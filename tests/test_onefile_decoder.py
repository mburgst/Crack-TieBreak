"""Byte-exact original payload tests of emitted plain-6502 memory decoder."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from onefile_decoder import assemble, pack_non_inplace


def decode(binary, labels, packed: bytes, expected: bytes, *, inplace=False,
           source=None, memory=None):
    origin = 0x0400
    destination = int.from_bytes(expected[:2], 'little')
    if source is None:
        source = int.from_bytes(packed[:2], 'little')
    assert source+len(packed)-2 <= 65536, 'Packed stream wraps physical C64 RAM'
    cpu = MPU(memory=memory if memory is not None else [0]*65536)
    cpu.memory[origin:origin+len(binary)] = binary
    cpu.memory[source:source+len(packed)-2] = packed[2:]
    cpu.x, cpu.y = source & 255, source >> 8
    cpu.pc = labels['dali_memory_unpack_inplace' if inplace else 'dali_memory_unpack']
    cpu.sp = 0xfd
    cpu.p = 0x24
    # RTS sentinel $0200, outside the decoder and all payloads.
    cpu.memory[0x1fe:0x200] = [0xff, 0x01]
    illegal = []
    count = 0
    minimum_sp = cpu.sp
    for count in range(6000000):
        if cpu.pc == 0x0200:
            break
        opcode = cpu.memory[cpu.pc]
        if cpu.disassemble[opcode][0] == '???':
            illegal.append((cpu.pc, opcode))
            raise AssertionError(('undocumented opcode', illegal))
        cpu.step()
        minimum_sp = min(minimum_sp, cpu.sp)
    else:
        raise AssertionError(('No RTS', hex(cpu.pc), count))
    actual = bytes(cpu.memory[destination:destination+len(expected)-2])
    if actual != expected[2:]:
        diffs = [(i, a, b) for i, (a, b) in enumerate(zip(actual, expected[2:])) if a != b]
        raise AssertionError(('Payload mismatch', diffs[:8], len(diffs)))
    return {'source': source, 'destination': destination, 'decoded_bytes': len(actual),
            'inplace': inplace, 'instructions': count, 'cycles': cpu.processorCycles,
            'sha256': hashlib.sha256(actual).hexdigest(), 'undocumented_opcodes': illegal,
            'maximum_stack_bytes_including_caller': 0xff-minimum_sp,
            'returned_with_balanced_stack': cpu.sp == 0xff, 'passed': True}, cpu.memory


def main():
    out = ROOT/'build/onefile-decoder'
    binary, labels = assemble(out)
    cases = []
    memory = None
    for name in ['gamep', 'gamen', 'titlep', 'titlen']:
        expected = (ROOT/f'build/release-v01/{name}.prg').read_bytes()
        packed = (ROOT/f'build/release-v01/{name}.dali').read_bytes()
        result, memory = decode(binary, labels, packed, expected, inplace=True, memory=memory)
        result['name'] = name+'-existing-inplace'
        cases.append(result)
        print(result['name'], 'passed', flush=True)
        if name.startswith('game'):
            # The >50KB core plus its >21KB compressed source cannot occupy
            # disjoint 64KB RAM. Real onefile core uses the tested in-place
            # layout. EOF streams are needed only for the smaller title image.
            continue
        target = out/f'{name}-eof.dali'
        log = pack_non_inplace(ROOT/f'build/release-v01/{name}.prg', target)
        target.with_suffix('.log').write_text(log)
        # Neither source address equals the file's packed load header. Exercise
        # page crossing at arbitrary addresses and repeated mode initialization.
        for source in [0xa000, 0xa0fe]:
            result, memory = decode(binary, labels, target.read_bytes(), expected,
                                    source=source, memory=memory)
            result['name'] = name+f'-eof-relocated-{source:04x}'
            cases.append(result)
            print(result['name'], 'passed', flush=True)
    onefile = ROOT/'build/onefile-v02'
    if (onefile/'core.dali').is_file() and (onefile/'title-view.prg').is_file():
        for name, packed, expected, source, inplace in [
                ('v02-core', 'core.dali', 'gamep.prg', None, True),
                ('v02-custom-title', 'title.dali', 'title-view.prg', 0x6000, False)]:
            result, memory = decode(binary, labels, (onefile/packed).read_bytes(),
                                    (onefile/expected).read_bytes(), source=source,
                                    inplace=inplace, memory=memory)
            result['name'] = name
            cases.append(result)
            print(result['name'], 'passed', flush=True)
    report = {'passed': all(x['passed'] for x in cases), 'cases': cases,
              'decoder_bytes': len(binary), 'decoder_sha256': hashlib.sha256(binary).hexdigest(),
              'scope': 'py65 executes actual emitted NMOS6502 decoder; full PAL/NTSC game and title byte comparisons; not hardware certification'}
    (out/'test-result.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
