.section pm EQ_PM
// Only the Global EQ clone has type 21. Stock peaks still go straight
// to their original destination, irrespective of Q. R9 holds Low Q.
.equ LOW_SHELF, 0x60a761
.equ PEAK, 0x60a845
EQ_DISPATCH:
    R2 = 0x3e1999c0;               // Low Q <= 0.15 with float rounding allowance
    COMP(R9, R2);
    IF LE JUMP LOW_SHELF (DB);
    R2 = 0x3f800000;               // restore R2 from 0x60a661
    NOP;
    JUMP PEAK;
