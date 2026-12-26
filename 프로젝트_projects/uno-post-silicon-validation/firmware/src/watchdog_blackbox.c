#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Persistent Post-Mortem Blackbox in .noinit_blackbox (0x800102 .. 0x800119)
 * Preserved across warm, external, and Watchdog System Resets.
 */
struct psv_crash_blackbox g_blackbox __attribute__((section(".noinit_blackbox")));
volatile uint8_t g_wdt_metrology_active   = 0U;
volatile uint8_t g_wdt_sleep_probe_active = 0U;
volatile uint8_t g_wdt_sleep_edge_seen    = 0U;

static uint16_t blackbox_compute_crc(const struct psv_crash_blackbox *bb)
{
    return psv_crc16_ccitt((const uint8_t *)bb, (uint16_t)(sizeof(*bb) - sizeof(uint16_t)));
}

void psv_blackbox_boot_init(void)
{
    uint8_t merged_reset = (uint8_t)(g_early_mcusr_raw | g_early_optiboot_r2);
    uint16_t expected_crc = blackbox_compute_crc(&g_blackbox);

    if (g_blackbox.magic != PSV_BLACKBOX_MAGIC || g_blackbox.crc16 != expected_crc) {
        /* Cold power-on or uninitialized SRAM: initialize clean blackbox */
        uint8_t *p = (uint8_t *)&g_blackbox;
        uint16_t i;
        for (i = 0U; i < sizeof(g_blackbox); ++i) {
            p[i] = 0U;
        }
        g_blackbox.magic = PSV_BLACKBOX_MAGIC;
        g_blackbox.boot_count = 1UL;
    } else {
        /* Valid warm / Watchdog reset blackbox recovered intact from .noinit SRAM! */
        g_blackbox.boot_count += 1UL;
    }

    g_blackbox.last_mcusr = merged_reset;
    g_blackbox.crc16 = blackbox_compute_crc(&g_blackbox);
}

void psv_blackbox_read(struct psv_crash_blackbox *out, uint8_t clear_after)
{
    uint8_t sreg = REG_SREG;
    cli();
    *out = g_blackbox;
    if (clear_after) {
        g_blackbox.wdt_trap_count = 0U;
        g_blackbox.interrupted_pc_word = 0U;
        g_blackbox.interrupted_sp = 0U;
        g_blackbox.interrupted_sreg = 0U;
        g_blackbox.fault_tag = 0U;
        g_blackbox.trap_tcnt1_ticks = 0UL;
        g_blackbox.crc16 = blackbox_compute_crc(&g_blackbox);
    }
    REG_SREG = sreg;
}

/*
 * C helper invoked from naked WDT_vect ISR with exact pre-prologue SP and SREG.
 * On ATmega328P (2-byte word PC), hardware pushes PCL at (SP_entry + 2) and PCH at (SP_entry + 1).
 */
void __attribute__((used)) psv_wdt_isr_c_handler(uint16_t sp_at_entry, uint8_t sreg_at_entry)
{
    if (g_wdt_sleep_probe_active) {
        REG_WDTCSR |= (uint8_t)(1U << BIT_WDIE);
        g_wdt_sleep_edge_seen = 1U;
        return;
    }
    if (g_wdt_metrology_active) {
        /* Re-arm WDIE immediately (hardware auto-clears WDIE on vector entry) */
        REG_WDTCSR |= (uint8_t)(1U << BIT_WDIE);
        psv_wdt_metrology_tick_isr();
        return;
    }

    /* Stage-1 Post-Mortem Watchdog Crash Trap (WDIE=1, WDE=1 -> hardware just cleared WDIE, leaving WDE=1) */
    uint8_t pch = *(const volatile uint8_t *)(uintptr_t)(sp_at_entry + 1U);
    uint8_t pcl = *(const volatile uint8_t *)(uintptr_t)(sp_at_entry + 2U);

    g_blackbox.magic = PSV_BLACKBOX_MAGIC;
    g_blackbox.wdt_trap_count += 1U;
    g_blackbox.interrupted_pc_word = (uint16_t)(((uint16_t)pch << 8) | (uint16_t)pcl);
    g_blackbox.interrupted_sp = (uint16_t)(sp_at_entry + 2U);
    g_blackbox.interrupted_sreg = sreg_at_entry;
    g_blackbox.last_cmd_opcode = g_current_cmd;
    g_blackbox.trap_tcnt1_ticks = psv_uptime_ticks();
    g_blackbox.crc16 = blackbox_compute_crc(&g_blackbox);

    /*
     * Do NOT set WDIE again: with WDE=1 and WDIE=0, the next WDT timeout triggers
     * Stage-2 Physical Silicon System Reset cleanly after sealing the .noinit blackbox!
     */
}

