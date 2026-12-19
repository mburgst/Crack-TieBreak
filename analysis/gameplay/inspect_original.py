"""Read-only listing/string helpers for the accepted original PAL core."""
from pathlib import Path
import hashlib, json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
MEM = (ROOT/'analysis/native/pal-handoff-01/entry-ram.bin').read_bytes()
assert hashlib.sha256(MEM[0xb00:0xcff0]).hexdigest() == '29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4'

def listing(start, end):
    dis = Disassembler(MPU(memory=list(MEM)))
    pc = start
    lines = []
    while pc < end:
        size, name = dis.instruction_at(pc)
        lines.append(f'{pc:04x} {MEM[pc:pc+size].hex():8} {name}')
        pc += size
    return '\n'.join(lines)+'\n'

if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for start,end in [(0x8000,0x8e70),(0x96e4,0xcff0),(0x2200,0x2a00)]:
        (OUT/f'original-linear-{start:04x}-{end:04x}.txt').write_text(listing(start,end))
    rows=[]
    for mode in ('ascii','screen'):
        chars=[]
        for i,b in enumerate(MEM):
            c=chr(b) if mode=='ascii' else chr(b+64) if 1<=b<=26 else chr(b)
            if c.isascii() and (c.isalpha() or c in ' -.,:!?0123456789'):
                chars.append(c)
            else:
                if len(chars)>=8 and sum(c.isalpha() for c in chars)>=5:
                    rows.append({'mode':mode,'address':f'{i-len(chars):04x}','text':''.join(chars)})
                chars=[]
    (OUT/'strings.json').write_text(json.dumps(rows,indent=2)+'\n')
