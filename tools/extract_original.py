#!/usr/bin/env python3
"""Decode standard CBM GCR sectors from an unchanged original G64.

Does not synthesize protection, patch code, or claim that D64 preserves GCR.
Every decoded header/data record is reported. Missing logical sectors are zeros
in the diagnostic D64 and are explicitly identified; allocated files require
checksum-valid sectors and are extracted by their DOS chains.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

GCR = {v: i for i, v in enumerate((0x0A, 0x0B, 0x12, 0x13, 0x0E, 0x0F, 0x16, 0x17,
                                 0x09, 0x19, 0x1A, 0x1B, 0x0D, 0x1D, 0x1E, 0x15))}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def sectors(track):
    return 21 if track <= 17 else 19 if track <= 24 else 18 if track <= 30 else 17

def xor(data):
    r = 0
    for b in data:
        r ^= b
    return r

def decode_at(bits, start, size):
    out = bytearray()
    for i in range(size):
        p = start + i * 10
        a = int(bits[p:p + 5], 2)
        b = int(bits[p + 5:p + 10], 2)
        if a not in GCR or b not in GCR:
            return None
        out.append(GCR[a] * 16 + GCR[b])
    return bytes(out)

def track_records(raw):
    # Duplicate for circular records spanning the last byte / track boundary.
    bs = ''.join(f'{x:08b}' for x in raw)
    bits = bs * 2
    n = len(bs)
    records = []
    run = 0
    for p in range(n * 2):
        if bits[p] == '1':
            run += 1
            continue
        if run >= 10 and p < n:
            marker = decode_at(bits, p, 1)
            if marker == b'\x08':
                data = decode_at(bits, p, 8)
                if data:
                    records.append({'kind': 'header', 'bit': p, 'raw': data.hex(),
                                    'sector': data[2], 'track': data[3],
                                    'disk_id_hex': data[4:6].hex(),
                                    'checksum_ok': xor(data[2:6]) == data[1]})
            elif marker == b'\x07':
                # Only marker + 256 payload + checksum are essential. Some
                # retail masters have a non-GCR pad in the second trailer
                # byte; requiring both pads would reject intact payloads.
                data = decode_at(bits, p, 258)
                if data:
                    trailer = decode_at(bits, p + 2580, 2)
                    records.append({'kind': 'data', 'bit': p, 'sha256': sha(data[1:257]),
                                    'checksum_ok': xor(data[1:257]) == data[257],
                                    'trailer_hex': None if trailer is None else trailer.hex(),
                                    'trailer_standard_gcr': trailer is not None,
                                    '_bytes': data[1:257]})
                else:
                    records.append({'kind': 'invalid_data_gcr', 'bit': p})
            else:
                records.append({'kind': 'other_sync_record', 'bit': p,
                                'marker': None if marker is None else marker.hex(),
                                'sync_bits': run})
        run = 0
    return records

def pet_name(data):
    return ''.join(chr(x) if 32 <= x <= 126 else f'{{{x:02x}}}' for x in data.rstrip(b'\xa0'))

def run(image, out):
    original = image.read_bytes()
    if original[:8] != b'GCR-1541':
        raise ValueError('Not G64')
    version, count, max_length = struct.unpack_from('<BBH', original, 8)
    offsets = struct.unpack_from('<' + 'I' * count, original, 12)
    speeds = struct.unpack_from('<' + 'I' * count, original, 12 + 4 * count)
    report = {'source': str(image.resolve()), 'source_bytes': len(original),
              'source_sha256': sha(original), 'g64_version': version,
              'halftrack_entries': count, 'maximum_track_size': max_length,
              'tracks': [], 'sector_conflicts': [], 'files': [], 'file_errors': []}
    logical = {}
    for i, offset in enumerate(offsets):
        if not offset:
            continue
        if offset + 2 > len(original):
            raise ValueError('Track offset out of bounds')
        length = struct.unpack_from('<H', original, offset)[0]
        raw = original[offset + 2: offset + 2 + length]
        if len(raw) != length:
            raise ValueError('Truncated G64 track')
        recs = track_records(raw)
        tr = {'physical_track': 1 + i / 2, 'bytes': length, 'sha256': sha(raw),
              'speed_entry': speeds[i], 'records': recs}
        report['tracks'].append(tr)
        # Only whole tracks become D64 logical sectors.
        if i % 2 == 0 and recs:
            t = 1 + i // 2
            for r, h in enumerate(recs):
                d = recs[(r + 1) % len(recs)]
                if (h['kind'] == 'header' and h['checksum_ok'] and h['track'] == t
                        and h['sector'] < sectors(t) and d['kind'] == 'data'
                        and d['checksum_ok']):
                    key = t, h['sector']
                    if key in logical and logical[key] != d['_bytes']:
                        report['sector_conflicts'].append({'track': t, 'sector': h['sector'],
                                                           'a_sha256': sha(logical[key]),
                                                           'b_sha256': d['sha256']})
                    else:
                        logical[key] = d['_bytes']
        for rec in recs:
            rec.pop('_bytes', None)

    d64 = bytearray()
    missing = []
    for t in range(1, 36):
        for s in range(sectors(t)):
            if (t, s) not in logical:
                missing.append([t, s])
            d64.extend(logical.get((t, s), bytes(256)))
    report['standard_35_track_valid_sectors'] = 683 - len(missing)
    report['standard_35_track_missing_sectors'] = missing
    report['diagnostic_d64_sha256'] = sha(d64)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'original-logical-diagnostic.d64').write_bytes(d64)
    extracted = out / 'extracted'
    extracted.mkdir(exist_ok=True)

    def write_report():
        (out / 'decode-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')

    report['complete_logical_d64'] = not missing and not report['sector_conflicts']
    report['dos_extraction_status'] = 'not_started'
    # Preserve low-level evidence even if DOS chains cannot be followed.
    write_report()

    def get(t, s):
        if t < 1 or t > 35 or s >= sectors(t):
            report['dos_extraction_status'] = f'Out of range chain {t}/{s}'
            write_report()
            raise ValueError(f'Out of range chain {t}/{s}')
        if (t, s) not in logical:
            report['dos_extraction_status'] = f'Missing or invalid checksum sector {t}/{s}'
            write_report()
            raise ValueError(f'Missing or invalid checksum sector {t}/{s}')
        return logical[t, s]

    bam = get(18, 0)
    report['disk_name'] = pet_name(bam[0x90:0xa0])
    report['disk_id_hex'] = bam[0xa2:0xa4].hex()
    directory = []
    visited = set()
    t, s = bam[0], bam[1]
    while t:
        if (t, s) in visited:
            raise ValueError('Directory loop')
        visited.add((t, s))
        block = get(t, s)
        directory.append([t, s])
        for slot in range(8):
            entry = block[slot * 32:slot * 32 + 32]
            if not entry[2]:
                continue
            info = {'index': len(report['files']), 'name': pet_name(entry[5:21]),
                    'name_hex': entry[5:21].hex(), 'file_type': entry[2],
                    'type': ['DEL','SEQ','PRG','USR','REL'][entry[2] & 7] if entry[2] & 7 < 5 else '?',
                    'start': [entry[3],entry[4]], 'directory_blocks': int.from_bytes(entry[30:32], 'little'),
                    'chain': []}
            payload = bytearray()
            ft, fs = entry[3], entry[4]
            seen = set()
            try:
                while ft:
                    if (ft, fs) in seen:
                        raise ValueError(f'File chain loop at {ft}/{fs}')
                    seen.add((ft, fs))
                    info['chain'].append([ft, fs])
                    sec = get(ft, fs)
                    if sec[0] == 0:
                        if not 1 <= sec[1] <= 255:
                            raise ValueError(f'Bad last-sector byte count {sec[1]}')
                        payload.extend(sec[2:sec[1] + 1])
                    else:
                        payload.extend(sec[2:])
                    ft, fs = sec[0], sec[1]
                clean = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in info['name'])
                filename = f"{info['index']:02d}-{clean}.{info['type'].lower()}"
                (extracted / filename).write_bytes(payload)
                info.update({'output': str((extracted / filename).resolve()), 'bytes': len(payload),
                             'sha256': sha(payload)})
                if info['type'] == 'PRG' and len(payload) >= 2:
                    a = int.from_bytes(payload[:2], 'little')
                    info.update({'load_address': f'${a:04x}', 'end_exclusive': f'${a+len(payload)-2:04x}'})
            except ValueError as exc:
                info['error'] = str(exc)
                report['file_errors'].append({'name':info['name'],'error':str(exc)})
            report['files'].append(info)
        t, s = block[0], block[1]
    report['directory_chain'] = directory
    report['dos_extraction_status'] = 'complete' if not report['file_errors'] else 'file_errors'
    write_report()
    print(json.dumps({k: v for k,v in report.items() if k != 'tracks'}, indent=2))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.image, args.out)
