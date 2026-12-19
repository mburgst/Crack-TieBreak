"""Assemble own hooks and exercise original scoring code with py65.

No scene release implementation is read.  Oracle for point trainer is the
unaltered original routine given the requested physical-side winner.  Off-mode
compares full resident memory and CPU state against the unaltered original.
"""
from pathlib import Path
import hashlib, itertools, json, subprocess
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
CC65=ROOT/'tools/vendor/cc65-snapshot-20261024/upstream/bin'
CORE=(ROOT/'analysis/native/pal-handoff-01/entry-ram.bin').read_bytes()
EXPECTED='29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4'
PATCHES=json.loads((OUT/'patches.json').read_text())

def build():
    assert hashlib.sha256(CORE[0xb00:0xcff0]).hexdigest()==EXPECTED
    (OUT/'trainer-driver.s').write_text('.setcpu "6502"\n.segment "CODE"\n.export hook_point,hook_set,hook_match,trainer_side,trainer_hooks_end\n.include "../../src/release/trainer_hooks.inc"\n')
    (OUT/'trainer-driver.cfg').write_text('MEMORY { RAM: start=$0900, size=$01f0, file=%O; }\nSEGMENTS { CODE: load=RAM, type=rw; }\n')
    subprocess.run([str(CC65/'ca65.exe'),'trainer-driver.s','-o','trainer-driver.o'],cwd=OUT,check=True,capture_output=True)
    subprocess.run([str(CC65/'ld65.exe'),'-C','trainer-driver.cfg','-o','trainer-hooks.bin','-Ln','trainer-hooks.labels','trainer-driver.o'],cwd=OUT,check=True,capture_output=True)
    labels={}
    for line in (OUT/'trainer-hooks.labels').read_text().splitlines():
        _,value,name=line.split()
        labels[name.lstrip('.')]=int(value,16)
    binary=(OUT/'trainer-hooks.bin').read_bytes()
    result={'origin':0x900,'bytes':len(binary),'end_exclusive':0x900+len(binary),'sha256':hashlib.sha256(binary).hexdigest(),'labels':labels}
    (OUT/'trainer-build.json').write_text(json.dumps(result,indent=2)+'\n')
    return binary,labels

def patched(binary,labels):
    mem=list(CORE)
    mem[0x900:0x900+len(binary)]=binary
    mem[0xaf1:0xaf4]=[0,0,0]
    for p in PATCHES['hooks']:
        address=p['address']
        old=bytes.fromhex(p['old_hex'])
        assert bytes(mem[address:address+len(old)])==old
        target=labels[p['new'].split()[1]]
        mem[address:address+3]=[0x20,target&255,target>>8]
    return mem

def call(mem,entry,registers=(0x73,0x61,0x29,0xc5)):
    cpu=MPU(memory=list(mem))
    cpu.a,cpu.x,cpu.y,cpu.p=registers
    cpu.pc=entry;cpu.sp=0xfd
    cpu.memory[0x1fe]=0xff;cpu.memory[0x1ff]=0x01
    for n in range(10000):
        if cpu.pc==0x200:
            return cpu,n
        cpu.step()
    raise AssertionError(f'No return from {entry:04x}, pc={cpu.pc:04x}')

def state(cpu):
    # B/U are PHP/PLP presentation bits, not separate NMOS CPU registers.
    return (cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p&~0x30)

def equal_effect(a,b):
    assert state(a)==state(b),(state(a),state(b))
    # Stack temporaries, our private low-memory code/options/scratch, and the
    # three patched call sites are deliberately excluded; all game state stays.
    assert a.memory[0xb00:0xace0]==b.memory[0xb00:0xace0]
    assert a.memory[0xace3:0xb1b4]==b.memory[0xace3:0xb1b4]
    assert a.memory[0xb1b7:0xb2b1]==b.memory[0xb1b7:0xb2b1]
    assert a.memory[0xb2b4:]==b.memory[0xb2b4:]
    assert a.memory[:0x100]==b.memory[:0x100]
    assert a.memory[0x200:0x900]==b.memory[0x200:0x900]

def seed(mem,*,tie=0,side=0,server=0,winner=0,p0=0,p1=0,fault=0):
    m=list(mem)
    m[0xb307]=tie;m[0xb97d]=side;m[0xb191]=server
    m[0xb190]=server;m[0xb18e]=fault;m[0xb18f]=winner
    m[0xb2fa:0xb2fc]=[p0,p1]
    m[0x9bfc:0x9bfe]=[p0,p1] if tie else [0,0]
    m[0xb192]=1;m[0xb193]=1;m[0xb306]=1;m[0x4b]=2
    return m

