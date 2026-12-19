"""Native, owned-process release boot/menu/gameplay checks using private disks."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/release-v01'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    p=argparse.ArgumentParser();p.add_argument('--machine',choices=['pal','ntsc','ntscold'],default='pal')
    p.add_argument('--device',type=int,default=8);p.add_argument('--second-drive',action='store_true')
    p.add_argument('--options',default='000');p.add_argument('--folder',required=True,type=Path)
    p.add_argument('--save-roundtrip',action='store_true')
    p.add_argument('--fallback',action='store_true')
    p.add_argument('--dma-boot',action='store_true')
    a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
    symbols=json.loads((OUT/'symbols.json').read_text());disk=OUT/'TieBreak-OurVersion-v01.d64'
    expected_hash=hashlib.sha256(disk.read_bytes()).hexdigest();media=a.folder/'working.d64';shutil.copyfile(disk,media)
    cli=[f'-drive{a.device}type','0' if a.fallback else '1541',
         ('+' if a.fallback else '-')+f'drive{a.device}truedrive','+autostart-handle-tde',f'-{a.device}',str(media)]
    if a.second_drive:
        other=9 if a.device==8 else 8
        cli += [f'-drive{other}type','1541',f'-drive{other}truedrive']
    v=HiddenViceBinary(VICE,a.folder/'vice.log',machine=a.machine,extra_cli=cli,warp=False)
    r={'machine':a.machine,'device':a.device,'second_drive':a.second_drive,
       'disk_sha256':expected_hash,'options':a.options,'fallback':a.fallback,
       'scope':'Native VICE 3.10, private release image; real 1541 unless explicitly marked virtual-drive KERNAL fallback; not physical hardware certification',
       'passed':False}
    try:
        with v:
            def capture(name):
                for _ in range(6):v.run_instructions(60000)
                v.screenshot(a.folder/name)
            for name,value in [(f'TrapDevice{a.device}',int(a.fallback)),(f'Drive{a.device}TrueEmulation',int(not a.fallback)),('AutostartHandleTrueDriveEmulation',0)]:set_resource(v,name,value)
            if a.dma_boot:
                r['dma_boot']=v.load_ram_basic(OUT/'boot.prg')
                v.write(0xba,b'\0')
            else:
                v.resume_until(0xa474,timeout=45)
                v.key_buffer(f'LOAD"TIE BREAK",{a.device},1\rRUN\r'.encode('ascii'))
            pc=v.resume_until_any([symbols['title_wait'],symbols['load_failed_halt']],timeout=180)
            assert pc==symbols['title_wait'],('title load failed',v.memory(0xaff,0xaff).hex())
            capture('01-original-title.png')
            r['detected_system']=v.memory(0xaf4,0xaf4)[0]
            assert r['detected_system']=={'pal':0,'ntsc':1,'ntscold':2}[a.machine]
            v.key_buffer(b' ')
            v.resume_until(symbols['menu_poll'],timeout=90)
            for i,n in enumerate(a.options):
                for _ in range(int(n)):
                    v.key_buffer(bytes([ord('1')+i]));v.run_instructions(1);v.resume_until(symbols['menu_poll'],timeout=30)
            r['menu_options']=v.memory(0xaf1,0xaf3).hex();assert r['menu_options']==''.join(f'{int(x):02x}' for x in a.options)
            capture('02-trainer-menu.png')
            v.key_buffer(b'\r')
            pc=v.resume_until_any([0x801e,symbols['load_failed_halt']],timeout=180)
            assert pc==0x801e,('core load failed',v.memory(0xaff,0xaff).hex())
            ram=v.memory(0,65535,'ram');(a.folder/'entry-ram.bin').write_bytes(ram)
            expected=(OUT/('gamep.prg' if a.machine=='pal' else 'gamen.prg')).read_bytes()[2:]
            r['core_sha256']=hashlib.sha256(ram[0xb00:0xcff0]).hexdigest()
            r['core_exact']=ram[0xb00:0xcff0]==expected;assert r['core_exact']
            r['selected_device']=ram[0xba];assert ram[0xba]==a.device
            r['entry_registers']=v.registers()
            v.run_instructions(1);v.resume_until(0x8082,timeout=90)
            capture('03-game-menu.png')
            v.snapshot(a.folder/'game-menu.vsf')
            r['game_menu_reached']=True
            v.resume_until(0x974b,timeout=30)
            last=v.memory(0x9b0e,0x9b0e)[0];ticks=0
            for _ in range(120):
                v.run_instructions(1);v.resume_until(0x974b,timeout=20)
                now=v.memory(0x9b0e,0x9b0e)[0];delta=(now-last)&255
                assert delta in (0,1),('unexpected menu tick delta',delta)
                ticks+=delta;last=now
            r['menu_physical_fields']=120;r['menu_logical_ticks']=ticks
            assert ticks in ({'pal':(120,),'ntsc':(100,101),'ntscold':(98,99)}[a.machine])
            if a.save_roundtrip:
                r['save_roundtrips']=[]
                for name,save,load,start,length in [('ranking',0x85a0,0x8557,0x1e42,257),('tournament-A',0x8cbb,0x8c6c,0x0701,166)]:
                    original=v.memory(start,start+length-1)
                    slot=v.memory(0x700,0x700)
                    if name.startswith('tournament'):v.write(0x700,b'A')
                    payload=bytes((i*29+0x42)&255 for i in range(length))
                    v.write(start,payload);v.call(save,timeout=120)
                    assert v.memory(0xba,0xba)[0]==a.device
                    v.write(start,bytes(length));v.call(load,timeout=120)
                    actual=v.memory(start,start+length-1);assert actual==payload,(name,'roundtrip failed')
                    v.write(start,original);v.write(0x700,slot)
                    r['save_roundtrips'].append({'file':name,'bytes':length,'device':a.device,'byte_exact':True,'fixture_sha256':hashlib.sha256(payload).hexdigest(),'method':'Original game save/load routine called by synthetic monitor caller; private disk only'})
                # Synthetic calls intentionally replace PC/stack/register context.
                # Restore the pre-call game context before testing normal input.
                v.restore(a.folder/'game-menu.vsf')
                r['synthetic_call_context_restored']=True
            # Select Training from the original main menu via its real joystick.
            # VICE 3.10 supports legacy joyport I/O simulation. $a2 writes
            # zero-based port output pins, read by device37 as active-low input.
            set_resource(v,'JoyPort1Device',37)
            def joy(value):v.request(0xa2,struct.pack('<HH',0,255^value))
            joy(0)
            for _ in range(2):
                joy(2)
                for tick in range(12):v.run_instructions(60000)
                joy(0)
                for tick in range(6):v.run_instructions(60000)
            capture('04-selection.png')
            r['training_selected']=v.memory(0x2813,0x2813)[0]==2
            assert r['training_selected']
            set_resource(v,'JoyPort1Device',1)
            r['passed']=True
    except Exception as exc:
        r['error']=repr(exc)
        try:r['failure_registers']=v.registers();r['failure_low_state']=v.memory(0xaf0,0xaff).hex()
        except Exception:pass
        raise
    finally:
        r['closure']=v.close();r['release_disk_unchanged']=hashlib.sha256(disk.read_bytes()).hexdigest()==expected_hash
        (a.folder/'result.json').write_text(json.dumps(r,indent=2)+'\n')
        print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
