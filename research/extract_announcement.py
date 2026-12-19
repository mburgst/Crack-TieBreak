from pathlib import Path

base = Path(__file__).parent / 'references'
d = (base / 'Another_Sending_GP_announcement.d64').read_bytes()
sectors = [0] + [21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17 for t in range(1,36)]
def sec(t,s):
    n = sum(sectors[:t]) + s
    return d[n*256:(n+1)*256]
t,s = 18,1
files = []
while t:
    b = sec(t,s)
    for i in range(8):
        e = b[2+i*32:2+i*32+30]
        if e[0] & 7:
            name=e[3:19].rstrip(b'\xa0').decode('ascii', errors='replace')
            print(name, e[0], e[1], e[2], flush=True)
            if e[0] & 7 == 2:
                files.append((name,e[1],e[2]))
    t,s = b[0],b[1]
assert len(files) == 1, files
name,t,s=files[0]
out=bytearray()
seen=set()
while t:
    assert (t,s) not in seen
    seen.add((t,s))
    b=sec(t,s)
    out.extend(b[2:] if b[0] else b[2:b[1]+1])
    t,s=b[0],b[1]
(base/'announcement.prg').write_bytes(out)
print('PRG size', len(out), flush=True)
