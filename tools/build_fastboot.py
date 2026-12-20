"""Build a Krill fast-boot disk around an unchanged one-file release.

The new D64 holds a small boot PRG as its first file (so LOAD"*",8,1 picks it)
followed by every file of the source D64, byte-identical; only the one-file's
directory name changes so it no longer shadows the boot. The boot uses Krill
r194 (author drive fixes plus this project's C64 fallback EOF fix, same as
tools/build_loader.py) with a raw-load, 1541-compatible, KERNAL-fallback
configuration and no decompressor.

    python tools/build_fastboot.py --source-d64 release/onefile-v02/TieBreak-OurVersion-v02-onefile.d64 \
        --main "tie break" --boot-name "tie break" --main-name "tie break 1file" --out build/fastboot
"""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'tools/vendor'
UPSTREAM = VENDOR / 'krill-v194/upstream'
BASECONFIG = ROOT / 'src/loader/loaderconfig.inc'
BOOTSRC = ROOT / 'src/fastboot/fastboot.s'
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
CC1541 = Path(r'C:\C64\Tools\cc1541_bin-3.0\cc1541.exe')   # cc1541 3.0
SETTINGS = dict(LOAD_COMPD_API=0, LOAD_RAW_API=1, UNINSTALL_API=1, LOAD_VIA_KERNAL_FALLBACK=1,
                NTSC_COMPATIBILITY=1, ONLY_1541_AND_COMPATIBLE=1, LOAD_TO_API=0, END_ADDRESS_API=0)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run(args, cwd):
    r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'{args[0]} failed:\n{r.stdout}{r.stderr}')
    return r.stdout + r.stderr


def d64_files(data: bytes):
    offs = [0]
    for t in range(1, 36):
        offs.append(offs[-1] + (21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17))

    def sec(t, s):
        at = (offs[t - 1] + s) * 256
        return data[at:at + 256]
    out, t, s = [], 18, 1
    while t:
        d = sec(t, s)
        t, s = d[0], d[1]
        for at in range(2, 256, 32):
            if (d[at] & 7) != 2:
                continue
            name = d[at + 3:at + 19].rstrip(b'\xa0')
            nt, ns, raw = d[at + 1], d[at + 2], bytearray()
            while nt:
                b = sec(nt, ns)
                raw += b[2:] if b[0] else b[2:b[1] + 1]
                nt, ns = b[0], b[1]
            out.append((name, bytes(raw)))
    return out


def petscii(name: str) -> bytes:
    return name.lower().encode('ascii').upper()   # unshifted PETSCII, as c1541 writes lowercase


