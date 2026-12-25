"""CPU fixture for the v07 rally keys (v05 keys behind the v07 TRAINERS switch at $0AF9): every stick position on both control ports.

VICE's monitor cannot hold a port-1 stick during play without also pressing RUN/STOP, so the
port-1 cases (fire shares the matrix line of F1) run here on the emitted code.
"""
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU
OUT = Path(__file__).resolve().parents[1]/'build/onefile-v07'
SYM = {k: int(v[1:], 16) for k, v in json.loads((OUT/'manifest.json').read_text())['ingame_symbols'].items()}
CODE = (OUT/'ingame.bin').read_bytes()
KEYS = {'F1': (0, 4), 'F3': (0, 5), '1': (7, 0), '2': (7, 3), 'Q': (7, 6)}


class Memory(list):
    joy1 = joy2 = 0; keys = ()
    def __getitem__(self, a):
        if a == 0xdc01:
            rows = super().__getitem__(0xdc00) & (255 ^ self.joy2); value = 255 ^ self.joy1
            for k in self.keys:
                if not rows >> KEYS[k][0] & 1: value &= 255 ^ (1 << KEYS[k][1])
            return value
        return super().__getitem__(a)


def machine(option=0, side=0, serving=1, master=1):
    m = Memory([0]*65536); m[0x2902:0x2902+len(CODE)] = list(CODE); m[0xdc00] = 0x7f; m[0xaf9] = master
    m[0xaf1], m[0xb97d], m[0xb18c], m[0xb18f], m[0xa69b], m[0xb18d] = option, side, serving, 255, 1, 2
    return MPU(memory=m)


def poll(cpu, keys=(), joy1=0, joy2=0):
    m = cpu.memory; m.keys, m.joy1, m.joy2 = keys, joy1, joy2
    cpu.sp = 0xf0; cpu.stPushWord(0xaffc); cpu.pc = 0x2902
    while cpu.pc not in (0xaffd, 0xb017): cpu.step()
    assert cpu.sp == 0xf0 and list.__getitem__(m, 0xdc00) == 0x7f or cpu.pc == 0xb017 and cpu.sp == 0xf0
    if cpu.pc == 0xaffd: assert cpu.a == m[0xdc01], 'row 7 value for the original Q test'
    return cpu.pc


for port in ('joy1', 'joy2'):
    for stick in range(32):
        cpu = machine(); m = cpu.memory
        for _ in range(3): poll(cpu, **{port: stick})
        poll(cpu)
        assert m[0xaf1] == 0 and not m[SYM['point_pending']], ('stick alone', port, stick)
        poll(cpu, ('F1',)); poll(cpu, ('F1',), **{port: stick}); poll(cpu, ('F1',)); poll(cpu)
        assert m[0xaf1] == 1, ('held key counts once', port, stick, m[0xaf1])
        poll(cpu, ('F3',)); poll(cpu, ('F3',), **{port: stick}); poll(cpu)
        assert m[SYM['point_pending']] == 1 and m[0xaf1] == 1
        poll(cpu, ('Q',)); assert not cpu.a & 0x40
for option in range(3):
    for side in range(2):
        cpu = machine(option, side); m = cpu.memory
        assert poll(cpu, ('F3',)) == 0xaffd, 'waits for the serve'
        m[0xb18c] = 0; assert poll(cpu, ('F3',)) == 0xb017
        assert m[0xb18f] ^ side == (option == 2) and m[0xb18d] == 1 and not m[SYM['point_pending']]
        assert poll(cpu, ('F3',)) == 0xaffd, 'held key wins one point only'
cpu = machine(); m = cpu.memory
for key in '12': poll(cpu, (key,)); poll(cpu)
assert m[0xaf1] == 0 and not m[SYM['point_pending']], 'keys 1 and 2 are free again'

cpu = machine(serving=0, master=0); m = cpu.memory
for key in ('F1', 'F3', 'F1', 'F3'):
    assert poll(cpu, (key,)) == 0xaffd; poll(cpu)
assert m[0xaf1] == 0 and not m[SYM['point_pending']] and not m[SYM['flash_count']], 'TRAINERS off: no keys'
poll(cpu, ('Q',)); assert not cpu.a & 0x40, 'TRAINERS off: Q still read'


class Moving(Memory):
    '''Fire in port 1 goes down or up at any single read of $dc01.'''
    reads = 0; at = 0; down = True
    def __getitem__(self, a):
        if a == 0xdc01:
            self.reads += 1; self.joy1 = 16 if (self.reads > self.at) == self.down else 0
        return super().__getitem__(a)


for at in range(8):
    for down in (True, False):
        cpu = machine(); m = cpu.memory = Moving(cpu.memory); m.at, m.down = at, down
        for _ in range(3):
            cpu.sp = 0xf0; cpu.stPushWord(0xaffc); cpu.pc = 0x2902
            while cpu.pc != 0xaffd: cpu.step()
        assert m[0xaf1] == 0, ('fire edge taken for F1', at, down)
print('PASS: TRAINERS off ignores F1/F3; 2 ports x 32 stick positions, held keys, Q unchanged, 6 team/side cases')
