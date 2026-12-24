.syntax unified
.thumb
@ Called at 0x28d99d84 with Global EQ setting ID in r5 and its record
@ in r1. The original slider calculation is needed in both cases.
.thumb_func
shelf_text:
    cmp r5, #191
    bne normal_text
    ldr r3, [r1, #4]
    ldr r12, =0x3dcccd00          @ same cutoff as shelf_send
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

@ Only the four Global EQ dispatch sites call this wrapper. The second
@ 44-byte record is Low Q. Compare its live parameter ID, not a slot guess.
@ Pass an exact, in-range Q marker in a private copy. The settings
@ store and HX Edit keep the real value. Both send paths copy the value.
.thumb_func
shelf_send:
    ldr ip, =0x2845ec68
    ldr ip, [ip]
    cmp r2, ip
    bne send_normal
    ldr ip, [r3, #4]
    ldr r0, =0x3dcccd00
    cmp ip, r0
    bhi send_normal
    push {r4, lr}
    sub sp, #8
    ldr r4, [r3]
    str r4, [sp]
    ldr r4, =0x40498000          @ 3.1484375, between normal control steps
    str r4, [sp, #4]
    mov r3, sp
    ldr ip, =0x28df35e9          @ stock shim ignores r0
    blx ip
    add sp, #8
    pop {r4, pc}
send_normal:
    ldr ip, =0x28df35e9
    bx ip
.ltorg
.balign 4
