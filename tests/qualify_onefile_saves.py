"""Native private-disk checks of bounded ranking/tournament I/O hooks.

Boots the exact onefile PRG into a cold BASIC machine, then invokes actual game
I/O routines using a synthetic monitor caller. This is I/O qualification, not
a natural full tournament playthrough. Never writes a source/release image.
"""
from __future__ import annotations
import argparse, hashlib, json, stat, struct, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
sys.path.insert(0,str(ROOT/'tools'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
import onefile_save
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
C1541=VICE.with_name('c1541.exe')
OUT=ROOT/'build/onefile-v02'

def main():
    p=argparse.ArgumentParser();p.add_argument('--folder',type=Path,required=True)
    p.add_argument('--device',type=int,default=8);p.add_argument('--second-drive',action='store_true')
    p.add_argument('--readonly',action='store_true');p.add_argument('--missing-device',action='store_true')
    p.add_argument('--full',action='store_true',help='Fill private disk, then attempt saving a new ranking file')
    p.add_argument('--component',action='store_true',help='Inject exact generated core/runtime after cold BASIC; separate I/O component test')
    a=p.parse_args();a.folder.mkdir(parents=True,exist_ok=False)
    m=json.loads((OUT/'manifest.json').read_text());s=m['startup_symbols'];e=m['engine_symbols']
    prg=ROOT/m['prg']['path'];prg_hash=hashlib.sha256(prg.read_bytes()).hexdigest()
    original=ROOT/'analysis/disk/pal-ocean/extracted'
    rank=(original/'05-W.prg').read_bytes();tour=(original/'04-A.prg').read_bytes()
    bad_count=bytearray(rank);bad_count[2]=0
    bad_mode=bytearray(tour);bad_mode[2]=2
    fixtures={'W':rank,'X':rank[:-1],'Y':rank+b'X'*400,'Z':b'\xff\xff'+rank[2:],
              'V':bytes(bad_count),'A':tour,'B':(original/'06-B.prg').read_bytes(),
              'C':(original/'07-C.prg').read_bytes(),'D':tour[:-1],
              'E':tour+b'X'*400,'F':bytes(bad_mode)}
    image=a.folder/'working.d64'
    def cmd(args):
        r=subprocess.run([str(x) for x in args],capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stdout+r.stderr)
        return r.stdout+r.stderr
    cmd([C1541,'-format','onefile saves,26','d64',image])
    commands=[C1541,'-attach',image]
    for name,data in fixtures.items():
        f=a.folder/(name+'.prg');f.write_bytes(data);commands.extend(['-write',f,name.lower()])
    cmd(commands)
    if a.full:
        bam=image.read_bytes()[357*256:358*256]
        blocks=sum(bam[4+(track-1)*4] for track in range(1,36) if track!=18)
        filler=a.folder/'filler.prg';filler.write_bytes(b'\x00\xc0'+b'X'*(blocks*254-2))
        cmd([C1541,'-attach',image,'-write',filler,'filler'])
        full_bam=image.read_bytes()[357*256:358*256]
        assert sum(full_bam[4+(track-1)*4] for track in range(1,36) if track!=18)==0
    image_before=hashlib.sha256(image.read_bytes()).hexdigest()
    if a.readonly:image.chmod(stat.S_IREAD)
    extra=[] if a.missing_device else [f'-drive{a.device}type','1541',f'-drive{a.device}truedrive',
                 f'-{a.device}',str(image.resolve())]
    if a.second_drive:
        other=9 if a.device==8 else 8
        extra.extend([f'-drive{other}type','1541',f'-drive{other}truedrive'])
    v=HiddenViceBinary(VICE,a.folder/'vice.log',extra_cli=extra,warp=False)
    r={'prg_sha256':prg_hash,'device':a.device,'second_drive':a.second_drive,
       'readonly':a.readonly,'missing_device':a.missing_device,'full':a.full,'cases':[],'passed':False,
       'scope':'Exact onefile cold boot; synthetic monitor callers of native game I/O on private DOS disk'}
    try:
        with v:
            want=(OUT/'gamep.prg').read_bytes()[2:]
            if a.component:
                r['scope']='Native component I/O: generated PAL core/runtime injected after cold BASIC; synthetic callers on private DOS disk'
                v.resume_until(0xa474,timeout=60)
                v.write(0xb00,want);v.write(0x900,(OUT/'runtime.bin').read_bytes())
                v.write(0xaf0,bytes([a.device,0,0,0,0,0,0,0,0]))
                v.write(0xba,bytes([a.device]));v.set_registers(PC=0x801e)
            else:
                v.load_ram_basic(prg);v.write(0xba,bytes([a.device]))
                v.resume_until(s['menu_poll'],timeout=60);v.key_buffer(b'P')
                v.resume_until(e['title_wait'],timeout=90);v.key_buffer(b' ')
                v.resume_until(0x801e,timeout=90)
                ram=v.memory(0xb00,0xcfef)
                r['core_exact']=ram==want
                if ram!=want:
                    (a.folder/'bad-core.bin').write_bytes(ram)
                    r['first_core_differences']=[hex(0xb00+i) for i,(x,y) in enumerate(zip(ram,want)) if x!=y][:20]
                assert r['core_exact'],r['first_core_differences']
            v.run_instructions(1)
            v.resume_until(0x8082,timeout=60)
            for _ in range(3):v.run_instructions(60000)
            v.snapshot(a.folder/'menu.vsf')
            # Native code must be the same assembled helper we qualified.
            common=(OUT/'save-common.bin').read_bytes()
            assert v.memory(0x9c0,0x9c0+len(common)-1)==common
            dos=(OUT/'save-dos-status.bin').read_bytes()
            assert v.memory(0x8a8,0x8a8+len(dos)-1)==dos
            def restore():
                v.restore(a.folder/'menu.vsf')
            if a.missing_device:
                restore();before=v.memory(0x1e42,0x1f42)
                v.call(0x8557,timeout=60)
                assert v.memory(0xaf8,0xaf8)!=b'\0';assert v.memory(0x1e42,0x1f42)==before
                r['cases'].append({'kind':'missing-device-load','state_retained':True})
                restore();before=v.memory(0x1e42,0x1f42)
                v.call(0x85a0,timeout=60)
                assert v.memory(0xaf8,0xaf8)!=b'\0';assert v.memory(0x1e42,0x1f42)==before
                r['cases'].append({'kind':'missing-device-save','state_retained':True})
            elif a.readonly:
                restore();before=v.memory(0x1e42,0x1f42)
                v.call(0x85a0,timeout=90)
                assert v.memory(0xaf8,0xaf8)!=b'\0';assert v.memory(0x1e42,0x1f42)==before
                assert v.memory(0xd020,0xd020,'cpu')[0]&15==2
                r['cases'].append({'kind':'readonly-save','state_retained':True,
                                    'dos_error':v.memory(0xaf8,0xaf8)[0],'red_border':True})
            elif a.full:
                restore();v.write(0x859f,b'Q')
                before=v.memory(0x1e42,0x1f42)
                v.call(0x85a0,timeout=90)
                error=v.memory(0xaf8,0xaf8)[0];assert error!=0
                assert v.memory(0x1e42,0x1f42)==before
                assert v.memory(0xd020,0xd020,'cpu')[0]&15==2
                r['cases'].append({'kind':'disk-full-save','state_retained':True,'dos_error':error,
                                  'initial_data_blocks_free':0,'red_border':True})
            else:
                for kind,names,entry,start,length in [('ranking','WXYZVM',0x8557,0x1e42,257),
                        ('tournament','ABCDEFGH',0x8c6c,0x701,166)]:
                    for name in names:
                        restore()
                        if kind=='ranking':v.write(0x859f,name.encode())
                        else:v.write(0x700,name.encode())
                        before=v.memory(start,start+length-1);guard=v.memory(0x8a8,0x8ff)
                        v.call(entry,timeout=90)
                        good=name in ('W' if kind=='ranking' else 'ABC')
                        actual=v.memory(start,start+length-1);error=v.memory(0xaf8,0xaf8)[0]
                        assert (error==0)==good,(kind,name,error)
                        assert actual==(fixtures[name][2:] if good else before),(kind,name,'payload')
                        assert v.memory(0x8a8,0x8ff)==guard
                        r['cases'].append({'kind':kind,'file':name,'expected_success':good,
                            'byte_exact_or_state_retained':True,'buffer_guard_intact':True})
                for kind,save,load,start,length,name in [('ranking',0x85a0,0x8557,0x1e42,257,'W'),
                        ('tournament',0x8cbb,0x8c6c,0x701,166,'A')]:
                    restore()
                    if kind=='tournament':v.write(0x700,b'A')
                    payload=bytearray(fixtures[name][2:]);payload[-1]^=0x01
                    v.write(start,payload);v.call(save,timeout=90)
                    assert v.memory(0xaf8,0xaf8)==b'\0'
                    v.write(start,bytes(length));v.call(load,timeout=90)
                    assert v.memory(start,start+length-1)==payload
                    assert v.memory(0xaf8,0xaf8)==b'\0'
                    r['cases'].append({'kind':kind+'-save-load','bytes':length,'byte_exact':True})
            restore()
            # The snapshot may have stopped inside an IRQ. Preserve its PC,
            # flags and stack so RTI restores the genuine interrupted context.
            v.run_instructions(1);v.resume_until(0x974b,timeout=30)
            for _ in range(3):v.run_instructions(60000)
            v.screenshot(a.folder/'menu-after-io.png')
            r['game_menu_continues']=True;r['passed']=True
    except BaseException as exc:
        r['error']=repr(exc)
        try:r['registers']=v.registers();r['state']=v.memory(0xaf0,0xaff).hex()
        except Exception:pass
        raise
    finally:
        r['closure']=v.close_report
        if a.readonly:
            image.chmod(stat.S_IREAD|stat.S_IWRITE)
            r['readonly_disk_unchanged']=hashlib.sha256(image.read_bytes()).hexdigest()==image_before
        (a.folder/'result.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
