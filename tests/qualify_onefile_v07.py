"""Hidden-VICE qualification of the v07 onefile (TrainerMenuKit startup menu).

Per machine (PAL, NTSC, old NTSC): menu with real CIA keys and joystick,
screen writes only in the border, docs reader out and back, game start;
then the v02 checks: exact core in RAM, option ABI, device, no disk API use
before the game menu, and the original game menu running at machine speed.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
KIT = Path(r'C:\C64\Source\TrainerMenuKit')
sys.path.insert(0, str(KIT / 'tests'))
from hidden_vice import HiddenViceBinary  # noqa: E402
from keyboard_matrix import set_keys  # noqa: E402

VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
V02 = ROOT / 'build/onefile-v02'
OUT = ROOT / 'build/onefile-v07'
SYSTEM = {'pal': 0, 'ntsc': 1, 'ntscold': 2}


def menu_labels():
    out = {}
    for line in (OUT / 'menu/trainer-menu.labels').read_text().splitlines():
        m = re.match(r'(\w+)\s*=\s*\$([0-9a-fA-F]+)', line)
        if m:
            out[m[1]] = int(m[2], 16)
    return out


def run(machine, folder):
    folder.mkdir(parents=True, exist_ok=True)
    man = json.loads((OUT / 'manifest.json').read_text())
    s = {k: int(v[1:], 16) for k, v in man['startup_symbols'].items()}
    e = {k: int(v[1:], 16) for k, v in man['engine_symbols'].items()}
    ml = menu_labels()
    prg = ROOT / man['prg']['path']
    after_draw = ml['tm_frame'] + 6
    r = {'machine': machine, 'prg_sha256': hashlib.sha256(prg.read_bytes()).hexdigest(), 'checks': [],
         'passed': False}
    rasters = []

    def check(name, ok, detail=None):
        r['checks'].append({'name': name, 'passed': bool(ok), 'detail': detail})
        print(('PASS ' if ok else 'FAIL ') + f'[{machine}] {name}' + ('' if detail is None else f'  {detail}'))

    v = HiddenViceBinary(VICE, folder / 'vice.log', machine=machine, warp=True)
    try:
        with v:
            def frame(n=1):
                for _ in range(n):
                    v.resume_until(after_draw, timeout=30)
                    io = v.memory(0xd011, 0xd012, 'io')
                    line = ((io[0] & 0x80) << 1) | io[1]
                    assert io[0] & 0x10, 'display blanked inside the menu'
                    assert not 51 <= line <= 250, f'screen write reached raster {line}'
                    rasters.append(line)

            def key(name, exits=False):
                set_keys(v, folder / 'kbd', [name])
                if exits:
                    v.resume_until(ml['tm_exit'], timeout=30)
                    set_keys(v, folder / 'kbd', [])
                    return
                frame(2)
                set_keys(v, folder / 'kbd', [])
                frame(10)

            def device(ident):
                n = b'JoyPort2Device'
                v.request(0x52, bytes([1, len(n)]) + n + b'\4' + struct.pack('<I', ident))

            def joy(bits):
                device(37)
                v.joystick(1, 255 ^ bits)
                frame(2)
                v.joystick(1, 255)
                device(0)
                frame(10)

            def values():
                return list(v.memory(ml['tm_values'] + 2, ml['tm_values'] + 7))   # v07: TRAINERS and a space first

            def master():
                return v.memory(ml['tm_values'], ml['tm_values'])[0]

            v.load_ram_basic(prg)
            v.write(0xba, b'\x08')
            v.resume_until(ml['tm_frame'], timeout=60)
            device(0)
            frame(20)
            vals = values()
            check('menu shows detected system and device 8, TRAINERS and options off',
                  master() == 0 and vals[:3] == [0, 0, 0] and vals[4] == 8 and vals[5] == SYSTEM[machine], vals)
            v.screenshot(folder / '01-menu.png')
            counts = {a: v.checkpoint(a, stop=False) for a in (0xffba, 0xffbd, 0xffc0, 0xffd5, 0xffd8, 0xffb1, 0xffb4)}
            key('1')
            check('options locked while TRAINERS is off', values()[:3] == [0, 0, 0], values())
            key('T')
            check('T switches TRAINERS on', master() == 1)
            key('1')
            key('1')
            key('2')
            key('3')
            key('3')
            vals = values()
            check('hotkeys 1,1,2,3,3 -> TEAM 2, TEAM 1, 2 sets', vals[:3] == [2, 1, 2], vals)
            joy(2)                       # from SETS TO WIN down to SAVE DEVICE
            sel = v.memory(ml['sel'], ml['sel'])[0]
            check('DOWN skips separator to SAVE DEVICE', sel == 6, sel)
            joy(8)
            joy(8)
            joy(4)
            check('RIGHT/RIGHT/LEFT: device 9', values()[4] == 9, values())
            joy(2)
            sel = v.memory(ml['sel'], ml['sel'])[0]
            check('DOWN skips the read-only VIDEO SYSTEM row', sel == 12, sel)
            v.screenshot(folder / '02-options.png')
            key('D', exits=True)
            v.resume_until(s['docs_poll'], timeout=30)
            check('menu stored options before docs', list(v.memory(0xaf0, 0xaf3)) == [9, 2, 1, 2],
                  list(v.memory(0xaf0, 0xaf3)))
            for _ in range(3):
                v.run_instructions(60000)
            pages = []
            for n in range(1, 9):
                pages.append(bytes(c & 127 for c in v.memory(0x400, 0x7e7)))
                v.screenshot(folder / f'03-docs-{n}.png')
                if n < 8:
                    v.key_buffer(b' \x1d\x11'[n % 3:n % 3 + 1])     # SPACE, CRSR right, CRSR down
                    v.run_instructions(1)
                    v.resume_until(s['docs_redraw'], timeout=30)
                    v.resume_until(s['docs_poll'], timeout=30)
                    for _ in range(3):
                        v.run_instructions(60000)
            check('guide: eight pages, title in row 2, rows 20-21 free, page n/8',
                  all(p[80] == 48 + i and p[81] == 46 and not p[840:880].strip() and p[960:968] == bytes([16, 1, 7, 5, 32, 48 + i, 47, 56])
                      and p[880] == 12 for i, p in enumerate(pages, 1)), [bytes(p[960:968]).hex() for p in pages[:1]])
            def page_now(keys):
                v.key_buffer(keys)
                v.run_instructions(1)
                v.resume_until(s['docs_redraw'], timeout=30)
                v.resume_until(s['docs_poll'], timeout=30)
                for _ in range(3):
                    v.run_instructions(60000)
                return v.memory(s['docs_page'], s['docs_page'])[0] + 1
            check('SPACE on page 8 wraps to page 1', page_now(b' ') == 1)
            check('CRSR left on page 1 wraps to page 8', page_now(b'\x9d') == 8)
            check('CRSR up goes back', page_now(b'\x91') == 7)
            def stick(bits):
                device(37)
                v.joystick(1, 255 ^ bits)
                for _ in range(4):
                    v.run_instructions(20000)
                v.joystick(1, 255)
                device(0)
                for _ in range(4):
                    v.run_instructions(20000)
            stick(8)
            v.resume_until(s['docs_poll'], timeout=30)
            check('joystick right: next page', v.memory(s['docs_page'], s['docs_page'])[0] == 7)
            stick(4)
            v.resume_until(s['docs_poll'], timeout=30)
            check('joystick left: previous page', v.memory(s['docs_page'], s['docs_page'])[0] == 6)
            stick(16)
            v.resume_until(ml['tm_frame'], timeout=30)
            frame(15)
            check('fire returns to the menu', values()[:5] == [2, 1, 2, 0, 9], values())
            key('D', exits=True)
            v.resume_until(s['docs_poll'], timeout=30)
            v.key_buffer(b'\r')
            v.run_instructions(1)
            v.resume_until(ml['tm_frame'], timeout=30)
            frame(15)
            check('docs RETURN returns to the menu with values kept', values()[:5] == [2, 1, 2, 0, 9], values())
            key('F1', exits=True)
            v.resume_until(e['title_wait'], timeout=90)
            for _ in range(3):
                v.run_instructions(60000)
            v.screenshot(folder / '04-title.png')
            packed = (V02 / 'core.dali').read_bytes()[2:]
            check('packed core intact after menu', v.memory(0xb00, 0xb00 + len(packed) - 1, 'ram') == packed)
            v.key_buffer(b' ')
            v.resume_until(0x801e, timeout=90)
            ram = v.memory(0, 65535, 'ram')
            want = (V02 / ('gamep.prg' if machine == 'pal' else 'gamen.prg')).read_bytes()[2:]
            keys = (OUT / 'ingame.bin').read_bytes()
            want = bytearray(want); want[0x2902-0xb00:0x2902-0xb00+len(keys)] = keys
            want[0xaffa-0xb00:0xb003-0xb00] = bytes([0x20, 2, 0x29] + [0xea]*6)
            check('unpacked core exact except the two v05 changes (v07 keys)', ram[0xb00:0xcff0] == want,
                  ['%04x' % (0xb00 + i) for i in range(len(want)) if ram[0xb00 + i] != want[i]][:8])
            check('option ABI $0AF1-$0AF3 = 2,1,2', ram[0xaf1:0xaf4] == bytes([2, 1, 2]), list(ram[0xaf1:0xaf4]))
            check('save device $BA = 9', ram[0xba] == 9, ram[0xba])
            check('TRAINERS handed to the game ($0AF9 = 1)', ram[0xaf9] == 1, ram[0xaf9])
            hits = {f'{a:04x}': v.checkpoint_info(i)['hits'] for a, i in counts.items()}
            check('no disk API calls', not any(hits.values()), hits)
            for i in counts.values():
                v.delete_checkpoint(i)
            v.run_instructions(1)
            v.resume_until(0x8082, timeout=60)
            v.resume_until(0x974b, timeout=30)
            last = v.memory(0x9b0e, 0x9b0e)[0]
            ticks = 0
            for _ in range(120):
                v.run_instructions(1)
                v.resume_until(0x974b, timeout=20)
                now = v.memory(0x9b0e, 0x9b0e)[0]
                ticks += (now - last) & 255
                last = now
            check('original game menu runs at machine speed',
                  ticks in {'pal': (120,), 'ntsc': (100, 101), 'ntscold': (98, 99)}[machine], ticks)
            for _ in range(3):
                v.run_instructions(60000)
            v.screenshot(folder / '05-game-menu.png')
            v.snapshot(OUT / 'qualification' / f'{machine}-game-menu.vsf')
    except BaseException as exc:
        r['error'] = repr(exc)
        raise
    finally:
        r['latest_raster_after_screen_writes'] = sorted(set(rasters), key=lambda x: (x < 251, x))[-3:]
        r['passed'] = bool(r['checks']) and all(c['passed'] for c in r['checks']) and 'error' not in r
        (folder / 'result.json').write_text(json.dumps(r, indent=2) + '\n')
    return r['passed']


if __name__ == '__main__':
    machines = sys.argv[1:] or ['pal', 'ntsc', 'ntscold']
    ok = all([run(m, OUT / 'qualification' / m) for m in machines])
    print('ALL PASSED' if ok else 'FAILURES')
    sys.exit(0 if ok else 1)
