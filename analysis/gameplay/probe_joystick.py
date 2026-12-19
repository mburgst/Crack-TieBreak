"""Verify actual monitor joystick injection, not joyport output-pin writes."""
from pathlib import Path
import sys,json,time,struct
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
OUT=Path(__file__).resolve().parent/'native-joystick-03'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
SNAP=ROOT/'analysis/native/our-v01-pal8-02/game-menu.vsf'

def main():
    OUT.mkdir(exist_ok=False);r={'snapshot':str(SNAP),'protocol_primary':'https://raw.githubusercontent.com/VICE-Team/svn-mirror/main/vice/src/monitor/monitor_binary.c','steps':[]}
    v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    try:
        with v:
            v.restore(SNAP)
            def resource(name,value):
                n=name.encode('ascii');v.request(0x52,bytes([1,len(n)])+n+b'\4'+struct.pack('<I',value))
            resource('JoyPort1Device',37)
            v.request(0xa2,struct.pack('<HH',0,0x1f))
            def advance():
                v.request(0xaa);time.sleep(.12);v.registers()
            def mark(label):
                v.screenshot(OUT/(label+'.png'))
                row={'label':label,'registers':v.registers(),'selection':v.memory(0x2813,0x2813).hex(),'joypins':v.memory(0xdc00,0xdc01,'cpu').hex(),'mode':v.memory(0x41,0x4b).hex()};r['steps'].append(row);print(row,flush=True)
            advance();mark('before')
            for i,value in enumerate([2,2,16]+[16]*8):
                v.request(0xa2,struct.pack('<HH',0,0x1f^value));advance()
                v.request(0xa2,struct.pack('<HH',0,0x1f));advance()
                mark('step-%02d'%(i+1))
            r['method']='JoyPort1Device=37 I/O simulation; $a2 zero-based port0, active-low pins. +warp launch for rendered frames.'
            v.snapshot(OUT/'after-inputs.vsf')
            (OUT/'after-inputs-ram.bin').write_bytes(v.memory(0,65535))
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
