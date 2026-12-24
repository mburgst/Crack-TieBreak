"""Tie Break onefile v06: v05 with the guide reader that every crack shares (same keys and joystick).

Reuses the v02 build intermediates (engine, packed core and title)
after checking that they are exactly the bytes inside the released v02 PRG,
assembles ingame_switches, launch_v05, engine_v05 and startup_v06 with KickAssembler.
The packed core, title and runtime stay the v02 bytes; v02/v03 are never written.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
V02 = ROOT / 'build/onefile-v02'
OUT = ROOT / 'build/onefile-v06'
KIT = Path(r'C:\C64\Source\TrainerMenuKit')
sys.path.insert(0, str(ROOT / 'tools'))
import build_release as original_builder  # noqa: E402
from kickass import assemble  # noqa: E402

V02_PRG_SHA = '7d71a09a1ecc97225a36f414d9782c9780914839ad0d81070c8016fe60b45678'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(args):
    p = subprocess.run([str(x) for x in args], cwd=ROOT, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stdout + p.stderr)
    return p.stdout + p.stderr


def labels_of(path):
    return {m[2]: int(m[1], 16) for m in
            re.finditer(r'^al ([0-9a-fA-F]+) \.([^\r\n]+)', path.read_text(), re.M)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v02 = (ROOT / 'release/onefile-v02/TieBreak-OurVersion-v02-onefile.prg').read_bytes()
    assert sha(v02) == V02_PRG_SHA
    v02_labels = labels_of(V02 / 'startup.lbl')
    mem = bytearray(65536)
    mem[0x801:0x801 + len(v02) - 2] = v02[2:]
    for label, name, skip in (('engine_image', 'engine.bin', 0), ('packed_core', 'core.dali', 2),
                              ('packed_title', 'title.dali', 2)):
        data = (V02 / name).read_bytes()[skip:]
        at = v02_labels[label]
        assert bytes(mem[at:at + len(data)]) == data, f'{name} differs from the v02 PRG'
    run([sys.executable, KIT / 'tools/build_menu.py', ROOT / 'src/onefile/trainer_menu_v06.json',
         OUT / 'menu'])
    # Assembled in dependency order; every image is checked against its neighbour's space.
    def symbols_file(name, text):
        """NAME = $xxxx lines of the v02 build as KickAssembler constants."""
        (OUT / name).write_text(re.sub(r'(?m)^(\w+)\s*=\s*(\S+)$', r'.const \1 = \2', text.replace(';', '//')))
    symbols_file('constants.asm', (V02 / 'constants.inc').read_text())
    # The scoring trainers are the first bytes of the resident runtime; the rest are timing and save hooks.
    hooks, _ = assemble(ROOT / 'src/release/trainer_hooks.asm', OUT / 'trainer_hooks.bin')
    runtime = (V02 / 'runtime.bin').read_bytes()
    assert runtime.startswith(hooks), 'trainer hooks differ from the v02 runtime'
    (OUT / 'runtime.bin').write_bytes(hooks + runtime[len(hooks):])
    part = lambda name, source: assemble(ROOT / 'src/onefile' / source, OUT / (name + '.bin'), [ROOT])
    ingame, ingame_labels = part('ingame', 'ingame_switches.asm')
    for game in ('gamep.prg', 'gamen.prg'):
        raw = (V02 / game).read_bytes()[2:]
        assert not any(raw[0x2902-0xb00:0x2a00-0xb00]), 'padding is not empty in ' + game
        assert raw[0xaffa-0xb00:0xb003-0xb00].hex() == 'a97f8d00dceaad01dc', 'Q key poll differs in ' + game
    (OUT / 'ingame-api.asm').write_text(''.join(f'.label {k} = ${ingame_labels[k]:04x}\n' for k in ('ingame_start', 'ingame_end', 'referee_keys')))
    launch, launch_labels = part('launch', 'launch_v05.asm')
    final = (V02 / 'final.bin').read_bytes()
    assert final.count(bytes.fromhex('4c1e80')) == 1
    (OUT / 'launch-api.asm').write_text(f'.const LAUNCH_BYTES = ${len(launch):04x}\n.label FINAL_EXIT = ${0x700 + final.index(bytes.fromhex("4c1e80")):04x}\n')
    engine, engine_labels = part('engine', 'engine_v05.asm')
    with (OUT / 'launch-api.asm').open('a') as f: f.write(f'.const ENGINE_V05_BYTES = ${len(engine):04x}\n')
    prg_bytes, labels = part('startup', 'startup_v06.asm')
    assert int.from_bytes(prg_bytes[:2], 'little') == 0x801
    lo, hi = 0xaf0 - 0x801 + 2, 0x1000 - 0x801 + 2      # option ABI page as in v02
    assert prg_bytes[lo:hi] == v02[lo:hi]
    prg = OUT / 'TieBreak-OurVersion-v06-onefile.prg'
    prg.write_bytes(prg_bytes)
    disk = OUT / 'TieBreak-OurVersion-v06-onefile.d64'
    run([original_builder.C1541, '-format', 'tie break v06,26', 'd64', disk])
    listing = run([original_builder.C1541, '-attach', disk, '-write', prg, 'tie break', '-list'])
    (OUT / 'directory.txt').write_text(listing)
    manifest = {'version': 'v06-onefile', 'base': 'v05-onefile', 'v02_prg_sha256': V02_PRG_SHA,
                'change': 'keys F1 and F3 during a rally: never lose a point, win the point at once',
                'prg': {'path': str(prg.relative_to(ROOT)), 'bytes': len(prg_bytes), 'sha256': sha(prg_bytes),
                        'end_exclusive': f'${0x801 + len(prg_bytes) - 2:04x}'},
                'disk': {'path': str(disk.relative_to(ROOT)), 'sha256': sha(disk.read_bytes())},
                'menu': json.loads((OUT / 'menu/report.json').read_text())['bytes'],
                'ingame_symbols': {k: f'${v:04x}' for k, v in ingame_labels.items()}, 'ingame_bytes': len(ingame),
                'engine_symbols': {k: f'${v:04x}' for k, v in engine_labels.items()}, 'engine_bytes': len(engine),
                'startup_symbols': {k: f'${v:04x}' for k, v in labels.items()}}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({k: manifest[k] for k in ('prg', 'disk', 'menu')}, indent=2))


if __name__ == '__main__':
    main()
