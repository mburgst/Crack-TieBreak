#!/usr/bin/env python3
"""Read-only MNIB sample inspection and explicitly diagnostic G64/DOS extraction.

The 8192-byte raw samples are preserved verbatim. The diagnostic G64 stores
those entire samples without estimating a revolution, aligning tracks,
repairing bad GCR, or reconstructing protection. It is not a qualified native
playback conversion. NIB addressing follows OpenCBM nibtools fileio.c read_nib.
"""
import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

from extract_original import run as decode_g64, sha


def inspect(image, out):
    original = image.read_bytes()
    if len(original) < 256 or original[:13] != b'MNIB-1541-RAW':
        raise ValueError('Not an MNIB raw image')
    out.mkdir(parents=True, exist_ok=True)
    samples = out / 'raw-samples'
    samples.mkdir(exist_ok=True)
    (samples / 'header.bin').write_bytes(original[:256])
    report = {
        'source': str(image.resolve()), 'source_bytes': len(original),
        'source_sha1': hashlib.sha1(original).hexdigest(),
        'source_sha256': sha(original), 'nib_version': original[13],
        'header_sha256': sha(original[:256]), 'tracks': [],
        'conversion_scope': 'Verbatim 8192-byte samples; no revolution inference, '
                            'alignment, repair, protection reconstruction or patches',
        'native_playback_qualified': False,
    }
    slots = {}
    terminated = False
    for index in range(120):
        halftrack, density = original[16 + index * 2:18 + index * 2]
        if not halftrack:
            terminated = True
            break
        if not 2 <= halftrack <= 85 or halftrack in slots:
            raise ValueError('Invalid or duplicate halftrack entry')
        start = 256 + index * 8192
        raw = original[start:start + 8192]
        if len(raw) != 8192:
            raise ValueError('Truncated NIB sample')
        name = f'track-{halftrack / 2:04.1f}.bin'
        (samples / name).write_bytes(raw)
        slots[halftrack] = (raw, density)
        report['tracks'].append({
            'physical_track': halftrack / 2, 'table_index': index,
            'density_flags': density, 'speed_zone': density & 3,
            'no_cycle_flag': bool(density & 0x20),
            'no_sync_flag': bool(density & 0x40),
            'all_ff_track_flag': bool(density & 0x80),
            'offset': start, 'bytes': len(raw), 'sha256': sha(raw),
            'byte_histogram': {f'{k:02x}': v for k, v in sorted(Counter(raw).items())},
            'raw_output': str((samples / name).resolve()),
        })
    if not terminated or len(original) != 256 + len(slots) * 8192:
        raise ValueError('Unexpected NIB table termination or trailing data')
    count = max(84, max(slots) - 1)
    header_size = 12 + count * 8
    payload = bytearray()
    offsets, speeds = [0] * count, [0] * count
    for halftrack, (raw, density) in slots.items():
        index = halftrack - 2
        offsets[index] = header_size + len(payload)
        speeds[index] = density & 3
        payload.extend(struct.pack('<H', len(raw)))
        payload.extend(raw)
    g64 = (b'GCR-1541' + struct.pack('<BBH', 0, count, 8192)
           + struct.pack('<' + 'I' * count, *offsets)
           + struct.pack('<' + 'I' * count, *speeds) + payload)
    converted = out / 'raw-samples-diagnostic.g64'
    converted.write_bytes(g64)
    report['diagnostic_g64'] = str(converted.resolve())
    report['diagnostic_g64_sha256'] = sha(g64)
    (out / 'nib-sample-report.json').write_text(json.dumps(report, indent=2) + '\n')
    decode_g64(converted, out)
    if image.read_bytes() != original:
        raise ValueError('Original input changed during inspection')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    inspect(args.image, args.out)
