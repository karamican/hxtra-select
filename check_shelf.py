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
import patch_comp
import visa_dis



def send(code, site, q, ident, low=True, active=True):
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
    cpu.mem_write(0x281e0d8c, struct.pack('<I', ident+1))
    cpu.mem_write(handle+16, struct.pack('<I', ident if active else 1))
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
    cpu.emu_start(0x28df35e9, site + 4, count=300)
    count = struct.unpack('<I', cpu.mem_read(0x281e0d70, 4))[0]
    assert count == (2 if low and active else 1)
    if count == 2:
        assert struct.unpack('<III', cpu.mem_read(0x281de4fc, 12)) == (321,13,5 if q<=.15 else 7)
    dest, param, value = struct.unpack('<III', cpu.mem_read(0x281de4f0, 12))
    assert dest == 321 and param == (2 if low else 5)
    assert value == struct.unpack_from('<I', data, 4)[0]
    assert cpu.mem_read(rec, 8) == record
    assert cpu.reg_read(arm.UC_ARM_REG_PC) == site+4
    assert cpu.reg_read(arm.UC_ARM_REG_SP) == sp
    assert cpu.reg_read(arm.UC_ARM_REG_R4) == 456
    return value


def label_is_shelf(code, q, setting=191):
    """Run the UI call and verify the actual text and return path."""
    cpu = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_THUMB | uc.UC_MODE_MCLASS)
    cpu.mem_map(0x28000000, 0x1000000)
    cpu.mem_write(0x28d8fa80, code)
    rec, sp = 0x28460000, 0x28464000
    cpu.mem_write(rec, struct.pack('<If', 3, q))
    cpu.reg_write(arm.UC_ARM_REG_SP, sp)
    cpu.reg_write(arm.UC_ARM_REG_R1, rec)
    cpu.reg_write(arm.UC_ARM_REG_R5, setting)
    cpu.emu_start(0x28d99d85, 0x28dfe21c, count=20)
    assert cpu.reg_read(arm.UC_ARM_REG_PC) == 0x28dfe21c
    ret = cpu.reg_read(arm.UC_ARM_REG_LR)
    if ret == 0x28d99d89:
        return False
    cpu.emu_start(ret, 0x28d99da2, count=16)
    assert cpu.reg_read(arm.UC_ARM_REG_PC) == 0x28d99da2
    assert cpu.mem_read(sp + 20, 6) == b'Shelf\0'
    return True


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
    private = db['models'][-1]
    assert private['name'] == 'HXtra_GlobalShelfStereo'
    ident = private['words'][13]
    slots = patch_comp.slot_lists(pa.get_entry_swapped(image, 3))
    assert slots[98] == (ident,)
    assert [i for i, ids in enumerate(slots) if ident in ids] == [98]
    graphs = memoryview(pa.get_entry_swapped(image, 4)).cast('I')
    ordinary = pa.entry4_blob.blob(graphs, 2)
    dedicated = pa.entry4_blob.blob(graphs, ident)
    assert len(private['params']) == 13
    extra = private['params'][-1]
    assert (extra['name'],extra['type'],extra['slot'],pa.f2u(extra['default'])) == ('Type',2,13,7)
    assert ordinary[104] == ordinary[112] == dedicated[104] == dedicated[112] == 7
    assert dsp.dm[reg+4] == 0x60ac56
    assert dsp.dm[0xc72f5] == 0x60abe8
    assert visa_dis.decode(dsp.sw, 0x60abe8).text == 'DM(I4,M5) = R10'
    assert dsp.sw[0x60a64d] == 12 and dsp.sw[0x60a64e] == 0x72dc
    assert dsp.sw[0x60a650] == 21
    assert (dsp.dm[0xc72dc+5],dsp.dm[0xc72dc+7]) == (0x60a761,0x60a845)

    def edges(blob,slot):
        pm=blob[blob[6]:blob[6]+blob[7]]
        assert patch_comp.pmap_sizes(pm)==pm[12:18]
        inputs=[pm[i] for i in range(pm[6],pm[8],4) if pm[i+2]==slot]
        if not inputs:
            return []
        src,=inputs
        assert pm[pm[0]+10*src+3] == (11 if slot==13 else 10)
        result=[]
        for i in range(pm[4],pm[6],4):
            if pm[i]!=src:
                continue
            k=pm[0]+10*pm[i+1]
            assert pm[k+3]==1
            path,pid,n=pm[pm[k]:pm[k]+3]
            assert n==blob[path]==1
            result.append((blob[path+1],pid))
        return sorted(result)

    assert edges(ordinary,13)==[]
    assert edges(dedicated,13)==[(4,1),(12,1)]
    assert edges(dedicated,2)==edges(ordinary,2)==[(4,4),(12,4)]
    for q in [.1,.14999,.15,.15001,.16,.2,.707,3.1484375,10.]:
        assert label_is_shelf(code,q)==(q<=.15)
        assert not label_is_shelf(code,q,192)
        for site in [0x28e1f51c,0x28e1f9c0,0x28e1fc6c,0x28e20042]:
            assert send(code,site,q,ident)==pa.f2u(q)
            assert send(code,site,q,ident,low=False)==pa.f2u(q)
            assert send(code,site,q,ident,active=False)==pa.f2u(q)
    print(path, 'passed M4 queue, stereo routing and native EQ checks')


if __name__ == '__main__':
    check(sys.argv[1])
