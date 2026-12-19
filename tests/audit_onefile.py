"""Audit the single-program DOS wrapper independently of its builder."""
import hashlib
import json
from pathlib import Path
from audit_release_disk import read_d64
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/onefile-v02'
def main():
    m=json.loads((OUT/'manifest.json').read_text())
    prg=(ROOT/m['prg']['path']).read_bytes()
    assert hashlib.sha256(prg).hexdigest()==m['prg']['sha256']
    d=read_d64((ROOT/m['disk']['path']).read_bytes(),'onefile disk',True)
    assert len(d['files'])==1
    f=d['files'][0];assert f['name']=='TIE BREAK' and f.pop('_payload')==prg
    assert int.from_bytes(prg[:2],'little')==0x801
    assert 0x801+len(prg)-2<0xd000
    r={'passed':True,'prg_sha256':m['prg']['sha256'],'one_program_only':True,
       'directory_name':f['name'],'byte_exact_extraction':True,'disk':d}
    (OUT/'disk-audit.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k!='disk'},indent=2))
if __name__=='__main__':main()
