#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(address))
#define SYSCTL_RCGC1 REG32(0x400FE104U)
#define SYSCTL_RCGC2 REG32(0x400FE108U)
#define GPIO_PORTA_DIR REG32(0x40004400U)
#define GPIO_PORTA_AFSEL REG32(0x40004420U)
#define GPIO_PORTA_DEN REG32(0x4000451CU)
#define GPIO_PORTA_PCTL REG32(0x4000452CU)
#define UART0_BASE 0x4000C000U
#define UART0_DR REG32(UART0_BASE + 0x000U)
#define UART0_FR REG32(UART0_BASE + 0x018U)
#define UART0_IBRD REG32(UART0_BASE + 0x024U)
#define UART0_FBRD REG32(UART0_BASE + 0x028U)
#define UART0_LCRH REG32(UART0_BASE + 0x02CU)
#define UART0_CTL REG32(UART0_BASE + 0x030U)
#define UART0_CC REG32(UART0_BASE + 0xFC8U)
#define UART_FR_RXFE (1U << 4)
#define UART_FR_TXFF (1U << 5)

extern uint32_t _estack;
extern uint32_t _sidata;
extern uint32_t _sdata;
extern uint32_t _edata;
extern uint32_t _sbss;
extern uint32_t _ebss;

void Reset_Handler(void);
void Default_Handler(void);
static void uart_init(void);
static void uart_write(const char *text);
static uint8_t uart_read(void);
__attribute__((noreturn))
static void process_commands(void);

__attribute__((section(".isr_vector"), used))
const uintptr_t vector_table[16] = {
    (uintptr_t)&_estack,
    (uintptr_t)Reset_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
    (uintptr_t)Default_Handler,
};

__attribute__((noreturn))
void Reset_Handler(void)
{
    uint32_t *source = &_sidata;
    for (uint32_t *destination = &_sdata; destination < &_edata; ++destination) {
        *destination = *source++;
    }
    for (uint32_t *destination = &_sbss; destination < &_ebss; ++destination) {
        *destination = 0U;
    }

    uart_init();
    uart_write("READY\n");
    process_commands();
}

__attribute__((noreturn))
void Default_Handler(void)
{
    for (;;) {
    }
}

static void uart_init(void)
{
    SYSCTL_RCGC1 |= 1U;
    SYSCTL_RCGC2 |= 1U;

    GPIO_PORTA_AFSEL |= 0x03U;
    GPIO_PORTA_DEN |= 0x03U;
    GPIO_PORTA_DIR |= 0x02U;
    GPIO_PORTA_PCTL = (GPIO_PORTA_PCTL & ~0xFFU) | 0x11U;

    UART0_CTL = 0U;
    UART0_IBRD = 8U;
    UART0_FBRD = 44U;
    UART0_LCRH = (3U << 5) | (1U << 4);
    UART0_CC = 0U;
    UART0_CTL = (1U << 0) | (1U << 8) | (1U << 9);
}

static void uart_write(const char *text)
{
    while (*text != '\0') {
        while ((UART0_FR & UART_FR_TXFF) != 0U) {
        }
        UART0_DR = (uint32_t)*text++;
    }
}

static uint8_t uart_read(void)
{
    while ((UART0_FR & UART_FR_RXFE) != 0U) {
    }
    return (uint8_t)(UART0_DR & 0xFFU);
}

static void process_commands(void)
{
    static const char ping[] = "PING";
    uint32_t length = 0U;
    uint32_t matches_ping = 1U;

    for (;;) {
        const uint8_t character = uart_read();
        if (character == '\r') {
            continue;
        }
        if (character == '\n') {
            if (length == sizeof(ping) - 1U && matches_ping != 0U) {
#ifndef NO_REPLY
                uart_write("PONG\n");
#endif
            }
            length = 0U;
            matches_ping = 1U;
            continue;
        }
        if (length < sizeof(ping) - 1U) {
            if (character != (uint8_t)ping[length]) {
                matches_ping = 0U;
            }
            ++length;
        } else {
            matches_ping = 0U;
        }
    }
}
