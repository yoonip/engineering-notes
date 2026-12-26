#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Dedicated 512-byte (4,096-bit) SRAM BIST Arena placed in .march_arena by custom linker script.
 */
#define MARCH_ARENA_BYTES 512U
static volatile uint8_t g_march_arena[MARCH_ARENA_BYTES] __attribute__((section(".march_arena"), used));

extern uint8_t __march_arena_end;

/* Read arbitrary Program Flash byte [0x0000..0x7FFF] via LPM instruction */
uint8_t psv_flash_read_byte(uint16_t flash_addr)
{
    uint8_t val;
    __asm__ __volatile__(
        "lpm %[out], Z\n\t"
        : [out] "=r" (val)
        : "z" (flash_addr)
    );
    return val;
}

/* Read Signature Row byte (SIGRD | SPMEN = 0x21) via timed SPMCSR + LPM */
static uint8_t spm_read_sig_byte(uint16_t sig_addr)
{
    uint8_t sreg = REG_SREG;
    uint8_t val;
    uint8_t cmd = (uint8_t)((1U << BIT_SIGRD) | (1U << BIT_SPMEN));
    cli();
    __asm__ __volatile__(
        "out 0x37, %[cmd]\n\t"      /* I/O 0x37 == SPMCSR (MMIO 0x57) */
        "lpm %[out], Z\n\t"
        : [out] "=r" (val)
        : [cmd] "r" (cmd), "z" (sig_addr)
    );
    REG_SREG = sreg;
    return val;
}

/* Read Fuse / Lock byte (BLBSET | SPMEN = 0x09) via timed SPMCSR + LPM */
static uint8_t spm_read_fuse_lock(uint16_t z_addr)
{
    uint8_t sreg = REG_SREG;
    uint8_t val;
    uint8_t cmd = (uint8_t)((1U << BIT_BLBSET) | (1U << BIT_SPMEN));
    cli();
    __asm__ __volatile__(
        "out 0x37, %[cmd]\n\t"
        "lpm %[out], Z\n\t"
        : [out] "=r" (val)
        : [cmd] "r" (cmd), "z" (z_addr)
    );
    REG_SREG = sreg;
    return val;
}

/* Non-destructive EEPROM byte read (Section 8.6.3) */
uint8_t psv_eeprom_read_byte(uint16_t ee_addr)
{
    uint8_t sreg = REG_SREG;
    uint8_t val;
    while (REG_EECR & (1U << BIT_EEPE)) {
        /* Wait if any prior EEPROM write is in progress */
    }
    cli();
    REG_EEAR = (uint16_t)(ee_addr & 0x03FFU);
    REG_EECR |= (uint8_t)(1U << BIT_EERE);
    val = REG_EEDR;
    REG_SREG = sreg;
    return val;
}

void psv_collect_silicon_id(struct psv_rsp_silicon_id *out, uint8_t boot_osccal)
{
    uint16_t i;
    uint16_t crc = 0xFFFFU;

    for (i = 0U; i < 32U; ++i) {
        out->sig_row[i] = spm_read_sig_byte(i);
    }
    out->dev_sig[0] = out->sig_row[0]; /* 0x1E */
    out->dev_sig[1] = out->sig_row[2]; /* 0x95 */
    out->dev_sig[2] = out->sig_row[4]; /* 0x0F */

    out->fuse_low   = spm_read_fuse_lock(0x0000U);
    out->lock_bits  = spm_read_fuse_lock(0x0001U);
    out->fuse_ext   = spm_read_fuse_lock(0x0002U);
    out->fuse_high  = spm_read_fuse_lock(0x0003U);
    out->osccal_factory = boot_osccal;

    /* Compute CRC-16-CCITT over live 512B Application Vector Table & .init0 [0x0000..0x01FF]
     * (Note: 0x7E00..0x7FFF is hardware-protected from App LPM when BLB1 Lock = 0xCF)
     */
    for (i = 0U; i < 512U; ++i) {
        uint8_t b = psv_flash_read_byte(i);
        uint8_t bit;
        crc ^= (uint16_t)b << 8;
        for (bit = 0U; bit < 8U; ++bit) {
            crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
        }
    }
    out->optiboot_crc16 = crc;
}

/*
 * 6-Element Bit-Oriented March C- SRAM BIST (10N bit operations over 4,096 6T SRAM bit cells):
 *   M0: up/down (w0)
 *   M1: up      (r0, w1)
 *   M2: up      (r1, w0)
 *   M3: down    (r0, w1)
 *   M4: down    (r1, w0)
 *   M5: up/down (r0)
 * When inject_fault != 0, flips bit 5 at byte index 0x0137 right before M2 to verify fault detection.
 */
