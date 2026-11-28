    // Partition K into 64-channel panels. Work on four positions and eight
    // output channels at a time so only eight integer accumulators are active.
    .arch_extension dotprod
    .macro redmi_small offset,a,b,c,d,e,f,g,h,rewind
        mov x17, x16
1:      ldr q0, [x11, #\offset]
        add x11, x11, x22
        ld1 {v3.16b, v4.16b}, [x12], #32
        sdot v\a\().4s, v3.16b, v0.4b[0]
        sdot v\b\().4s, v3.16b, v0.4b[1]
        sdot v\c\().4s, v3.16b, v0.4b[2]
        sdot v\d\().4s, v3.16b, v0.4b[3]
        sdot v\e\().4s, v4.16b, v0.4b[0]
        sdot v\f\().4s, v4.16b, v0.4b[1]
        sdot v\g\().4s, v4.16b, v0.4b[2]
        sdot v\h\().4s, v4.16b, v0.4b[3]
        subs x17, x17, #1
        b.ne 1b
        .if \rewind
            msub x11, x16, x22, x11
            sub x12, x12, x16, lsl #5
        .endif
    .endm
L8LoopSz_TILE_12:
    mov x16, #16
    cmp x13, x16
    csel x16, x13, x16, lo
    redmi_small 0,8,9,10,11,20,21,22,23,1
    redmi_small 16,12,13,14,15,24,25,26,27,1
    redmi_small 32,16,17,18,19,28,29,30,31,0
    subs x13, x13, x16
    b.ne L8LoopSz_TILE_12
