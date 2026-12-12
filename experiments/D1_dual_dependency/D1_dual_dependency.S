
    .option norvc
    .option norelax

    .section .text
    .global _start
    .global trace_end

_start:

    # Initialize MMIO
    lui  x12, 0x10000
    addi x13, x0, 1
    addi x14, x0, 2

    # Clear LED
    sw x0, 0(x12)

    # Initialize operands
    addi x1, x0, 7
    addi x2, x0, 5
    addi x3, x0, 20
    addi x4, x0, 9
    addi x7, x0, 0

    # START marker
    sw x13, 20(x12)

    # ========================================
    # ROI: D1 - DUAL OPERAND DEPENDENCY
    # ========================================

    add x5, x1, x2
    sub x6, x3, x4

    # Expected: NOT TAKEN (12 != 11)
    beq x5, x6, target

    addi x7, x0, 1

target:

    addi x8, x0, 2

    # STOP marker
    sw x14, 20(x12)

    # ========================================
    # FUNCTIONAL VERIFICATION (OUTSIDE ROI)
    # ========================================

trace_end:

    addi x15, x0, 12
    bne  x5, x15, fail

    addi x15, x0, 11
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
