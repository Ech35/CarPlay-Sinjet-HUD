.syntax unified
.thumb
.fpu fpv4-sp-d16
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

.global fb_ratio_hook
.thumb_func
fb_ratio_hook:
 push {r0,r1,r2,r3,r12,lr}
 bl fb_ratio_commit
 cmp r0,#0
 pop {r0,r1,r2,r3,r12,lr}
 beq 2f
 bx lr
2: push.w {r4,r5,r6,r7,r8,r9,r10,r11,lr}
 b.w native_ratio_resume

.global fb_paint_hook
.thumb_func
fb_paint_hook:
 /* Preserve the caller's six args; supply its r4 widget as argument seven. */
 push {r4,r5,r6,lr}
 sub sp,#16
 ldr r5,[sp,#32]
 str r5,[sp,#0]
 ldr r5,[sp,#36]
 str r5,[sp,#4]
 str r4,[sp,#8]
 bl fb_paint
 add sp,#16
 pop {r4,r5,r6,pc}

.global fb_speed_hook
.thumb_func
fb_speed_hook:
 push {r4,lr}
 bl 3f
 bl fb_speed_after
 pop {r4,pc}
3: push {r4,r5,r6,lr}
 vpush {d8,d9}
 b.w native_speed_resume
