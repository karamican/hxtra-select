.section pm EQ_PM
// 3.80 standard Stomp. The 48 kHz coefficient routine reads Q into
// R9 at 0x60a63d, then jumps through DM[0xc72dc + type] at 0x60a664.
// Enter only from the type-7 slot. Restore R2 (0x60a661) before either
// stock destination. Both start by computing their own comparison flags.
.equ LOW_SHELF, 0x60a761
.equ PEAK, 0x60a845
EQ_DISPATCH:
    R2 = 0x40498000;              // exact Global EQ Low Q marker, 3.1484375
    COMP(R9, R2);
    IF EQ JUMP LOW_SHELF (DB);
    R2 = 0x3f800000;
    NOP;
    JUMP PEAK;
