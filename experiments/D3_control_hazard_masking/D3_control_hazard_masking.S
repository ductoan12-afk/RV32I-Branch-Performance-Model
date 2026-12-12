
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

    /* Initialize branch condition */
#if TAKEN_FIRST
    addi x1, x0, 0
#else
    addi x1, x0, 1
#endif

    /* Initialize operands */
    addi x2, x0, 7
    addi x3, x0, 5
    addi x7, x0, 0
    addi x9, x0, 0

    /* START marker */
    sw x13, 20(x12)

    /* ========================================
       REGION OF INTEREST
       ======================================== */

    add x5, x2, x3

    /* BEQ1: independent control branch */
    beq x1, x0, target_1

#if TAKEN_FIRST

    /* Wrong-path instruction: must not retire */
    addi x9, x0, 1

target_1:

    /* BEQ2: dependent on ADD */
    beq x5, x0, target_2

#else

    /* BEQ2: dependent on ADD */
    beq x5, x0, target_2

target_1:

#endif

    addi x7, x0, 1

target_2:

    addi x8, x0, 2

    /* STOP marker */
    sw x14, 20(x12)

    /* ========================================
       FUNCTIONAL VERIFICATION
       ======================================== */

trace_end:

    addi x15, x0, 12
    bne  x5, x15, fail

    addi x15, x0, 1
    bne  x7, x15, fail

    addi x15, x0, 2
    bne  x8, x15, fail

    /* Wrong-path instruction must not execute */
    bne  x9, x0, fail

pass:

    addi x16, x0, 0xA5
    sw   x16, 0(x12)
    jal  x0, halt

fail:

    addi x16, x0, 0xE1
    sw   x16, 0(x12)

halt:

    jal x0, halt