def main():
    binary,labels=build();work=patched(binary,labels)
    count={'off_point':0,'on_point':0,'off_game':0,'set_trainer':0,'set_hook_register_contract':0,'match_length':0,'device_instruction':0}
    # Normal scores include deuce/advantage, game-winning and ordinary points;
    # tiebreak scores include 6-all, one-point leads and two-point wins.
    scores={0:[(0,0),(2,1),(3,2),(3,3),(4,3),(3,4)],1:[(0,0),(5,6),(6,6),(6,7),(7,6),(10,9)]}
    for tie,side,server,winner,fault in itertools.product((0,1),(0,1),(0,1),(0,1,255),(0,1)):
        for p0,p1 in scores[tie]:
            original=seed(CORE,tie=tie,side=side,server=server,winner=winner,p0=p0,p1=p1,fault=fault)
            changed=seed(work,tie=tie,side=side,server=server,winner=winner,p0=p0,p1=p1,fault=fault)
            equal_effect(call(original,0xb1b4)[0],call(changed,0xb1b4)[0]);count['off_point']+=1
            for chosen in (1,2):
                wanted=side^(chosen-1)
                oracle=list(original);oracle[0xb18f]=wanted
                changed[0xaf1]=chosen
                a=call(oracle,0xb1b4)[0];b=call(changed,0xb1b4)[0]
                equal_effect(a,b)
                assert b.memory[0xb18f]==wanted
                count['on_point']+=1
    # Every finished game enters b25b.  Exercise both game winners, all court
    # orientations and each of the five legal set slots, including tie breaks.
    cases=[(0,5,4,False),(0,4,5,False),(0,6,5,False),(0,5,6,False),
           (0,5,5,False),(1,6,6,True),(0,1,1,False)]
    for side,server,slot,gamewinner,(tie,g0,g1,finishtie) in itertools.product((0,1),(0,1),range(1,6),(0,1),cases):
        # b25b maps ordinary point-array winner through server+court side;
        # tiebreak point arrays already have the logical team order.
        pointwinner=gamewinner if tie else gamewinner^side^server
        setup={'tie':tie,'side':side,'server':server,'p0':2 if pointwinner else 4,'p1':4 if pointwinner else 2}
        a=seed(CORE,**setup);b=seed(work,**setup)
        for m in (a,b):
            m[0xb306]=slot
            m[0xb2fc:0xb306]=[6,2,2,6,6,1,3,6,0,0]
            base=0xb2fc+(slot-1)*2;m[base:base+2]=[g0,g1]
        normal=call(a,0xb25b)[0];off=call(b,0xb25b)[0]
        equal_effect(normal,off);count['off_game']+=1
        complete=normal.memory[0xb306]==slot+1
        for chosen in (1,2):
            b[0xaf2]=chosen
            trained=call(b,0xb25b)[0]
            expected=list(normal.memory[base:base+2])
            if complete and expected[chosen-1]<expected[2-chosen]:expected.reverse()
            assert trained.memory[base:base+2]==expected,(side,server,slot,gamewinner,tie,g0,g1,chosen,expected,trained.memory[base:base+2])
            assert trained.memory[0xb306]==normal.memory[0xb306]
            if complete:
                sets=[0,0]
                for i in range(slot):
                    first,second=trained.memory[0xb2fc+2*i:0xb2fe+2*i]
                    sets[0 if first>=second else 1]+=1
                assert trained.memory[0xb2f8:0xb2fa]==sets
            else:
                equal_effect(normal,trained)
            count['set_trainer']+=1
    for option,slot,registers in itertools.product((0,1,2),range(1,6),[(0x73,0x61,0x29,0xc5),(0,0,0,0x0a)]):
        a=list(CORE);b=list(work)
        for m in (a,b):
            m[0xb306]=slot;m[0xb2fc+(slot-1)*2:0xb2fe+(slot-1)*2]=[6,2]
        b[0xaf2]=option
        # A one-instruction oracle verifies the displaced INC's exact register
        # and flag contract, independent of the later changed match outcome.
        a[0x300:0x304]=list(CORE[0xb2b1:0xb2b4])+[0x60]
        original=call(a,0x300,registers)[0];trained=call(b,labels['hook_set'],registers)[0]
        assert state(original)==state(trained),(option,slot,state(original),state(trained))
        count['set_hook_register_contract']+=1
    for option,default,registers in itertools.product(range(8),(2,3),[(0x73,0x61,0x29,0xc5),(0x00,0x00,0x00,0x0a)]):
        a=list(CORE);b=list(work)
        a[0x4b]=b[0x4b]=default;b[0xaf3]=option
        original=call(a,0xb195,registers)[0];trained=call(b,labels['hook_match'],registers)[0]
        assert state(original)==state(trained)
        assert trained.memory[0x4b]==(option if 1<=option<=3 else default)
        for addr in range(0xb195,0xb308):
            if addr not in (0xb1b4,0xb1b5,0xb1b6,0xb2b1,0xb2b2,0xb2b3):assert original.memory[addr]==trained.memory[addr]
        count['match_length']+=1
    for fix in PATCHES['device_fixes']:
        addr=fix['address'];assert CORE[addr:addr+2].hex()==fix['old_hex']
        for device in (8,9,10,11,30):
            m=list(CORE);m[addr:addr+2]=bytes.fromhex(fix['new_hex']);m[0xba]=device
            cpu=MPU(memory=m);cpu.pc=addr;cpu.a=0x73;cpu.y=0x29;cpu.step()
            assert cpu.x==device and cpu.a==0x73 and cpu.y==0x29
            assert bytes(m[addr+4:addr+7])==b'\x20\xba\xff'
            count['device_instruction']+=1
    result={'passed':True,'method':'py65 executes assembled own hooks plus original scoring routines; no scene patch implementation used','source_core_sha256':EXPECTED,'counts':count,'total_cases':sum(count.values()),'hooks':json.loads((OUT/'trainer-build.json').read_text()),'limits':['Pure 6502 routine tests do not certify the entire game or physical hardware.','Native VICE validation is recorded separately.']}
    (OUT/'trainer-tests.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
