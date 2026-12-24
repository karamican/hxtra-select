"""Offline regression for a finished HXtra Select .hxf with Shelf enabled.
Run python check_shelf.py FILE.hxf with Unicorn installed.
"""
import struct
import sys
from pathlib import Path

import unicorn as uc
from unicorn import arm_const as arm

sys.path[:0] = [str(Path(__file__).parent / p) for p in ('tools', 'tools/sharc')]
import patch_amp as pa
import visa_dis
import ssim


def send(code, site, q, low=True):
    cpu = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_THUMB | uc.UC_MODE_MCLASS)
    cpu.mem_map(0x28000000, 0x1000000)
    cpu.mem_write(0x28d8fa80, code)
    cpu.mem_write(0x2845ec68, struct.pack('<I', 2))
    rec, sp = 0x28460000, 0x28464000
    record = struct.pack('<If', 3, q)
    cpu.mem_write(rec, record)
    cpu.reg_write(arm.UC_ARM_REG_SP, sp)
    handle = 0x28462000
    cpu.mem_write(handle, struct.pack('<II', 0x281d3448, 321))
    cpu.mem_write(0x281e0d78, struct.pack('<I', 1))
    cpu.reg_write(arm.UC_ARM_REG_R1, handle)
    cpu.reg_write(arm.UC_ARM_REG_R2, 2 if low else 5)
    cpu.reg_write(arm.UC_ARM_REG_R3, rec)
    cpu.reg_write(arm.UC_ARM_REG_R4, 456)
    cpu.emu_start(site | 1, 0x28df35e8, count=60)
    assert cpu.reg_read(arm.UC_ARM_REG_PC) == 0x28df35e8
    assert cpu.reg_read(arm.UC_ARM_REG_R1) == handle
    assert cpu.reg_read(arm.UC_ARM_REG_R2) == (2 if low else 5)
    data = cpu.mem_read(cpu.reg_read(arm.UC_ARM_REG_R3), 8)
    assert data[:4] == record[:4] and cpu.mem_read(rec, 8) == record
    # Run the real stock buffered dispatch, stubbing only lock/unlock.
    for addr in [0x28e24c00, 0x28e24bb0]:
        cpu.mem_write(addr, bytes.fromhex('7047'))
    cpu.emu_start(0x28df35e9, site + 4, count=120)
    assert struct.unpack('<I', cpu.mem_read(0x281e0d70, 4))[0] == 1
    dest, param, value = struct.unpack('<III', cpu.mem_read(0x281de4f0, 12))
    assert dest == 321 and param == (2 if low else 5)
    assert value == struct.unpack_from('<I', data, 4)[0]
    assert cpu.mem_read(rec, 8) == record
    assert cpu.reg_read(arm.UC_ARM_REG_PC) == site+4
    assert cpu.reg_read(arm.UC_ARM_REG_SP) == sp
    assert cpu.reg_read(arm.UC_ARM_REG_R4) == 456
    return value


def check(path):
    image = pa.load_l6ia_from_any(path)[0]
    entry = pa.get_entry_swapped(image, 0)
    _, offset, size, base, _ = pa._parse_e0_segments(entry)[6]
    assert base == 0x28d8fa80
    code = entry[offset:offset+size]
    dsp = visa_dis.load(path)
    reg, = [i for i in range(0x200000, 0x200610, 8) if dsp.dm.get(i) == 0x102]
    db = pa.parse_entry3_full(pa.get_entry_swapped(image, 3))
    assert db['models'][1]['words'][13] == 2
    setting = db['models'][1]['params'][1]
    blob = pa.entry4_blob.blob(memoryview(pa.get_entry_swapped(image, 4)).cast('I'), 2)
    # Check the shipped VISA code at the boundary with the new PM instructions.
    assert dsp.dm[reg+4] == 0x60ac56
    assert 'R9 = DM(3,I3)' in visa_dis.decode(dsp.sw, 0x60a63d).text
    assert '0xc72dc' in visa_dis.decode(dsp.sw, 0x60a64c).text
    assert 'JUMP (M13,I12)' == visa_dis.decode(dsp.sw, 0x60a664).text
    shelf = dsp.dm[0xc72dc+5]
    assert shelf == 0x60a761
    for site in [0x28e1f51c, 0x28e1f9c0, 0x28e1fc6c, 0x28e20042]:
        assert send(code, site, .1, False) == pa.f2u(.1)
        for writer, init in [(795, 1404), (851, 1420)]:
            pid = blob[writer+1]
            assert pid == blob[init+1] == 4
            sim = ssim.Sim()
            sim.pm = dsp.pm
            sim.dm = dsp.dm.copy()
            sim.dm[600] = 800
            sim.dm[800] = 7
            for q, expected in [(.2,7),(.1,5),(.1,5),(.2,7),(.707,7),(3.1,7),(3.2,7),(10.,7),(None,7)]:
                # None is an ordinary stereo Parametric EQ block at Q=0.1.
                word = send(code, site, q) if q else pa.f2u(.1)
                # Exercise a range-limited transfer before entering the DSP.
                value = pa.asf(word)
                assert setting['min'] <= value <= setting['max']
                assert value == (3.1484375 if expected == 5 else pa.asf(pa.f2u(q or .1)))
                # Start at the actual type-7 table destination. R9 is the
                # stored Q. Recheck on changes to gain and frequency.
                for freq, gain in [(200,-12),(110,-5),(200,6)]:
                    sim.u[:16] = list(range(16))
                    sim.u[2], sim.u[9] = pa.f2u(1), word
                    sim.u[7], sim.u[14] = pa.f2u(freq), pa.f2u(10**(gain/20))
                    before = sim.u[:]
                    sim.pc = dsp.dm[0xc72dc+7]
                    for _ in range(10):
                        if sim.pc in (shelf, 0x60a845):
                            break
                        sim.step()
                    assert sim.pc == (shelf if expected == 5 else 0x60a845)
                    assert sim.u == before
    print(path, 'passed M4 send and DSP control checks')


if __name__ == '__main__':
    check(sys.argv[1])
