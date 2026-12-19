"""Bind final onefile release claims to exact artifacts and selected receipts."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/onefile-v02'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--boot',nargs='+',type=Path,required=True)
    p.add_argument('--io',nargs='+',type=Path,required=True);p.add_argument('--diskboot',type=Path,required=True)
    a=p.parse_args();m=json.loads((OUT/'manifest.json').read_text())
    prg=ROOT/m['prg']['path'];disk=ROOT/m['disk']['path']
    assert sha(prg)==m['prg']['sha256'];assert sha(disk)==m['disk']['sha256']
    def read_receipt(path,exact=True):
        path=(ROOT/path).resolve() if not path.is_absolute() else path.resolve()
        assert path.is_relative_to(ROOT)
        data=json.loads(path.read_text());assert data['passed'],path
        if exact:assert data['prg_sha256']==sha(prg),(path,'not exact final PRG')
        closure=data.get('closure')
        if closure:assert closure['process_closed'] and closure['quit_acknowledged'] and not closure['kill_used'] and closure['returncode']==0,path
        return {'receipt':str(path.relative_to(ROOT)),'sha256':sha(path),'result':data}
    boots=[read_receipt(x) for x in a.boot]
    assert {x['result']['machine'] for x in boots}=={'pal','ntsc','ntscold'}
    assert any(x['result'].get('docs_pages_distinct') for x in boots)
    for x in boots:assert not any(x['result']['disk_api_hits'].values()) and x['result']['core_exact']
    ios=[read_receipt(x) for x in a.io];diskboot=read_receipt(a.diskboot)
    assert diskboot['result']['core_exact']
    assert not any(diskboot['result']['post_start_disk_api_hits'].values())
    assert any(x['result']['second_drive'] and x['result']['device']==9 for x in ios)
    assert any(x['result']['readonly'] for x in ios)
    assert any(x['result']['missing_device'] for x in ios)
    components=[read_receipt(ROOT/'build/onefile-decoder/test-result.json',False),
                read_receipt(ROOT/'build/onefile-handoff/result.json',False),
                read_receipt(ROOT/'analysis/onefile-save/routine-tests.json',False),
                read_receipt(OUT/'disk-audit.json',False)]
    assert components[0]['result']['decoder_sha256']==sha(OUT/'decoder.bin')
    for name,digest in components[1]['result']['input_sha256'].items():
        assert sha(OUT/name)==digest,('stale handoff proof',name)
    for segment in components[2]['result']['hooks']['segments']:
        assert sha(OUT/segment['file'])==segment['sha256'],('stale save proof',segment['file'])
    assert components[3]['result']['prg_sha256']==sha(prg)
    source=json.loads((ROOT/'analysis/disk/pal-ocean/decode-report.json').read_text())
    originals=[]
    for f in source['files']:
        path=ROOT/'analysis/disk/pal-ocean/extracted'/Path(f['output']).name
        assert sha(path)==f['sha256'];originals.append({'file':path.name,'sha256':sha(path)})
    base=ROOT/'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64'
    assert sha(base)==m['base_sha256']
    v01=ROOT/'release/TieBreak-OurVersion-v01.d64'
    assert sha(v01)=='3bff4b2d48c949ffccf0e9f36fba20734044c78c668a0339fb9d8bb1e40d43ae'
    result={'passed':True,'version':'v02-onefile','prg_sha256':sha(prg),'disk_sha256':sha(disk),
            'prg_bytes':prg.stat().st_size,'native_boot_cases':boots,'native_io_cases':ios,
            'native_diskboot_case':diskboot,'component_cases':components,
            'originals_unchanged':originals,'base_sha256':sha(base),'v01_disk_unchanged':True,
            'scope':'One initial PRG load; title, embedded guide and complete game run from RAM; ordinary persistent save/load uses selected storage',
            'limits':['Native VICE evidence, not physical C64/drive certification.',
                      'No complete match or tournament playthrough certification.',
                      'Relative SID modulation/SFX pitch and PAL-N remain earlier qualification limits.',
                      'Interrupted writes or failing media are not made atomic.',
                      'User-authorized unqualified PAL source; intact RADWAR removal not demonstrated.']}
    (OUT/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'passed':True,'prg_sha256':result['prg_sha256'],'native_boot_cases':len(boots),'native_io_cases':len(ios)},indent=2))
if __name__=='__main__':main()
