"""Real original menus select two COMPUTER players; verify a natural point."""
from pathlib import Path
import argparse,json,sys,time,struct
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-auto-singles-01'
SNAP=ROOT/'analysis/native/our-v01-pal8-02/game-menu.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    global OUT
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--doubles',action='store_true');args=parser.parse_args()
    players=4 if args.doubles else 2;chosen=2 if args.doubles else 1
    if args.doubles:OUT=OUT.parent/'native-auto-doubles-01'
    OUT.mkdir(exist_ok=False)
    r={'input':'DOWN DOWN FIRE selects training; '+('DOWN FIRE selects doubles' if args.doubles else 'FIRE selects singles')+'; for each player DOWN FIRE chooses COMPUTER then FIRE chooses the default character; FIRE best-of-three, FIRE first court.','players':players,'chosen_player_or_team':chosen,'scope':'Own release continued from native menu snapshot; actual menu input and original AI rallies; own trainer flags selected in private RAM.'}
    v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',37)
            v.write(0xaf1,[chosen,chosen,1]);cp=v.checkpoint(0xace0)
            def advance():v.request(0xaa);time.sleep(.16);v.registers()
            def joy(bits):v.request(0xa2,struct.pack('<HH',0,255^bits))
            joy(0);advance()
            inputs=[2,2,16]+([2,16] if args.doubles else [16])+[2,16,16]*players+[16,16]
            for i,bits in enumerate(inputs):
                joy(bits);advance();joy(0);advance()
                if i in (4,7,10,11):v.screenshot(OUT/f'menu-{i:02d}.png')
                print('input',i,hex(v.registers()['PC']),v.memory(0x41,0x49).hex(),flush=True)
            r['before_init']=v.registers();r['mode']=v.memory(0x41,0x49).hex()
            assert r['before_init']['PC']==0xace0,r['before_init']
            assert v.memory(0x41,0x41+players)==bytes([players]+[0]*players),r['mode']
            v.delete_checkpoint(cp);set_resource(v,'JoyPort1Device',1)
            v.run_instructions(1);v.resume_until(0xace3,timeout=15)
            assert v.memory(0x4b,0x4b)==b'\x01';r['sets_to_win']=1
            try:set_resource(v,'Speed',0);r['speed_resource_zero']=True
            except RuntimeError:r['speed_resource_zero']=False
            v.resume_until(0xb1b4,timeout=45)
            before=v.memory(0xb2fa,0xb2fb);actual=v.memory(0xb18f,0xb18f)[0]
            side=v.memory(0xb97d,0xb97d)[0];server=v.memory(0xb191,0xb191)[0]
            r['natural_point_entry']=v.registers();r['actual_physical_winner']=actual
            v.screenshot(OUT/'natural-point.png')
            v.run_instructions(1);v.resume_until(0xb1c6,timeout=15)
            assert v.memory(0xb18f,0xb18f)==bytes([side^(chosen-1)])
            v.resume_until(0xb255,timeout=15)
            after=v.memory(0xb2fa,0xb2fb);index=side^server^(chosen-1)
            assert after[index]==before[index]+1 and after[index^1]==before[index^1]
            r['trainer_point']={'chosen_player_or_team':chosen,'player1_physical_side':side,'server_at_game_start':server,'expected_point_index':index,'before':before.hex(),'after':after.hex()}
            v.snapshot(OUT/'after-point.vsf');(OUT/'after-point-ram.bin').write_bytes(v.memory(0,65535))
            r['passed']=True
    except BaseException as error:
        r['error']=repr(error);raise
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
