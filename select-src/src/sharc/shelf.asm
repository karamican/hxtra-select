.section dm EQ_DM
EQ_Q707: .word 0x3f34fdf4
.section pm EQ_PM
// 3.80 standard Stomp: the stock 0x102 control at 60ac56 dispatches
// pids 1..4 via DM 0xc72f5. Type is DM[DM[R12]+0] (60abe8).
// The stereo parametric low Q writers carry pid 150. Only Global EQ sends the marker.
// Set type first, then tail-call the normal Q setter to recompute once.
// Do not mutate the input value shared by writers or the audio callback.
.equ ORIG_CTRL_102, 0x60ac56
CTRL_102:
    R1 = 150;
    COMP(R4, R1);
    IF NE JUMP ORIG_CTRL_102;
    I4 = R8;
    R0 = DM(0, I4);
    I4 = R12;
    R2 = DM(0, I4);
    I4 = R2;
    R4 = 4;
    R1 = 0x3d800000;                 // private Global EQ marker from shelf_send
    COMP(R0, R1);
    IF NE JUMP eq_peak;
    R8 = EQ_Q707;
    R0 = 5;
    JUMP eq_apply;
eq_peak:
    R0 = 7;
eq_apply:
    DM(0, I4) = R0;
    JUMP ORIG_CTRL_102;
