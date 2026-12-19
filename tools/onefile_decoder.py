"""Assemble/test the memory-only Dali v0.3 decoder for the onefile release.

The original default-in-place streams require their original packed load
address. New payloads use --no-inplace so they may be staged freely without
the stream's terminal raw-tail assumptions.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CC65 = ROOT / 'tools/vendor/cc65-snapshot-20261024/upstream/bin'
PACKER = ROOT / 'build/loader/dali-krill-v194.exe'
PACKER_SHA256 = '806c91365072942ca64b90c8450312241b854c31486cb7308822bc2d0c43fa08'


def assemble(output: Path, origin: int = 0x0400) -> tuple[bytes, dict[str, int]]:
    """Build relocatable include at origin; return actual emitted bytes/labels."""
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = output / 'dali-driver.s'
    include = 'src/onefile/dali_memory.inc'
    source.write_text('.setcpu "6502"\n.segment "CODE"\n'
                      '.export dali_memory_unpack,dali_memory_unpack_inplace,dali_memory_end\n'
                      f'.include "{include}"\n')
    config = output / 'dali-driver.cfg'
    config.write_text(f'MEMORY {{ RAM: start=${origin:04x}, size=$0300, file=%O; }}\n'
                      'SEGMENTS { CODE: load=RAM, type=rw; }\n')
    subprocess.run([str(CC65/'ca65.exe'), '-g', '-I', str(ROOT), str(source), '-o', str(output/'dali.o')],
                   cwd=ROOT, check=True, capture_output=True)
    subprocess.run([str(CC65/'ld65.exe'), '-C', str(config), '-o', str(output/'dali.bin'),
                    '-Ln', str(output/'dali.lbl'), str(output/'dali.o')],
                   check=True, capture_output=True)
    labels = {m[2]: int(m[1], 16) for m in re.finditer(
        r'^al ([0-9a-fA-F]+) \.([^\r\n]+)', (output/'dali.lbl').read_text(), re.M)}
    binary = (output/'dali.bin').read_bytes()
    (output/'dali-manifest.json').write_text(json.dumps({
        'origin': origin, 'bytes': len(binary), 'end_exclusive': origin+len(binary),
        'sha256': hashlib.sha256(binary).hexdigest(), 'labels': labels,
        'zero_page': ['$f0', '$f5'], 'documented_6502_opcodes_only': True,
        'pristine_upstream_source': 'tools/vendor/krill-v194/upstream/loader/tools/dali/dzx0_dali.asm',
        'adaptations': ['ca65 syntax', 'XY BE16 source-header ABI', 'dual in-place/EOF entries',
                        'LAX replaced by documented LDA/TAX',
                        'zero-low-byte repeated matches use Krill corrected match-page entry'],
    }, indent=2)+'\n')
    return binary, labels


def pack_non_inplace(source: Path, output: Path) -> str:
    """Use the hash-bound bundled Dali v0.3 codec and explicit EOF stream."""
    assert hashlib.sha256(PACKER.read_bytes()).hexdigest() == PACKER_SHA256
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(PACKER), '--no-inplace', '-o', str(output.resolve()),
                             str(source.resolve())], cwd=ROOT, check=True,
                            capture_output=True, text=True)
    return result.stdout+result.stderr


if __name__ == '__main__':
    binary, labels = assemble(ROOT/'build/onefile-decoder')
    print(f'Memory-only Dali decoder: {len(binary)} bytes at $0400; {labels}')
