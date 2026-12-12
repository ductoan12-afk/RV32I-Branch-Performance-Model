OUTPUT_ARCH(riscv)
ENTRY(_start)

MEMORY
{
    IMEM (rx)  : ORIGIN = 0x80000000, LENGTH = 32K
    DRAM (rwx) : ORIGIN = 0x80008000, LENGTH = 32K
}

SECTIONS
{
    .text : ALIGN(4)
    {
        KEEP(*(.text.start))
        *(.text .text.*)
    } > IMEM

    .rodata : ALIGN(4)
    {
        *(.rodata .rodata.*)
        *(.srodata .srodata.*)
        *(.eh_frame .eh_frame.*)
    } > IMEM

    .data : ALIGN(4)
    {
        __data_start = .;
        *(.data .data.*)
        *(.sdata .sdata.*)
        . = ALIGN(4);
        __data_end = .;
    } > DRAM AT> IMEM

    __data_load_start = LOADADDR(.data);
    __image_end = LOADADDR(.data) + SIZEOF(.data);

    .bss (NOLOAD) : ALIGN(4)
    {
        __bss_start = .;
        *(.bss .bss.*)
        *(.sbss .sbss.*)
        *(COMMON)
        . = ALIGN(4);
        __bss_end = .;
    } > DRAM

    __stack_top = ORIGIN(DRAM) + LENGTH(DRAM);

    PROVIDE(__global_pointer$ = __data_start + 0x800);
}

ASSERT(__image_end <= 0x80008000,
       "ERROR: Image exceeds 32 KiB Instruction BRAM")

ASSERT(__bss_end <= 0x8000E000,
       "ERROR: Insufficient space for 8 KiB stack")
