#include <stddef.h>

#define PERF_CTRL    (*(volatile unsigned int *)0x10000014u)
#define UART_DATA    (*(volatile unsigned int *)0x1000000Cu)
#define UART_STATUS  (*(volatile unsigned int *)0x10000010u)

/* Board initialization */
void initialise_board(void)
{
}

/* Start/stop FPGA performance measurement */
void start_trigger(void)
{
    PERF_CTRL = 1u;
}

void stop_trigger(void)
{
    PERF_CTRL = 2u;
}

/* Minimal bare-metal memset */
void *memset(void *dest, int value, size_t n)
{
    unsigned char *p = (unsigned char *)dest;

    while (n--)
        *p++ = (unsigned char)value;

    return dest;
}

/* UART output, outside the measured region */
static void uart_putc(char c)
{
    while ((UART_STATUS & 1u) == 0u)
    {
    }

    UART_DATA = (unsigned int)(unsigned char)c;
}

static void uart_puts(const char *s)
{
    while (*s)
        uart_putc(*s++);
}

void embench_report(int result)
{
    /* Functional validation indicator */
    *(volatile unsigned int *)0x10000000u =
        (result == 0) ? 0xA5u :
        (result == 2) ? 0xE2u : 0xE1u;

    if (result == 0)
        uart_puts("EMBENCH: PASS\r\n");
    else if (result == 2)
        uart_puts("EMBENCH: UNVERIFIED\r\n");
    else
        uart_puts("EMBENCH: FAIL\r\n");
}

__attribute__((noreturn))
void _exit(int status)
{
    (void)status;
    uart_puts("EMBENCH: ABORT\r\n");
    for (;;) {}
}