def build(a):
    global UPSTREAM, BASECONFIG, BOOTSRC
    UPSTREAM, BASECONFIG, BOOTSRC = a.krill_upstream, a.base_config, a.boot_src
    out = (ROOT / a.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    work = out / 'work'
    for rel in ('loader/src', 'loader/include', 'shared'):
        shutil.copytree(UPSTREAM / rel, work / rel)
    shutil.copy2(UPSTREAM / 'loader/version.inc', work / 'loader/version.inc')
    drive = work / 'loader/src/drives/drivecode1541.s'
    text = drive.read_text()
    for before, after in {'TEMP                   = LINKSECTOR41': 'TEMP                   = .lobyte(checksum + 1)',
                          'beq nostepwait; stepping to adjacent track:': 'beq initlinktb; stepping to adjacent track:'}.items():
        assert text.count(before) == 1, before
        text = text.replace(before, after)
    drive.write_text(text)
    resident = work / 'loader/src/resident.s'
    text = resident.read_text()
    before = '''    .if PLATFORM = diskio::platform::COMMODORE_16
            sta STATUS; the CLRCH call above sets STATUS ($90)
    .endif; PLATFORM = diskio::platform::COMMODORE_16'''
    after = '''    ; Local C64 fallback EOF fix: preserve status across CLALL/CLRCH,
    ; including VICE virtual-device traps. Existing C16 behavior is retained.
    .if (PLATFORM = diskio::platform::COMMODORE_16) | (PLATFORM = diskio::platform::COMMODORE_64)
            sta STATUS
    .endif'''
    assert text.count(before) == 1
    resident.write_text(text.replace(before, after))

    cfgdir = out / 'config'
    cfgdir.mkdir()
    cfg = BASECONFIG.read_text().replace('DECOMPRESSORS::ZX0', 'DECOMPRESSORS::NONE')
    for k, v in SETTINGS.items():
        cfg, n = re.subn(r'(?m)^\.define %s\s+\d+' % k, '.define %s %d' % (k, v), cfg)
        assert n == 1, k
    (cfgdir / 'loaderconfig.inc').write_text(cfg)

    files = d64_files(a.source_d64.read_bytes())
    main = [r for n, r in files if n == petscii(a.main)]
    assert len(main) == 1, 'one-file not found in source D64'
    main = main[0]
    assert main[:2] == b'\x01\x08', 'one-file must load at $0801'
    sys_line = re.search(rb'\x9e\s*(\d+)', main[2:40])
    entry = int(sys_line.group(1))
    end = 0x0801 + len(main) - 2
    assert end <= 0xc000, 'one-file overlaps the resident at $C000'
    (cfgdir / 'fastboot_config.inc').write_text(
        'ENTRY = $%04x\n.define MAINNAME .byte "%s"\n' % (entry, a.main_name.lower()))

    ca65, ld65 = a.cc65_bin / 'ca65.exe', a.cc65_bin / 'ld65.exe'
    flags = [ca65, '--cpu', '6502X', '-t', 'c64', '-D', 'PLATFORM=64', '-I', '.', '-I', work / 'shared',
             '-I', work / 'loader/include', '-I', cfgdir, '-D', 'EXTCONFIGPATH']
    src = work / 'loader/src'
    log = run(flags + ['-D', 'RESIADDR=$c000', '-o', out / 'resident.o', 'resident.s'], src)
    log += run(flags + ['-D', 'INSTADDR=$0900', '-o', out / 'install.o', 'install.s'], src)
    log += run(flags + ['-o', out / 'fastboot.o', BOOTSRC], src)
    link = out / 'fastboot.link'
    link.write_text('''MEMORY {
 ZP:   start = $e0,   size = $20,  type = rw;
 HDR:  start = $07ff, size = $02,  file = %O;
 MAIN: start = $0801, size = $3000, file = %O;
 HI:   start = $bffe, size = $1002;   # resident.s: .org RESIADDR-2 incl. 2-byte header
}
SEGMENTS {
 LOADADDR:       load = HDR;
 STARTUP:        load = MAIN;
 DISKIO_INSTALL: load = MAIN, start = $08fe;   # install.s: .org INSTADDR-2 incl. 2-byte header
 DISKIO:         load = MAIN, run = HI, define = yes;
 BOOTHI:         load = MAIN, run = HI, define = yes;
 DISKIO_ZP:      load = ZP, type = zp;
}
''')
    boot_prg = out / 'fastboot.prg'
    log += run([ld65, '-C', link, '-m', out / 'fastboot.map', '-Ln', out / 'fastboot.lbl', '-o', boot_prg,
                out / 'fastboot.o', out / 'resident.o', out / 'install.o'], out)
    (out / 'build.log').write_text(log)
    boot = boot_prg.read_bytes()
    mapping = (out / 'fastboot.map').read_text()
    seg = {m[1]: (int(m[2], 16), int(m[3], 16)) for m in
           re.finditer(r'^(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})\s+[0-9A-F]{6}', mapping, re.M)}
    assert seg['DISKIO'][0] == 0xbffe and seg['DISKIO_INSTALL'][0] == 0x08fe and seg['BOOTHI'][1] < 0xc800, seg   # run addresses of the high part

    # New disk: boot first, then every source file unchanged (one-file renamed).
    image = out / a.d64_name
    # cc1541: boot keeps the DOS-style interleave 10 (fast for the stock KERNAL
    # load); the one-file gets interleave 4, Krill's native layout (as in Katakis).
    with tempfile.TemporaryDirectory() as tmp:
        label = (a.label or 'fastboot,fb').split(',')
        cmd = [CC1541, '-q', '-n', label[0], '-i', (label[1] if len(label) > 1 else 'fb') + ' 2a', '-S', '10',
               '-f', a.boot_name.lower(), '-w', boot_prg]
        expected = [(petscii(a.boot_name), boot)]
        for i, (name, raw) in enumerate(files):
            f = Path(tmp) / ('%02d.prg' % i)
            f.write_bytes(raw)
            is_main = name == petscii(a.main)
            newname = a.main_name if is_main else name.decode('latin-1').lower()
            cmd += (['-s', str(a.main_interleave)] if is_main else []) + ['-f', newname.lower(), '-w', f]
            expected.append((petscii(newname), raw))
        if image.exists():
            image.unlink()
        run(cmd + [image], out)
    back = d64_files(image.read_bytes())
    assert back == expected, 'disk read-back mismatch'
    manifest = dict(
        status='built; native qualification separate',
        loader='Krill r194 + author 2024 drive fixes + local C64 fallback EOF fix; raw load, KERNAL fallback, 1541-compatible native drive code, uninstall before game start',
        settings=SETTINGS, source_d64=str(a.source_d64), source_d64_sha256=sha(a.source_d64.read_bytes()),
        onefile_sha256=sha(main), onefile_range=['$0801', '$%04x' % (end - 1)], entry='$%04x' % entry,
        boot=dict(file=boot_prg.name, bytes=len(boot), blocks=-(-len(boot) // 254), sha256=sha(boot),
                  segments={k: ['$%04x' % v[0], '$%04x' % v[1]] for k, v in seg.items()}),
        d64=dict(file=image.name, sha256=sha(image.read_bytes()),
                 files=[dict(name=n.decode('latin-1'), bytes=len(r), sha256=sha(r)) for n, r in expected]))
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(boot_bytes=len(boot), boot_blocks=manifest['boot']['blocks'], d64=manifest['d64']['sha256'],
                          entry=manifest['entry']), indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-d64', type=Path, required=True)
    p.add_argument('--main', required=True, help='DOS name of the one-file in the source D64')
    p.add_argument('--boot-name', required=True)
    p.add_argument('--main-name', required=True)
    p.add_argument('--d64-name', default='fastboot.d64')
    p.add_argument('--label')
    p.add_argument('--main-interleave', type=int, default=4)
    p.add_argument('--out', type=Path, default=Path('build/fastboot'))
    p.add_argument('--krill-upstream', type=Path, default=UPSTREAM, help='Extracted Krill r194 tree (loader/, shared/)')
    p.add_argument('--cc65-bin', type=Path, default=VENDOR / 'cc65-snapshot-20261024/upstream/bin')
    p.add_argument('--base-config', type=Path, default=BASECONFIG)
    p.add_argument('--boot-src', type=Path, default=BOOTSRC)
    build(p.parse_args())
