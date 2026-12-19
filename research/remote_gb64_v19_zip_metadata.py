"""Inspect GameBase v19 Extras/Disks ZIP names using HTTP ranges only."""
import struct
import urllib.request

URL = 'https://archive.org/download/gb64v19/Extras/Disks.zip'
LENGTH = 896545908

def read(offset, count):
    req = urllib.request.Request(URL, headers={'Range': f'bytes={offset}-{offset+count-1}'})
    with urllib.request.urlopen(req, timeout=30) as r:
        assert r.status == 206, r.status
        data = r.read(count+1)
        assert len(data) == count, len(data)
        return data

tail = read(LENGTH-22, 22)
assert tail[:4] == b'PK\x05\x06', tail[:4]
count, size, offset = struct.unpack_from('<HII', tail, 10)
print('entries', count, 'central directory size', size, 'offset', offset, flush=True)
data = read(offset, size)
p = 0
while p < len(data):
    assert data[p:p+4] == b'PK\x01\x02'
    compressed, uncompressed = struct.unpack_from('<II', data, p+20)
    nl, el, cl = struct.unpack_from('<HHH', data, p+28)
    local_offset = struct.unpack_from('<I', data, p+42)[0]
    name = data[p+46:p+46+nl].decode('utf-8', errors='replace')
    if 'tie' in name.lower() or 'adidas' in name.lower():
        print(name, 'compressed=', compressed, 'uncompressed=', uncompressed, 'local_offset=', local_offset, flush=True)
    p += 46+nl+el+cl
