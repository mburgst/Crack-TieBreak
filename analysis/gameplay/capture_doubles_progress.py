from pathlib import Path
import hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-auto-doubles-progress-01'
SNAP=Path(__file__).resolve().parent/'native-auto-doubles-01/after-point.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    OUT.mkdir(exist_ok=False);r={'scope':'Continue the naturally scored doubles state, without game-code/register/score edits; two-second PAL progress sample.','snapshot_sha256':hashlib.sha256(SNAP.read_bytes()).hexdigest()}
    v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    def sample():
        return {'registers':v.registers(),'animation_frame':v.memory(0x9b0d,0x9b0e).hex(),'ball':v.memory(0xa69b,0xa6a5).hex(),'player1':v.memory(0xb96d,0xb983).hex(),'player2':v.memory(0xb984,0xb99a).hex(),'player3':v.memory(0xb99b,0xb9b1).hex(),'player4':v.memory(0xb9b2,0xb9c8).hex(),'points':v.memory(0xb2fa,0xb2fb).hex()}
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',1);set_resource(v,'JoyPort2Device',1);set_resource(v,'Speed',100)
            r['before']=sample()
            checks={hex(a):v.checkpoint(a,stop=False) for a in (0x99bc,0x9a74,0xb1b4)}
            v.request(0xaa);time.sleep(2);v.registers()
            r['after']=sample();r['hits']={name:v.checkpoint_info(ident) for name,ident in checks.items()}
            assert r['hits']['0x99bc']['hits']>=90
            assert r['before']['animation_frame']!=r['after']['animation_frame']
            assert any(r['before'][name]!=r['after'][name] for name in ('ball','player1','player2','player3','player4'))
            v.screenshot(OUT/'court-progress.png');(OUT/'ram.bin').write_bytes(v.memory(0,65535))
            r['passed']=True
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
