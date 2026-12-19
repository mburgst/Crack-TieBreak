from pathlib import Path
import json,sys,time,struct
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-gameplay-irq-01'
SNAP=Path(__file__).resolve().parent/'native-joystick-03/after-inputs.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    OUT.mkdir(exist_ok=False);r={};v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',37)
            v.write(0xaf1,[0,0,0])
            v.request(0xa2,struct.pack('<HH',0,0xef));v.run_instructions(65535)
            v.request(0xa2,struct.pack('<HH',0,0xff));v.resume_until(0xace0,timeout=25)
            set_resource(v,'JoyPort1Device',1)
            v.run_instructions(1);v.resume_until(0xace3,timeout=15)
            checks={hex(a):v.checkpoint(a,stop=False) for a in (0x99bc,0x9a74,0xb1b4,0xab2d,0x9f64)}
            r['before']=v.registers();r['state_before']=v.memory(0x9b0d,0x9b0e).hex()
            v.request(0xaa);time.sleep(.6);v.registers()
            r['after']=v.registers();r['state_after']=v.memory(0x9b0d,0x9b0e).hex()
            r['hits']={name:v.checkpoint_info(ident) for name,ident in checks.items()}
            (OUT/'ram.bin').write_bytes(v.memory(0,65535))
            r['io']=v.memory(0xd000,0xddff,'cpu').hex()
            r['irq_vector']=v.memory(0xfffe,0xffff).hex()
            r['vic_regs']=v.memory(0xd011,0xd01a,'cpu').hex()
            r['cia1']=v.memory(0xdc00,0xdc0f,'cpu').hex()
            r['cia2']=v.memory(0xdd00,0xdd0f,'cpu').hex()
            v.screenshot(OUT/'on-court.png');v.snapshot(OUT/'on-court.vsf')
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
