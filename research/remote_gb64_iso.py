"""List ISO directory metadata over HTTP ranges; never fetch file payloads."""
import struct
import sys
import urllib.request

URL = 'https://archive.org/download/gbc-v18/GBC_V18_01.iso'

def read_at(offset, length):
    req = urllib.request.Request(URL, headers={'Range': f'bytes={offset}-{offset+length-1}'})
    with urllib.request.urlopen(req, timeout=20) as r:
        if r.status != 206:
            raise RuntimeError(f'Range refused: {r.status}; refusing full ISO download')
        data = r.read(length + 1)
        if len(data) != length:
            raise RuntimeError(f'Wrong range length: {len(data)} != {length}')
        return data

def entries(extent, size, joliet):
    data = read_at(extent * 2048, size)
    pos = 0
    out = []
    while pos < len(data):
        count = data[pos]
        if not count:
            pos = ((pos // 2048) + 1) * 2048
            continue
        rec = data[pos:pos+count]
        name = rec[33:33+rec[32]]
        if name not in (b'\x00', b'\x01'):
            text = name.decode('utf-16-be' if joliet else 'ascii', errors='replace')
            out.append((text, struct.unpack_from('<I', rec, 2)[0], struct.unpack_from('<I', rec, 10)[0], bool(rec[25] & 2)))
        pos += count
    return out

desc = read_at(16 * 2048, 8 * 2048)
chosen = None
joliet = False
for off in range(0, len(desc), 2048):
    d = desc[off:off+2048]
    if d[1:6] != b'CD001':
        continue
    if d[0] == 1 and chosen is None:
        chosen = d
    if d[0] == 2 and d[88:90] == b'%/':
        chosen, joliet = d, True
    if d[0] == 255:
        break
assert chosen is not None
root = chosen[156:190]
extent, size = struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0]
for component in ('', 'Extras', 'Disks', sys.argv[1] if len(sys.argv) > 1 else 'A'):
    items = entries(extent, size, joliet)
    if component:
        match = next((x for x in items if x[0].casefold() == component.casefold()), None)
        if match is None:
            print('Cannot find', component, 'in', [x[0] for x in items], flush=True)
            break
        extent, size = match[1:3]
        print('Entering', match, flush=True)
        items = entries(extent, size, joliet)
    print('Directory', component or '/', flush=True)
    for item in items:
        if 'tie' in item[0].lower() or 'adidas' in item[0].lower():
            print(item, flush=True)
