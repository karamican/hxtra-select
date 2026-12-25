.syntax unified
.thumb
@ Called at 0x28d99d84 with Global EQ setting ID in r5 and its record
@ in r1. The original slider calculation is needed in both cases.
.thumb_func
shelf_text:
    cmp r5, #191
    bne normal_text
    ldr r3, [r1, #4]
    ldr r12, =0x3e1999c0          @ Low Q <= 0.15 with float rounding allowance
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

@ Only reached from the four Global EQ writers. Stock handle+16 is
@ the model index (28da7dd0). The final model is our private clone.
@ On any mismatch, tail-call the original sender with unchanged args.
.thumb_func
shelf_send:
    cmp r1, #0
    beq original_send
    ldr ip, =0x2845ec68
    ldr ip, [ip]
    cmp r2, ip
    bne original_send
    ldr ip, =0x281e0d8c
    ldr ip, [ip]
    cmp ip, #864
    bls original_send
    push {r4,r5,r6,lr}
    ldr r4, [r1,#16]
    sub ip, ip, #1
    cmp r4, ip
    bne wrong_model
    mov r4, r1
    mov r5, r3
    ldr r6, =0x28df35e9
    blx r6                   @ normal Low Q write
    cmp r0, #0
    blt send_done
    ldr r0, [r5,#4]
    ldr r1, =0x3e1999c0
    cmp r0, r1
    ite ls
    movls r2, #5
    movhi r2, #7
    movs r1, #2              @ integer record, no float conversion
    push {r1,r2}
    mov r3, sp
    mov r1, r4
    movs r2, #13             @ private Type parameter
    blx r6
    add sp, #8
send_done:
    pop {r4,r5,r6,pc}
wrong_model:
    pop {r4,r5,r6,lr}
original_send:
    ldr ip, =0x28df35e9
    bx ip
.ltorg
.balign 4
