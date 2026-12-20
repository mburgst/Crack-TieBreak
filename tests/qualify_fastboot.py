"""Native VICE checks for the Krill fast-boot disk (hidden VICE windows).

For each drive case the disk is cold-booted with LOAD"*",dev,1 typed into the
KERNAL keyboard buffer (10-byte limit: LOAD"*",8 / LOAD"*",9, the boot loads
at its own $0801 address either way), then RUN. A breakpoint on the one-file's
entry stops the machine; the stopwatch gives the emulated time from RETURN,
RAM $0801..end is compared with the one-file, and the drive CPU must be back
in its ROM (loader uninstalled, or never installed for fallback cases).
After the breakpoint the game runs a few more seconds and a screenshot is kept.
The same measurement is taken for the original one-file disk for comparison.
"""
from __future__ import annotations
import argparse, ctypes, hashlib, json, re, select, socket, subprocess, threading, time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
PROMPT = re.compile(rb'\((?:C|8|9|10|11):\$[0-9a-fA-F]+\) $', re.M)
PAL_HZ, NTSC_HZ = 985248, 1022727


def hide_loop(proc):
    user = ctypes.windll.user32
    cb = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(h, _):
        o = wintypes.DWORD()
        user.GetWindowThreadProcessId(h, ctypes.byref(o))
        if o.value == proc.pid and user.IsWindowVisible(h):
            user.ShowWindow(h, 0)
        return True
    f = cb(visit)
    while proc.poll() is None:
        user.EnumWindows(f, 0)
        time.sleep(.02)


class Vice:
    def __init__(self, args, port, log):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        self.log = open(log, 'wb')
        self.p = subprocess.Popen([str(VICE), '-default', '-remotemonitor', '-remotemonitoraddress',
                                   f'ip4://127.0.0.1:{port}', *map(str, args)], stdout=self.log,
                                  stderr=subprocess.STDOUT, startupinfo=si)
        threading.Thread(target=hide_loop, args=(self.p,), daemon=True).start()
        for _ in range(400):
            try:
                self.s = socket.create_connection(('127.0.0.1', port), timeout=.2)
                break
            except OSError:
                time.sleep(.05)
        self.cmd('')

    def prompt(self, timeout):
        data, end = bytearray(), time.monotonic() + timeout
        while time.monotonic() < end:
            if select.select([self.s], [], [], max(0, end - time.monotonic()))[0]:
                c = self.s.recv(65536)
                if not c:
                    raise EOFError
                data += c
                if PROMPT.search(data):
                    while select.select([self.s], [], [], .01)[0]:
                        data += self.s.recv(65536)
                    return data.decode('latin-1')
        raise TimeoutError

    def cmd(self, text, timeout=20):
        self.s.sendall(text.encode('latin-1') + b'\n')
        return self.prompt(timeout)

    def go(self):
        self.s.sendall(b'x\n')

    def mem(self, a, b, bank=''):
        d = bytearray()
        for line in self.cmd(f'm {bank}{a:04x} {b:04x}', 60).splitlines():
            m = re.match(r'>[C89]:([0-9a-f]{4})\s+((?:[0-9a-f]{2}\s+)+)', line)
            if m:
                d += bytes(int(x, 16) for x in m.group(2).split()[:16])
        return bytes(d[:b - a + 1])

    def close(self):
        try:
            self.s.sendall(b'quit\n')
        except OSError:
            pass
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.log.close()


