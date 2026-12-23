"""Hidden-VICE test of the v05 rally keys in natural rallies of four computer players.

python tests/ingame_v05.py pal|ntsc [singles]     (after qualify_onefile_v05.py, which leaves the game-menu snapshot)
The match is set up through the original menus with the joystick in port 1. Keys are real
CIA matrix keys. Nothing in the game is poked except the options reset at the start.
"""
from pathlib import Path
import json, struct, sys, time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'TrainerMenuKit/tests'))
from hidden_vice import HiddenViceBinary  # noqa: E402
from keyboard_matrix import set_keys      # noqa: E402
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
OUT = ROOT / 'build/onefile-v05'
SYM = {k: int(v[1:], 16) for k, v in json.loads((OUT/'manifest.json').read_text())['ingame_symbols'].items()}
CODE = (OUT/'ingame.bin').read_bytes()
POLL, SCORE = SYM['referee_keys'], 0xb1b4


def main(machine, singles=False):
    folder = OUT/'ingame'/(machine+('-singles' if singles else '')); folder.mkdir(parents=True, exist_ok=True)
    checks = []
    def check(name, ok, detail=None):
        checks.append(dict(name=name, passed=bool(ok), detail=detail))
        print('PASS' if ok else 'FAIL', f'[{machine}] {name}', '' if detail is None else detail, flush=True)
    with HiddenViceBinary(VICE, folder/'vice.log', machine=machine, warp=True) as v:
        v.request(0xaa); time.sleep(1.5); v.registers(); v.events.clear()
        v.restore(OUT/'qualification'/f'{machine}-game-menu.vsf')
        def device(n):
            name = b'JoyPort1Device'
            v.request(0x52, bytes([1, len(name)])+name+b'\4'+struct.pack('<I', n))
        def ticks(n):
            """n menu frames; True as soon as the match is initialised ($ace0)."""
            return any(v.resume_until_any([0x974b, 0xace0], timeout=60) == 0xace0 for _ in range(n))
        v.write(0xaf1, [0, 0, 0])
        device(37); v.joystick(0, 255); ticks(10)
        DOWN, FIRE = 2, 16
        setup = [DOWN, DOWN, FIRE]+([FIRE]+[DOWN, FIRE, FIRE]*2 if singles else [DOWN, FIRE]+[DOWN, FIRE, FIRE]*4)
        for step, bits in enumerate(setup+[FIRE]*14):
            v.joystick(0, 255 ^ bits); begun = ticks(6); v.joystick(0, 255)
            if begun or ticks(50): break
            v.screenshot(folder/f'menu-{step:02d}.png')
        # Off before play: the simulated stick also holds RUN/STOP (pause), a limit of this VICE.
        device(1)
        mode = list(v.memory(0x41, 0x45)); check('singles, two computer players' if singles else 'doubles, four computer players', mode[0] == (2 if singles else 4) and all(x < 128 for x in mode[1:1+mode[0]]), mode)
        if not checks[-1]['passed']: print('match setup missed a press, repeating'); return None
        byte = lambda a: v.memory(a, a)[0]
        polls = lambda n: [v.resume_until(POLL, timeout=60) for _ in range(n)]
        def tap(key):
            set_keys(v, folder/'kbd', [key]); polls(3)
            colour = v.memory(0xd020, 0xd020, 'io')[0] & 15
            set_keys(v, folder/'kbd', []); polls(3)
            return colour
        def rally():
            """Wait until a struck ball is in play."""
            for _ in range(4000):
                polls(1)
                if not byte(0xb18c) and byte(0xa69b) and byte(0xb18f) == 255: return True
        def next_point(limit=90):
            """Finish the next point; returns the team that got it, from the game's own scorer."""
            v.resume_until(SCORE, timeout=limit); v.resume_until(0xb1c6, timeout=5)
            return 1+(byte(0xb18f) ^ byte(0xb97d))
        polls(5); v.screenshot(folder/'court.png')
        natural = [next_point() for _ in range(3)]
        check('untouched rallies are scored', True, natural)
        for key in ('1', '2', 'F5', 'F7'): rally(); tap(key)
        check('keys 1, 2, F5, F7 do nothing', byte(0xaf1) == 0 and byte(SYM['point_pending']) == 0)
        rally(); set_keys(v, folder/'kbd', ['F1']); polls(60); set_keys(v, folder/'kbd', []); polls(3)
        check('F1 held 60 frames switches once', byte(0xaf1) == 1, byte(0xaf1))
        while byte(0xaf1): rally(); tap('F1')
        for want, colour in ((1, 5), (2, 3), (0, 2), (1, 5)):
            rally(); c = tap('F1')
            check(f'F1 -> option {want}', byte(0xaf1) == want and c == colour, [byte(0xaf1), c])
        polls(20); check('border back to the court colour', v.memory(0xd020, 0xd020, 'io')[0] & 15 == byte(0x990c) & 15)
        got = [next_point() for _ in range(4)]; check('never lose a point: team 1 gets every natural point', got == [1]*4, got)
        rally(); tap('F1'); got = [next_point() for _ in range(4)]; check('team 2 gets every natural point', got == [2]*4, got)
        for option, team in ((2, 2), (0, 1), (1, 1)):
            while byte(0xaf1) != option: rally(); tap('F1')
            for n in range(3):
                rally(); score = list(v.memory(0xb2fa, 0xb2fb)); games = list(v.memory(0xb2fc, 0xb305))
                hits = v.checkpoint(SYM['award'], stop=False)
                set_keys(v, folder/'kbd', ['F3']); t0 = v.checkpoint(POLL, stop=False)
                who = next_point(); set_keys(v, folder/'kbd', [])
                frames = v.checkpoint_info(t0)['hits']; forced = v.checkpoint_info(hits)['hits']
                v.resume_until(0xadc9, timeout=30)
                check(f'F3 with option {option}: team {team} wins at once', who == team and forced == 1 and frames <= 12,
                      dict(team=who, frames=frames, before=score, after=list(v.memory(0xb2fa, 0xb2fb)), games=[games, list(v.memory(0xb2fc, 0xb305))]))
                v.delete_checkpoint(t0); v.delete_checkpoint(hits)
                if n == 0: polls(40); v.screenshot(folder/f'after-point-{option}.png')
        # pressed while waiting for the serve: takes effect once the serve is struck
        v.resume_until(0xadd0, timeout=60); polls(2); serving = byte(0xb18c); tap('F3')
        check('F3 before the serve waits for the ball', serving == 1 and byte(SYM['point_pending']) == 1)
        check('  then wins the point', next_point() == 1 and byte(SYM['point_pending']) == 0)
        got = None
        while byte(0xaf1): rally(); tap('F1')
        got = [next_point() for _ in range(6)]; check('off: later rallies are normal and go on', True, got)
        now = bytearray(v.memory(0x2902, 0x2902+len(CODE)-1)); want = bytearray(CODE)
        for a in ('last_keys', 'flash_count', 'point_pending'): now[SYM[a]-0x2902] = want[SYM[a]-0x2902] = 0
        check('switch code untouched by the match', now == want and not any(v.memory(0x2902+len(CODE), 0x29ff)))
        v.screenshot(folder/'end.png')
    ok = all(c['passed'] for c in checks)
    (folder/'result.json').write_text(json.dumps(dict(passed=ok, checks=checks), indent=1)); print('RESULT', machine, 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    # A press can fall between two menu polls; the match setup is then repeated from the snapshot.
    for attempt in range(5):
        ok = main(sys.argv[1], 'singles' in sys.argv)
        if ok is not None: break
    sys.exit(not ok)
