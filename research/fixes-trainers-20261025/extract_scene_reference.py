"""Extract research-only PRGs to inspect public trainer labels; never a game base."""
from pathlib import Path
import hashlib, json

ROOT = Path(__file__).parent / 'scene-reference-31291'
image = ROOT / 'extracted' / 'TIEBREAK.D64'
data = image.read_bytes()
counts = [0] + [21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17 for t in range(1, 36)]
def sector(t, s):
    assert 1 <= t <= 35 and 0 <= s < counts[t]
    n = sum(counts[:t]) + s
    return data[n*256:(n+1)*256]

outdir = ROOT / 'extracted-prgs'
outdir.mkdir(exist_ok=True)
rows = []
t, s = 18, 1
visited = set()
while t:
    assert (t, s) not in visited
    visited.add((t, s))
    block = sector(t, s)
    for i in range(8):
        e = block[2+i*32:2+i*32+30]
        if e[0] & 7 != 2:
            continue
        ft, fs = e[1], e[2]
        name = e[3:19].rstrip(b'\xa0')
        payload, seen = bytearray(), set()
        while ft:
            assert (ft, fs) not in seen
            seen.add((ft, fs))
            b = sector(ft, fs)
            payload += b[2:] if b[0] else b[2:b[1]+1]
            ft, fs = b[0], b[1]
        path = outdir / ('reference-%02d.prg' % len(rows))
        path.write_bytes(payload)
        rows.append({'name_petscii_hex': name.hex(), 'display_name': name.decode('ascii', errors='replace'), 'file': str(path.relative_to(ROOT)), 'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()})
    t, s = block[0], block[1]
report = {'purpose': 'research-only trainer/docs inspection; no implementation reuse', 'image': str(image), 'image_sha256': hashlib.sha256(data).hexdigest(), 'files': rows}
(ROOT / 'extraction.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
