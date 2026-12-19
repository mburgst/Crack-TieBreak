"""Read trainer UI on a research-only scene PRG; preserve source/reference bytes."""
from pathlib import Path
import hashlib, json, sys
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parents[1] / 'tests'))
from hidden_vice import HiddenViceBinary

ref = ROOT/'scene-reference-31291'/'extracted-prgs'/'reference-00.prg'
out = ROOT/'scene-reference-31291'/'native-trainer-menu'
out.mkdir(exist_ok=True)
sha = hashlib.sha256(ref.read_bytes()).hexdigest()
v = HiddenViceBinary(Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe'), out/'vice.log')
report = {'purpose':'Read historical trainer labels only; no code copied to game build', 'reference_sha256':sha, 'events':[], 'code_patches':False, 'register_writes':False}
def capture(label):
    ram = v.memory(0x400, 0x7e7, 'ram')
    text = ''.join(chr((x&0x7f)+64) if (x&0x7f)<32 else chr(x&0x7f) for x in ram)
    rows = [text[i:i+40] for i in range(0,1000,40)]
    (out/(label+'.txt')).write_text('\n'.join(rows)+'\n')
    v.screenshot(out/(label+'.png'))
    report['events'].append({'label':label,'registers':v.registers(),'screen_rows':rows})
    print(label, '\n'.join(rows), flush=True)
try:
    with v:
        v.autostart(ref)
        v.resume_until(0x3500, timeout=45)
        v.run_instructions(65535)
        capture('01-ccg-intro')
        for i, key in enumerate([b'FIRE', b'FIRE', b'Y', b'1', b'Y', b'1', b'Y'],2):
            if key==b'FIRE':v.joystick(1,16)
            else:v.key_buffer(key)
            for j in range(12):v.run_instructions(65535)
            if key==b'FIRE':
                v.joystick(1,0)
                for j in range(12):v.run_instructions(65535)
            capture('%02d-after-%s'%(i,key.decode('ascii').replace(' ','space')))
finally:
    report['closure'] = v.close()
    report['reference_unchanged'] = hashlib.sha256(ref.read_bytes()).hexdigest()==sha
    (out/'capture.json').write_text(json.dumps(report,indent=2)+'\n')
