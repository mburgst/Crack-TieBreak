"""Verify only historical trainer UI text; no patch/code extraction."""
from pathlib import Path
import hashlib, json
root = Path(__file__).parent
ref = root/'scene-reference-31291'/'reference-00-pass4.prg'
raw = ref.read_bytes()
base = int.from_bytes(raw[:2],'little')
part = raw[2+0x1b14-base:2+0x1bd0-base]
text = ''.join(chr(x+64) if x<32 else chr(x) for x in part)
labels = json.loads((root/'historical-trainer-labels.json').read_text())
checks = []
for item in labels['labels']:
    for name in ['screen_code_text','followup']:
        expected = item[name]
        checks.append({'option':item['option'], 'field':name, 'present_exactly':expected in text})
assert all(x['present_exactly'] for x in checks), checks
receipt = {'method':'Decode screen-code text in 1b14-1bcf only', 'reference_sha256':hashlib.sha256(raw).hexdigest(), 'checks':checks, 'all_six_labels_match':True}
(root/'label-text-verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
