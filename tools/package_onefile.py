"""Package the qualified onefile successor without modifying v01 artifacts.

Only an explicit source whitelist and qualification-referenced JSON receipts
enter the rebuild archive. Archives have fixed 2026-10-26 member timestamps.
No packaging occurs until the exact current PRG and one-program D64 pass the
root qualification report and the independent DOS audit.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'build/onefile-v02'
DIST = ROOT/'release/onefile-v02'
NAME = 'TieBreak-OurVersion-v02-onefile'
BASE = ROOT/'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64'
BASE_SHA256 = '164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26'
STAMP = (2026, 10, 26, 0, 0, 0)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inside_root(path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT/path
    path = path.resolve()
    require(path.is_relative_to(ROOT), 'Package source escapes workspace: '+str(path))
    return path


def describe(path):
    path = Path(path)
    return {'path': path.relative_to(ROOT).as_posix(),
            'bytes': path.stat().st_size, 'sha256': sha(path)}


def zip_files(target, pairs):
    """Create and verify a deterministic archive; replace only this v02 target."""
    seen = set()
    target = Path(target)
    pending = target.with_suffix(target.suffix+'.tmp')
    with zipfile.ZipFile(pending, 'w', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        for path, name in sorted(pairs, key=lambda item: item[1]):
            path = inside_root(path)
            require(path.is_file(), 'Missing package source: '+str(path))
            name = name.replace('\\', '/')
            require(name not in seen and not name.startswith('/') and
                    '..' not in Path(name).parts and ':' not in name,
                    'Unsafe/duplicate ZIP member: '+name)
            seen.add(name)
            info = zipfile.ZipInfo(name, STAMP)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(),
                             compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(pending) as archive:
        require(archive.testzip() is None, 'Archive CRC verification failed: '+str(target))
        require(len(archive.namelist()) == len(seen), 'Archive member count changed')
    pending.replace(target)
    return {**describe(target), 'members': len(seen)}


def qualification_receipts(value):
    """Collect existing in-workspace JSON paths explicitly named in the report."""
    paths = set()
    if isinstance(value, dict):
        for child in value.values():
            paths.update(qualification_receipts(child))
    elif isinstance(value, list):
        for child in value:
            paths.update(qualification_receipts(child))
    elif isinstance(value, str) and value.lower().endswith('.json'):
        candidate = Path(value.replace('\\', '/'))
        # Descriptive strings and bare filenames are not inferred as evidence.
        if candidate.is_absolute() or candidate.parts[0] in ('analysis', 'build', 'research'):
            path = inside_root(candidate)
            require(path.is_file(), 'Qualification names missing evidence: '+str(path))
            paths.add(path)
    return paths


def check_inputs():
    qualification = BUILD/'qualification.json'
    require(qualification.is_file(), 'Onefile qualification.json is required before packaging')
    q = json.loads(qualification.read_text())
    require(q.get('passed') is True, 'Onefile qualification has not passed')
    manifest = json.loads((BUILD/'manifest.json').read_text())
    prg = BUILD/(NAME+'.prg')
    disk = BUILD/(NAME+'.d64')
    require(prg.is_file() and disk.is_file(), 'Current onefile PRG and D64 must exist')
    prg_hash, disk_hash = sha(prg), sha(disk)
    require(q.get('prg_sha256') == prg_hash == manifest['prg']['sha256'],
            'PRG differs from its qualification or build manifest')
    require(q.get('disk_sha256') == disk_hash == manifest['disk']['sha256'],
            'D64 differs from its qualification or build manifest')
    require(inside_root(manifest['prg']['path']) == prg.resolve(), 'Unexpected manifest PRG path')
    require(inside_root(manifest['disk']['path']) == disk.resolve(), 'Unexpected manifest D64 path')
    require(sha(BASE) == BASE_SHA256 == manifest['base_sha256'], 'Selected source G64 changed')
    original_report = json.loads((ROOT/'analysis/disk/pal-ocean/decode-report.json').read_text())
    require(len(original_report['files']) == 8, 'Unexpected original file manifest')
    for entry in original_report['files']:
        path = ROOT/'analysis/disk/pal-ocean/extracted'/Path(entry['output']).name
        require(path.is_file() and sha(path) == entry['sha256'],
                'Original extracted file changed: '+str(path))
    audit = json.loads((BUILD/'disk-audit.json').read_text())
    require(audit.get('passed') is True and audit.get('prg_sha256') == prg_hash and
            audit.get('one_program_only') is True and audit.get('byte_exact_extraction') is True,
            'Current independent onefile disk audit is required')
    # Re-read the actual disk with the independent DOS parser. An old audit
    # cannot conceal extra files or a current wrapper differing from the PRG.
    sys.path.insert(0, str(ROOT/'tests'))
    from audit_release_disk import read_d64
    parsed = read_d64(disk.read_bytes(), 'packaged onefile D64', True)
    require(len(parsed['files']) == 1, 'Onefile D64 must contain exactly one PRG')
    only = parsed['files'][0]
    require(only['name'] == 'TIE BREAK' and only['_payload'] == prg.read_bytes(),
            'D64 program must be the byte-exact qualified onefile')
    require(int.from_bytes(prg.read_bytes()[:2], 'little') == 0x0801,
            'Unexpected single-program load address')
    receipts = qualification_receipts(q)
    return q, manifest, prg, disk, receipts


def instructions_text():
    sys.path.insert(0, str(ROOT/'tools'))
    from onefile_docs import PAGES
    parts = ['TIE BREAK - OUR VERSION V02 ONEFILE',
             'Newly written playing guide, also available inside the program.', '']
    for title, body in PAGES:
        parts.extend([title, '', *body, '', ''])
    parts.extend(['Guide sources and manual provenance: research/manual/README.md in the project archive.',
                  'The program includes this guide, the original title/music and the resident game.',
                  'Only user-requested ranking/tournament persistence needs writable storage.', ''])
    return '\n'.join(parts)


def copy_runtime(prg, disk):
    DIST.mkdir(parents=True, exist_ok=True)
    sources = [(prg, prg.name), (disk, disk.name),
               (ROOT/'src/onefile/README.md', 'README.md'),
               (BUILD/'qualification.json', 'qualification.json')]
    pairs = []
    for source, name in sources:
        require(source.is_file(), 'Missing runtime source: '+str(source))
        target = DIST/name
        shutil.copyfile(source, target)
        pairs.append((target, name))
    instruction_file = DIST/'INSTRUCTIONS.txt'
    instruction_file.write_text(instructions_text(), encoding='utf-8')
    pairs.append((instruction_file, instruction_file.name))
    old_licenses = ROOT/'build/release-v01/licenses'
    require((old_licenses/'manifest.json').is_file(), 'Original third-party notices are missing')
    license_paths = []
    for source in sorted(old_licenses.rglob('*')):
        if source.is_file():
            relative = source.relative_to(old_licenses)
            target = DIST/'licenses'/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            license_paths.append(target)
            pairs.append((target, 'licenses/'+relative.as_posix()))
    # The full marked source includes the decoder's copyright, every license
    # condition and disclaimer, plus explicit adaptation/ABI documentation.
    decoder_notice = DIST/'licenses/Dali-memory-decoder-source.inc'
    shutil.copyfile(ROOT/'src/onefile/dali_memory.inc', decoder_notice)
    license_paths.append(decoder_notice)
    pairs.append((decoder_notice, 'licenses/'+decoder_notice.name))
    license_manifest = DIST/'licenses/onefile-license-manifest.json'
    license_manifest.write_text(json.dumps({
        'date': '2026-10-26', 'scope': 'Unchanged v01 tool notices plus the v02 memory decoder',
        'upstream_notices_preserved': True,
        'legacy_manifest_sha256': sha(old_licenses/'manifest.json'),
        'notices': [{'file': p.relative_to(DIST/'licenses').as_posix(),
                     'bytes': p.stat().st_size, 'sha256': sha(p)} for p in license_paths],
    }, indent=2)+'\n')
    license_paths.append(license_manifest)
    pairs.append((license_manifest, 'licenses/'+license_manifest.name))
    return pairs, license_paths


def project_sources(q, receipt_paths, license_paths):
    fixed = [
        'README.md', 'SOURCE_STATUS.json', 'research/BASE_SELECTION_20261025.md',
        'research/manual/README.md',
        'tools/build_onefile.py', 'tools/build_release.py', 'tools/build_loader.py',
        'tools/package_onefile.py',
        'tests/audit_release_disk.py', 'tests/hidden_vice.py',
        'tests/vice_binary.py', 'tests/capture_entry.py',
        'src/release/release.s', 'src/release/trainer_hooks.inc',
        'src/loader/loaderconfig.inc', 'src/loader/README.md',
        'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64',
        'analysis/disk/pal-ocean/decode-report.json',
        'analysis/disk/pal-ocean/original-logical-diagnostic.d64',
        'analysis/disk/pal-ocean/independent-extraction-check.json',
        'analysis/disk/pal-ocean/STATIC_ANALYSIS.md',
        'analysis/disk/pal-ocean/pal-core-memory.bin',
        'analysis/gameplay/patches.json', 'analysis/gameplay/FINDINGS.md',
        'analysis/gameplay/trainer-tests.json',
        'analysis/gameplay/verify_trainers.py', 'analysis/gameplay/verify_trainers_native.py',
        'analysis/native/pal-handoff-01/entry-ram.bin',
        'tools/vendor/krill-v194/loader-v194.zip',
        'tools/vendor/cc65-snapshot-20261024/upstream/bin/ca65.exe',
        'tools/vendor/cc65-snapshot-20261024/upstream/bin/ld65.exe',
        'build/loader/dali-krill-v194.exe', 'build/loader/manifest.json',
        'build/loader/install-c64.prg', 'build/loader/loader-c64.prg',
        'build/loader/loadersymbols.inc', 'build/loader/QUALIFICATION.md',
        'build/onefile-v02/manifest.json', 'build/onefile-v02/qualification.json',
        'build/onefile-v02/disk-audit.json',
        'release/TieBreak-OurVersion-v01.d64',
    ]
    # These are our exact v01 payload fixtures, used by the memory-decoder unit
    # tests. They contain no third-party scene game or trainer implementation.
    fixed += [f'build/release-v01/{name}.{suffix}'
              for name in ('gamep', 'gamen', 'titlep', 'titlen')
              for suffix in ('prg', 'dali')]
    paths = {ROOT/name for name in fixed}
    paths.update(receipt_paths)
    paths.update((ROOT/'tools').glob('onefile*.py'))
    paths.update((ROOT/'tests').glob('*onefile*.py'))
    optional = ['tools/qualify_onefile_report.py', 'analysis/onefile-save/FINDINGS.md',
                'analysis/onefile-save/routine-tests.json', 'build/onefile-handoff/result.json',
                'build/onefile-decoder/test-result.json',
                'analysis/onefile/docs-reader-standalone/result.json']
    paths.update(ROOT/name for name in optional if (ROOT/name).is_file())
    for folder in ['src/onefile', 'analysis/disk/pal-ocean/extracted',
                   'tools/vendor/krill-v194/upstream', 'build/release-v01/licenses']:
        paths.update(p for p in (ROOT/folder).rglob('*') if p.is_file())
    # Include the source/current generated manifest material without transient
    # object files, private save fixtures, screenshots or emulator snapshots.
    paths.update(BUILD/name for name in [
        'docs_pages.json', 'engine-symbols.json', 'final-symbols.json',
        'runtime-symbols.json', 'save-hooks.json', 'startup-symbols.json'])
    require(len(list((ROOT/'analysis/disk/pal-ocean/extracted').glob('*.prg'))) == 8,
            'All eight unchanged extracted original files are required')
    require(all(p.is_file() for p in paths),
            'Missing project sources: '+', '.join(str(p) for p in paths if not p.is_file()))
    for p in paths:
        inside_root(p)
        require(not any(part.lower() in ('references', 'scenebase', 'pal_scenebase',
                                        'scenebase-sb169138') for part in p.parts),
                'Scene reference payloads may not enter the project archive: '+str(p))
    prefix = NAME+'-project/'
    pairs = [(p, prefix+p.relative_to(ROOT).as_posix()) for p in paths]
    # Include exactly the newly added notices as well as the unchanged legacy
    # notices. Their project path is stable even in an extracted rebuild.
    pairs.extend((p, prefix+'build/onefile-v02/licenses/'+
                  p.relative_to(DIST/'licenses').as_posix()) for p in license_paths)
    return pairs


def main():
    q, manifest, prg, disk, receipts = check_inputs()
    runtime_pairs, licenses = copy_runtime(prg, disk)
    runtime = zip_files(DIST/(NAME+'.zip'), runtime_pairs)
    project_pairs = project_sources(q, receipts, licenses)
    project = zip_files(DIST/(NAME+'-project.zip'), project_pairs)
    # The project/run ZIP hashes live outside the ZIPs to avoid circular hashes.
    result = {'version': 'v02-onefile', 'date': '2026-10-26',
              'qualification_passed': True,
              'prg': describe(DIST/prg.name), 'disk': describe(DIST/disk.name),
              'qualification': describe(DIST/'qualification.json'),
              'release_archive': runtime, 'project_archive': project,
              'runtime_contents': [describe(p) for p, _ in runtime_pairs],
              'source_base_sha256': BASE_SHA256,
              'scene_reference_payloads_included': False,
              'original_manual_scans_included': False,
              'source_manual_provenance_included': True,
              'fixed_zip_member_timestamp': list(STAMP)}
    package_manifest = DIST/'package-manifest.json'
    package_manifest.write_text(json.dumps(result, indent=2)+'\n')
    sum_paths = [p for p, _ in runtime_pairs]+[DIST/(NAME+'.zip'),
                  DIST/(NAME+'-project.zip'), package_manifest]
    (DIST/'SHA256SUMS.txt').write_text(''.join(
        sha(p)+'  '+p.relative_to(DIST).as_posix()+'\n'
        for p in sorted(sum_paths, key=lambda item: item.relative_to(DIST).as_posix())))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
