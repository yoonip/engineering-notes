#ifndef UNO_PSV_ATMEGA328P_REGS_H
#define UNO_PSV_ATMEGA328P_REGS_H

/*
 * Direct Memory-Mapped I/O (MMIO) Register Definitions for ATmega328P
 * Reference: Microchip/Atmel ATmega328P Datasheet DS40002061B, Section 36 (pp. 618-622).
 *
 * No Arduino SDK / Arduino.h dependencies are permitted anywhere in this tree.
 * AVR lower I/O space [0x00..0x3F] maps to Data Address Space [0x20..0x5F].
 * Extended I/O space [0x60..0xFF] maps directly to Data Address Space [0x60..0xFF].
 */

#include <stdint.h>

#define PSV_MMIO8(addr)   (*(volatile uint8_t *)(uintptr_t)(addr))
#define PSV_MMIO16(addr)  (*(volatile uint16_t *)(uintptr_t)(addr))

/* --- GPIO Ports B, C, D (DS40002061B Section 14.4) --- */
#define REG_PINB          PSV_MMIO8(0x23U)
#define REG_DDRB          PSV_MMIO8(0x24U)
#define REG_PORTB         PSV_MMIO8(0x25U)

#define REG_PINC          PSV_MMIO8(0x26U)
#define REG_DDRC          PSV_MMIO8(0x27U)
#define REG_PORTC         PSV_MMIO8(0x28U)

#define REG_PIND          PSV_MMIO8(0x29U)
#define REG_DDRD          PSV_MMIO8(0x2AU)
#define REG_PORTD         PSV_MMIO8(0x2BU)

/* --- Timer Interrupt Flag Registers --- */
#define REG_TIFR0         PSV_MMIO8(0x35U)
#define REG_TIFR1         PSV_MMIO8(0x36U)
#define REG_TIFR2         PSV_MMIO8(0x37U)

#define BIT_ICF1          5U
#define BIT_OCF1B         2U
#define BIT_OCF1A         1U
#define BIT_TOV1          0U

/* --- Pin Change & External Interrupt Flags --- */
#define REG_PCIFR         PSV_MMIO8(0x3BU)
#define REG_EIFR          PSV_MMIO8(0x3CU)
#define REG_EIMSK         PSV_MMIO8(0x3DU)
#define REG_GPIOR0        PSV_MMIO8(0x3EU)

/* --- EEPROM Control & Data Registers (Section 8.6.3) --- */
#define REG_EECR          PSV_MMIO8(0x3FU)
#define REG_EEDR          PSV_MMIO8(0x40U)
#define REG_EEARL         PSV_MMIO8(0x41U)
#define REG_EEARH         PSV_MMIO8(0x42U)
#define REG_EEAR          PSV_MMIO16(0x41U)
#define REG_GTCCR         PSV_MMIO8(0x43U)

#define BIT_EEPM1         5U
#define BIT_EEPM0         4U
#define BIT_EERIE         3U
#define BIT_EEMPE         2U
#define BIT_EEPE          1U
#define BIT_EERE          0U

/* --- 8-bit Timer/Counter0 (Section 15.9) --- */
#define REG_TCCR0A        PSV_MMIO8(0x44U)
#define REG_TCCR0B        PSV_MMIO8(0x45U)
#define REG_TCNT0         PSV_MMIO8(0x46U)
#define REG_OCR0A         PSV_MMIO8(0x47U)
#define REG_OCR0B         PSV_MMIO8(0x48U)

#define REG_GPIOR1        PSV_MMIO8(0x4AU)
#define REG_GPIOR2        PSV_MMIO8(0x4BU)

/* --- Hardware SPI Engine (Section 19.5) --- */
#define REG_SPCR          PSV_MMIO8(0x4CU)
#define REG_SPSR          PSV_MMIO8(0x4DU)
#define REG_SPDR          PSV_MMIO8(0x4EU)

#define BIT_SPIE          7U
#define BIT_SPE           6U
#define BIT_DORD          5U
#define BIT_MSTR          4U
#define BIT_CPOL          3U
#define BIT_CPHA          2U
#define BIT_SPR1          1U
#define BIT_SPR0          0U

