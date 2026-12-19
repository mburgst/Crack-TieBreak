"""Assemble bounded onefile save-load hooks and apply exact original patches.

No scene implementation is used. Helpers are separately linked into the two
original LOAD blocks and $09c0 runtime RAM. Source assertions bound every block.
"""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/onefile-v02'
CC65=ROOT/'tools/vendor/cc65-snapshot-20261024/upstream/bin'
AREAS=[('SAVECOMMON',0x09c0,0x130,'save-common.bin'),
       ('RANKLOAD',0x8557,0x46,'save-rank-load.bin'),
       ('TOURLOAD',0x8c6c,0x4c,'save-tour-load.bin'),
       ('DOSSTATUS',0x08a8,0x58,'save-dos-status.bin')]

def build(out=OUT):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    driver=out/'save-driver.s'
    driver.write_text('.setcpu "6502"\n.include "src/onefile/save_hooks.inc"\n')
    cfg=out/'save-driver.cfg'
    cfg.write_text('MEMORY {\n'+''.join(
        f' M{i}: start=${start:04x},size=${size:04x},file="{name}";\n'
        for i,(segment,start,size,name) in enumerate(AREAS))+'}\nSEGMENTS {\n'+''.join(
        f' {segment}: load=M{i},type=rw;\n'
        for i,(segment,start,size,name) in enumerate(AREAS))+'}\n')
    obj=out/'save-driver.o';labels=out/'save-driver.lbl'
    for cmd in [[CC65/'ca65.exe','-g','-I',ROOT,'-o',obj,driver],
                [CC65/'ld65.exe','-C',cfg,'-Ln',labels,obj]]:
        p=subprocess.run([str(x) for x in cmd],cwd=out,capture_output=True,text=True)
        if p.returncode:raise RuntimeError(p.stdout+p.stderr)
    symbols={m[2]:int(m[1],16) for m in re.finditer(r'^al ([0-9a-fA-F]+) \.([^\r\n]+)',labels.read_text(),re.M)}
    data=[]
    for segment,start,size,name in AREAS:
        payload=(out/name).read_bytes();assert len(payload)<=size
        data.append({'segment':segment,'address':start,'file':name,'bytes':len(payload),
                     'sha256':hashlib.sha256(payload).hexdigest()})
    manifest={'schema':1,'buffer':[0x7a7,0x8a7],'selected_device':0xaf0,
              'result':0xaf8,'segments':data,'symbols':symbols}
    (out/'save-hooks.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def apply(memory,out=OUT):
    """Patch a 64K game memory image; returns exact before/after ledger.

    Core may already contain v01 trainer/device/NTSC fixes. Common runtime is
    returned separately as a segment too; callers using make_core() must also
    install save-common.bin at $09c0 after initial depacking.
    """
    out=Path(out);manifest=json.loads((out/'save-hooks.json').read_text())
    labels=manifest['symbols'];ledger=[]
    def change(address,old,new,description):
        old=bytes.fromhex(old) if isinstance(old,str) else bytes(old)
        assert bytes(memory[address:address+len(old)])==old,(hex(address),description)
        assert len(old)==len(new)
        memory[address:address+len(new)]=new
        ledger.append({'address':address,'old_hex':old.hex(),'new_hex':bytes(new).hex(),
                       'description':description})
    original=(ROOT/'analysis/disk/pal-ocean/pal-core-memory.bin').read_bytes()
    for segment,start,size,name in AREAS:
        if segment not in ('RANKLOAD','TOURLOAD'):continue
        data=(out/name).read_bytes()
        # These original regions include one already accepted device fix.
        before=bytearray(original[start:start+len(data)])
        for device in (0x8570,0x8c8b):
            if start<=device<start+len(data) and bytes(memory[device:device+2])==b'\xa6\xba':
                before[device-start:device-start+2]=b'\xa6\xba'
        change(start,before,data,f'Bounded transactional {segment.lower()}')
    for address,target,expected in [(0x861d,'io_resume_guard','206c8c'),
                                    (0x85ea,'io_save_status','20d8ff'),
                                    (0x8d0b,'io_save_status','20d8ff')]:
        destination=labels[target]
        change(address,expected,bytes((0x20,destination&255,destination>>8)),target)
    return ledger

if __name__=='__main__':print(json.dumps(build(),indent=2))
