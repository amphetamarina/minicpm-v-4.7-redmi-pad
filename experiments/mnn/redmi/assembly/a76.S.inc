    // Software pipeline two K quads. Start the second weight load early and
    // reuse each activation register as soon as both output halves consumed it.
    .arch_extension dotprod
    .macro redmi_dot4 dst0,dst1,dst2,dst3,weight,src
        sdot v\dst0\().4s, v\weight\().16b, v\src\().4b[0]
        sdot v\dst1\().4s, v\weight\().16b, v\src\().4b[1]
        sdot v\dst2\().4s, v\weight\().16b, v\src\().4b[2]
        sdot v\dst3\().4s, v\weight\().16b, v\src\().4b[3]
    .endm
    cmp x13, #2
    b.lo L8LoopSz_TILE_12
.Lredmi_big_pair:
    ld1 {v3.16b, v4.16b}, [x12], #32
    ld1 {v0.16b, v1.16b, v2.16b}, [x11], x22
    ld1 {v5.16b, v6.16b}, [x12], #32
    redmi_dot4 8,9,10,11,3,0
    redmi_dot4 20,21,22,23,4,0
    ldr q0, [x11]
    redmi_dot4 12,13,14,15,3,1
    redmi_dot4 24,25,26,27,4,1
    ldr q1, [x11, #16]
    redmi_dot4 16,17,18,19,3,2
    redmi_dot4 28,29,30,31,4,2
    ldr q2, [x11, #32]
    add x11, x11, x22
    redmi_dot4 8,9,10,11,5,0
    redmi_dot4 20,21,22,23,6,0
    redmi_dot4 12,13,14,15,5,1
    redmi_dot4 24,25,26,27,6,1
    redmi_dot4 16,17,18,19,5,2
    redmi_dot4 28,29,30,31,6,2
    sub x13, x13, #2
    cmp x13, #2
    b.hs .Lredmi_big_pair
    cbz x13, L8LoopSzEnd_TILE_12
    // The original inner loop handles an odd final K quad.
