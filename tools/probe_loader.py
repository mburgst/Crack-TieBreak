"""Owned native VICE proof of normal-DOS raw + matching-Dali loading.

Only synthetic bytes. Each case boots a private image via actual KERNAL LOAD
from device 8/9; no game image, injected loader state, or shared VICE is used.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

from build_loader import ROOT, OUT, VENDOR, build, run, sha256, write

sys.path.insert(0, str(ROOT / 'tests'))
from hidden_vice import HiddenViceBinary
from capture_entry import set_resource

VICE_BIN = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin')
PROBE = OUT / 'probe-native'
CASES = ('pal-8', 'ntsc-8', 'pal-9', 'ntsc-9', 'pal-multi',
         'ntsc-multi', 'pal-fallback', 'ntsc-fallback')


def prepare(manifest):
    PROBE.mkdir(parents=True, exist_ok=True)
    for name, expected in manifest['outputs'].items():
        assert sha256(OUT / name) == expected['sha256'], f'Loader artifact changed: {name}'
    assert sha256(Path(manifest['matching_packer']['path'])) == manifest['matching_packer']['sha256']
    data = bytearray()
    state = 0x82641
    for i in range(0xcff0 - 0x0b00):
        state = ((state << 13) ^ state) & 0xffffffff
        state ^= state >> 17
        state = ((state << 5) ^ state) & 0xffffffff
        data.append((state & 255) if (i // 1024) % 3 == 0 else ((i // 17) & 255))
    raw = bytes(x ^ 0x5a for x in data)
    (PROBE / 'payload.prg').write_bytes(b'\x00\x0b' + data)
    (PROBE / 'raw.prg').write_bytes(b'\x00\x0b' + raw)
    packer = Path(manifest['matching_packer']['path'])
    write(PROBE / 'dali.log', run([str(packer), '-o', str(PROBE / 'payload.dali'),
                                 str(PROBE / 'payload.prg')], PROBE))
    packed = (PROBE / 'payload.dali').read_bytes()
    assert int.from_bytes(packed[2:4], 'big') == 0x0b00, 'Wrong Dali target-header byte order'
    assert int.from_bytes(packed[:2], 'little') + len(packed) - 2 == 0xcff0
    cc65 = VENDOR / 'cc65-snapshot-20261024/upstream/bin'
    run([str(cc65 / 'ca65.exe'), '--cpu', '6502X', '-I', str(ROOT),
         '-D', f"RESIDENT_BYTES={manifest['resident_range'][1] - manifest['resident_range'][0] + 1}",
         '-D', 'PROBE_RAW_THEN_DALI=1', '-o', str(PROBE / 'probe.o'),
         str(ROOT / 'src/loader/probe.s')], ROOT)
    write(PROBE / 'probe.link', 'MEMORY { RAM: start=$07ff, size=$3801, file=%O; }\nSEGMENTS { CODE: load=RAM; }\n')
    run([str(cc65 / 'ld65.exe'), '-C', str(PROBE / 'probe.link'), '-o',
         str(PROBE / 'boot.prg'), str(PROBE / 'probe.o')], ROOT)
    disk = PROBE / 'synthetic-loader.d64'
    run([str(VICE_BIN / 'c1541.exe'), '-format', 'loader probe,26', 'd64', str(disk)], ROOT)
    write(PROBE / 'directory.log', run([str(VICE_BIN / 'c1541.exe'), '-attach', str(disk),
         '-write', str(PROBE / 'boot.prg'), 'boot', '-write', str(PROBE / 'raw.prg'), 'raw',
         '-write', str(PROBE / 'payload.dali'), 'payload', '-list'], ROOT))
    return bytes(data), raw, disk


def case(name, data, raw, source_disk):
    machine = name.split('-')[0]
    device = int(name[-1]) if name[-1].isdigit() else (8 if machine == 'pal' else 9)
    fallback = name.endswith('fallback')
    folder = PROBE / name
    folder.mkdir(exist_ok=True)
    disk = folder / 'private.d64'
    shutil.copyfile(source_disk, disk)
    extra = [f'-drive{device}type', '0' if fallback else '1541',
             ('+' if fallback else '-') + f'drive{device}truedrive',
             '+autostart-handle-tde', f'-{device}', str(disk)]
    secondary = []
    if name.endswith('multi'):
        secondary = [n for n in (8, 9, 10) if n != device]
        for n in secondary:
            extra += [f'-drive{n}type', '1571' if n == 10 else '1541', f'-drive{n}truedrive']
    v = HiddenViceBinary(VICE_BIN / 'x64sc.exe', folder / 'vice.log',
                         machine=machine, extra_cli=extra)
    result = {'name': name, 'machine': machine, 'selected_device': device,
              'path': 'KERNAL fallback' if fallback else 'native fastloader',
              'connected_secondary_drives': secondary, 'passed': False,
              'boot': f'Cold BASIC -> keyboard buffer LOAD"BOOT",{device},1 then RUN',
              'payload_bytes': len(data)}
    try:
        with v:
            for key, value in [(f'TrapDevice{device}', int(fallback)),
                               (f'Drive{device}TrueEmulation', int(not fallback)),
                               ('AutostartHandleTrueDriveEmulation', 0)]:
                set_resource(v, key, value)
            for n in secondary:
                set_resource(v, f'TrapDevice{n}', 0)
                set_resource(v, f'Drive{n}TrueEmulation', 1)
            v.resume_until(0xa474, timeout=30)
            v.key_buffer(f'LOAD"BOOT",{device},1\rRUN\r'.encode('ascii'))
            pc = v.resume_until_any((0x0906, 0x0903), timeout=90)
            actual_raw = v.memory(0x0b00, 0xcfef, 'ram')
            result['raw_stop_pc'] = pc
            result['raw_sha256'] = hashlib.sha256(actual_raw).hexdigest()
            result['raw_matches'] = pc == 0x0906 and actual_raw == raw
            result['raw_status_0a00_0a04'] = v.memory(0x0a00, 0x0a04, 'ram').hex()
            (folder / 'raw-loaded.bin').write_bytes(actual_raw)
            if not result['raw_matches']:
                result['raw_failure_registers'] = v.registers()
                result['kernal_status_90'] = v.memory(0x90, 0x90, 'ram')[0]
                (folder / 'failure-ram.bin').write_bytes(v.memory(0, 65535, 'ram'))
                raise RuntimeError('Raw-file transfer failed before Dali phase')
            pc = v.resume_until_any((0x0900, 0x0903), timeout=90)
            actual = v.memory(0x0b00, 0xcfef, 'ram')
            result['packed_stop_pc'] = pc
            result['packed_sha256'] = hashlib.sha256(actual).hexdigest()
            result['packed_matches'] = pc == 0x0900 and actual == data
            result['status_0a00_0a04'] = v.memory(0x0a00, 0x0a04, 'ram').hex()
            result['restored_device_0ba'] = v.memory(0xba, 0xba, 'ram')[0]
            result['memory_port_01'] = v.registers()['01']
            (folder / 'dali-loaded.bin').write_bytes(actual)
            result['passed'] = result['raw_matches'] and result['packed_matches'] and result['restored_device_0ba'] == device
    except Exception as exc:
        result['error'] = repr(exc)
        try:
            result['last_registers'] = v.registers()
            (folder / 'failure-ram.bin').write_bytes(v.memory(0, 65535, 'ram'))
        except Exception as capture_error:
            result['failure_capture_error'] = repr(capture_error)
    finally:
        result['closure'] = v.close()
        write(folder / 'result.json', json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-build', action='store_true')
    parser.add_argument('--case', choices=CASES, action='append')
    args = parser.parse_args()
    manifest = json.loads((OUT / 'manifest.json').read_text()) if args.skip_build else build()
    data, raw, disk = prepare(manifest)
    results = {'scope': 'Synthetic native C64 loader proof; not game/hardware qualification',
               'vice_sha256': sha256(VICE_BIN / 'x64sc.exe'),
               'packer': manifest['matching_packer'], 'cases': [],
               'loader_outputs': manifest['outputs'],
               'fixture_sha256': {name: sha256(PROBE / name) for name in
                                   ('boot.prg', 'payload.prg', 'raw.prg', 'payload.dali', 'synthetic-loader.d64')},
               'bootstrap_source_sha256': sha256(ROOT / 'src/loader/probe.s'),
               'startup_api_source_sha256': sha256(ROOT / 'src/loader/startup_api.inc'),
               'payload_sha256': hashlib.sha256(data).hexdigest(),
               'raw_sha256': hashlib.sha256(raw).hexdigest()}
    for name in args.case or CASES:
        results['cases'].append(case(name, data, raw, disk))
        write(PROBE / 'result.json', json.dumps(results, indent=2) + '\n')
    assert all(x['passed'] for x in results['cases']), 'Inspect build/loader/probe-native/result.json'


if __name__ == '__main__':
    main()
