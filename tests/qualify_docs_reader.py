"""Native standalone qualification of the source reader before game integration."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary

CC65=ROOT/'tools/vendor/cc65-snapshot-20261024/upstream/bin'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
OUT=ROOT/'analysis/onefile/docs-reader-standalone'

def run(args):
    r=subprocess.run([str(x) for x in args],cwd=ROOT,text=True,capture_output=True)
    assert r.returncode==0,r.stdout+r.stderr

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    run([sys.executable,ROOT/'tools/onefile_docs.py'])
    source=''' .segment "CODE"
.org $07ff
.word $0801
.word basic_end
.word 10
.byte $9e,"12288",0
basic_end: .word 0
.res $3000-*
entry:
sei
lda #$37
sta $01
jsr $ff81
jsr docs_reader
sta $02f0
done: jmp done
.include "src/onefile/docs_reader.inc"
.include "build/onefile-v02/docs_pages.inc"
'''
    (OUT/'reader.s').write_text(source)
    (OUT/'reader.link').write_text('MEMORY { RAM: start=$07ff, size=$9801, file=%O; }\nSEGMENTS { CODE: load=RAM; }\n')
    run([CC65/'ca65.exe','-g','-I',ROOT,'-o',OUT/'reader.o',OUT/'reader.s'])
    run([CC65/'ld65.exe','-C',OUT/'reader.link','-Ln',OUT/'reader.lbl','-o',OUT/'reader.prg',OUT/'reader.o'])
    labels={m[2]:int(m[1],16) for m in re.finditer(r'^al ([0-9a-fA-F]+) \.([^\r\n]+)',(OUT/'reader.lbl').read_text(),re.M)}
    payload=(OUT/'reader.prg').read_bytes()
    payload_end=int.from_bytes(payload[:2],'little')+len(payload)-2
    report={'passed':False,'reader_module_bytes':payload_end-labels['docs_reader'],
            'standalone_wrapper_bytes':labels['docs_reader']-labels['entry'],
            'prg_sha256':hashlib.sha256((OUT/'reader.prg').read_bytes()).hexdigest(),'scope':'Standalone reader UI; final integrated game separately qualified','cases':[]}
    for machine in ['pal','ntsc']:
        folder=OUT/machine;folder.mkdir(exist_ok=True)
        v=HiddenViceBinary(VICE,folder/'vice.log',machine=machine,warp=False)
        case={'machine':machine,'passed':False,'pages':[]}
        try:
            with v:
                v.load_ram_basic(OUT/'reader.prg')
                v.resume_until(labels['docs_poll'],timeout=40)
                for page in range(7):
                    actual=v.memory(labels['docs_page'],labels['docs_page'])[0]
                    assert actual==page,(page,actual)
                    screen=v.memory(0x0400,0x07e7)
                    (folder/f'page-{page+1}.screen.bin').write_bytes(screen)
                    for _ in range(2):v.run_instructions(60000)
                    v.screenshot(folder/f'page-{page+1}.png')
                    case['pages'].append({'page':page+1,'screen_sha256':hashlib.sha256(screen).hexdigest()})
                    if page<6:
                        v.key_buffer(b'N');v.run_instructions(1)
                        v.resume_until(labels['docs_redraw'],timeout=30)
                        v.resume_until(labels['docs_poll'],timeout=30)
                v.key_buffer(b'P');v.run_instructions(1)
                v.resume_until(labels['docs_redraw'],timeout=30)
                v.resume_until(labels['docs_poll'],timeout=30)
                assert v.memory(labels['docs_page'],labels['docs_page'])[0]==5
                v.key_buffer(b'\r');v.run_instructions(1)
                v.resume_until(labels['done'],timeout=30)
                assert v.memory(0x2f0,0x2f0)==b'\1'
                case['play_returns_without_reloading']=True
                v.set_registers(PC=labels['entry'])
                v.resume_until(labels['docs_poll'],timeout=30)
                v.key_buffer(b'M');v.run_instructions(1)
                v.resume_until(labels['done'],timeout=30)
                assert v.memory(0x2f0,0x2f0)==b'\0'
                case['menu_return']=True
                case['passed']=True
        finally:
            case['closure']=v.close();report['cases'].append(case)
            report['passed']=len(report['cases'])==2 and all(x['passed'] for x in report['cases'])
            (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
