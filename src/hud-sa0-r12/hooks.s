.syntax unified
.thumb
.section .text.hooks,"ax",%progbits

/* Scatter-loader ABI is (source,destination,expanded_size), return zero.
 * The stock decoder stays intact for any other caller; only this descriptor
 * selects this versioned stream. Build verification checks all RAM bytes.
 */
.global r11_unpack
.thumb_func
r11_unpack:
    push {r4,r5,r6,lr}
    adds r4,r1,r2
1:  cmp r1,r4
    bhs 6f
    ldrb r2,[r0],#1
    cmp r2,#128
    bhs 3f
    adds r2,#1
2:  ldrb r3,[r0],#1
    strb r3,[r1],#1
    subs r2,#1
    bne 2b
    b 1b
3:  subs r2,#125
    ldrb r5,[r0],#1
    ldrb r6,[r0],#1
    orr r5,r5,r6,lsl#8
    cbz r5,5f
    subs r5,r1,r5
4:  ldrb r3,[r5],#1
    strb r3,[r1],#1
    subs r2,#1
    bne 4b
    b 1b
5:  movs r3,#0
7:  strb r3,[r1],#1
    subs r2,#1
    bne 7b
    b 1b
6:  movs r0,#0
    pop {r4,r5,r6,pc}

/* Native export preserves r0-r3; preserve that ABI around observation too. */
.global r11_can_hook
.thumb_func
r11_can_hook:
    push {r0,r1,r2,r3,r12,lr}
    bl native_export_can
    ldr r0,[sp]
    bl r11_observe
    pop {r0,r1,r2,r3,r12,pc}

/* Insert item 13 before the existing exit sentinel (item 40). Field +0x2c
 * excludes that sentinel, so both its byte and the index must move together.
 */
.global r11_menu_tail
.thumb_func
r11_menu_tail:
    push {r2,r3}
    movs r2,#13
    strb r2,[r1,r0]
    adds r0,#1
    movs r2,#40
    strb r2,[r1,r0]
    str r0,[r1,#0x2c]
    pop {r2,r3}
    bx lr

.ltorg
