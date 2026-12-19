"""Read-only native boot observation of an explicitly named original image."""
from pathlib import Path
import argparse, hashlib, json, shutil, struct, time
from hidden_vice import HiddenViceBinary

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('--machine',default='ntsc',choices=['ntsc','pal'])
    p.add_argument('--folder',type=Path,required=True)
    p.add_argument('--seconds',type=int,default=90)
    p.add_argument('--space-after-sample',type=int)
    a=p.parse_args(); a.folder.mkdir(parents=True,exist_ok=False)
    original=a.image.resolve(); media=a.folder/('original-working-copy'+original.suffix)
    shutil.copyfile(original,media)
    report={'image':str(original),'sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
            'machine':a.machine,'samples':[],'game_memory_writes':False,
            'game_register_writes':False,'scope':'Original boot observation only, no gameplay qualification'}
    v=HiddenViceBinary(VICE,a.folder/'vice.log',machine=a.machine,extra_cli=[
        '-drive8type','1541','-drive8truedrive',
        '+autostart-handle-tde','-8',str(media)])
    try:
        with v:
            for name,value in [('TrapDevice8',0),('Drive8TrueEmulation',1),
                               ('AutostartHandleTrueDriveEmulation',0)]:
                name=name.encode('ascii')
                v.request(0x52,bytes([1,len(name)])+name+b'\4'+struct.pack('<I',value))
            report['drive_resources']={}
            for name in ['TrapDevice8','Drive8TrueEmulation','Drive8Type']:
                encoded=name.encode('ascii')
                result=v.request(0x51,bytes([len(encoded)])+encoded)
                report['drive_resources'][name]=int.from_bytes(result[2:2+result[1]],'little')
            assert report['drive_resources']=={'TrapDevice8':0,'Drive8TrueEmulation':1,'Drive8Type':1541}
            v.autostart(media)
            deadline=time.monotonic()+a.seconds
            i=0
            while time.monotonic()<deadline:
                v.request(0xaa)
                time.sleep(min(10,max(0,deadline-time.monotonic())))
                regs=v.registers()
                ram=v.memory(0,65535,'ram')
                (a.folder/f'ram-{i:02}.bin').write_bytes(ram)
                v.screenshot(a.folder/f'screen-{i:02}.png')
                report['samples'].append({'sample':i,'registers':regs,
                    'ram_sha256':hashlib.sha256(ram).hexdigest()})
                if a.space_after_sample==i:
                    v.key_buffer(b' ')
                    report.setdefault('inputs',[]).append({'after_sample':i,
                        'method':'VICE KERNAL keyboard-buffer feed','text':'SPACE'})
                (a.folder/'boot.json').write_text(json.dumps(report,indent=2)+'\n')
                print('sample',i,'PC',hex(regs['PC']),flush=True);i+=1
    finally:
        report['closure']=v.close()
        report['original_unchanged']=hashlib.sha256(original.read_bytes()).hexdigest()==report['sha256']
        (a.folder/'boot.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