#define BIT_SPIF          7U
#define BIT_WCOL          6U
#define BIT_SPI2X         0U

/* --- Analog Comparator (Section 23.3) --- */
#define REG_ACSR          PSV_MMIO8(0x50U)
#define BIT_ACD           7U
#define BIT_ACBG          6U
#define BIT_ACO           5U

/* --- Sleep, Reset Cause, MCU Control & SPM (Sections 10, 11, 26, 27) --- */
#define REG_SMCR          PSV_MMIO8(0x53U)
#define REG_MCUSR         PSV_MMIO8(0x54U)
#define REG_MCUCR         PSV_MMIO8(0x55U)
#define REG_SPMCSR        PSV_MMIO8(0x57U)
#define REG_SPL           PSV_MMIO8(0x5DU)
#define REG_SPH           PSV_MMIO8(0x5EU)
#define REG_SP            PSV_MMIO16(0x5DU)
#define REG_SREG          PSV_MMIO8(0x5FU)

#define BIT_WDRF          3U
#define BIT_BORF          2U
#define BIT_EXTRF         1U
#define BIT_PORF          0U

#define BIT_PUD           4U

#define BIT_SIGRD         5U
#define BIT_BLBSET        3U
#define BIT_SPMEN         0U

/* --- Watchdog Timer & Clock / Power Management (Sections 10, 11.8) --- */
#define REG_WDTCSR        PSV_MMIO8(0x60U)
#define REG_CLKPR         PSV_MMIO8(0x61U)
#define REG_PRR           PSV_MMIO8(0x64U)
#define REG_OSCCAL        PSV_MMIO8(0x66U)

#define BIT_WDIF          7U
#define BIT_WDIE          6U
#define BIT_WDP3          5U
#define BIT_WDCE          4U
#define BIT_WDE           3U
#define BIT_WDP2          2U
#define BIT_WDP1          1U
#define BIT_WDP0          0U

/* --- Interrupt Masks --- */
#define REG_PCICR         PSV_MMIO8(0x68U)
#define REG_EICRA         PSV_MMIO8(0x69U)
#define REG_PCMSK0        PSV_MMIO8(0x6BU)
#define REG_PCMSK1        PSV_MMIO8(0x6CU)
#define REG_PCMSK2        PSV_MMIO8(0x6DU)
#define REG_TIMSK0        PSV_MMIO8(0x6EU)
#define REG_TIMSK1        PSV_MMIO8(0x6FU)
#define REG_TIMSK2        PSV_MMIO8(0x70U)

#define BIT_ICIE1         5U
#define BIT_OCIE1B        2U
#define BIT_OCIE1A        1U
#define BIT_TOIE1         0U

/* --- 10-bit SAR ADC (Section 24.9) --- */
#define REG_ADCL          PSV_MMIO8(0x78U)
#define REG_ADCH          PSV_MMIO8(0x79U)
#define REG_ADCW          PSV_MMIO16(0x78U)
#define REG_ADCSRA        PSV_MMIO8(0x7AU)
#define REG_ADCSRB        PSV_MMIO8(0x7BU)
#define REG_ADMUX         PSV_MMIO8(0x7CU)
#define REG_DIDR0         PSV_MMIO8(0x7EU)
#define REG_DIDR1         PSV_MMIO8(0x7FU)

#define BIT_ADEN          7U
#define BIT_ADSC          6U
#define BIT_ADATE         5U
#define BIT_ADIF          4U
#define BIT_ADIE          3U

#define BIT_REFS1         7U
#define BIT_REFS0         6U
#define BIT_ADLAR         5U

