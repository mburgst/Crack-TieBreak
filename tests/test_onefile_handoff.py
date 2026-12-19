"""Execute the emitted complete onefile final stage against exact game payloads.

This tests actual assembled final.bin, decoder.bin, runtime.bin and the packed
PAL core. NTSC cases must run the emitted patch-table loop through its zero
terminator and produce every byte of the separately emitted expected NTSC core.
No handoff instructions or patch-table behavior are reimplemented in Python.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'build/onefile-v02'
OUTPUT = ROOT/'build/onefile-handoff'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    names = ['final.bin', 'decoder.bin', 'runtime.bin', 'core.dali',
             'gamep.prg', 'gamen.prg', 'final-symbols.json', 'manifest.json']
    files = {name: (BUILD/name).read_bytes() for name in names}
    manifest = json.loads(files['manifest.json'])
    labels = json.loads(files['final-symbols.json'])
    cases = []
    assert labels['final_start'] == 0x0700
    assert 0x0700+len(files['final.bin']) <= 0x0900
    assert 0x0400+len(files['decoder.bin']) <= 0x0700
    assert 0x0900+len(files['runtime.bin']) <= 0x0af0

    for system, name, device, trainers in [
            (0, 'pal-device8', 8, b'\x00\x00\x00'),
            (0, 'pal-device9', 9, b'\x02\x01\x03'),
            (1, 'ntsc-device9', 9, b'\x01\x02\x01'),
            (2, 'ntscold-device30', 30, b'\x02\x02\x03')]:
        # Nonzero RAM makes accidental reliance on zero-fill visible, including
        # KERNAL vectors and system variables in pages 2 and 3.
        memory = [(address*73+(address>>8)*19+0x5b)&255 for address in range(65536)]
        memory[0x0400:0x0400+len(files['decoder.bin'])] = files['decoder.bin']
        memory[0x0700:0x0700+len(files['final.bin'])] = files['final.bin']
        memory[0x0900:0x0900+len(files['runtime.bin'])] = files['runtime.bin']
        memory[0x0b00:0x0b00+len(files['core.dali'])-2] = files['core.dali'][2:]
        memory[0x0af0:0x0af8] = bytes([device])+trainers+bytes([system, 2, 0x6d, 0xc9])
        before_kernel = bytes(memory[0x0200:0x0400])
        before_options = bytes(memory[0x0af0:0x0b00])
        before_runtime = bytes(memory[0x0900:0x0900+len(files['runtime.bin'])])
        cpu = MPU(memory=memory)
        cpu.pc = labels['final_start']
        cpu.sp = 0xf1
        cpu.p = 0x28  # Deliberately decimal, IRQ-enabled input; stage must repair.
        seen = set()
        minimum_sp = cpu.sp
        patch_entries = 0
        instructions = 0
        for instructions in range(2000000):
            if cpu.pc == 0x801e:
                break
            if cpu.pc == labels['final_patch_next']:
                patch_entries += 1
            seen.add(cpu.pc)
            opcode = memory[cpu.pc]
            assert cpu.disassemble[opcode][0] != '???', (name, hex(cpu.pc), opcode)
            cpu.step()
            minimum_sp = min(minimum_sp, cpu.sp)
        else:
            raise AssertionError((name, 'No game handoff', hex(cpu.pc), instructions))

        expected = files['gamep.prg' if system == 0 else 'gamen.prg'][2:]
        core = bytes(memory[0x0b00:0xcff0])
        if core != expected:
            diffs = [(hex(i+0x0b00), a, b) for i, (a, b) in
                     enumerate(zip(core, expected)) if a != b]
            raise AssertionError((name, 'Full core mismatch', len(diffs), diffs[:10]))
        repaired_kernel = bytearray(before_kernel)
        repaired_kernel[0x028a-0x0200] = 0x40
        repaired_kernel[0x0291-0x0200] = 0x80
        assert bytes(memory[0x0200:0x0400]) == repaired_kernel, (name, 'KERNAL RAM damaged')
        repaired_options = bytearray(before_options)
        repaired_options[5:8] = b'\x04\x00\x00'
        assert bytes(memory[0x0af0:0x0b00]) == repaired_options, (name, 'Options damaged')
        assert bytes(memory[0x0900:0x0900+len(files['runtime.bin'])]) == before_runtime
        assert memory[0x00:0x02] == [0x2f, 0x36]
        assert memory[0xba] == device
        assert cpu.p & 0x0c == 0x04, (name, 'Wrong decimal/IRQ state', cpu.p)
        assert cpu.sp == 0xf1, (name, 'Unbalanced stack', cpu.sp)
        assert bool(patch_entries) == bool(system)
        if system:
            assert patch_entries == len(manifest['ntsc_hunks'])+1, (
                name, 'Terminator not reached', patch_entries, manifest['ntsc_hunks'])
        cases.append({'name': name, 'system': system, 'device': device,
                      'trainers_preserved': trainers.hex(), 'passed': True,
                      'core_bytes': len(core), 'core_sha256': sha(core),
                      'instructions': instructions, 'cycles': cpu.processorCycles,
                      'patch_loop_entries_including_terminator': patch_entries,
                      'minimum_sp': minimum_sp, 'stack_balanced': True,
                      'kernal_pages_2_3_preserved_except_restored_028a_0291': True,
                      'runtime_and_options_preserved': True,
                      'processor_port': memory[:2], 'handoff_pc': cpu.pc})
        print(name, 'passed', flush=True)

    # Avoid signing a mixed build if another process rebuilt assets mid-test.
    assert all((BUILD/name).read_bytes() == data for name, data in files.items())
    result = {'passed': True, 'cases': cases, 'input_sha256':
              {name: sha(data) for name, data in files.items()},
              'scope': 'Actual emitted full final-stage code in py65 through $801e; '
                       'PAL/NTSC/old-NTSC exact core and bounded memory guards; '
                       'no native or physical hardware claim'}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
