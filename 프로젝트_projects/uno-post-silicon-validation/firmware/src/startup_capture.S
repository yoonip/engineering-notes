/*
 * Bare-Metal .init0 Early Reset Forensics & 4-Cycle Watchdog Disarm Hook
 *
 * Executes immediately after vector 0x0000 BEFORE avr-libc .init2/.init4 clears registers or .bss:
 *   1. Captures CPU register r2 (where Optiboot v4.4+ passes the pre-bootloader MCUSR value).
 *   2. Captures raw hardware MCUSR (I/O 0x34 / MMIO 0x54) and clears it to 0x00.
 *   3. Executes the mandatory 4-cycle timed WDTCSR (MMIO 0x60) unlock sequence to clear WDE & WDIE,
 *      preventing ATmega328P post-WDRF 16 ms infinite boot-reset loops (DS40002061B Section 11.8.2).
 */

    .section .noinit_blackbox, "aw", @nobits
    .global g_early_optiboot_r2
    .global g_early_mcusr_raw
g_early_optiboot_r2:
    .space 1
g_early_mcusr_raw:
    .space 1

    .section .init0, "ax", @progbits
    .global __psv_init0_capture
__psv_init0_capture:
    cli
    sts     g_early_optiboot_r2, r2
    in      r24, 0x34                   /* Read MCUSR (I/O 0x34 == MMIO 0x54) */
    sts     g_early_mcusr_raw, r24
    eor     r1, r1                      /* Guarantee r1 == 0 */
    out     0x34, r1                    /* Clear MCUSR before clearing WDE */
    ldi     r24, (1 << 4) | (1 << 3)    /* WDCE (bit 4) | WDE (bit 3) */
    sts     0x60, r24                   /* WDTCSR timed write cycle 0 */
    sts     0x60, r1                    /* WDTCSR = 0x00 within 2 cycles (< 4-cycle hardware limit) */
