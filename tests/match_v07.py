"""Hidden-VICE test: a whole v07 singles match won by team 1 with the rally keys.

python tests/match_v07.py pal|ntsc      (after qualify_onefile_v07, which leaves the game-menu snapshot)
The match is set up through the original menus with the joystick in port 1 (two computer
players, as in ingame_v05.py). The TRAINERS switch and "never lose a point: team 1" are set
in their option bytes, as the start menu would; then F3 (real CIA matrix key) wins every
point. The test follows the game's own scorer until no point is scored any more and records
the screens after the match.
"""
from pathlib import Path
import json, struct, sys, time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'TrainerMenuKit/tests'))
from hidden_vice import HiddenViceBinary  # noqa: E402
from keyboard_matrix import set_keys      # noqa: E402
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
OUT = ROOT / 'build/onefile-v07'
SYM = {k: int(v[1:], 16) for k, v in json.loads((OUT/'manifest.json').read_text())['ingame_symbols'].items()}
POLL, SCORE = SYM['referee_keys'], 0xb1b4


def main(machine):
    folder = OUT/'match'/machine; folder.mkdir(parents=True, exist_ok=True)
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
            return any(v.resume_until_any([0x974b, 0xace0], timeout=60) == 0xace0 for _ in range(n))
        v.write(0xaf9, [1]); v.write(0xaf1, [1, 0, 0])
        device(37); v.joystick(0, 255); ticks(10)
        DOWN, FIRE = 2, 16
        for step, bits in enumerate([DOWN, DOWN, FIRE, FIRE]+[DOWN, FIRE, FIRE]*2+[FIRE]*14):
            v.joystick(0, 255 ^ bits); begun = ticks(6); v.joystick(0, 255)
            if begun or ticks(50): break
        device(1)
        mode = list(v.memory(0x41, 0x45))
        check('singles, two computer players', mode[0] == 2 and all(x < 128 for x in mode[1:3]), mode)
        if not checks[-1]['passed']: print('match setup missed a press, repeating'); return None
        byte = lambda a: v.memory(a, a)[0]
        winners, games = [], []
        for n in range(300000):
            try:
                pc = v.resume_until_any([POLL, 0x974b], timeout=60)
            except Exception:                   # noqa: BLE001
                pc = None
            if pc != POLL:
                break
            if not byte(0xb18c) and byte(0xa69b) and byte(0xb18f) == 255:   # ball struck and in play
                set_keys(v, folder/'kbd', ['F3'])
                try:
                    v.resume_until(SCORE, timeout=30); v.resume_until(0xb1c6, timeout=5)
                    winners.append(1+(byte(0xb18f) ^ byte(0xb97d)))
                    games.append(list(v.memory(0xb2fc, 0xb305)))
                finally:
                    set_keys(v, folder/'kbd', [])
        v.screenshot(folder/'after-match-0.png')
        for i in range(1, 6):
            [v.run_instructions(50000) for _ in range(8)]; v.screenshot(folder/f'after-match-{i}.png')
        check('team 1 wins every point with F3', winners and all(w == 1 for w in winners), dict(points=len(winners)))
        check('the match ends (no more points)', pc != POLL, dict(stop_pc=None if pc is None else hex(pc), last_games=games[-1:] if games else None))
    ok = all(c['passed'] for c in checks)
    (folder/'result.json').write_text(json.dumps(dict(passed=ok, checks=checks, games=games), indent=1)); print('RESULT', machine, 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    for attempt in range(5):
        ok = main(sys.argv[1])
        if ok is not None: break
    sys.exit(not ok)
