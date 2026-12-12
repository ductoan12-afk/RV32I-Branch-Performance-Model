.section .text.start, "ax"
.align 2

.globl _start
.type _start, @function

_start:
    # Initialize stack pointer
    la sp, __stack_top

    # Initialize global pointer
    .option push
    .option norelax
    la gp, __global_pointer$
    .option pop

    # Copy initialized .data into upper Data RAM
    la t0, __data_load_start
    la t1, __data_start
    la t2, __data_end

copy_data:
    bgeu t1, t2, data_done
    lw t3, 0(t0)
    sw t3, 0(t1)
    addi t0, t0, 4
    addi t1, t1, 4
    j copy_data

data_done:
    # Clear .bss
    la t0, __bss_start
    la t1, __bss_end

clear_bss:
    bgeu t0, t1, bss_done
    sw zero, 0(t0)
    addi t0, t0, 4
    j clear_bss

bss_done:
    # Initialize simulated UART status only on Spike
    auipc t0, 0
    bgez t0, uart_init_done

    li t0, 0x10000010
    li t1, 1
    sw t1, 0(t0)

uart_init_done:
    # Execute Embench-IoT
    li a0, 0
    li a1, 0
    call main
    call embench_report

finished:
    j finished
