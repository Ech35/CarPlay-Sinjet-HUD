.syntax unified
.thumb
.section .text.hooks,"ax",%progbits
.global fb_page_hook
.thumb_func
fb_page_hook:
 push {r0,r1,r2,r3,r12,lr}
 bl fb_page_prepare
 pop {r0,r1,r2,r3,r12,lr}
 mov r2,r0
 movs r1,#0
 b.w native_page_resume
.global fb_receive_hook
.thumb_func
fb_receive_hook:
 push {r0,r1,r2,r3,r12,lr}
 bl fb_receive
 cmp r0,#0
 pop {r0,r1,r2,r3,r12,lr}
 beq 1f
 bx lr
1: push {r4,r5,r6,lr}
 mov r6,r0
 b.w native_receive_resume
.global fb_tick_hook
.thumb_func
fb_tick_hook:
 push {r0,r1,r2,r3,r12,lr}
 bl fb_tick
 pop {r0,r1,r2,r3,r12,lr}
 b.w native_loop_check
.global fb_logical_hook
.thumb_func
fb_logical_hook:
 movw r3,#0x402e
 cmp r0,r3
 beq fb_car_descriptor
 b.w old_logical
.global fb_name_hook
.thumb_func
fb_name_hook:
 movw r3,#0x402e
 cmp r0,r3
 bne 1f
 mov r0,r1
 mov r1,r2
 b.w fb_car_name
1: b.w old_name
