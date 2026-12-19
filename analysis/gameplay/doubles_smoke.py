"""Real menu input, four native player tasks, and a doubles scoring fixture."""
from pathlib import Path
import json,sys,time,struct
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-doubles-01'
SNAP=ROOT/'analysis/native/our-v01-pal8-02/game-menu.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    OUT.mkdir(exist_ok=False);r={'input':'DOWN DOWN FIRE, DOWN FIRE, 14 FIRE pulses; original menus select doubles, four computers, default players/rackets, best-of-three, first court.','scope':'Rendered native doubles setup and synthetic scoring fixture; no full-match claim.'};v=HiddenViceBinary(VICE,OUT/'vice.log',warp=False)
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',37)
            v.write(0xaf1,[2,2,1]);cp=v.checkpoint(0xace0)
            def advance():v.request(0xaa);time.sleep(.08);v.registers()
            def joy(bits):v.request(0xa2,struct.pack('<HH',0,255^bits))
            joy(0)
            for i,bits in enumerate([2,2,16,2,16]+[16]*14):
                joy(bits);advance();joy(0);advance()
                if i>=16:v.screenshot(OUT/f'menu-{i:02d}.png')
            r['before_init']=v.registers();r['mode']=v.memory(0x41,0x49).hex()
            assert r['before_init']['PC']==0xace0,r['before_init']
            assert v.memory(0x41,0x45)==bytes([4,255,255,255,255])
            v.delete_checkpoint(cp);set_resource(v,'JoyPort1Device',1)
            v.run_instructions(1);v.resume_until(0xace3,timeout=15)
            assert v.memory(0x4b,0x4b)==b'\x01'
            r['sets_to_win']=1
            checks={hex(a):v.checkpoint(a,stop=False) for a in (0x99bc,0x9a74,0xb1b4)}
            v.request(0xaa);time.sleep(1.2);v.registers()
            r['native_hits']={name:v.checkpoint_info(ident) for name,ident in checks.items()}
            v.screenshot(OUT/'four-player-court.png')
            v.snapshot(OUT/'before-fixture.vsf')
            (OUT/'before-fixture-ram.bin').write_bytes(v.memory(0,65535))
            # Execute an explicitly seeded native CPU fixture after the real
            # four-player mode has initialized. Do not resume the game after
            # the synthetic call or claim it was a natural rally.
            regs=v.registers();v.set_registers(FL=(regs['FL']|4)&~8)
            v.write(0xb2fa,[0,0]);v.write(0xb307,[0]);v.write(0xb18f,[0])
            side=v.memory(0xb97d,0xb97d)[0];server=v.memory(0xb191,0xb191)[0]
            v.call(0xb1b4)
            actual=v.memory(0xb2fa,0xb2fb);index=side^1^server
            assert actual==bytes([1,0] if index==0 else [0,1])
            r['doubles_point_fixture']={'chosen_team':2,'player1_physical_side':side,'server_at_game_start':server,'expected_index':index,'point_counters':actual.hex()}
            r['passed']=True
    finally:
        r['closure']=v.close();(OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
