"""Private RAM tests of our scoring hooks in owned, hidden native PAL VICE."""
from pathlib import Path
import hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from verify_trainers import build,patched,seed,CORE,PATCHES
OUT=Path(__file__).resolve().parent/'native-routines-02'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
SNAP=ROOT/'analysis/native/pal-handoff-01/menu.vsf'

def main():
    OUT.mkdir(exist_ok=False)
    binary,labels=build();work=patched(binary,labels)
    saved_hash=hashlib.sha256(SNAP.read_bytes()).hexdigest()
    report={'method':'Native PAL VICE restores original native menu snapshot; own hooks and synthetic scoring fixtures only in private RAM. No source disk or snapshot is written.','routine_cases':[]}
    v=HiddenViceBinary(VICE,OUT/'vice.log')
    def prepare(values):
        v.restore(SNAP)
        v.write(0x900,binary);v.write(0xaf1,b'\0\0\0')
        for p in PATCHES['hooks']:v.write(p['address'],work[p['address']:p['address']+3])
        # Only original scoring variables are seeded. Code outside the three
        # hook sites remains the original native-loaded program.
        for addr,length in [(0x4a,2),(0x9bfc,2),(0xb18d,8),(0xb2f8,16),(0xb97d,1)]:
            v.write(addr,values[addr:addr+length])
        regs=v.registers();v.set_registers(FL=(regs['FL']|4)&~8)
    try:
        with v:
            for tie,side,server,chosen in [(0,0,0,1),(0,1,0,1),(0,1,1,2),(1,0,1,1),(1,1,1,2)]:
                values=seed(work,tie=tie,side=side,server=server,winner=chosen%2,p0=0,p1=0)
                prepare(values);v.write(0xaf1,[chosen]);v.call(0xb1b4)
                result=v.memory(0xb2fa,0xb2fb)
                index=chosen-1 if tie else side^(chosen-1)^server
                expected=bytes([1,0] if index==0 else [0,1])
                assert result==expected,(tie,side,server,chosen,result,expected)
                report['routine_cases'].append({'kind':'point','tie':tie,'side':side,'server':server,'chosen':chosen,'point_counters':result.hex(),'expected':expected.hex(),'registers':v.registers()})
            for slot,chosen,actual in [(1,1,1),(1,2,0),(3,1,1),(5,2,0)]:
                values=seed(work,p0=4 if actual==0 else 2,p1=4 if actual==1 else 2)
                values[0xb306]=slot
                base=0xb2fc+2*(slot-1)
                values[0xb2fc:0xb306]=[6,2,2,6,6,2,2,6,0,0]
                values[base:base+2]=[5,4] if actual==0 else [4,5]
                prepare(values);v.write(0xaf2,[chosen]);v.call(0xb25b)
                result=v.memory(base,base+1)
                expected=bytes([6,4] if chosen==1 else [4,6])
                assert result==expected,(slot,chosen,actual,result,expected)
                assert v.memory(0xb306,0xb306)==bytes([slot+1])
                report['routine_cases'].append({'kind':'set','slot':slot,'chosen':chosen,'actual_game_winner':actual+1,'game_totals':result.hex(),'expected':expected.hex(),'sets_won':v.memory(0xb2f8,0xb2f9).hex(),'registers':v.registers()})
            for option in (0,1,2,3,4,6):
                prepare(seed(work));v.write(0x4b,[2]);v.write(0xaf3,[option]);v.call(labels['hook_match'])
                actual=v.memory(0x4b,0x4b)[0];expected=option if 1<=option<=3 else 2
                assert actual==expected
                report['routine_cases'].append({'kind':'match_length','option':option,'sets_to_win':actual,'expected':expected,'registers':v.registers()})
            report['scope']='Scoring CPU routines only; these fixtures are not a natural full-match or display qualification.'
            report['passed']=True
    finally:
        report['closure']=v.close()
        report['original_snapshot_unchanged']=hashlib.sha256(SNAP.read_bytes()).hexdigest()==saved_hash
        (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
