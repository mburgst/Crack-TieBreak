"""Native exact-PRG boot, reader continuation and memory-only handoff proof."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/onefile-v02'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    p=argparse.ArgumentParser();p.add_argument('--folder',type=Path,required=True)
    p.add_argument('--machine',choices=['pal','ntsc','ntscold'],default='pal')
    p.add_argument('--docs',action='store_true');p.add_argument('--device',type=int,default=8)
    p.add_argument('--options',default='000');p.add_argument('--disk',type=Path)
    a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
    m=json.loads((OUT/'manifest.json').read_text());s=m['startup_symbols'];e=m['engine_symbols']
    prg=ROOT/m['prg']['path'];extra=[]
    if a.disk:extra=[f'-drive{a.device}type','1541',f'-drive{a.device}truedrive',f'-{a.device}',str(a.disk.resolve())]
    v=HiddenViceBinary(VICE,a.folder/'vice.log',machine=a.machine,extra_cli=extra,warp=False)
    r={'machine':a.machine,'device':a.device,'docs':a.docs,'prg_sha256':hashlib.sha256(prg.read_bytes()).hexdigest(),
       'scope':'Native VICE; initial PRG injected byte-exact into RAM after cold BASIC; no attached disks unless noted',
       'passed':False}
    try:
        with v:
            def capture(name):
                for _ in range(3):v.run_instructions(60000)
                v.screenshot(a.folder/name)
            r['boot']=v.load_ram_basic(prg)
            v.write(0xba,bytes([a.device]))
            v.resume_until(s['menu_poll'],timeout=60)
            assert v.memory(0xaf4,0xaf4)[0]=={'pal':0,'ntsc':1,'ntscold':2}[a.machine]
            counts={}
            for address in (0xffba,0xffbd,0xffc0,0xffd5,0xffd8,0xffb1,0xffb4):
                counts[address]=v.checkpoint(address,stop=False)
            for i,n in enumerate(a.options):
                for _ in range(int(n)):
                    v.key_buffer(bytes([ord('1')+i]));v.run_instructions(1);v.resume_until(s['menu_poll'],timeout=30)
            capture('01-startup-menu.png')
            if a.docs:
                v.key_buffer(b'D');v.resume_until(s['docs_poll'],timeout=30)
                pages=[]
                for page in range(7):
                    assert v.memory(s['docs_page'],s['docs_page'])[0]==page
                    capture(f'02-docs-{page+1}.png')
                    pages.append(hashlib.sha256(v.memory(0x400,0x7e7)).hexdigest())
                    if page<6:
                        v.key_buffer(b'N');v.run_instructions(1);v.resume_until(s['docs_poll'],timeout=30)
                v.key_buffer(b'P');v.run_instructions(1);v.resume_until(s['docs_poll'],timeout=30)
                assert v.memory(s['docs_page'],s['docs_page'])[0]==5
                v.key_buffer(b'M');v.run_instructions(1);v.resume_until(s['menu_poll'],timeout=30)
                v.key_buffer(b'D');v.resume_until(s['docs_poll'],timeout=30)
                v.key_buffer(b'\r');r['docs_pages_distinct']=len(set(pages))==7
                assert r['docs_pages_distinct']
            else:v.key_buffer(b'P')
            v.resume_until(e['title_wait'],timeout=90)
            capture('03-original-title.png')
            # Source core must still be intact after title, docs and trainer choice.
            packed=(OUT/'core.dali').read_bytes()[2:]
            assert v.memory(0xb00,0xb00+len(packed)-1,'ram')==packed
            r['packed_core_survives_title']=True
            v.key_buffer(b' ')
            v.resume_until(0x801e,timeout=90)
            ram=v.memory(0,65535,'ram');(a.folder/'entry-ram.bin').write_bytes(ram)
            want=(OUT/('gamep.prg' if a.machine=='pal' else 'gamen.prg')).read_bytes()[2:]
            r['core_exact']=ram[0xb00:0xcff0]==want;assert r['core_exact']
            assert ram[0xaf1:0xaf4]==bytes(map(int,a.options))
            assert ram[0xba]==a.device
            r['disk_api_hits']={f'{addr:04x}':v.checkpoint_info(ident)['hits'] for addr,ident in counts.items()}
            assert not any(r['disk_api_hits'].values()),r['disk_api_hits']
            for ident in counts.values():v.delete_checkpoint(ident)
            v.run_instructions(1);v.resume_until(0x8082,timeout=60)
            capture('04-original-menu.png');v.snapshot(a.folder/'game-menu.vsf')
            v.resume_until(0x974b,timeout=30)
            last=v.memory(0x9b0e,0x9b0e)[0];ticks=0
            for _ in range(120):
                v.run_instructions(1);v.resume_until(0x974b,timeout=20)
                now=v.memory(0x9b0e,0x9b0e)[0];delta=(now-last)&255
                assert delta in (0,1);ticks+=delta;last=now
            r['menu_physical_fields']=120;r['menu_logical_ticks']=ticks
            assert ticks in {'pal':(120,),'ntsc':(100,101),'ntscold':(98,99)}[a.machine]
            r['game_menu_reached']=True;r['passed']=True
    except BaseException as exc:r['error']=repr(exc);raise
    finally:
        r['closure']=v.close_report
        (a.folder/'result.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2))
if __name__=='__main__':main()
