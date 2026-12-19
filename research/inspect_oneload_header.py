"""Fetch only the public 7z directory headers into a sparse local file."""
from pathlib import Path
import urllib.request, struct, json, subprocess

OUT=Path(__file__).resolve().parent/'oneload-source-search-20261024'
URL='https://archive.org/download/oneload64/OneLoad64-Games-Collection-v5.7z'
SIZE=553791574

def fetch(start,end):
    req=urllib.request.Request(URL,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=35) as r:
        if r.status!=206:raise RuntimeError(f'Range unsupported {r.status}')
        value=r.read(end-start+2)
        if len(value)!=end-start+1:raise RuntimeError('Range length mismatch')
        return value

head=fetch(0,31)
assert head[:6]==b'7z\xbc\xaf\x27\x1c'
offset,length,crc=struct.unpack_from('<QQI',head,12)
assert length<10_000_000,(offset,length)
footer_start=32+offset
# The encoded header's packed block normally immediately precedes NextHeader.
# A 4 MiB tail cap obtains header metadata without conversion/game payloads.
tail_start=max(32,footer_start-4*1024*1024)
tail=fetch(tail_start,SIZE-1)
path=OUT/'directory-only.7z'
with path.open('wb') as f:
    f.write(head);f.seek(tail_start);f.write(tail)
info={'url':URL,'archive_bytes':SIZE,'next_header_offset':offset,
      'next_header_size':length,'range_bytes_fetched':len(head)+len(tail),
      'sparse_directory_only':True,'not_a_complete_archive':True}
(OUT/'header-ranges.json').write_text(json.dumps(info,indent=2)+'\n')
r=subprocess.run([r'C:\Program Files\7-Zip\7z.exe','l','-slt',str(path)],capture_output=True,text=True)
(OUT/'directory.txt').write_text(r.stdout+r.stderr,encoding='utf-8')
print(json.dumps(info,indent=2));print('7z_exit',r.returncode)
blocks=r.stdout.split('\n\n')
for block in blocks:
    if any(term in block.lower() for term in ['tie break','tie-break','tiebreak']):print(block)
