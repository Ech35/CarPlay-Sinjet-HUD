.syntax unified
.thumb
.section .text,"ax",%progbits
/* Strict RFC 3629 scalar UTF-8 validation. r0 bytes, r1 byte count excludes
 * the already checked terminator. Printable ASCII only; never reads beyond
 * the supplied count. Caller-saved registers only, so no stack allocation. */
.global text_ok
.thumb_func
text_ok:
    cbz r1, .Lutf_good
.Lutf_next:
    ldrb r2, [r0], #1
    subs r1, #1
    cmp r2, #0x80
    bhs .Lutf_multi
    cmp r2, #0x20
    blo .Lutf_bad
    cmp r2, #0x7f
    beq .Lutf_bad
    b .Lutf_more
.Lutf_multi:
    cmp r2, #0xc2
    blo .Lutf_bad
    cmp r2, #0xf4
    bhi .Lutf_bad
    cmp r2, #0xe0
    blo .Lutf_two
    cmp r2, #0xf0
    blo .Lutf_three
    cmp r1, #3
    blo .Lutf_bad
    ldrb r3, [r0]
    cmp r2, #0xf0
    bne .Lutf_max
    cmp r3, #0x90
    blo .Lutf_bad
.Lutf_max:
    cmp r2, #0xf4
    bne .Lutf_four_ok
    cmp r3, #0x90
    bhs .Lutf_bad
.Lutf_four_ok:
    movs r2, #3
    b .Lutf_cont
.Lutf_three:
    cmp r1, #2
    blo .Lutf_bad
    ldrb r3, [r0]
    cmp r2, #0xe0
    bne .Lutf_surrogate
    cmp r3, #0xa0
    blo .Lutf_bad
.Lutf_surrogate:
    cmp r2, #0xed
    bne .Lutf_three_ok
    cmp r3, #0xa0
    bhs .Lutf_bad
.Lutf_three_ok:
    movs r2, #2
    b .Lutf_cont
.Lutf_two:
    cmp r1, #1
    blo .Lutf_bad
    movs r2, #1
.Lutf_cont:
    subs r1, r1, r2
.Lutf_loop:
    ldrb r3, [r0], #1
    lsrs r3, #6
    cmp r3, #2
    bne .Lutf_bad
    subs r2, #1
    bne .Lutf_loop
.Lutf_more:
    cmp r1, #0
    bne .Lutf_next
.Lutf_good:
    movs r0, #1
    bx lr
.Lutf_bad:
    movs r0, #0
    bx lr