/*
 * Naked Watchdog Interrupt Vector (Vector 6)
 * Captures exact hardware SP before any register is pushed so *(SP+1):*(SP+2) is the exact return PC.
 */
ISR(WDT_vect, ISR_NAKED)
{
    __asm__ __volatile__(
        "push r24\n\t"
        "in   r24, 0x3F\n\t"        /* Save SREG (I/O 0x3F) in r24 temporarily */
        "push r24\n\t"
        "push r0\n\t"
        "push r1\n\t"
        "eor  r1, r1\n\t"
        "push r18\n\t"
        "push r19\n\t"
        "push r20\n\t"
        "push r21\n\t"
        "push r22\n\t"
        "push r23\n\t"
        "push r25\n\t"
        "push r26\n\t"
        "push r27\n\t"
        "push r30\n\t"
        "push r31\n\t"
        /* We pushed 15 bytes above. Original SP_at_entry = current_SP + 15 */
        "in   r24, 0x3D\n\t"        /* SPL */
        "in   r25, 0x3E\n\t"        /* SPH */
        "adiw r24, 15\n\t"          /* Arg 1 (r25:r24) = exact SP_at_entry */
        /* Read saved SREG from (SP_at_entry - 1) -> load via Z */
        "movw r30, r24\n\t"
        "sbiw r30, 1\n\t"
        "ld   r22, Z\n\t"           /* Arg 2 (r22) = exact SREG at entry */
        "rcall psv_wdt_isr_c_handler\n\t"
        "pop  r31\n\t"
        "pop  r30\n\t"
        "pop  r27\n\t"
        "pop  r26\n\t"
        "pop  r25\n\t"
        "pop  r23\n\t"
        "pop  r22\n\t"
        "pop  r21\n\t"
        "pop  r20\n\t"
        "pop  r19\n\t"
        "pop  r18\n\t"
        "pop  r1\n\t"
        "pop  r0\n\t"
        "pop  r24\n\t"
        "out  0x3F, r24\n\t"        /* Restore SREG */
        "pop  r24\n\t"
        "reti\n\t"
    );
}

/*
 * Deliberate CPU deadlock target function for Stage-8 Post-Mortem Fault Injection.
 * Marked noinline + used so avr-addr2line resolves its exact ELF symbol & line number.
 */
void __attribute__((noinline, used, noreturn)) psv_fault_deadlock_target(uint8_t fault_tag)
{
    g_blackbox.fault_tag = fault_tag;
    g_blackbox.crc16 = blackbox_compute_crc(&g_blackbox);
    sei();
    for (;;) {
        __asm__ __volatile__("nop\n\t" ::: "memory");
    }
}

void __attribute__((noreturn)) psv_fault_arm_and_hang(uint8_t fault_tag)
{
    /* Arm Dual-Stage Watchdog: WDIE=1 (Stage-1 trap at 64 ms) + WDE=1 (Stage-2 silicon reset at +64 ms) */
    uint8_t wdt_cfg = (uint8_t)((1U << BIT_WDIF) | (1U << BIT_WDIE) | (1U << BIT_WDE) | (1U << BIT_WDP1));
    cli();
    __asm__ __volatile__(
        "wdr\n\t"
        "ldi r18, %[unlock]\n\t"
        "sts 0x60, r18\n\t"
        "sts 0x60, %[cfg]\n\t"
        :
        : [unlock] "M" ((1U << BIT_WDCE) | (1U << BIT_WDE)),
          [cfg]    "r" (wdt_cfg)
        : "r18", "memory"
    );
    psv_fault_deadlock_target(fault_tag);
}
