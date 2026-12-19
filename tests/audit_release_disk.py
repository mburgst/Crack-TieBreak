"""Independently audit the normal DOS release disk and retained original files.

No builder/extractor imports; only reads source images and release inputs.
Writes this audit's JSON and independently extracted payloads. Structural
copyability is checked here; native boot and protection provenance are separate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64'
BASE_SHA256 = '164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26'
HASH_ALGORITHM_SHA256 = 'af3a29ff234d42c401c8be4d6f77ce81e1a3b7fc969b5807f0559d0c69930588'
HASH_SOURCE = ROOT / 'tools/vendor/krill-v194/upstream/loader/tools/cc1541/cc1541.c'
LOADER_CONFIG = ROOT / 'src/loader/loaderconfig.inc'
SECTOR_COUNTS = (0,) + (21,) * 17 + (19,) * 7 + (18,) * 6 + (17,) * 5
DISK_BYTES = 683 * 256
EXPECTED_NAMES = {'TIE BREAK', 'GAMEP', 'GAMEN', 'TITLEP', 'TITLEN', 'A', 'W', 'B', 'C'}


class AuditFailure(Exception):
    pass


def require(condition, description):
    if not condition:
        raise AuditFailure(description)


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def within_root(path):
    p = Path(path)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    require(p.is_relative_to(ROOT), 'Manifest path outside workspace: ' + str(p))
    return p


def filename_hash(raw_name, maximum=16):
    """Literal integer/carry semantics of upstream cc1541.c:364-387.

    max_hash_length is 16 by default at line 268. Filenames are hashed as
    directory PETSCII bytes, backwards, after trimming trailing $a0 padding.
    Assignment to each unsigned char in C truncates the sum to eight bits.
    """
    pos = min(maximum, len(raw_name.split(b'\0', 1)[0]))
    while pos > 0 and raw_name[pos - 1] == 0xa0:
        pos -= 1
    low = high = pos
    carry = 1
    for i in range(pos - 1, -1, -1):
        total = low + raw_name[i] + carry
        carry = int(total >= 256)
        low = total & 255
        total = low + high + carry
        carry = int(total >= 256)
        high = total & 255
    return (high << 8) | low


def read_d64(data, description, strict_bam):
    require(len(data) == DISK_BYTES, description + ': must be exactly 174848 bytes / 35 tracks, no error tail')
    owners = {(18, 0): 'BAM'}

    def sector(track, number):
        require(1 <= track <= 35, description + ': track out of range: ' + str(track))
        require(0 <= number < SECTOR_COUNTS[track], description + ': sector out of range: ' + str((track, number)))
        index = sum(SECTOR_COUNTS[:track]) + number
        return data[index * 256:(index + 1) * 256]

    def claim(key, owner):
        require(key not in owners, description + ': sector overlap/loop at ' + str(key) + ' for ' + owner + ', already ' + owners.get(key, ''))
        owners[key] = owner

    bam = sector(18, 0)
    require(bam[:3] == bytes([18, 1, 0x41]), description + ': BAM must point to 18/1 and use DOS version A')
    if strict_bam:
        require(bam[0xa5:0xa7] == b'2A', description + ': expected normal DOS 2A format')
    files = []
    directory_chain = []
    track, number = bam[0], bam[1]
    while track:
        require(track == 18, description + ': directory must remain on track 18')
        claim((track, number), 'directory')
        directory_chain.append([track, number])
        block = sector(track, number)
        for slot in range(8):
            at = 32 * slot
            kind = block[at + 2]
            if kind == 0:
                continue
            require(kind == 0x82, description + ': expected closed PRG, found type ' + hex(kind))
            raw_name = block[at + 5:at + 21]
            trimmed = raw_name.rstrip(b'\xa0')
            require(trimmed and b'\xa0' not in trimmed, description + ': empty or internally padded name')
            require(all(32 <= x <= 126 for x in trimmed), description + ': non-ASCII PETSCII name unsupported in this release')
            name = trimmed.decode('ascii')
            require(name not in {x['name'] for x in files}, description + ': duplicate filename ' + name)
            ft, fs = block[at + 3:at + 5]
            require(ft != 0, description + ': nonempty PRG has no first sector: ' + name)
            chain, payload = [], bytearray()
            terminal = None
            while ft:
                claim((ft, fs), 'file ' + name)
                chain.append([ft, fs])
                file_sector = sector(ft, fs)
                nt, ns = file_sector[:2]
                if nt:
                    payload.extend(file_sector[2:])
                else:
                    require(1 <= ns <= 255, description + ': invalid final-sector count for ' + name)
                    # For n used payload bytes, the last link is 00,(n+1).
                    payload.extend(file_sector[2:ns + 1])
                    terminal = [nt, ns]
                ft, fs = nt, ns
            directory_blocks = int.from_bytes(block[at + 30:at + 32], 'little')
            require(directory_blocks == len(chain), description + ': false directory block count for ' + name)
            require(len(chain) == max(1, (len(payload) + 253) // 254), description + ': noncanonical chain size for ' + name)
            files.append({'name': name, 'name_petscii_hex': raw_name.hex(), 'type_hex': hex(kind),
                          'directory_position': [track, number, slot], 'directory_blocks': directory_blocks,
                          'chain': chain, 'last_link': terminal, 'final_payload_bytes': terminal[1] - 1,
                          'bytes': len(payload), 'sha256': sha(payload), '_payload': bytes(payload)})
        track, number = block[:2]
        if track == 0:
            require(number == 255, description + ': last directory link must be 00 FF')
    require(files, description + ': empty directory')
    bam_rows = []
    allocated, free = set(), set()
    for t in range(1, 36):
        pos = 4 * t
        bitmap = int.from_bytes(bam[pos + 1:pos + 4], 'little')
        valid_mask = (1 << SECTOR_COUNTS[t]) - 1
        bits = bitmap & valid_mask
        free_count = bin(bits).count('1')
        if strict_bam:
            require(bitmap & ~valid_mask == 0, description + ': free bits beyond track geometry on ' + str(t))
            require(bam[pos] == free_count, description + ': BAM count differs from bitmap on track ' + str(t))
        for s in range(SECTOR_COUNTS[t]):
            (free if bits & (1 << s) else allocated).add((t, s))
        bam_rows.append({'track': t, 'sectors': SECTOR_COUNTS[t], 'stored_free': bam[pos],
                         'bitmap_free': free_count, 'bitmap_hex': bam[pos + 1:pos + 4].hex()})
    if strict_bam:
        require(not (set(owners) & free), description + ': live directory/data/BAM sector marked free')
        require(allocated == set(owners), description + ': allocated but unreachable sectors: ' + str(sorted(allocated - set(owners))))
    return {'bytes': len(data), 'sha256': sha(data), 'tracks': 35, 'sectors': 683,
            'disk_name': bam[0x90:0xa0].rstrip(b'\xa0').decode('ascii'),
            'disk_id_hex': bam[0xa2:0xa4].hex(), 'dos_type_hex': bam[0xa5:0xa7].hex(),
            'directory_chain': directory_chain, 'directory_final_link': [track, number],
            'data_blocks': sum(len(x['chain']) for x in files),
            'allocated_blocks_including_directory_and_bam': len(allocated),
            'free_blocks_including_directory_track': len(free),
            'free_blocks_directory_listing_excludes_track18': sum(t != 18 for t, s in free),
            'orphan_allocations': [list(x) for x in sorted(allocated - set(owners))],
            'bam_checked': strict_bam, 'bam': bam_rows, 'files': files}


def export_files(disk, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for i, item in enumerate(disk['files']):
        clean = re.sub(r'[^A-Za-z0-9._-]', '_', item['name'])
        target = destination / ('%02d-%s.prg' % (i, clean))
        target.write_bytes(item.pop('_payload'))
        item['independent_extraction'] = str(target.relative_to(ROOT))


def structural_negative_checks(data, disk):
    """Corrupt only bytearray copies to show the structural gates reject damage."""
    def offset(t, s):
        return 256 * (sum(SECTOR_COUNTS[:t]) + s)
    first, second = disk['files'][:2]
    dt, ds, slot = first['directory_position']
    first_dir = offset(dt, ds) + slot * 32
    dt, ds, slot = second['directory_position']
    second_dir = offset(dt, ds) + slot * 32
    final_dir = offset(*disk['directory_chain'][-1])
    final_data = offset(*first['chain'][-1])
    cases = [
        ('BAM free count mismatch', [(offset(18, 0) + 4, data[offset(18, 0) + 4] ^ 1)]),
        ('False directory block count', [(first_dir + 30, data[first_dir + 30] ^ 1)]),
        ('Invalid file end byte count', [(final_data + 1, 0)]),
        ('Directory terminator is not 00 FF', [(final_dir + 1, 254)]),
        ('Two files share a sector chain', [(second_dir + 3, first['chain'][0][0]), (second_dir + 4, first['chain'][0][1])]),
        ('File track outside 35-track geometry', [(first_dir + 3, 36)]),
    ]
    results = []
    for label, edits in cases:
        changed = bytearray(data)
        for address, value in edits:
            changed[address] = value
        try:
            read_d64(bytes(changed), label, True)
        except AuditFailure as error:
            results.append({'case': label, 'rejected': True, 'reason': str(error)})
        else:
            raise AuditFailure('Auditor failed its in-memory negative check: ' + label)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=ROOT / 'build/release-v01/manifest.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/release-v01/disk-audit.json')
    parser.add_argument('--extracted', type=Path, default=ROOT / 'analysis/release-disk')
    args = parser.parse_args()
    report = {'audit': 'Independent CBM DOS release disk audit', 'status': 'failed',
              'scope': 'Structural DOS copyability and byte identity; not boot, physical hardware, or intact RADWAR removal certification',
              'original_images_modified': False}
    tracked = {}

    def read(path):
        path = within_root(path)
        value = path.read_bytes()
        tracked[path] = sha(value)
        return value

    try:
        manifest = json.loads(read(args.manifest))
        report['manifest'] = str(args.manifest.resolve().relative_to(ROOT))
        report['manifest_sha256'] = tracked[args.manifest.resolve()]
        disk_path = within_root(manifest['disk']['path'])
        disk_raw = read(disk_path)
        require(len(disk_raw) == manifest['disk']['bytes'], 'Release size differs from manifest')
        require(sha(disk_raw) == manifest['disk']['sha256'], 'Release SHA256 differs from manifest')
        disk = read_d64(disk_raw, 'release', True)
        require({x['name'] for x in disk['files']} == EXPECTED_NAMES, 'Release must have exactly the nine planned DOS filenames')
        expected = {x['name']: x for x in manifest['files']}
        require(len(expected) == len(manifest['files']) == 9, 'Manifest must have nine unique entries')
        require(set(expected) == EXPECTED_NAMES, 'Manifest filename set differs from release plan')
        for item in disk['files']:
            entry = expected[item['name']]
            source = read(entry['source'])
            require((item['bytes'], item['sha256']) == (entry['bytes'], entry['sha256']), 'Disk payload differs from manifest: ' + item['name'])
            require(item['_payload'] == source, 'Disk payload differs from actual build source: ' + item['name'])
            item['matches_manifest_and_source'] = True

        original_source = read(BASE)
        require(sha(original_source) == BASE_SHA256, 'Pinned unchanged PAL G64 source hash differs')
        require(within_root(manifest['base']) == BASE.resolve(), 'Manifest uses a different base path')
        require(manifest['base_sha256'] == BASE_SHA256, 'Manifest base hash differs from independently pinned source')
        original_report_path = ROOT / 'analysis/disk/pal-ocean/decode-report.json'
        original_report = json.loads(read(original_report_path))
        require(original_report['source_sha256'] == BASE_SHA256, 'Original GCR decode receipt is bound to a different image')
        original_logical = read(ROOT / 'analysis/disk/pal-ocean/original-logical-diagnostic.d64')
        require(sha(original_logical) == original_report['diagnostic_d64_sha256'], 'Original logical D64 differs from GCR decode receipt')
        original = read_d64(original_logical, 'original logical sectors', False)
        require(len(original['files']) == len(original_report['files']) == 8, 'Expected all eight original files')
        preserved = []
        for actual, receipt in zip(original['files'], original_report['files']):
            require(actual['name'] == receipt['name'], 'Original directory order/name mismatch')
            require((actual['bytes'], actual['sha256']) == (receipt['bytes'], receipt['sha256']), 'Independent original chain extraction differs: ' + actual['name'])
            # Decode receipts retain acquisition-machine absolute provenance.
            # Resolve their basenames beneath this checkout for portable copies.
            original_basename = Path(str(receipt['output']).replace('\\', '/')).name
            old_extraction = read(ROOT / 'analysis/disk/pal-ocean/extracted' / original_basename)
            copy = read(args.manifest.parent / 'extracted-original-files' / original_basename)
            require(actual['_payload'] == old_extraction == copy, 'Original file extraction/preserved copy changed: ' + actual['name'])
            if actual['name'] in {'A', 'W', 'B', 'C'}:
                release_item = next(x for x in disk['files'] if x['name'] == actual['name'])
                require(release_item['_payload'] == actual['_payload'], 'Release default save differs from original: ' + actual['name'])
            preserved.append({'name': actual['name'], 'bytes': actual['bytes'], 'sha256': actual['sha256'],
                              'independent_chain_matches_gcr_receipt': True, 'retained_original_and_release_copy_unchanged': True})
        report['source'] = {'path': str(BASE.relative_to(ROOT)), 'bytes': len(original_source), 'sha256': sha(original_source),
                            'pinned_hash_matches': True, 'gcr_decode_receipt_sha256': tracked[original_report_path],
                            'all_eight_original_files_preserved': True, 'files': preserved}

        c_source = read(HASH_SOURCE).decode('utf-8')
        config = read(LOADER_CONFIG).decode('utf-8')
        maximum_match = re.search(r'^\s*\.define\s+FILENAME_MAXLENGTH\s+(\d+)\s*$', config, re.M)
        require(maximum_match is not None and int(maximum_match[1]) == 16, 'Audit expects the active 16-byte Krill filename setting')
        function_start = c_source.index('/* Calculates a hash from a filename to be used by Krill\'s loader */')
        function_end = c_source.index('\n}', function_start) + 2
        algorithm = c_source[function_start:function_end]
        require(sha(algorithm.encode()) == HASH_ALGORITHM_SHA256, 'Upstream filenamehash changed; re-read before trusting the Python transcription')
        require(re.search(r"^#define\s+FILENAMEEMPTYCHAR\s+\(' ' \| 0x80\)", c_source, re.M), 'Upstream filename padding constant changed')
        require(all(token in algorithm for token in ['max_hash_length', 'FILENAMEEMPTYCHAR', 'int carry = 1;',
                    'sum = hashlo + filename[i] + carry;', 'sum += hashhi + carry;', '(hashhi << 8) | hashlo']), 'Upstream hash algorithm changed; inspect before trusting the port')
        hash_groups = {}
        for item in disk['files']:
            value = filename_hash(bytes.fromhex(item['name_petscii_hex']), 16)
            item['krill_filename_hash_hex'] = '%04x' % value
            hash_groups.setdefault(value, []).append(item['name'])
        collisions = [{'hash_hex': '%04x' % key, 'names': names} for key, names in hash_groups.items() if len(names) > 1]
        require(not collisions, 'Krill filename hash collisions: ' + str(collisions))
        start_line = c_source[:function_start].count('\n') + 1
        report['krill_filename_hashes'] = {'source': str(HASH_SOURCE.relative_to(ROOT)), 'source_sha256': tracked[HASH_SOURCE],
            'algorithm_lines': [start_line, start_line + algorithm.count('\n')], 'algorithm_text_sha256': sha(algorithm.encode()),
            'source_collision_checker_lines': [1320, 1389], 'active_filename_maxlength': 16,
            'hashing_raw_directory_petscii': True, 'collisions': collisions,
            'files': [{'name': x['name'], 'hash_hex': x['krill_filename_hash_hex']} for x in disk['files']]}
        report['in_memory_corruption_checks'] = structural_negative_checks(disk_raw, disk)
        export_files(disk, args.extracted / 'release')
        export_files(original, args.extracted / 'original')
        report['release'] = disk
        report['original_independent_extraction'] = {'directory_chain': original['directory_chain'],
                                                    'files': original['files']}
        # Detect concurrent rebuilds or accidental input modifications.
        unchanged = all(sha(path.read_bytes()) == digest for path, digest in tracked.items())
        require(unchanged, 'An input changed during audit; rerun after the build finishes')
        report['all_read_inputs_unchanged_during_audit'] = True
        report['status'] = 'pass'
    except (AuditFailure, OSError, ValueError, KeyError) as error:
        report['error'] = str(error)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': report['status'], 'output': str(args.output),
                      'error': report.get('error'), 'release_files': len(report.get('release', {}).get('files', []))}, indent=2))
    return 0 if report['status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
