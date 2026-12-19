"""Capture an original's native handoff state without code/register patches."""
from pathlib import Path
import argparse, hashlib, json, shutil, struct, time
from hidden_vice import HiddenViceBinary

VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def set_resource(v,name,value):
    n=name.encode('ascii');v.request(0x52,bytes([1,len(n)])+n+b'\4'+struct.pack('<I',value))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path);p.add_argument('--folder',type=Path,required=True)
    p.add_argument('--machine',choices=['pal','ntsc'],default='pal')
    p.add_argument('--title-key',action='store_true')
    a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
    image=a.image.resolve();media=a.folder/('working'+image.suffix);shutil.copyfile(image,media)
    sha=hashlib.sha256(image.read_bytes()).hexdigest()
    v=HiddenViceBinary(VICE,a.folder/'vice.log',machine=a.machine,
        extra_cli=['-drive8type','1541','-drive8truedrive','+autostart-handle-tde','-8',str(media)])
    r={'input':str(image),'sha256':sha,'machine':a.machine,'game_patches':False,
       'register_writes':False,'method':'Native original disk boot; entry execution checkpoint; optional VICE keyboard-buffer SPACE input'}
    try:
        with v:
            for name,value in [('TrapDevice8',0),('Drive8TrueEmulation',1),('AutostartHandleTrueDriveEmulation',0)]:set_resource(v,name,value)
            v.autostart(media)
            if a.title_key:
                v.resume_until(0x0952,timeout=180)
                v.screenshot(a.folder/'original-title.png')
                v.key_buffer(b' ')
                v.run_instructions(1)
            v.resume_until(0x801e,timeout=240)
            ram=v.memory(0,65535,'ram');(a.folder/'entry-ram.bin').write_bytes(ram)
            r['entry_registers']=v.registers()
            r['core_sha256']=hashlib.sha256(ram[0xb00:0xcff0]).hexdigest()
            r['low_sha256']=hashlib.sha256(ram[:0xb00]).hexdigest()
            r['io']=v.memory(0xd000,0xdfff,'cpu').hex()
            (a.folder/'capture.json').write_text(json.dumps(r,indent=2)+'\n')
            print('native entry',a.machine,r['entry_registers'],r['core_sha256'],flush=True)
            v.run_instructions(1);v.resume_until(0x8082,timeout=90)
            v.run_instructions(65535);v.resume_until(0x974b,timeout=90)
            v.screenshot(a.folder/'original-menu.png')
            (a.folder/'menu-ram.bin').write_bytes(v.memory(0,65535,'ram'))
            v.snapshot(a.folder/'menu.vsf')
            r['menu_registers']=v.registers();r['native_menu_reached']=True
    finally:
        r['closure']=v.close();r['original_unchanged']=hashlib.sha256(image.read_bytes()).hexdigest()==sha
        (a.folder/'capture.json').write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':main()
