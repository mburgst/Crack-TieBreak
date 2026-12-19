"""Build the Krill/Dali startup loader without make, Perl or game files.

Upstream remains pristine. Source/include/shared trees are copied into
build/loader/work; author drive fixes and a marked local C64 EOF fix apply there.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'tools/vendor'
UPSTREAM = VENDOR / 'krill-v194/upstream'
CONFIG = ROOT / 'src/loader/loaderconfig.inc'
OUT = ROOT / 'build/loader'
RESIDENT = 0x0400
INSTALL = 0x1000
ZP = 0xE0

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path: Path, text: str) -> None:
    with path.open('w', encoding='utf-8', newline='\n') as f:
        f.write(text)

def run(args: list[str], cwd: Path) -> str:
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed:\n{result.stdout}{result.stderr}')
    return result.stdout + result.stderr

def build_dali(clang: Path | None = None, acme: Path | None = None) -> dict:
    """Build the Dali v0.3 codec shipped with this exact Krill decoder.

    Dali 0.3.5 is a different format (header endian and bit order). A tiny
    Windows POSIX-tempfile shim is force-included; upstream source is unedited.
    """
    clang = clang or Path(r'C:\Program Files\LLVM\bin\clang.exe')
    acme = acme or Path(r'C:\C64\Tools\acme\acme.exe')
    source = UPSTREAM / 'loader/tools/dali'
    work = OUT / 'dali-work'
    work.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, work, dirs_exist_ok=True)
    logs = []
    for name, define, array in (('small', [], 'decruncher_small'),
                                ('fast', ['-DSFX_FAST=1'], 'decruncher')):
        logs.append(run([str(acme), '-f', 'cbm', *define, '-l', f'sfx_{name}.lst',
                         '-o', f'sfx_{name}.bin', 'sfx.asm'], work))
        listing = (work / f'sfx_{name}.lst').read_text()
        constants = re.findall(r'\b(DALI_\w+)\s*=\s*\$([0-9a-fA-F]+)', listing)
        assert constants, 'ACME did not emit Dali SFX constants'
        blob = (work / f'sfx_{name}.bin').read_bytes()
        header = ''.join(f'#define {k} 0x{v}\n' for k, v in constants)
        header += f'static const unsigned char {array}[] = {{' + ','.join(str(x) for x in blob) + '};\n'
        write(work / f'sfx_{name}.h', header)
    shim = work / 'windows-tempfile.h'
    write(shim, '''/* Local host portability shim; not a codec change. */
#include <io.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <string.h>
#define fdopen _fdopen
static int mkstemp(char *name) {
    if (_mktemp_s(name, strlen(name) + 1)) return -1;
    return _open(name, _O_RDWR | _O_CREAT | _O_EXCL | _O_BINARY, _S_IREAD | _S_IWRITE);
}
''')
    src = work / 'salvador/src'
    sources = [src / f'{name}.c' for name in ('salvador', 'expand', 'matchfinder', 'shrink')]
    sources += [src / f'libdivsufsort/lib/{name}.c' for name in
                ('divsufsort', 'divsufsort_utils', 'sssort', 'trsort')]
    flags = [str(clang), '-O2', '-Wno-deprecated-declarations', '-I', str(src),
             '-I', str(src / 'libdivsufsort/include')]
    objects = []
    for source_file in sources:
        obj = work / (source_file.stem + '.obj')
        defines = ['-Dmain=salvador_main'] if source_file.stem == 'salvador' else []
        logs.append(run(flags + defines + ['-c', str(source_file), '-o', str(obj)], work))
        objects.append(str(obj))
    output = OUT / 'dali-krill-v194.exe'
    logs.append(run(flags + ['-include', str(shim), str(work / 'dali.c'), *objects,
                             '-Wl,/Brepro', '-o', str(output)], work))
    write(OUT / 'dali-build.log', ''.join(logs))
    return {'path': str(output), 'sha256': sha256(output),
            'source': 'Pristine Dali v0.3 and Salvador 1.3.0 bundled in Krill v194',
            'source_sha256': sha256(source / 'dali.c'),
            'format': 'in-place, PRG packed-load LE16 + target BE16 + Dali v0.3 stream',
            'clang_sha256': sha256(clang), 'acme_sha256': sha256(acme),
            'host_portability_shim': str(shim)}

def record_qualification(manifest: dict) -> dict:
    """Carry forward only complete native proof bound to these exact tools."""
    path = OUT / 'probe-native/result.json'
    qualification = manifest['qualification']
    qualification.update(native_vice_matrix_passed=False, physical_hardware_tested=False)
    if not path.is_file():
        return manifest
    proof = json.loads(path.read_text())
    expected = {'pal-8', 'ntsc-8', 'pal-9', 'ntsc-9', 'pal-multi',
                'ntsc-multi', 'pal-fallback', 'ntsc-fallback'}
    cases = proof.get('cases', [])
    bound = (proof.get('loader_outputs') == manifest['outputs'] and
             proof.get('packer', {}).get('sha256') == manifest['matching_packer']['sha256'])
    passed = (bound and {case['name'] for case in cases} == expected and len(cases) == 8 and
              all(case.get('passed') and case.get('raw_matches') and case.get('packed_matches') and
                  case.get('closure', {}).get('quit_acknowledged') and
                  case.get('closure', {}).get('process_closed') and
                  not case.get('closure', {}).get('kill_used') for case in cases))
    qualification.update(native_vice_matrix_passed=passed, proof_hashes_match=bound,
                         proof_sha256=sha256(path))
    if passed:
        manifest['status'] = 'Eight native VICE cases passed: six fastloader, two KERNAL fallback; no physical hardware certification'
        qualification.update(native_vice_cases_passed=8, case_names=sorted(expected),
                             payload_bytes_per_raw_and_dali_phase=50416,
                             game_qualification=False)
    return manifest

def build(cc65_bin: Path | None = None) -> dict:
    if cc65_bin is None:
        cc65_bin = VENDOR / 'cc65-snapshot-20261024/upstream/bin'
    ca65, ld65 = cc65_bin / 'ca65.exe', cc65_bin / 'ld65.exe'
    assert ca65.is_file() and ld65.is_file(), 'Pass --cc65-bin with ca65.exe and ld65.exe'
    archive = VENDOR / 'krill-v194/loader-v194.zip'
    assert sha256(archive) == 'c273980bb81eb5b16e6163869cec147fc76e27bdba6d03e8a3438b8251aa00f1'
    work = OUT / 'work'
    work.mkdir(parents=True, exist_ok=True)
    for relative in ('loader/src', 'loader/include', 'shared'):
        shutil.copytree(UPSTREAM / relative, work / relative, dirs_exist_ok=True)
    shutil.copy2(UPSTREAM / 'loader/version.inc', work / 'loader/version.inc')
    target = work / 'loader/src/drives/drivecode1541.s'
    text = target.read_text()
    changes = {
        'TEMP                   = LINKSECTOR41': 'TEMP                   = .lobyte(checksum + 1)',
        'beq nostepwait; stepping to adjacent track:': 'beq initlinktb; stepping to adjacent track:',
    }
    for before, after in changes.items():
        assert text.count(before) == 1, f'Upstream fix precondition failed: {before}'
        text = text.replace(before, after)
    write(target, text)
    # Local C64 compatibility correction: VICE virtual-device CLALL/CLRCH can
    # clear EOF. Without restoring the saved status, the fallback reads once
    # more from a channel it has just closed and reports $c0 after valid data.
    target = work / 'loader/src/resident.s'
    text = target.read_text()
    before = '''    .if PLATFORM = diskio::platform::COMMODORE_16
            sta STATUS; the CLRCH call above sets STATUS ($90)
    .endif; PLATFORM = diskio::platform::COMMODORE_16'''
    after = '''    ; Local C64 fallback EOF fix: preserve status across CLALL/CLRCH,
    ; including VICE virtual-device traps. Existing C16 behavior is retained.
    .if (PLATFORM = diskio::platform::COMMODORE_16) | (PLATFORM = diskio::platform::COMMODORE_64)
            sta STATUS
    .endif'''
    assert text.count(before) == 1, 'Fallback EOF fix precondition failed'
    write(target, text.replace(before, after))
    src = work / 'loader/src'
    flags = [str(ca65), '--cpu', '6502X', '-g', '-t', 'c64', '-D', 'PLATFORM=64',
             '-I', '.', '-I', str(work/'shared'), '-I', str(work/'loader/include'),
             '-I', str(CONFIG.parent), '-D', 'EXTCONFIGPATH']
    logs = []
    for name, define in (('resident', f'RESIADDR={RESIDENT}'), ('install', f'INSTADDR={INSTALL}')):
        logs.append(run(flags + ['-D', define, '-o', str(OUT/f'{name}.o'), f'{name}.s'], src))
    cfg = f'''MEMORY {{
 ZPRAM: start = ${ZP:04x}, size = ${0x100-ZP:04x};
 INSTALLRAM: start = ${INSTALL-2:04x}, size = ${0x10002-INSTALL:04x}, file = "{(OUT/'install-c64.prg').as_posix()}";
 RESIDENTRAM: start = ${RESIDENT-2:04x}, size = ${0x10002-RESIDENT:04x}, file = "{(OUT/'loader-c64.prg').as_posix()}";
}}
SEGMENTS {{
 DISKIO_ZP: load = ZPRAM, type = zp;
 DISKIO: load = RESIDENTRAM;
 DISKIO_INSTALL: load = INSTALLRAM;
}}
'''
    write(OUT/'loader.link', cfg)
    logs.append(run([str(ld65), '-C', str(OUT/'loader.link'), '-vm', '-m', str(OUT/'loader.map'),
                     '-Ln', str(OUT/'loader.lbl'), '-o', str(OUT/'unused.bin'),
                     str(OUT/'resident.o'), str(OUT/'install.o')], src))
    # The label file also contains duplicate local drive-side names (including
    # uninstall). Read the public export table, not those debug labels.
    exports = (OUT/'loader.map').read_text().split('Exports list by name:')[1].split('Exports list by value:')[0]
    labels = {m[1]: int(m[2], 16) for m in re.finditer(r'\b(\w+)\s+([0-9A-Fa-f]{6})\s+[A-Z]+', exports)}
    wanted = ('install', 'loadraw', 'loadcompd', 'uninstall', 'loader_zp_first', 'loader_zp_last')
    symbols = {k: labels[k] for k in wanted}
    write(OUT/'loadersymbols.inc', '; Deterministic preparatory loader API. Loader by Krill.\n' +
        '\n'.join(f'{k} = ${v:04x}' for k,v in symbols.items()) + '\n')
    for name, origin in (('install-c64.prg', INSTALL), ('loader-c64.prg', RESIDENT)):
        data = (OUT/name).read_bytes()
        assert int.from_bytes(data[:2], 'little') == origin
    resident_size = (OUT/'loader-c64.prg').stat().st_size - 2
    assert RESIDENT + resident_size <= 0x0800, 'Resident collides with BASIC bootstrap'
    packer = build_dali()
    manifest = {
        'status': 'Compiled startup tools; runtime proof is hash-bound in build/loader/probe-native/result.json',
        'qualification': {'release_ready': False, 'scope': 'Tool compilation is not game/hardware qualification',
                          'native_probe': str(OUT/'probe-native/result.json')},
        'loader': 'Krill repository v194 plus author drive fixes 2024-08-05 and 2024-11-13',
        'local_compatibility_fix': 'C64 KERNAL fallback restores saved STATUS after CLOSE/CLALL/CLRCH, as C16 already did upstream',
        'patch_preconditions': {
            'author_drive_fixes': [{'source': 'loader/src/drives/drivecode1541.s',
                                    'before': old, 'after': new, 'required_occurrences': 1}
                                   for old, new in changes.items()],
            'local_c64_eof_fix': {'source': 'loader/src/resident.s', 'before': before,
                                 'after': after, 'required_occurrences': 1,
                                 'resident_bytes_added': 2}},
        'configuration_sha256': sha256(CONFIG),
        'archive_sha256': sha256(archive),
        'tool_versions': {'ca65': run([str(ca65), '--version'], src).strip(),
                          'ld65': run([str(ld65), '--version'], src).strip()},
        'tool_sha256': {'ca65': sha256(ca65), 'ld65': sha256(ld65)},
        'api': symbols,
        'resident_range': [RESIDENT, RESIDENT + resident_size - 1],
        'install_range': [INSTALL, INSTALL + (OUT/'install-c64.prg').stat().st_size - 3],
        'features': {'dali': True, 'pal_ntsc': True, 'kernal_fallback': True,
                     'normal_cbm_dos_files': True, 'multiple_connected_drives': True,
                     'selected_device_before_install': '$BA (KERNAL FA)', 'uninstall_before_kernal_saves': True},
        'outputs': {name: {'sha256': sha256(OUT/name), 'size': (OUT/name).stat().st_size}
                    for name in ('install-c64.prg', 'loader-c64.prg', 'loadersymbols.inc')},
        'matching_packer': packer,
    }
    record_qualification(manifest)
    write(OUT/'build.log', ''.join(logs))
    write(OUT/'manifest.json', json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    return manifest

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--cc65-bin', type=Path)
    build(p.parse_args().cc65_bin)
