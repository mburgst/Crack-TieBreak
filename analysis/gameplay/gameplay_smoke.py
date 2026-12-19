"""Actual CPU-vs-CPU rallies through the original game and new point hook."""
from pathlib import Path
import hashlib,json,struct,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource
OUT=Path(__file__).resolve().parent/'native-gameplay-03'
SNAP=Path(__file__).resolve().parent/'native-joystick-03/after-inputs.vsf'
VICE=Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')

def main():
    OUT.mkdir(exist_ok=False);sha=hashlib.sha256(SNAP.read_bytes()).hexdigest()
    r={'snapshot':str(SNAP),'snapshot_sha256':sha,'method':'Continue own release native menu snapshot; real port-pin joystick input; computer-vs-computer singles. Options changed only in private test RAM before original match initialization. Natural rallies and original scoring call boundaries.','points':[]}
    v=HiddenViceBinary(VICE,OUT/'vice.log')
    try:
        with v:
            v.restore(SNAP);set_resource(v,'JoyPort1Device',37)
            v.write(0xaf1,[1,1,1])
            assert v.memory(0xb1b4,0xb1b6)==b'\x20\0\x09'
            def joy(bits):v.request(0xa2,struct.pack('<HH',0,255^bits))
            joy(16);v.run_instructions(65535);joy(0)
            v.resume_until(0xace0,timeout=50)
            r['match_entry']=v.registers()
            # The installed 3.10 IO-simulation device clears unrelated high
            # input bits. Return to a normal neutral joystick before gameplay
            # so the original RUN/STOP pause key is not falsely held down.
            set_resource(v,'JoyPort1Device',1)
            r['gameplay_input_device']='Normal joystick device1, neutral; CPU controls both players.'
            v.run_instructions(1);v.resume_until(0xace3,timeout=15)
            assert v.memory(0x4b,0x4b)==b'\x01'
            r['sets_to_win']=1
            for n in range(4):
                v.resume_until(0xb1b4,timeout=55)
                before=v.memory(0xb2fa,0xb2fb)
                side=v.memory(0xb97d,0xb97d)[0];server=v.memory(0xb191,0xb191)[0]
                actual=v.memory(0xb18f,0xb18f)[0]
                v.screenshot(OUT/f'rally-{n+1:02d}.png')
                v.run_instructions(1);v.resume_until(0xb1c6,timeout=15)
                assert v.memory(0xb18f,0xb18f)==bytes([side])
                v.resume_until(0xb255,timeout=15)
                after=v.memory(0xb2fa,0xb2fb)
                index=side^server
                assert after[index]==before[index]+1
                assert after[index^1]==before[index^1]
                row={'rally':n+1,'actual_physical_winner':actual,'player1_side':side,'server_at_game_start':server,'before':before.hex(),'after':after.hex(),'expected_point_index':index,'registers':v.registers()}
                r['points'].append(row);print(row,flush=True)
            v.resume_until(0xb25b,timeout=20)
            r['natural_game_complete']=True
            v.run_instructions(1);v.resume_until(0xb2f7,timeout=15)
            r['first_game_totals']=v.memory(0xb2fc,0xb2fd).hex()
            assert r['first_game_totals']=='0100'
            # Continue real native scheduling briefly so a rendered on-court
            # image exists, then capture running state for subsequent tests.
            v.request(0xaa);time.sleep(.3);v.registers()
            v.screenshot(OUT/'on-court.png')
            v.snapshot(OUT/'after-game.vsf')
            (OUT/'after-game-ram.bin').write_bytes(v.memory(0,65535))
            r['passed']=True
    except BaseException as error:
        r['error']=repr(error)
        try:r['failure_registers']=v.registers();v.screenshot(OUT/'failure.png')
        except Exception:pass
        raise
    finally:
        r['closure']=v.close();r['snapshot_unchanged']=hashlib.sha256(SNAP.read_bytes()).hexdigest()==sha
        (OUT/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

if __name__=='__main__':main()
