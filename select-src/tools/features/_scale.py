"""HXtra GR + Real Names, 2026-12-21. Compile dB thresholds and pixels together.

Each record is a count and a list of halfword-aligned byte offsets from the
lower left corner of one segment. No font rasterization runs on the pedal.
"""
from functools import lru_cache
import math

DB = (1, 2, 3, 4, 6, 8, 10, 14, 19, 25)
# Top row first. The thin edge meter rotates the complete label as a unit.
SMALL = {
    '0': ('111','101','101','101','111'),
    '1': ('010','110','010','010','111'),
    '2': ('111','001','111','100','111'),
    '3': ('111','001','111','001','111'),
    '4': ('101','101','111','001','001'),
    '5': ('111','100','111','001','111'),
    '6': ('111','100','111','101','111'),
    '8': ('111','101','111','101','111'),
    '9': ('111','101','111','001','111'),
}
REGULAR = {
    '0': ('0110','1001','1001','1001','1001','1001','0110'),
    '1': ('0010','0110','1010','0010','0010','0010','1111'),
    '2': ('0110','1001','0001','0010','0100','1000','1111'),
    '3': ('1110','0001','0001','0110','0001','0001','1110'),
    '4': ('0010','0110','1010','1010','1111','0010','0010'),
    '5': ('1111','1000','1000','1110','0001','0001','1110'),
    '6': ('0110','1000','1000','1110','1001','1001','0110'),
    '8': ('0110','1001','1001','0110','1001','1001','0110'),
    '9': ('0110','1001','1001','0111','0001','0001','0110'),
}


def rows(db, size, vertical):
    # At 5 px wide even '25' fits as one number turned clockwise.
    face = SMALL if size == 1 or (vertical and size == 3) else REGULAR
    bitmap = ['0'.join(line) for line in zip(*(face[digit] for digit in str(db)))]
    if vertical and size == 1:
        bitmap = [''.join(col) for col in zip(*reversed(bitmap))]
    if size >= 3:
        bitmap = [''.join(c * 2 for c in line) for line in bitmap for _ in range(2)]
    return bitmap


def offsets(db, size, vertical):
    width, height = (size * 5, 21) if vertical else (30, size * 5)
    bitmap = rows(db, size, vertical)
    x0 = (width - len(bitmap[0])) // 2
    y0 = (height - len(bitmap)) // 2
    if min(x0, y0) < 0:
        raise ValueError(f'{db} dB exceeds a {width} x {height} segment')
    return sorted(2 * (240 * (x0 + x) + y0 + y) for y, row in enumerate(reversed(bitmap))
                  for x, bit in enumerate(row) if bit == '1')


@lru_cache(maxsize=1)
def assembly():
    # Match the original comparison units (1/256 octave), including rounding.
    steps = [round(db * 256 / (20 * math.log10(2))) for db in DB]
    records, positions, total = [], [], 0
    for vertical in (False, True):
        for size in range(1, 5):
            n = 0
            for db in DB:
                pixels = offsets(db, size, vertical)
                positions.append(2 * (8 * len(DB) + len(records)))
                records.extend([len(pixels), *pixels])
                n += len(pixels)
            total = max(total, n)
    if max(positions) > 65535:
        raise ValueError('Offset table exceeds the M4 halfword index range')
    lines = [f'.equ GR_INK_BYTES, {2 * total}', '.macro GR_THRESHOLDS',
             '    .hword ' + ', '.join(map(str, steps)), '.endm', '.macro GR_PIXELS']
    for group in (positions, records):
        for k in range(0, len(group), 10):
            lines.append('    .hword ' + ', '.join(map(str, group[k:k + 10])))
    return '\n'.join(lines + ['.endm', ''])
