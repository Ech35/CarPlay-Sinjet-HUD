.syntax unified
.thumb
.section .text.hooks,"ax",%progbits
.global ca_clock_hook
.thumb_func
ca_clock_hook:
 str r0,[r1,#0x70]
 str r0,[r1,#0x74]
 str r0,[r1,#0x64]
 b.w native_clock_resume
.global ca_page_hook
.thumb_func
ca_page_hook:
 cmp r0,#7
 bne 1f
 push {r0,r2,r3,lr}
 mov r0,r1
 bl ca_page
 mov r1,r0
 pop {r0,r2,r3,lr}
1: mov r2,r0
 movs r0,#0
 b.w native_page_resume
.global ca_receive_hook
.thumb_func
ca_receive_hook:
 push {r0,r1,r2,r3,r12,lr}
 mov r0,r1
 mov r1,r2
 bl ca_receive
 cmp r0,#0
 pop {r0,r1,r2,r3,r12,lr}
 beq 1f
 bx lr
1: push.w {r4,r5,r6,r7,r8,r9,r10,lr}
 b.w native_receive_resume
.global ca_tick_hook
.thumb_func
ca_tick_hook:
 push {r0,r1,r2,r3,r12,lr}
 bl ca_tick
 pop {r0,r1,r2,r3,r12,lr}
 ldr r0,=0x20029480
 ldr r0,[r0]
 b.w native_tick_resume
.ltorg