static uint8_t run_march_c_minus(uint8_t inject_fault, uint16_t *fail_addr_out)
{
    uint16_t idx;
    uint8_t bit;

    *fail_addr_out = 0U;

    /* M0: Write 0 to all cells ascending */
    for (idx = 0U; idx < MARCH_ARENA_BYTES; ++idx) {
        g_march_arena[idx] = 0x00U;
    }

    /* M1: Ascending (r0, w1) bit-by-bit */
    for (idx = 0U; idx < MARCH_ARENA_BYTES; ++idx) {
        uint8_t expected = 0x00U;
        for (bit = 0U; bit < 8U; ++bit) {
            uint8_t mask = (uint8_t)(1U << bit);
            if (g_march_arena[idx] != expected) {
                *fail_addr_out = (uint16_t)(uintptr_t)&g_march_arena[idx];
                return 0U;
            }
            expected = (uint8_t)(expected | mask);
            g_march_arena[idx] = expected;
        }
    }

    if (inject_fault) {
        /* Negative control: corrupt bit 5 at arena offset 0x0137 (1->0 transition fault) */
        g_march_arena[0x0137U] ^= (uint8_t)(1U << 5U);
    }

    /* M2: Ascending (r1, w0) bit-by-bit */
    for (idx = 0U; idx < MARCH_ARENA_BYTES; ++idx) {
        uint8_t expected = 0xFFU;
        for (bit = 0U; bit < 8U; ++bit) {
            uint8_t mask = (uint8_t)(1U << bit);
            if (g_march_arena[idx] != expected) {
                *fail_addr_out = (uint16_t)(uintptr_t)&g_march_arena[idx];
                return 0U;
            }
            expected = (uint8_t)(expected & (uint8_t)~mask);
            g_march_arena[idx] = expected;
        }
    }

    /* M3: Descending (r0, w1) bit-by-bit */
    for (idx = MARCH_ARENA_BYTES; idx > 0U; --idx) {
        uint16_t k = (uint16_t)(idx - 1U);
        uint8_t expected = 0x00U;
        for (bit = 8U; bit > 0U; --bit) {
            uint8_t mask = (uint8_t)(1U << (bit - 1U));
            if (g_march_arena[k] != expected) {
                *fail_addr_out = (uint16_t)(uintptr_t)&g_march_arena[k];
                return 0U;
            }
            expected = (uint8_t)(expected | mask);
            g_march_arena[k] = expected;
        }
    }

    /* M4: Descending (r1, w0) bit-by-bit */
    for (idx = MARCH_ARENA_BYTES; idx > 0U; --idx) {
        uint16_t k = (uint16_t)(idx - 1U);
        uint8_t expected = 0xFFU;
        for (bit = 8U; bit > 0U; --bit) {
            uint8_t mask = (uint8_t)(1U << (bit - 1U));
            if (g_march_arena[k] != expected) {
                *fail_addr_out = (uint16_t)(uintptr_t)&g_march_arena[k];
                return 0U;
            }
            expected = (uint8_t)(expected & (uint8_t)~mask);
            g_march_arena[k] = expected;
        }
    }

    /* M5: Final read-verify all 0 */
    for (idx = 0U; idx < MARCH_ARENA_BYTES; ++idx) {
        if (g_march_arena[idx] != 0x00U) {
            *fail_addr_out = (uint16_t)(uintptr_t)&g_march_arena[idx];
            return 0U;
        }
    }

    return 1U;
}

/*
 * Deterministic Hardware Multiplier + Barrel/ALU Golden Signature
 * Exercises AVR 8x8 hardware multiplier (MUL/MULS), carry chains, shifts, and XOR mixing.
 */
static uint32_t compute_alu_golden_signature(void)
{
    uint32_t acc = 0x243F6A88UL;
    uint16_t i;
    for (i = 1U; i <= 256U; ++i) {
        uint32_t x = (uint32_t)i * 0x9E37UL;
        acc ^= (x << (i & 7U)) | (x >> (32U - (i & 7U)));
        acc = (acc * 1664525UL) + 1013904223UL;
    }
    return acc;
}

void psv_run_bist(struct psv_rsp_bist *out)
{
    uint16_t neg_fail_addr = 0U;
    uint8_t neg_res;
    uint16_t i;
    uint16_t crc;
    uint16_t sp_now;
    uint32_t t_start = psv_uptime_ticks();
    uint16_t tcnt_start = REG_TCNT1;

    out->sram_bytes_tested = MARCH_ARENA_BYTES;
    out->march_pass = run_march_c_minus(0U, &out->first_fail_addr);

    /* Run fault-injected negative control and confirm exact address match */
    neg_res = run_march_c_minus(1U, &neg_fail_addr);
    out->fault_inject_pass = (neg_res == 0U &&
                              neg_fail_addr == (uint16_t)(uintptr_t)&g_march_arena[0x0137U]) ? 1U : 0U;

    out->alu_golden_sig = compute_alu_golden_signature();

    /* CRC-16 over first 4 KiB of Application Flash */
    crc = 0xFFFFU;
    for (i = 0U; i < 4096U; ++i) {
        uint8_t b = psv_flash_read_byte(i);
        uint8_t bit;
        crc ^= (uint16_t)b << 8;
        for (bit = 0U; bit < 8U; ++bit) {
            crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
        }
    }
    out->flash_app_crc16 = crc;

    /* CRC-16 over first 256 B of EEPROM */
    crc = 0xFFFFU;
    for (i = 0U; i < 256U; ++i) {
        uint8_t b = psv_eeprom_read_byte(i);
        uint8_t bit;
        crc ^= (uint16_t)b << 8;
        for (bit = 0U; bit < 8U; ++bit) {
            crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
        }
    }
    out->eeprom_crc16 = crc;

    {
        uint32_t ovr_delta = psv_uptime_ticks() - t_start;
        uint16_t tcnt_now = REG_TCNT1;
        uint32_t total_cycles = (ovr_delta << 16) + (uint32_t)tcnt_now - (uint32_t)tcnt_start;
        out->bist_cycles_t1 = (uint16_t)(total_cycles >> 6); /* 4 us ticks (cycles / 64) */
    }

    sp_now = REG_SP;
    if (sp_now > (uint16_t)(uintptr_t)&__march_arena_end) {
        out->stack_headroom_b = (uint16_t)(sp_now - (uint16_t)(uintptr_t)&__march_arena_end);
    } else {
        out->stack_headroom_b = 0U;
    }
    out->reserved = 0U;
}
