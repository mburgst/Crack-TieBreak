"""Build our copyable Tie Break from the explicitly selected, unchanged PAL input."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/release-v01'
FILES = ROOT/'analysis/disk/pal-ocean/extracted'
CC65 = ROOT/'tools/vendor/cc65-snapshot-20261024/upstream/bin'
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
BASE = ROOT/'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64'
BASE_HASH = '164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26'
CORE_HASH = '29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4'

def sha(data): return hashlib.sha256(data).hexdigest()
def run(args):
    r=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,text=True)
    if r.returncode: raise RuntimeError(str(args[0])+'\n'+r.stdout+r.stderr)
    return r.stdout+r.stderr

def assemble():
    loader=json.loads((ROOT/'build/loader/manifest.json').read_text())
    size=loader['resident_range'][1]-loader['resident_range'][0]+1
    run([CC65/'ca65.exe','--cpu','6502X','-g','-I',ROOT,'-D',f'RESIDENT_BYTES={size}',
         '-o',OUT/'boot.o',ROOT/'src/release/release.s'])
    (OUT/'boot.link').write_text('MEMORY { RAM: start=$07ff, size=$4801, file=%O; }\nSEGMENTS { CODE: load=RAM; }\n')
    run([CC65/'ld65.exe','-C',OUT/'boot.link','-Ln',OUT/'boot.lbl','-m',OUT/'boot.map',
         '-o',OUT/'boot.prg',OUT/'boot.o'])
    labels={m[2]:int(m[1],16) for m in re.finditer(r'^al ([0-9a-fA-F]+) \.([^\r\n]+)',(OUT/'boot.lbl').read_text(),re.M)}
    (OUT/'symbols.json').write_text(json.dumps(labels,indent=2)+'\n')
    return labels,loader

def patch(memory,address,old,new,description,ledger):
    old=bytes.fromhex(old) if isinstance(old,str) else bytes(old)
    new=bytes.fromhex(new) if isinstance(new,str) else bytes(new)
    assert len(old)==len(new),(description,'patch changes length')
    assert bytes(memory[address:address+len(old)])==old,(hex(address),description,'old bytes differ')
    memory[address:address+len(old)]=new
    ledger.append({'address':address,'address_hex':f'{address:04x}','old_hex':old.hex(),'new_hex':new.hex(),'description':description})

def adjust_notes(memory,start,ledger):
    old=bytes(memory[start:start+190]);new=bytearray()
    for off in range(0,190,2):
        frequency=int.from_bytes(old[off:off+2],'little')
        new.extend(round(frequency*985248/1022730).to_bytes(2,'little'))
    patch(memory,start,old,new,'NTSC base SID note frequencies scaled by PAL/NTSC clock ratio',ledger)

def make_core(labels,ntsc):
    memory=bytearray(65536)
    for name in ['02-GA.prg','03-GB.prg']:
        p=(FILES/name).read_bytes();start=int.from_bytes(p[:2],'little');memory[start:start+len(p)-2]=p[2:]
    assert sha(memory[0xb00:0xcff0])==CORE_HASH
    recipes=json.loads((ROOT/'analysis/gameplay/patches.json').read_text());ledger=[]
    for p in recipes['device_fixes']:
        patch(memory,p['address'],p['old_hex'],p['new_hex'],p['purpose'],ledger)
    for p in recipes['hooks']:
        symbol=p['new'].split()[1]
        patch(memory,p['address'],p['old_hex'],b'\x20'+struct.pack('<H',labels[symbol]),p['meaning'],ledger)
    if ntsc:
        patch(memory,0x9768,'20032a20d1c4ee0e9b',b'\x20'+struct.pack('<H',labels['ntsc_menu_tick'])+b'\x4c\x71\x97\xea\xea\xea',
              'PAL-rate menu music, RNG and frame counter; keyboard/raster remain physical-field paced',ledger)
        patch(memory,0x9a5f,'ee0d9bee0e9b',b'\x20'+struct.pack('<H',labels['ntsc_game_tick'])+b'\xea\xea\xea',
              'PAL-rate gameplay frame and animation counters, preserving both raster phases',ledger)
        adjust_notes(memory,0x2ad9,ledger)
    return b'\x00\x0b'+memory[0xb00:0xcff0],ledger

def pack(path,packer):
    target=path.with_suffix('.dali')
    log=run([packer,'-o',target,path])
    path.with_suffix('.dali.log').write_text(log)
    return target

def main():
    assert sha(BASE.read_bytes())==BASE_HASH
    status=json.loads((ROOT/'SOURCE_STATUS.json').read_text());assert status.get('working_base_adopted') is True
    assert status['working_base_sha256']==BASE_HASH
    OUT.mkdir(parents=True,exist_ok=True)
    labels,loader=assemble()
    packer=ROOT/'build/loader/dali-krill-v194.exe'
    assert packer.is_file(),'Build the decoder-matched bundled Dali first'
    original=json.loads((ROOT/'analysis/disk/pal-ocean/decode-report.json').read_text())
    originals=OUT/'extracted-original-files';originals.mkdir(exist_ok=True)
    for item in original['files']:
        source=FILES/Path(item['output']).name;data=source.read_bytes();assert sha(data)==item['sha256']
        (originals/source.name).write_bytes(data)
    contents=[('tie break',OUT/'boot.prg')];patches={}
    for ntsc,suffix in [(False,'p'),(True,'n')]:
        core,ledger=make_core(labels,ntsc);path=OUT/f'game{suffix}.prg';path.write_bytes(core)
        contents.append((f'game{suffix}',pack(path,packer)));patches[f'game{suffix}']=ledger
        title=bytearray(65536);raw=(FILES/'01-TD.prg').read_bytes();address=int.from_bytes(raw[:2],'little');title[address:address+len(raw)-2]=raw[2:]
        title_ledger=[]
        if ntsc:adjust_notes(title,0x80d9,title_ledger)
        path=OUT/f'title{suffix}.prg';path.write_bytes(raw[:2]+title[address:address+len(raw)-2])
        contents.append((f'title{suffix}',pack(path,packer)));patches[f'title{suffix}']=title_ledger
    for name in ['A','W','B','C']:
        source=next(originals.glob('*-'+name+'.prg'));contents.append((name.lower(),source))
    disk=OUT/'TieBreak-OurVersion-v01.d64'
    run([C1541,'-format','tie break ours,26','d64',disk])
    args=[C1541,'-attach',disk]
    for name,path in contents:args.extend(['-write',path,name])
    args.append('-list');directory=run(args);(OUT/'directory.txt').write_text(directory)
    assert disk.stat().st_size==174848
    manifest={'version':'v01','base':str(BASE.relative_to(ROOT)),'base_sha256':BASE_HASH,
              'base_was_explicitly_authorized':True,'intact_RADWAR_removal_demonstrated':False,
              'core_original_sha256':CORE_HASH,'packer':str(packer.relative_to(ROOT)),
              'packer_sha256':sha(packer.read_bytes()),'loader_manifest':loader,
              'patches':patches,'files':[{'name':name.upper(),'source':str(path.relative_to(ROOT)),
              'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())} for name,path in contents],
              'disk':{'path':str(disk.relative_to(ROOT)),'bytes':disk.stat().st_size,'sha256':sha(disk.read_bytes())},
              'qualification':'build complete; consult native qualification report before release',
              'limits':['No physical hardware certification.','NTSC base note tables and update rates are corrected; relative SID modulation and SFX pitch are not claimed identical to PAL.',
                        'PAL-N timing is not separately corrected.','Safe trainer sets-to-win range is 1..3, matching original five-set storage.']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'disk':manifest['disk'],'files':[(x['name'],x['bytes']) for x in manifest['files']],
                      'runtime_end':labels['ntsc_game_tick'],'startup':labels['start']},indent=2))

if __name__=='__main__':main()
