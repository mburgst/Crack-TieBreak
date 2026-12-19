"""Read only a known ZIP central directory inside a remote ISO image."""
import struct
import urllib.request

url = 'https://archive.org/download/gbc-v18/GBC_V18_01.iso'
base, length = 930564 * 2048, 80312

def read(offset, count):
    req = urllib.request.Request(url, headers={'Range': f'bytes={base+offset}-{base+offset+count-1}'})
    with urllib.request.urlopen(req, timeout=20) as r:
        assert r.status == 206, r.status
        data = r.read(count+1)
        assert len(data) == count, len(data)
        return data

eocd = read(length-22, 22)
assert eocd[:4] == b'PK\x05\x06', eocd[:4]
count, size, offset = struct.unpack_from('<HII', eocd, 10)
print('entries', count, 'central directory size', size, 'offset', offset, flush=True)
data = read(offset, size)
p = 0
while p < len(data):
    assert data[p:p+4] == b'PK\x01\x02'
    compressed, uncompressed = struct.unpack_from('<II', data, p+20)
    nl, el, cl = struct.unpack_from('<HHH', data, p+28)
    name = data[p+46:p+46+nl].decode('utf-8', errors='replace')
    print(name, compressed, uncompressed, flush=True)
    p += 46+nl+el+cl
