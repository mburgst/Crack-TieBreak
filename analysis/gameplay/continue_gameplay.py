from pathlib import Path
import json,sys,time,struct
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-gameplay-progress-01'
SNAP=Path(__file__).resolve().parent/'native-gameplay-irq-01/on-court.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    OUT.mkdir(exist_ok=False);r={'steps':[]};v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',1)
            set_resource(v,'JoyPort2Device',37)
            checks={hex(a):v.checkpoint(a,stop=False) for a in (0xb1b4,0xb32f)}
            v.request(0xa2,struct.pack('<HH',1,0xff))
            for n in range(6):
                if n==2:v.request(0xa2,struct.pack('<HH',1,0xef))
                if n==3:v.request(0xa2,struct.pack('<HH',1,0xff))
                v.request(0xaa);time.sleep(1.5);v.registers()
                row={'seconds':(n+1)*1.5,'registers':v.registers(),'game_phase':v.memory(0xb18c,0xb194).hex(),'score':v.memory(0xb2f8,0xb307).hex(),'player1':v.memory(0xb96d,0xb983).hex(),'player2':v.memory(0xb984,0xb99a).hex(),'ready':v.memory(0xb330,0xb330).hex(),'ball':v.memory(0xa69b,0xa6a5).hex(),'hits':{name:v.checkpoint_info(ident) for name,ident in checks.items()}}
                r['steps'].append(row);print(row,flush=True);v.screenshot(OUT/f'court-{n:02d}.png')
            (OUT/'ram.bin').write_bytes(v.memory(0,65535));v.snapshot(OUT/'after.vsf')
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':main()
