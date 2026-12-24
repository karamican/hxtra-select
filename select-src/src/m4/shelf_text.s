.syntax unified
.thumb
@ Called at 0x28d99d84 with Global EQ setting ID in r5 and its record
@ in r1. The original slider calculation is needed in both cases.
.thumb_func
shelf_text:
    cmp r5, #191
    bne normal_text
    ldr r3, [r1, #4]
    ldr r12, =0x3dcccd00          @ same threshold as EQ_DISPATCH
    cmp r3, r12
    bhi normal_text
    ldr r3, =0x28dfe21d
    blx r3
    mov r5, r0
    ldr r3, =0x6c656853          @ Shel
    str r3, [sp, #20]
    movs r3, #102                @ f and NUL
    str r3, [sp, #24]
    ldr r3, =0x28d99da3          @ resume at the common slider + text setters
    bx r3
normal_text:
    ldr r3, =0x28dfe21d
    bx r3
.ltorg
.balign 4