/* --- 16-bit Timer/Counter1 with Input Capture Unit (Section 16.11) --- */
#define REG_TCCR1A        PSV_MMIO8(0x80U)
#define REG_TCCR1B        PSV_MMIO8(0x81U)
#define REG_TCCR1C        PSV_MMIO8(0x82U)
#define REG_TCNT1L        PSV_MMIO8(0x84U)
#define REG_TCNT1H        PSV_MMIO8(0x85U)
#define REG_TCNT1         PSV_MMIO16(0x84U)
#define REG_ICR1L         PSV_MMIO8(0x86U)
#define REG_ICR1H         PSV_MMIO8(0x87U)
#define REG_ICR1          PSV_MMIO16(0x86U)
#define REG_OCR1A         PSV_MMIO16(0x88U)
#define REG_OCR1B         PSV_MMIO16(0x8AU)

/* --- 8-bit Timer/Counter2 with PWM & Async Operation (Section 18.11) --- */
#define REG_TCCR2A        PSV_MMIO8(0xB0U)
#define REG_TCCR2B        PSV_MMIO8(0xB1U)
#define REG_TCNT2         PSV_MMIO8(0xB2U)
#define REG_OCR2A         PSV_MMIO8(0xB3U)
#define REG_OCR2B         PSV_MMIO8(0xB4U)
#define REG_ASSR          PSV_MMIO8(0xB6U)

/* --- 2-Wire Serial Interface / I2C (TWI, Section 22.9) --- */
#define REG_TWBR          PSV_MMIO8(0xB8U)
#define REG_TWSR          PSV_MMIO8(0xB9U)
#define REG_TWAR          PSV_MMIO8(0xBAU)
#define REG_TWDR          PSV_MMIO8(0xBBU)
#define REG_TWCR          PSV_MMIO8(0xBCU)
#define REG_TWAMR         PSV_MMIO8(0xBDU)

#define BIT_TWINT         7U
#define BIT_TWEA          6U
#define BIT_TWSTA         5U
#define BIT_TWSTO         4U
#define BIT_TWWC          3U
#define BIT_TWEN          2U
#define BIT_TWIE          0U

#define BIT_ICNC1         7U
#define BIT_ICES1         6U
#define BIT_WGM13         4U
#define BIT_WGM12         3U
#define BIT_CS12          2U
#define BIT_CS11          1U
#define BIT_CS10          0U

/* --- USART0 (Section 20.11) --- */
#define REG_UCSR0A        PSV_MMIO8(0xC0U)
#define REG_UCSR0B        PSV_MMIO8(0xC1U)
#define REG_UCSR0C        PSV_MMIO8(0xC2U)
#define REG_UBRR0L        PSV_MMIO8(0xC4U)
#define REG_UBRR0H        PSV_MMIO8(0xC5U)
#define REG_UBRR0         PSV_MMIO16(0xC4U)
#define REG_UDR0          PSV_MMIO8(0xC6U)

#define BIT_RXC0          7U
#define BIT_TXC0          6U
#define BIT_UDRE0         5U
#define BIT_FE0           4U
#define BIT_DOR0          3U
#define BIT_UPE0          2U
#define BIT_U2X0          1U
#define BIT_MPCM0         0U

#define BIT_RXCIE0        7U
#define BIT_TXCIE0        6U
#define BIT_UDRIE0        5U
#define BIT_RXEN0         4U
#define BIT_TXEN0         3U
#define BIT_UCSZ02        2U

#define BIT_UCSZ01        2U
#define BIT_UCSZ00        1U

/* --- Silicon Memory Map Constants (ATmega328P) --- */
#define ATMEGA328P_FLASH_ORIGIN     0x0000UL
#define ATMEGA328P_FLASH_SIZE       0x8000UL   /* 32 KiB Flash (16K x 16-bit words) */
#define ATMEGA328P_OPTIBOOT_BASE    0x7E00UL   /* 512-byte Optiboot region */
#define ATMEGA328P_SRAM_ORIGIN      0x0100U    /* Internal 2 KiB SRAM starts after 0x00FF ext I/O */
#define ATMEGA328P_SRAM_END         0x08FFU    /* Top of 2 KiB SRAM (initial SP = 0x08FF) */
#define ATMEGA328P_SRAM_SIZE        2048U
#define ATMEGA328P_EEPROM_SIZE      1024U

#ifndef F_CPU
#define F_CPU 16000000UL
#endif

#endif /* UNO_PSV_ATMEGA328P_REGS_H */
