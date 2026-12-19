"""Exercise actual assembled bounded-load hooks with a KERNAL channel model.

The model supplies bytes/status only at public KERNAL entry points. Assembly
performs all bounds checks, validation, staging, commits and resume unwinding.
Native VICE save/load tests are a separate qualification gate.
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import onefile_save

def setup():
    manifest=onefile_save.build()
    mem=bytearray((ROOT/'analysis/native/pal-handoff-01/entry-ram.bin').read_bytes())
    for address in [0x8570,0x85bb,0x85d5,0x8c8b,0x8cdc,0x8cf6]:
        assert mem[address:address+2]==b'\xa2\x08'
        mem[address:address+2]=b'\xa6\xba'
    ledger=onefile_save.apply(mem)
    common=(onefile_save.OUT/'save-common.bin').read_bytes()
    mem[0x9c0:0x9c0+len(common)]=common
    dos=(onefile_save.OUT/'save-dos-status.bin').read_bytes()
    mem[0x8a8:0x8a8+len(dos)]=dos
    return mem,manifest,ledger

class Channel:
    def __init__(self,mem,payload=None,device=8,save_error=0,read_error_at=None,dos_error=0):
        self.cpu=MPU(memory=list(mem));self.payload=payload;self.position=0
        self.status=0;self.calls=[];self.saved=None;self.save_error=save_error
        self.dos_error=dos_error;self.status_channel=False;self.dos_position=0
        self.read_error_at=read_error_at;self.cpu.memory[0xba]=device
        self.cpu.memory[0xaf0]=device;self.device=device
    def returns(self):
        c=self.cpu;c.sp=(c.sp+1)&255;low=c.memory[0x100+c.sp]
        c.sp=(c.sp+1)&255;high=c.memory[0x100+c.sp]
        c.pc=((high<<8)+low+1)&65535
    def carry(self,on):self.cpu.p=(self.cpu.p&254)|int(on)
    def call(self,entry,max_steps=30000):
        c=self.cpu;c.pc=entry;c.sp=0xfd;c.memory[0x1fe]=0xff;c.memory[0x1ff]=1
        for n in range(max_steps):
            if c.pc==0x200:return c,n
            if c.pc in [0x9734,0xc531,0xff84,0x96e4,0xc53a,0x9706]:
                self.returns();continue
            if c.pc==0xffbd:self.calls.append(('setnam',c.a));self.returns();continue
            if c.pc==0xffba:
                assert c.x==self.device,(c.x,self.device)
                self.status_channel=(c.y==15)
                c.memory[0xba]=c.x;self.calls.append(('setlfs',c.x,c.y));self.returns();continue
            if c.pc==0xffc0:
                self.calls.append(('open',));self.carry(self.payload is None)
                self.returns();continue
            if c.pc==0xffc6:self.carry(False);self.returns();continue
            if c.pc==0xffcf:
                if self.status_channel:
                    status=f'{self.dos_error:02d},STATUS,00,00\r'.encode()
                    c.a=status[self.dos_position];self.dos_position+=1
                    self.returns();continue
                data=self.payload or b''
                c.a=data[self.position] if self.position<len(data) else 0
                self.position+=1
                self.status=64 if self.position>=len(data) else 0
                if self.read_error_at is not None and self.position>=self.read_error_at:self.status=2
                self.returns();continue
            if c.pc==0xffb7:c.a=self.status;self.returns();continue
            if c.pc in (0xffc3,0xffcc):self.returns();continue
            if c.pc==0xffd8:
                start=c.memory[c.a]+256*c.memory[(c.a+1)&255]
                end=c.x+256*c.y
                self.saved=bytes(c.memory[start:end]);c.a=self.save_error
                self.carry(bool(self.save_error));self.returns();continue
            c.step()
        raise AssertionError(f'No return from ${entry:04x}; pc=${c.pc:04x}')

def main():
    mem,manifest,ledger=setup();root=ROOT/'analysis/onefile-save'
    root.mkdir(parents=True,exist_ok=True);counts={}
    def inc(key):counts[key]=counts.get(key,0)+1
    originals=ROOT/'analysis/disk/pal-ocean/extracted'
    rank=(originals/'05-W.prg').read_bytes()
    tournaments=[(originals/f).read_bytes() for f in ['04-A.prg','06-B.prg','07-C.prg']]
    cases=[('rank',0x8557,0x1e42,257,rank),
           *[(f'tour-{i}',0x8c6c,0x701,166,p) for i,p in enumerate(tournaments)]]
    for name,entry,start,length,data in cases:
        for device in [8,9,10,11,30]:
            ch=Channel(mem,data,device);cpu,n=ch.call(entry)
            assert bytes(cpu.memory[start:start+length])==data[2:]
            assert cpu.memory[0xaf8]==0
            assert cpu.memory[0x8a8:0x900]==list(mem[0x8a8:0x900])
            inc('valid_original_files_devices')
        badfiles=[None,b'',data[:1],data[:2],data[:3],data[:-1],data+b'X',data+b'X'*400,
                  b'\xff\xff'+data[2:]]
        for bad in badfiles:
            ch=Channel(mem,bad,9);before=bytes(ch.cpu.memory[start:start+length]);cpu,n=ch.call(entry)
            assert bytes(cpu.memory[start:start+length])==before,(name,bad)
            assert cpu.memory[0xaf8]!=0
            assert cpu.memory[0x8a8:0x900]==list(mem[0x8a8:0x900])
            assert ch.position<=length+2
            inc('missing_bad_length_header_retains_state')
        for error_at in [3,33,length]:
            ch=Channel(mem,data,9,read_error_at=error_at);before=bytes(ch.cpu.memory[start:start+length])
            cpu,n=ch.call(entry);assert cpu.memory[0xaf8]!=0
            assert bytes(cpu.memory[start:start+length])==before;inc('read_error_retains_state')
    for count in range(256):
        data=bytearray(rank);data[2]=count;ch=Channel(mem,data);cpu,n=ch.call(0x8557)
        assert bool(cpu.memory[0xaf8]==0)==(count in [2,4,8,16]),count
        inc('ranking_bracket_count_validation')
    for mode in [0,1,2,255]:
        for count in [0,1,2,5,6,10,11,255]:
            for court in [0,3,4,255]:
                data=bytearray(tournaments[0]);data[2]=mode;data[3]=count
                data[4]=16 if mode==0 else 32;data[5]=court
                valid=mode in [0,1] and 2<=count<=(10 if mode==0 else 5) and court<4
                ch=Channel(mem,data);cpu,n=ch.call(0x8c6c)
                assert bool(cpu.memory[0xaf8]==0)==valid,(mode,count,court)
                inc('tournament_bounds_validation')
    # Prove guard unwinds just the resume wrapper, reaching original main-menu
    # return instead of unconditional original $87e0 resumed-tournament entry.
    for data in [None,b'\x01\x07'+b'\0'*166]:
        ch=Channel(mem,data);c=ch.cpu;c.memory[0x200:0x204]=[0x20,manifest['symbols']['io_resume_guard']&255,
                          manifest['symbols']['io_resume_guard']>>8,0x00]
        # Fake caller return sentinel $0200 from $85f8 and wrapper return $861f.
        c.pc=manifest['symbols']['io_resume_guard'];c.sp=0xfb
        c.memory[0x1fc:0x200]=[0x1f,0x86,0xff,0x01]
        # Inline stepping with Channel.call's outer sentinel stack substituted
        # by a tiny wrapper invokes it with one additional valid frame.
        wrapper=0x0300;c.memory[wrapper:wrapper+7]=[0x20,c.pc&255,c.pc>>8,0x4c,0x02,0x02,0x60]
        # On failure, guard's PLA/PLA removes wrapper return and RTS reaches0200.
        cpu,n=ch.call(wrapper);assert cpu.memory[0xaf8]!=0;inc('resume_failure_returns_main_menu')
    for entry,start,length in [(0x85a0,0x1e42,257),(0x8cbb,0x701,166)]:
        for device in [8,9,10,30]:
            for error in [0,5,25,28]:
                ch=Channel(mem,rank,device,save_error=error)
                before=bytes(ch.cpu.memory[start:start+length]);cpu,n=ch.call(entry)
                assert ch.saved==before
                assert bytes(cpu.memory[start:start+length])==before
                assert cpu.memory[0xaf8]==error
                inc('save_success_error_returns_intact')
        for dos_error in [0,25,26,63,72,74]:
            ch=Channel(mem,rank,9,dos_error=dos_error)
            ch.cpu.p|=8  # DOS numeric parsing must be binary even after BCD scoring.
            before=bytes(ch.cpu.memory[start:start+length]);cpu,n=ch.call(entry)
            assert bytes(cpu.memory[start:start+length])==before
            assert cpu.memory[0xaf8]==dos_error
            inc('save_dos_status_error_returns_intact')
    result={'passed':True,'counts':counts,'total':sum(counts.values()),'hooks':manifest,
            'patch_ledger':ledger,'scope':'Assembled 6502 hooks with public KERNAL channel model; native VICE separate'}
    (root/'routine-tests.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'passed':True,'counts':counts,'total':sum(counts.values())},indent=2))

if __name__=='__main__':main()
