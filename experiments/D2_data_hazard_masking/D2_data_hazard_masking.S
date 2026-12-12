
    .option norvc
    .option norelax

    .section .text
    .global _start
    .global trace_end

_start:

    /* Initialize MMIO */
    lui  x12, 0x10000
    addi x13, x0, 1
    addi x14, x0, 2

    /* Clear LED */
    sw x0, 0(x12)

    /* Position-independent data address */
.Ldata_addr:
    auipc x10, %pcrel_hi(data_word)
    addi  x10, x10, %pcrel_lo(.Ldata_addr)

    addi x7, x0, 0

    /* START marker */
    sw x13, 20(x12)

    /* ========================================
       REGION OF INTEREST
       ======================================== */

    lw x5, 0(x10)

#if DEPENDENT
    addi x6, x5, 1
#else
    addi x6, x0, 1
#endif

    beq x5, x0, target

    addi x7, x0, 1

target:

    addi x8, x0, 2

    /* STOP marker */
    sw x14, 20(x12)

    /* ========================================
       FUNCTIONAL VERIFICATION
       ======================================== */

trace_end:

    addi x15, x0, 9
    bne  x5, x15, fail

#if DEPENDENT
    addi x15, x0, 10
#else
    addi x15, x0, 1
#endif

    bne  x6, x15, fail

    addi x15, x0, 1
    bne  x7, x15, fail

    addi x15, x0, 2
    bne  x8, x15, fail

pass:

    addi x16, x0, 0xA5
    sw   x16, 0(x12)
    jal  x0, halt

fail:

    addi x16, x0, 0xE1
    sw   x16, 0(x12)

halt:

    jal x0, halt

    .balign 4

data_word:

    .word 9
