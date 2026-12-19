"""Cold device-9 DOS load of the exact onefile; docs -> game -> AI court.

Creates only a private one-PRG disk. No snapshot shortcuts or synthetic game
routine calls are used; normal KERNAL LOAD/RUN and actual game menu input.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource

OUT=ROOT/'build/onefile-v02'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
C1541=VICE.with_name('c1541.exe')

def sha(data):return hashlib.sha256(data).hexdigest()

def command(args):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,text=True,capture_output=True)
    assert p.returncode==0,p.stdout+p.stderr
    return p.stdout+p.stderr

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,required=True)
    p.add_argument('--gameplay',action='store_true')
    p.add_argument('--load-speed',type=int,default=100,
                   help='Requested emulator speed during initial LOAD only; UI/game returns to100. VICE3.10 rejects0 and uses normal speed.')
    a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((OUT/'manifest.json').read_text())
    s=manifest['startup_symbols'];e=manifest['engine_symbols']
    original=ROOT/manifest['prg']['path'];raw=original.read_bytes()
    assert sha(raw)==manifest['prg']['sha256']
    private_prg=a.folder/'onefile.prg';private_prg.write_bytes(raw)
    for name in ['manifest.json','gamep.prg','gamen.prg']:
        shutil.copyfile(OUT/name,a.folder/name)
    disk=a.folder/'onefile-only.d64'
    command([C1541,'-format','onefile proof,26','d64',disk])
    directory=command([C1541,'-attach',disk,'-write',private_prg,'tie break','-list'])
    (a.folder/'directory.txt').write_text(directory)
    image_hash=sha(disk.read_bytes())
    r={'passed':False,'prg_sha256':sha(raw),'prg_bytes':len(raw),
       'disk_initial_sha256':image_hash,'device':9,'second_drive':8,
       'method':'Cold BASIC; real 1541 device9 standard KERNAL LOAD"TIE BREAK",9,1 / RUN; second1541 device8 connected; no RAM/register injection; actual menu input',
       'docs':True,'gameplay_requested':a.gameplay,
       'initial_load_speed_requested_percent':a.load_speed,
       'initial_load_emulator_speed_percent':a.load_speed,
       'ui_and_game_emulator_speed_percent':100}
    cli=['-drive9type','1541','-drive9truedrive','-drive8type','1541','-drive8truedrive',
         '+autostart-handle-tde','-9',str(disk.resolve())]
    v=HiddenViceBinary(VICE,a.folder/'vice.log',machine='pal',extra_cli=cli,warp=False)
    try:
        with v:
            for n,val in [('TrapDevice9',0),('Drive9TrueEmulation',1),('TrapDevice8',0),('Drive8TrueEmulation',1),('AutostartHandleTrueDriveEmulation',0)]:set_resource(v,n,val)
            v.resume_until(0xa474,timeout=60)
            set_resource(v,'Speed',a.load_speed)
            api_addresses=(0xffba,0xffbd,0xffc0,0xffd5,0xffd8,0xffb1,0xffb4)
            api_checks={address:v.checkpoint(address,stop=False) for address in api_addresses}
            v.key_buffer(b'LOAD"TIE BREAK",9,1\rRUN\r')
            v.resume_until(s['start'],timeout=180)
            address=int.from_bytes(raw[:2],'little')
            loaded=v.memory(address,address+len(raw)-3)
            assert loaded==raw[2:],'Standard KERNAL LOAD must reproduce whole PRG'
            r['initial_payload_exact']=True
            set_resource(v,'Speed',100)
            r['initial_device']=v.memory(0xba,0xba)[0]
            assert r['initial_device']==9
            baseline={addr:v.checkpoint_info(cp)['hits'] for addr,cp in api_checks.items()}
            assert baseline[0xffd5]==1,baseline
            r['initial_disk_api_hits']={f'{addr:04x}':n for addr,n in baseline.items()}
            v.resume_until(s['menu_poll'],timeout=60)
            def capture(name):
                for _ in range(3):v.run_instructions(60000)
                v.screenshot(a.folder/name)
            for key in b'11223':
                v.key_buffer(bytes([key]));v.run_instructions(1);v.resume_until(s['menu_poll'],timeout=30)
            assert v.memory(0xaf1,0xaf3)==b'\2\2\1'
            capture('01-startup-menu.png')
            v.key_buffer(b'D');v.resume_until(s['docs_poll'],timeout=30)
            capture('02-instructions.png')
            v.key_buffer(b'N');v.run_instructions(1);v.resume_until(s['docs_poll'],timeout=30)
            assert v.memory(s['docs_page'],s['docs_page'])==b'\1'
            v.key_buffer(b'\r');v.resume_until(e['title_wait'],timeout=90)
            capture('03-original-title.png')
            v.key_buffer(b' ');v.resume_until(0x801e,timeout=90)
            ram=v.memory(0,65535);(a.folder/'entry-ram.bin').write_bytes(ram)
            expected=(a.folder/'gamep.prg').read_bytes()[2:]
            r['core_exact']=ram[0xb00:0xcff0]==expected
            r['core_sha256']=sha(ram[0xb00:0xcff0]);assert r['core_exact']
            assert ram[0xba]==9 and ram[0xaf0]==9 and ram[0xaf1:0xaf4]==b'\2\2\1'
            r['selected_device']=ram[0xba]
            v.run_instructions(1);v.resume_until(0x8082,timeout=60)
            capture('04-original-game-menu.png');v.snapshot(a.folder/'game-menu.vsf')
            r['game_menu_selected_device']=v.memory(0xba,0xba)[0]
            assert r['game_menu_selected_device']==9
            r['original_game_menu_reached']=True
            after={addr:v.checkpoint_info(cp)['hits'] for addr,cp in api_checks.items()}
            r['post_start_disk_api_hits']={f'{addr:04x}':after[addr]-baseline[addr] for addr in api_addresses}
            assert not any(r['post_start_disk_api_hits'].values())
            if a.gameplay:
                cp=v.checkpoint(0xace0)
                set_resource(v,'JoyPort1Device',37)
                def advance():
                    v.request(0xaa);time.sleep(.16);v.registers()
                def joy(bits):v.request(0xa2,struct.pack('<HH',0,255^bits))
                joy(0);advance()
                inputs=[2,2,16,2,16]+[2,16,16]*4+[16,16]
                for bits in inputs:
                    joy(bits);advance();joy(0);advance()
                r['training_init_registers']=v.registers()
                r['player_setup']=v.memory(0x41,0x45).hex()
                assert r['training_init_registers']['PC']==0xace0
                assert r['player_setup']=='0400000000'
                v.delete_checkpoint(cp)
                set_resource(v,'JoyPort1Device',1)
                v.run_instructions(1);v.resume_until(0xace3,timeout=30)
                assert v.memory(0x4b,0x4b)==b'\1'
                v.resume_until(0x99bc,timeout=30)
                def state():
                    return {'animation':v.memory(0x9b0d,0x9b0e).hex(),
                            'ball':v.memory(0xa69b,0xa6a5).hex(),
                            'players':[v.memory(start,start+22).hex() for start in (0xb96d,0xb984,0xb99b,0xb9b2)],
                            'points':v.memory(0xb2fa,0xb2fb).hex()}
                checks={addr:v.checkpoint(addr,stop=False) for addr in (0x99bc,0x9a74)}
                r['court_before']=state();v.screenshot(a.folder/'05-court.png')
                v.request(0xaa);time.sleep(2.5);v.registers()
                r['court_after']=state();v.screenshot(a.folder/'06-court-progress.png')
                r['raster_phase_hits']={f'{addr:04x}':v.checkpoint_info(cp)['hits'] for addr,cp in checks.items()}
                assert all(n>80 for n in r['raster_phase_hits'].values())
                assert r['court_before']['animation']!=r['court_after']['animation']
                assert r['court_before']['players']!=r['court_after']['players']
                r['actual_doubles_court_motion']=True
                assert v.memory(0xba,0xba)==b'\t'
                v.snapshot(a.folder/'court-progress.vsf')
            end={addr:v.checkpoint_info(cp)['hits'] for addr,cp in api_checks.items()}
            r['all_post_start_disk_api_hits']={f'{addr:04x}':end[addr]-baseline[addr] for addr in api_addresses}
            assert not any(r['all_post_start_disk_api_hits'].values())
            r['passed']=True
    except BaseException as ex:
        r['error']=repr(ex)
        try:r['failure_registers']=v.registers()
        except Exception:pass
        raise
    finally:
        r['closure']=v.close()
        log_text=(a.folder/'vice.log').read_text(errors='replace')
        if 'Setting speed to 0 is no longer supported' in log_text:
            r['initial_load_emulator_speed_percent']=100
            r['speed_request_note']='VICE3.10 rejected requested Speed0 and kept normal speed; vendor warning retained in vice.log'
        r['original_prg_unchanged']=sha(original.read_bytes())==r['prg_sha256']
        r['private_disk_unchanged']=sha(disk.read_bytes())==image_hash
        (a.folder/'result.json').write_text(json.dumps(r,indent=2)+'\n')
        print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
