#!/usr/bin/env python3
"""Reproduce static startup/loader mapping from the acquired PAL original.

This reports evidence, not a blanket assertion that every historical edition
has the same protection. The input original files are never modified.
"""
import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_prg(mem, path):
    data = path.read_bytes()
    address = int.from_bytes(data[:2], 'little')
    mem[address:address + len(data) - 2] = data[2:]
    return {'filename': path.name, 'load': f'${address:04x}',
            'end_exclusive': f'${address + len(data) - 2:04x}',
            'bytes': len(data), 'sha256': digest(data)}


def listing(mem, start, end):
    cpu = MPU(memory=mem)
    dis = Disassembler(cpu)
    lines = []
    pc = start
    while pc < end:
        size, text = dis.instruction_at(pc)
        lines.append(f'{pc:04x} {bytes(mem[pc:pc+size]).hex():8} {text}')
        pc += size
    return '\n'.join(lines) + '\n'


def run(root, out):
    out.mkdir(parents=True, exist_ok=True)
    files = root / 'analysis/disk/pal-ocean/extracted'
    boot = [0] * 65536
    sources = [load_prg(boot, files / '00-TIE-BREAK.prg')]
    # $0906-$0923 copies four complete pages, then calls $0500.
    boot[0x0500:0x0900] = boot[0x0b49:0x0f49]
    (out / 'bootstrap-relocated-0500-08ff.txt').write_text(
        '; Installer $0500-$050a; $050b-$0518 is variables/command data.\n' +
        listing(boot, 0x0500, 0x050b) +
        '\n; C64 loader at actual entry $0519.\n' +
        listing(boot, 0x0519, 0x06f7) +
        '\n; $06f7 begins embedded drive program; $0807 begins receive tables.\n',
        encoding='utf-8')
    (out / 'bootstrap-080e-0b48.txt').write_text(
        listing(boot, 0x0900, 0x0b49), encoding='utf-8')
    # The relocated C64 uploader sends $06f7-$08f6 to drive $0400-$05ff.
    drive = [0] * 65536
    drive[0x0400:0x0600] = boot[0x06f7:0x08f7]
    (out / 'drive-0400-05ff.bin').write_bytes(bytes(drive[0x0400:0x0600]))
    (out / 'drive-0400-05ff.txt').write_text(
        listing(drive, 0x0400, 0x0600), encoding='utf-8')
    core = [0] * 65536
    sources.extend(load_prg(core, files / name)
                   for name in ['02-GA.prg', '03-GB.prg'])
    # $805a-$806f relocates this music player into low RAM.
    core[0x0400:0x0700] = core[0x4000:0x4300]
    for label, start, end in [('core-entry-801e-80b4', 0x801e, 0x80b5),
                              ('core-menu-irq-96e4-977b', 0x96e4, 0x977c),
                              ('core-music-0400-06ff', 0x0400, 0x0700)]:
        (out / f'{label}.txt').write_text(listing(core, start, end), encoding='utf-8')
    report = {
        'inputs': sources,
        'core_start': '$0b00', 'core_end_exclusive': '$cff0',
        'core_bytes': 0xcff0 - 0x0b00,
        'core_sha256': digest(bytes(core[0x0b00:0xcff0])),
        'bootstrap_loader_source': '$0b49-$0f48',
        'bootstrap_loader_relocated': '$0500-$08ff',
        'bootstrap_load_vector_install': '$0330/$0331 = $0519',
        'drive_upload_c64_source': '$06f7-$08f6',
        'drive_upload_destination': '$0400-$05ff',
        'drive_upload_sha256': digest(bytes(drive[0x0400:0x0600])),
        'post_title_transfer': 'GA -> $0b00; GB -> $7000; JMP $801e',
        'core_init': [
            '$801e SEI; clears stack page $0100-$01ff; SP=$ff',
            '$802c sets $01=$36; $8030 blanks display via $c531',
            '$8038 CLALL; $803b IOINIT; $803e RESTOR',
            '$8046-$8053 masks and acknowledges both CIA interrupt sources',
            '$8056 sets $9d=0',
            '$805a-$806f copies own music driver $4000-$42ff -> $0400-$06ff',
            '$8071-$8078 sets RAM NMI vector to $80b3 (RTI)',
            '$807b sets $01=$35; $807f calls music/raster IRQ setup $9706',
            '$9706 calls music init $2a00, IRQ=$974b, frame counter=$9b0e=0',
            '$8082 menu loop sets VIC bank/screen and enters ordinary menu routines',
        ],
        'evidence_limits': [
            'Static mappings alone do not prove absence of all delayed checks.',
            'A complete native boot/gameplay/save-load trace remains necessary.',
            'The RADWAR metadata describes an independent physical Ocean disk.',
            'TIMEX historical reports are not automatically applicable to this image.',
        ],
    }
    g64_path = root / 'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64'
    g64 = g64_path.read_bytes()
    track_tail = []
    for physical in range(36, 43):
        offset = struct.unpack_from('<I', g64, 12 + (physical - 1) * 8)[0]
        length = struct.unpack_from('<H', g64, offset)[0]
        raw = g64[offset + 2:offset + 2 + length]
        track_tail.append({'track': physical, 'bytes': length,
                           'sha256': digest(raw),
                           'byte_counts': {f'${k:02x}': v for k, v in sorted(Counter(raw).items())}})
    report['g64_sha256'] = digest(g64)
    report['tracks36_42'] = track_tail
    report['source_qualification'] = (
        'Not established as an intact protected RADWAR original: track36 has '
        '6249 $55 bytes and one $ff, identical to tracks37-42, whereas independent '
        'physical Ocean catalogue specifies a signature on track36. This does not '
        'prove a crack; a different retail master or incomplete preservation '
        'remains possible.')
    native_path = root / 'analysis/native/pal-handoff-01/entry-ram.bin'
    if native_path.exists():
        native = native_path.read_bytes()
        report['native_handoff_core_sha256'] = digest(native[0x0b00:0xcff0])
        report['native_handoff_core_exact_original_files'] = native[0x0b00:0xcff0] == bytes(core[0x0b00:0xcff0])
    (out / 'startup-map.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    run(args.root, args.out or args.root / 'analysis/protection')
