"""Extract a fresh project archive and prove byte-identical PRG/D64 rebuilding."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
NAME='TieBreak-OurVersion-v02-onefile'
DIST=ROOT/'release/onefile-v02'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--folder',type=Path,required=True)
    a=p.parse_args();folder=a.folder.resolve()
    assert folder.is_relative_to(ROOT/'build')
    folder.mkdir(parents=True,exist_ok=False)
    archive=DIST/(NAME+'-project.zip');digest=sha(archive)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name in z.namelist():
            target=(folder/name).resolve();assert target.is_relative_to(folder)
        z.extractall(folder)
    project=folder/(NAME+'-project');receipts=[]
    for command in [[sys.executable,'tools/build_onefile.py'],[sys.executable,'tests/audit_onefile.py']]:
        r=subprocess.run(command,cwd=project,capture_output=True,text=True)
        receipts.append({'command':command,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
        assert r.returncode==0,r.stdout+r.stderr
    artifacts=[]
    for suffix in ['prg','d64']:
        original=DIST/(NAME+'.'+suffix);rebuilt=project/'build/onefile-v02'/original.name
        assert original.read_bytes()==rebuilt.read_bytes()
        artifacts.append({'filename':original.name,'sha256':sha(original),'byte_identical':True})
    assert sha(archive)==digest
    result={'passed':True,'project_archive_sha256':digest,'project_archive':str(archive.relative_to(ROOT)),
            'extracted_project':str(project.relative_to(ROOT)),'artifacts':artifacts,
            'independent_rebuilt_disk_audit_passed':True,'commands':receipts}
    (DIST/'rebuild-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='commands'},indent=2))
if __name__=='__main__':main()