def case(name, image, onefile, entry, folder, port, *, video='pal', drive=1541, device=8,
         truedrive=True, other=None):
    folder.mkdir(parents=True, exist_ok=True)
    args = ['-pal' if video == 'pal' else '-ntsc', '-warp', '-sound', '-sounddev', 'dummy',
            f'-drive{device}type', drive]
    args += [f'-drive{device}truedrive', f'+trapdevice{device}'] if truedrive else \
            [f'+drive{device}truedrive', f'-trapdevice{device}']
    if other:
        args += [f'-drive{other}type', 1541, f'-drive{other}truedrive']
    args += [f'-{device}', image]
    v = Vice(args, port, folder / 'vice.log')
    try:
        v.go()
        time.sleep(3)
        v.cmd('')
        kb = b'LOAD"*",%d\r' % device
        v.cmd('> 0277 ' + ' '.join('%02x' % c for c in kb))
        v.cmd('> 00c6 %02x' % len(kb))
        v.cmd('sw reset')
        loading = bytes([0x0c, 0x0f, 0x01, 0x04, 0x09, 0x0e, 0x07])
        v.cmd('break exec a480')            # BASIC main loop; only the hit after LOADING counts
        for _ in range(50):
            v.go()
            v.prompt(900)
            if loading in v.mem(0x0400, 0x07e7):
                break
        v.cmd('del')
        load_cycles = int(re.search(r'Stopwatch:\s*(\d+)', v.cmd('sw')).group(1))
        kb = b'RUN\r'
        v.cmd('> 0277 ' + ' '.join('%02x' % c for c in kb))
        v.cmd('> 00c6 %02x' % len(kb))
        v.cmd('break exec %04x' % entry)
        want = onefile[2 + entry - 0x0801:2 + entry - 0x0801 + 16]
        for _ in range(20):                 # the boot stub may share the SYS address
            v.go()
            v.prompt(600)
            if v.mem(entry, entry + 15) == want:
                break
        total = int(re.search(r'Stopwatch:\s*(\d+)', v.cmd('sw')).group(1))
        v.cmd('del')
        v.cmd('bank ram')                   # read RAM under BASIC ROM as well
        ram = v.mem(0x0801, 0x0801 + len(onefile) - 3)
        v.cmd('bank cpu')
        drive_pc = None
        if truedrive:
            v.cmd('dev %d:' % device)
            regs = v.cmd('r')
            m = re.search(r'\.;([0-9a-f]{4})', regs)
            drive_pc = m.group(1) if m else regs[-120:]
            v.cmd('dev c:')
        hz = PAL_HZ if video == 'pal' else NTSC_HZ
        v.go()
        time.sleep(4)
        v.cmd('')
        v.cmd('screenshot "%s" 2' % (folder / 'after-entry.png').resolve())
        ok_ram = ram == onefile[2:]
        diffs = [0x0801 + i for i, (x, y) in enumerate(zip(ram, onefile[2:])) if x != y]
        ok_drive = (drive_pc is None) or int(drive_pc, 16) >= 0x8000
        return dict(name=name, video=video, drive=drive, device=device, truedrive=truedrive, other_drive=other,
                    image_sha256=hashlib.sha256(Path(image).read_bytes()).hexdigest(),
                    boot_load_seconds=round(load_cycles / hz, 2), seconds_to_game_entry=round(total / hz, 2),
                    ram_equals_onefile=ok_ram, ram_diff_count=len(diffs), first_diffs=['$%04x' % d for d in diffs[:8]], ram_bytes_compared=len(ram), drive_pc_after_entry=drive_pc, drive_in_rom=ok_drive,
                    passed=bool(ok_ram and ok_drive))
    finally:
        v.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build', type=Path, default=ROOT / 'build/fastboot')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    m = json.loads((a.build / 'manifest.json').read_text())
    image = a.build / m['d64']['file']
    onefile_entry = [f for f in m['d64']['files'] if f['sha256'] == m['onefile_sha256']][0]
    source = Path(m['source_d64'])
    if not source.is_absolute():
        source = ROOT / source
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    from build_fastboot import d64_files
    onefile = [r for n, r in d64_files(image.read_bytes()) if hashlib.sha256(r).hexdigest() == m['onefile_sha256']][0]
    entry = int(m['entry'][1:], 16)
    a.out.mkdir(parents=True, exist_ok=False)
    cases = [
        ('pal-1541-native', dict(video='pal')),
        ('ntsc-1541-native', dict(video='ntsc')),
        ('pal-1541-device9-with-8', dict(device=9, other=8)),
        ('pal-1571-native', dict(drive=1571)),
        ('pal-virtual-device-fallback', dict(truedrive=False)),
    ]
    results = []
    for i, (name, kw) in enumerate(cases):
        results.append(case(name, image, onefile, entry, a.out / name, 6600 + i, **kw))
        print(json.dumps(results[-1]), flush=True)
    ref = case('reference-onefile-pal-1541-kernal', source, onefile, entry, a.out / 'reference', 6620)
    print(json.dumps(ref), flush=True)
    result = dict(status='pass' if all(r['passed'] for r in results) and ref['passed'] else 'fail',
                  build_manifest_sha256=hashlib.sha256((a.build / 'manifest.json').read_bytes()).hexdigest(),
                  d64_sha256=m['d64']['sha256'], onefile_dos_name=onefile_entry['name'], cases=results, reference=ref,
                  scope='Emulated VICE 3.10 boot-to-entry checks; not physical hardware or SD2IEC firmware')
    (a.out / 'qualification.json').write_text(json.dumps(result, indent=1) + '\n')
    print(result['status'])


if __name__ == '__main__':
    main()
