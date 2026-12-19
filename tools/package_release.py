"""Create local release and rebuild archives from an explicitly whitelisted tree."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/release-v01'
DIST=ROOT/'release'
NAME='TieBreak-OurVersion-v01'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def zip_files(target,pairs):
    seen=set()
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path,name in sorted(pairs,key=lambda x:x[1]):
            assert name not in seen and not name.startswith('/') and '..' not in Path(name).parts
            seen.add(name);i=zipfile.ZipInfo(name,(2026,10,25,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,path.read_bytes())
    with zipfile.ZipFile(target) as z:assert z.testzip() is None
    return {'path':str(target.relative_to(ROOT)),'bytes':target.stat().st_size,'sha256':sha(target),'members':len(seen)}

def main():
    q=json.loads((BUILD/'qualification.json').read_text());assert q['passed']
    disk=BUILD/(NAME+'.d64');assert sha(disk)==q['disk_sha256']
    DIST.mkdir(exist_ok=True)
    for path in [disk,BUILD/'README.md',BUILD/'qualification.json']:
        shutil.copyfile(path,DIST/path.name)
    run_pairs=[(DIST/disk.name,disk.name),(DIST/'README.md','README.md'),(DIST/'qualification.json','qualification.json')]
    run_pairs += [(p,'licenses/'+p.relative_to(BUILD/'licenses').as_posix()) for p in (BUILD/'licenses').rglob('*') if p.is_file()]
    runtime=zip_files(DIST/(NAME+'.zip'),run_pairs)
    fixed=[
        'tools/build_release.py','tools/build_loader.py','tools/package_release.py','tools/qualify_release_report.py',
        'tests/audit_release_disk.py','tests/qualify_release.py','tests/hidden_vice.py','tests/vice_binary.py','tests/capture_entry.py',
        'src/loader/loaderconfig.inc','src/loader/README.md','src/release/release.s','src/release/trainer_hooks.inc',
        'README.md','SOURCE_STATUS.json','research/BASE_SELECTION_20261025.md',
        'original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64',
        'analysis/disk/pal-ocean/decode-report.json','analysis/disk/pal-ocean/original-logical-diagnostic.d64',
        'analysis/gameplay/patches.json','analysis/gameplay/trainer-tests.json','analysis/gameplay/FINDINGS.md',
        'analysis/gameplay/verify_trainers.py','analysis/gameplay/verify_trainers_native.py',
        'analysis/native/pal-handoff-01/entry-ram.bin',
        'analysis/native/our-v01-qualified-pal9save/entry-ram.bin',
        'analysis/gameplay/native-auto-doubles-01/result.json',
        'analysis/gameplay/native-auto-doubles-progress-01/result.json',
        'analysis/gameplay/native-routines-01/result.json',
        'research/fixes-trainers-20261025/FINDINGS.md','research/fixes-trainers-20261025/historical-trainer-labels.json',
        'tools/vendor/krill-v194/loader-v194.zip',
        'tools/vendor/cc65-snapshot-20261024/upstream/bin/ca65.exe',
        'tools/vendor/cc65-snapshot-20261024/upstream/bin/ld65.exe',
        'build/loader/install-c64.prg','build/loader/loader-c64.prg','build/loader/loadersymbols.inc',
        'build/loader/manifest.json','build/loader/dali-krill-v194.exe','build/loader/QUALIFICATION.md',
        'build/loader/probe-native/result.json',
        'build/release-v01/README.md','build/release-v01/manifest.json','build/release-v01/qualification.json',
        'build/release-v01/disk-audit.json',
    ]
    folders=['analysis/disk/pal-ocean/extracted','tools/vendor/krill-v194/upstream','build/release-v01/licenses',
             'build/release-v01/extracted-original-files']
    paths={ROOT/x for x in fixed}
    paths.update(ROOT/case['receipt'] for case in q['native_release_cases'])
    for folder in folders:paths.update(p for p in (ROOT/folder).rglob('*') if p.is_file())
    for p in paths:assert p.is_file(),p
    assert not any('references' in p.parts or 'scenebase' in p.parts for p in paths)
    pairs=[(p,NAME+'-project/'+p.relative_to(ROOT).as_posix()) for p in paths]
    project=zip_files(DIST/(NAME+'-project.zip'),pairs)
    out={'disk':{'path':str((DIST/disk.name).relative_to(ROOT)),'sha256':sha(DIST/disk.name),'bytes':disk.stat().st_size},
         'release_archive':runtime,'project_archive':project,'scene_reference_payloads_included':False}
    (DIST/'package-manifest.json').write_text(json.dumps(out,indent=2)+'\n')
    names=[disk.name,NAME+'.zip',NAME+'-project.zip']
    (DIST/'SHA256SUMS.txt').write_text(''.join(sha(DIST/n)+'  '+n+'\n' for n in names))
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
