"""Reproducible memory-only Tie Break successor; never modifies v01 artifacts."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/onefile-v02'
sys.path.insert(0,str(ROOT/'tools'))
import build_release as original_builder
import onefile_decoder

def sha(data):return hashlib.sha256(data).hexdigest()
def run(args):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,text=True)
    if p.returncode:raise RuntimeError(p.stdout+p.stderr)
    return p.stdout+p.stderr
def assemble(name,origin,size):
    cfg=OUT/(name+'.cfg')
    cfg.write_text(f'MEMORY {{ RAM: start=${origin:04x}, size=${size:04x}, file=%O; }}\nSEGMENTS {{ CODE: load=RAM; }}\n')
    run([original_builder.CC65/'ca65.exe','--cpu','6502','-g','-I',ROOT,'-o',OUT/(name+'.o'),ROOT/'src/onefile'/(name+'.s')])
    run([original_builder.CC65/'ld65.exe','-C',cfg,'-Ln',OUT/(name+'.lbl'),'-m',OUT/(name+'.map'),'-o',OUT/(name+'.bin'),OUT/(name+'.o')])
    labels={m[2]:int(m[1],16) for m in re.finditer(r'^al ([0-9a-fA-F]+) \.([^\r\n]+)',(OUT/(name+'.lbl')).read_text(),re.M)}
    (OUT/(name+'-symbols.json')).write_text(json.dumps(labels,indent=2)+'\n')
    return (OUT/(name+'.bin')).read_bytes(),labels
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    base=original_builder.BASE.read_bytes();assert sha(base)==original_builder.BASE_HASH
    status=json.loads((ROOT/'SOURCE_STATUS.json').read_text());assert status['working_base_adopted']
    run([sys.executable,ROOT/'tools/onefile_docs.py','--output',OUT/'docs_pages.inc'])
    decoder,dec_labels=onefile_decoder.assemble(OUT/'decoder-build')
    (OUT/'decoder.bin').write_bytes(decoder)
    import onefile_save
    onefile_save.build(out=OUT)
    runtime,labels=assemble('runtime',0x900,0x1f0)
    (OUT/'runtime-api.inc').write_text('\n'.join(f'{k} = ${v:04x}' for k,v in labels.items() if not k.startswith('@'))+'\n')
    cores={};ledgers={}
    for ntsc,name in [(False,'gamep'),(True,'gamen')]:
        core,ledger=original_builder.make_core(labels,ntsc)
        memory=bytearray(65536);memory[0xb00:0xcff0]=core[2:]
        ledger+=onefile_save.apply(memory,out=OUT)
        cores[name]=bytes(memory[0xb00:0xcff0]);ledgers[name]=ledger
        (OUT/(name+'.prg')).write_bytes(b'\x00\x0b'+cores[name])
    packer=original_builder.ROOT/'build/loader/dali-krill-v194.exe'
    assert sha(packer.read_bytes())==onefile_decoder.PACKER_SHA256
    (OUT/'core-pack.log').write_text(run([packer,'-o',OUT/'core.dali',OUT/'gamep.prg']))
    core_pack=(OUT/'core.dali').read_bytes();core_address=int.from_bytes(core_pack[:2],'little')
    assert core_address+len(core_pack)-2==0xcff0
    assert 0xb00+len(core_pack)-2<=0x6000
    td=(original_builder.FILES/'01-TD.prg').read_bytes();title=bytearray(65536)
    start=int.from_bytes(td[:2],'little');title[start:start+len(td)-2]=td[2:]
    view=bytearray(65536)
    view[0xa000:0xb4d0]=title[0x8000:0x94d0]
    view[0xc000:0xc3e8]=title[0x6f42:0x732a]
    view[0xc400:0xc7e8]=title[0x732a:0x7712]
    view[0xe000:0xff40]=title[0x5002:0x6f42]
    (OUT/'title-view.prg').write_bytes(b'\x00\xa0'+view[0xa000:0xff40])
    (OUT/'title-pack.log').write_text(onefile_decoder.pack_non_inplace(OUT/'title-view.prg',OUT/'title.dali'))
    title_pack=(OUT/'title.dali').read_bytes();assert 0x6000+len(title_pack)-2<=0x9500
    # Run one shared PAL payload and apply only the exact emitted NTSC deltas.
    diffs=bytearray();hunks=[];i=0
    while i<len(cores['gamep']):
        if cores['gamep'][i]==cores['gamen'][i]:i+=1;continue
        begin=i
        while i<len(cores['gamep']) and cores['gamep'][i]!=cores['gamen'][i] and i-begin<255:i+=1
        # Merge intervening equal bytes of the SID frequency table to reduce descriptors.
        if begin+0xb00>=0x2ad9 and begin+0xb00<0x2b97:i=0x2b97-0xb00
        data=cores['gamen'][begin:i];addr=begin+0xb00
        diffs+=struct.pack('<HB',addr,len(data))+data;hunks.append({'address':addr,'bytes':len(data)})
    diffs+=b'\0\0';assert len(diffs)<256
    (OUT/'ntsc-patches.bin').write_bytes(diffs)
    (OUT/'ntsc-notes.bin').write_bytes(cores['gamen'][0x2ad9-0xb00:0x2b97-0xb00])
    constants={'CORE_PACKED_ADDRESS':core_address,'CORE_PACKED_BYTES':len(core_pack)-2,
               'TITLE_PACKED_BYTES':len(title_pack)-2,'TITLE_BACKGROUND':title[0x7712],
               'DECODER_BYTES':len(decoder),'RUNTIME_BYTES':len(runtime)}
    constants['DALI_MEMORY_UNPACK']=dec_labels['dali_memory_unpack']
    constants['DALI_MEMORY_UNPACK_INPLACE']=dec_labels['dali_memory_unpack_inplace']
    def write_constants():
        (OUT/'constants.inc').write_text('\n'.join(f'{k} = ${v:04x}' for k,v in constants.items())+'\n')
    write_constants();final,final_labels=assemble('final',0x700,0x200)
    constants['FINAL_BYTES']=len(final);write_constants()
    engine,engine_labels=assemble('engine',0x9500,0xb00)
    constants['ENGINE_BYTES']=len(engine);write_constants()
    startup,startup_labels=assemble('startup',0x7ff,0xc801)
    prg=OUT/'TieBreak-OurVersion-v02-onefile.prg';prg.write_bytes(startup)
    assert int.from_bytes(startup[:2],'little')==0x801
    disk=OUT/'TieBreak-OurVersion-v02-onefile.d64'
    run([original_builder.C1541,'-format','tie break v02,26','d64',disk])
    (OUT/'directory.txt').write_text(run([original_builder.C1541,'-attach',disk,'-write',prg,'tie break','-list']))
    manifest={'version':'v02-onefile','prg':{'path':str(prg.relative_to(ROOT)),'bytes':len(startup),'sha256':sha(startup),
             'load_address':0x801,'end_exclusive':0x801+len(startup)-2},
              'base_sha256':sha(base),'verified_protected_original_crack':False,
              'disk':{'path':str(disk.relative_to(ROOT)),'bytes':disk.stat().st_size,'sha256':sha(disk.read_bytes())},
              'core_sha256':{k:sha(v) for k,v in cores.items()},'patches':ledgers,
              'decoder_labels':dec_labels,'sizes':constants,'ntsc_hunks':hunks,
              'startup_symbols':startup_labels,'engine_symbols':engine_labels,'runtime_symbols':labels,
              'final_symbols':final_labels,'runtime_disk_access':'Only original ranking/tournament user save/load paths; no title/game/level loads',
              'initial_defaults':'Original resident world-ranking defaults; fresh tournament initialization remains original',
              'source_game_payloads': ['02-GA.prg','03-GB.prg','01-TD.prg']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'prg':manifest['prg'],'sizes':constants},indent=2))
if __name__=='__main__':main()
