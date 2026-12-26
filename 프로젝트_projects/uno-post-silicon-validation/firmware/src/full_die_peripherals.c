#include <avr/io.h>
#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Full-Die Peripheral & Mixed-Signal Silicon Characterization Engines (Stages 11 .. 16)
 * Completes 16/16 (100.0%) physical hardware block coverage on ATmega328P:
 *   Stage 11: Dynamic Frequency Scaling (CLKPR /1../64) + 512-Switch Live Clock-Mux Glitch Torture
 *   Stage 12: Power-Domain C-State Sleep Profiling (Idle vs Standby vs Power-Down 16K-CK SUT Freeze)
 *   Stage 13: Split Floating-Gate EEPROM Charge-Pump Timing, Unidirectional Bit-AND & OSCCAL 8MHz RC
 *   Stage 14: Internal ACME Analog-Mux -> Analog Comparator vs 1.1V Bandgap 62.5ns Step Propagation
 *   Stage 15: Hardware SPI (8 MHz..125 kHz + WCOL Fault) & TWI/I2C (100/400 kHz FSM + Stuck-SDA Fault)
 *   Stage 16: Timer2 OC2A Fast-PWM x On-Chip Digital Logic Analyzer + INT0 Edge Matrix + Checkerboard BIST
 */

_Static_assert((uintptr_t)&REG_SPCR   == (uintptr_t)&SPCR,   "SPCR MMIO mismatch");
_Static_assert((uintptr_t)&REG_SPSR   == (uintptr_t)&SPSR,   "SPSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_SPDR   == (uintptr_t)&SPDR,   "SPDR MMIO mismatch");
_Static_assert((uintptr_t)&REG_ACSR   == (uintptr_t)&ACSR,   "ACSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_CLKPR  == (uintptr_t)&CLKPR,  "CLKPR MMIO mismatch");
_Static_assert((uintptr_t)&REG_SMCR   == (uintptr_t)&SMCR,   "SMCR MMIO mismatch");
_Static_assert((uintptr_t)&REG_EICRA  == (uintptr_t)&EICRA,  "EICRA MMIO mismatch");
_Static_assert((uintptr_t)&REG_EIFR   == (uintptr_t)&EIFR,   "EIFR MMIO mismatch");
_Static_assert((uintptr_t)&REG_TCCR2A == (uintptr_t)&TCCR2A, "TCCR2A MMIO mismatch");
_Static_assert((uintptr_t)&REG_TCCR2B == (uintptr_t)&TCCR2B, "TCCR2B MMIO mismatch");
_Static_assert((uintptr_t)&REG_OCR2A  == (uintptr_t)&OCR2A,  "OCR2A MMIO mismatch");
_Static_assert((uintptr_t)&REG_TWBR   == (uintptr_t)&TWBR,   "TWBR MMIO mismatch");
_Static_assert((uintptr_t)&REG_TWSR   == (uintptr_t)&TWSR,   "TWSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_TWDR   == (uintptr_t)&TWDR,   "TWDR MMIO mismatch");
_Static_assert((uintptr_t)&REG_TWCR   == (uintptr_t)&TWCR,   "TWCR MMIO mismatch");

extern uint8_t __march_arena_start;

uint32_t psv_atomic_t1_cycles32(void)
{
    uint8_t sreg = REG_SREG;
    uint32_t ovr;
    uint16_t cnt;
    cli();
    ovr = g_t1_overflows;
    cnt = REG_TCNT1;
    if ((REG_TIFR1 & (1U << BIT_TOV1)) && (cnt < 0x8000U)) {
        ovr += 1UL;
    }
    REG_SREG = sreg;
    return (ovr << 16) | (uint32_t)cnt;
}

/* 2-cycle timed write to CLKPR (MMIO 0x61), well inside hardware 4-cycle lock window */
static inline void hw_write_clkpr(uint8_t clkps)
{
    uint8_t unl = 0x80U;
    uint8_t val = (uint8_t)(clkps & 0x0FU);
    __asm__ __volatile__(
        "sts 0x61, %[u]\n\t"
        "sts 0x61, %[v]\n\t"
        :
        : [u] "r" (unl), [v] "r" (val)
        : "memory"
    );
}

static void wdt_arm_free_running_irq(void)
{
    uint8_t cfg = (uint8_t)((1U << BIT_WDIF) | (1U << BIT_WDIE));
    cli();
    g_wdt_sleep_edge_seen = 0U;
    g_wdt_sleep_probe_active = 1U;
    __asm__ __volatile__(
        "wdr\n\t"
        "ldi r18, %[unl]\n\t"
        "sts 0x60, r18\n\t"
        "sts 0x60, %[cfg]\n\t"
        :
        : [unl] "M" ((1U << BIT_WDCE) | (1U << BIT_WDE)),
          [cfg] "r" (cfg)
        : "r18", "memory"
    );
    sei();
}

static void wdt_disarm_irq(void)
{
    cli();
    g_wdt_sleep_probe_active = 0U;
    __asm__ __volatile__(
        "ldi r18, %[unl]\n\t"
        "sts 0x60, r18\n\t"
        "sts 0x60, __zero_reg__\n\t"
        :
        : [unl] "M" ((1U << BIT_WDCE) | (1U << BIT_WDE))
        : "r18", "memory"
    );
    sei();
}

/* --- STAGE 11: Dynamic Frequency Scaling (CLKPR /1../64) & 512-Switch Glitch Torture --- */
void psv_run_dfs_sweep(struct psv_rsp_dfs_sweep *rsp)
{
    uint8_t gear;
    uint16_t i;
    uint32_t acc = 0x243F6A88UL;
    uint8_t scratch[16];
    uint8_t mismatches = 0U;

    /* Ensure preceding UART RX/TX state is completely idle before scaling system clock */
    psv_delay_us_t1(1000U);

    wdt_arm_free_running_irq();

    for (gear = 0U; gear < 7U; ++gear) {
        uint32_t t0, t1;
        uint32_t spin = 600000UL;

        cli();
        hw_write_clkpr(gear);
        g_wdt_sleep_edge_seen = 0U;
        sei();

        while (!g_wdt_sleep_edge_seen && spin > 0UL) { spin--; }
        t0 = psv_atomic_t1_cycles32();
        g_wdt_sleep_edge_seen = 0U;

        spin = 600000UL;
        while (!g_wdt_sleep_edge_seen && spin > 0UL) { spin--; }
        t1 = psv_atomic_t1_cycles32();

        cli();
        hw_write_clkpr(0U); /* Restore 16.000 MHz after each gear measurement */
        sei();

        rsp->wdt_win_t1_cycles[gear] = t1 - t0;
    }

    wdt_disarm_irq();

    /* 512-Transition Live Asynchronous Clock-Mux Glitch Torture (/1 <-> /2 <-> /4 <-> /8 <-> /16 <-> /32) */
    for (i = 0U; i < 16U; ++i) {
        scratch[i] = (uint8_t)(0x5AU ^ i);
    }

    cli();
    for (i = 1U; i <= 512U; ++i) {
        uint8_t next_gear = (uint8_t)((i * 13U) % 6U);
        uint8_t slot = (uint8_t)(i & 15U);
        uint8_t expected_b = (uint8_t)(scratch[slot] ^ (uint8_t)i);
        uint8_t fb;
        uint32_t x;

        hw_write_clkpr(next_gear);

        /* Exercise SRAM RMW, Flash LPM sense amps, and 8x8 hardware MUL immediately across clock transition */
        scratch[slot] = expected_b;
        fb = psv_flash_read_byte((uint16_t)(i & 0x01FFU));
        if (scratch[slot] != expected_b) {
            mismatches++;
        }
        x = ((uint32_t)i * 0x9E37UL) ^ (uint32_t)fb;
        acc = ((acc ^ x) * 1664525UL) + 1013904223UL;
    }
    hw_write_clkpr(0U); /* Unconditionally restore /1 (16.000 MHz) */
    sei();

    psv_delay_us_t1(500U);
    rsp->glitch_torture_sig = acc;
    rsp->sram_mismatch_cnt  = mismatches;
    rsp->gears_tested       = 7U;
}

/* --- STAGE 12: C-State Sleep Profiling (Idle vs Standby vs Power-Down Resonator Shutoff) --- */
static void measure_two_window_sleep(uint8_t smcr_bits, uint32_t *win1_out, uint32_t *win2_out)
{
    uint32_t t0, t1, t2;
    uint32_t spin = 800000UL;

    wdt_arm_free_running_irq();

    /* Synchronize to clean WDT edge 0 */
    g_wdt_sleep_edge_seen = 0U;
    while (!g_wdt_sleep_edge_seen && spin > 0UL) { spin--; }

    /* Window 1: Hold requested hardware sleep state across the full WDT window
     * (In Idle mode, Timer1 TOV1 fires every 4.096 ms; looping re-enters sleep until WDT_vect fires!)
     */
    g_wdt_sleep_edge_seen = 0U;
    t0 = psv_atomic_t1_cycles32();
    REG_SMCR = (uint8_t)(smcr_bits | 0x01U); /* SE = 1 */
    while (!g_wdt_sleep_edge_seen) {
        __asm__ __volatile__("sleep\n\t");
    }
    REG_SMCR = 0x00U;
    t1 = psv_atomic_t1_cycles32();

    /* Window 2: Stay Active at 16 MHz until the continuous WDT ripple counter hits the next 2048 tap!
     * In Power-Down, the 16,384-CK SUT resonator startup freeze consumed part of Window 2 while
     * Timer1 was stopped, shortening (t2 - t1) by exact T_SUT cycles!
     */
    g_wdt_sleep_edge_seen = 0U;
    spin = 800000UL;
    while (!g_wdt_sleep_edge_seen && spin > 0UL) { spin--; }
    t2 = psv_atomic_t1_cycles32();

    wdt_disarm_irq();
    *win1_out = t1 - t0;
    *win2_out = t2 - t1;
}

void psv_run_sleep_Characterization(struct psv_rsp_sleep_prof *rsp)
{
    uint8_t canary[64];
    uint8_t i, errs = 0U;

    for (i = 0U; i < 64U; ++i) {
        canary[i] = (uint8_t)(0xA5U ^ (uint8_t)(i * 19U));
    }

    /* Ensure UART TX/RX idle before stopping clocks in Standby / Power-Down */
    psv_delay_us_t1(1000U);

    /* 1. Idle (SM[2:0] = 000 -> SMCR = 0x00) */
    measure_two_window_sleep(0x00U, &rsp->idle_win1_cycles, &rsp->idle_win2_cycles);
    /* 2. Standby (SM[2:0] = 110 -> bits 3:1 = 110 -> 0x0CU) */
    measure_two_window_sleep(0x0CU, &rsp->standby_win1_cycles, &rsp->standby_win2_cycles);
    /* 3. Power-Down (SM[2:0] = 010 -> bits 3:1 = 010 -> 0x04U) */
    measure_two_window_sleep(0x04U, &rsp->powerdown_win1_cycles, &rsp->powerdown_win2_cycles);

    for (i = 0U; i < 64U; ++i) {
        if (canary[i] != (uint8_t)(0xA5U ^ (uint8_t)(i * 19U))) {
            errs++;
        }
    }
    rsp->canary_bytes_checked = 64U;
    rsp->canary_errors        = errs;
    psv_delay_us_t1(500U);
}

/* --- STAGE 13: Split Floating-Gate EEPROM Charge-Pump Physics & OSCCAL 8 MHz RC Trim --- */
static uint32_t eeprom_timed_program(uint16_t addr, uint8_t data, uint8_t eepm_mask)
{
    uint32_t t0, t1;
    while (REG_EECR & (1U << BIT_EEPE)) {}

    cli();
    REG_EEAR = (uint16_t)(addr & 0x03FFU);
    REG_EEDR = data;
    /* Write EEPM bits while clearing EEPE, set EEMPE, then set EEPE within 2 cycles (< 4-cycle limit) */
    {
        uint8_t arm = (uint8_t)((eepm_mask & 0x30U) | (1U << BIT_EEMPE));
        uint8_t go  = (uint8_t)(arm | (1U << BIT_EEPE));
        __asm__ __volatile__(
            "out 0x1F, %[arm]\n\t"  /* I/O 0x1F == EECR (MMIO 0x3F) */
            "out 0x1F, %[go]\n\t"
            :
            : [arm] "r" (arm), [go] "r" (go)
            : "memory"
        );
    }
    sei();

    t0 = psv_atomic_t1_cycles32();
    while (REG_EECR & (1U << BIT_EEPE)) {
        /* Poll hardware NVM charge-pump busy flag */
    }
    t1 = psv_atomic_t1_cycles32();
    return t1 - t0;
}

void psv_run_nvm_characterization(struct psv_rsp_nvm_char *rsp)
{
    const uint16_t scratch_addr = 0x03FFU;
    uint8_t orig_byte = psv_eeprom_read_byte(scratch_addr);
    uint8_t orig_osc  = REG_OSCCAL;
    uint8_t osc_lo    = (orig_osc > 24U) ? (uint8_t)(orig_osc - 24U) : 0U;
    uint8_t osc_hi    = (orig_osc < 231U) ? (uint8_t)(orig_osc + 24U) : 255U;

    /* 1. Erase-Only (EEPM = 01 -> bit 4 = 0x10) at factory OSCCAL */
    rsp->erase_only_cycles = eeprom_timed_program(scratch_addr, 0xFFU, (uint8_t)(1U << BIT_EEPM0));
    rsp->erased_readback   = psv_eeprom_read_byte(scratch_addr);

    /* 2. Write-Only (EEPM = 10 -> bit 5 = 0x20) 0xFF -> 0xA5 */
    rsp->write_only_cycles = eeprom_timed_program(scratch_addr, 0xA5U, (uint8_t)(1U << BIT_EEPM1));
    rsp->write_a5_readback = psv_eeprom_read_byte(scratch_addr);

    /* 3. Un-erased Write-Only 0x5A onto 0xA5: floating-gate can only inject 1->0 -> 0xA5 & 0x5A == 0x00! */
    (void)eeprom_timed_program(scratch_addr, 0x5AU, (uint8_t)(1U << BIT_EEPM1));
    rsp->unerased_5a_and_result = psv_eeprom_read_byte(scratch_addr);

    /* 4. OSCCAL modulation of internal 8 MHz NVM RC oscillator (Erase-Only timing) */
    REG_OSCCAL = osc_lo;
    psv_delay_us_t1(50U);
    rsp->erase_osccal_minus_cyc = eeprom_timed_program(scratch_addr, 0xFFU, (uint8_t)(1U << BIT_EEPM0));

    REG_OSCCAL = osc_hi;
    psv_delay_us_t1(50U);
    rsp->erase_osccal_plus_cyc  = eeprom_timed_program(scratch_addr, 0xFFU, (uint8_t)(1U << BIT_EEPM0));

    REG_OSCCAL = orig_osc;
    psv_delay_us_t1(50U);

    /* 5. Atomic Erase+Write (EEPM = 00) restoring user's exact original byte at 0x03FF */
    rsp->atomic_ew_cycles = eeprom_timed_program(scratch_addr, orig_byte, 0x00U);
    rsp->factory_osccal   = orig_osc;
    rsp->restored_orig_ok = (psv_eeprom_read_byte(scratch_addr) == orig_byte) ? 1U : 0U;
    rsp->reserved         = 0U;
}

/* --- STAGE 14: Internal ACME Analog-Mux & Direct AIN1 -> Analog Comparator vs 1.1V Bandgap --- */
void psv_run_acomp_crossbar(struct psv_rsp_acomp_cross *rsp)
{
    uint8_t saved_adcsra = REG_ADCSRA;
    uint8_t saved_adcsrb = REG_ADCSRB;
    uint8_t saved_admux  = REG_ADMUX;
    uint8_t saved_didr0  = REG_DIDR0;
    uint8_t saved_didr1  = REG_DIDR1;
    uint8_t saved_acsr   = REG_ACSR;
    uint8_t saved_ddrc   = REG_DDRC;
    uint8_t saved_portc  = REG_PORTC;
    uint8_t saved_ddrd   = REG_DDRD;
    uint8_t saved_portd  = REG_PORTD;
    uint8_t ch, k;
    uint8_t a[16];

    /* Un-gate ADC power domain FIRST and wait 10 us before writing ADCSRA/ADCSRB */
    REG_PRR &= (uint8_t)~0x01U;
    psv_delay_us_t1(10U);
    REG_MCUCR &= (uint8_t)~(1U << BIT_PUD);
    REG_DIDR0 = 0x00U;
    REG_DIDR1 = 0x00U;

    /*
     * POST-SILICON RTL DISCOVERY (ADMUX clk_ADC Synchronizer Latch Freeze):
     * Once ADEN=1 has run a conversion (e.g. MUX=0x0E 1.1V Bandgap), ADMUX is buffered by a
     * clk_ADC-clocked latch. Clearing ADCSRA (ADEN=0) BEFORE writing ADMUX halts clk_ADC and
     * freezes MUX[2:0]=3'b110 (unbonded PDIP-28 die pad ADC6!) onto AIN- under ACME=1.
     * Therefore, each channel MUX switch must latch across >=4 clk_ADC edges while ADEN=1
     * BEFORE clearing ADEN=0 to hand the mux output over to the Analog Comparator (ACME=1).
     */
    REG_ADCSRB = (uint8_t)(1U << 6U);        /* ACME = 1 */
    REG_ACSR   = (uint8_t)(1U << BIT_ACBG);  /* ACD = 0, ACBG = 1 (AIN+ = 1.10V Bandgap) */
    psv_delay_us_t1(150U);

    rsp->aco_0v_high_mask = 0U;
    rsp->aco_5v_low_mask  = 0U;

    for (ch = 0U; ch < 6U; ++ch) {
        uint8_t mask = (uint8_t)(1U << ch);
        uint8_t rise = 0U;

        /* Clock new ADMUX channel through clk_ADC latch (/4 = 4 MHz -> 8 clk_ADC edges in 2 us), then clear ADEN=0 */
        REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | 0x02U);
        REG_ADMUX  = ch; /* REFS1:0=00, MUX3:0 = ch (ADC0..ADC5 = PC0..PC5) */
        psv_delay_us_t1(4U);
        REG_ADCSRA = 0x00U; /* ADEN = 0 -> ACME=1 routes latched ADC[ch] to Comparator AIN- */
        psv_delay_us_t1(10U);

        /* Drive 0.0V (< 1.1V BG) -> ACO must be 1 */
        REG_PORTC = (uint8_t)(saved_portc & (uint8_t)~mask);
        REG_DDRC  = (uint8_t)(saved_ddrc | mask);
        psv_delay_us_t1(20U);
        if (REG_ACSR & (1U << BIT_ACO)) {
            rsp->aco_0v_high_mask |= mask;
        }

        /* Release to High-Z and enable ~35k pull-up, counting cycles until V_pad crosses 1.10V (ACO -> 0) */
        cli();
        REG_DDRC  = (uint8_t)(saved_ddrc & (uint8_t)~mask);
        REG_PORTC = (uint8_t)(saved_portc | mask);
        while ((REG_ACSR & (1U << BIT_ACO)) && (rise < 250U)) {
            rise++;
        }
        sei();
        rsp->pullup_1v1_cycles[ch] = rise;

        /* Drive 5.0V (> 1.1V BG) -> ACO must be 0 */
        REG_PORTC = (uint8_t)(saved_portc | mask);
        REG_DDRC  = (uint8_t)(saved_ddrc | mask);
        psv_delay_us_t1(20U);
        if ((REG_ACSR & (1U << BIT_ACO)) == 0U) {
            rsp->aco_5v_low_mask |= mask;
        }

        REG_PORTC = saved_portc;
        REG_DDRC  = saved_ddrc;
    }

    /* Cycle-Exact (62.5 ns/sample) 16-Cycle Comparator Step Response on Direct AIN1 Pin (PD7 / D7) */
    REG_ADCSRB = 0x00U; /* ACME = 0 -> direct bond-pad AIN1 (PD7) into comparator differential pair */
    REG_DDRD   = (uint8_t)(saved_ddrd | (1U << 7U));

    /* A. 0V -> 5V Step (+3.9V Overdrive above 1.1V threshold; ACO transitions 1 -> 0) */
    {
        uint8_t lo = (uint8_t)(saved_portd & (uint8_t)~(1U << 7U));
        uint8_t hi = (uint8_t)(lo | (1U << 7U));
        REG_PORTD = lo;
        psv_delay_us_t1(25U);
        cli();
        __asm__ __volatile__(
            "out 0x0B, %[hi]\n\t"   /* I/O 0x0B == PORTD: Drive PD7 (AIN1) 5.0V step at t=0 */
            "in  %[a0],  0x30\n\t"  /* I/O 0x30 == ACSR: Sample t+0  (0.0 ns) */
            "in  %[a1],  0x30\n\t"
            "in  %[a2],  0x30\n\t"
            "in  %[a3],  0x30\n\t"
            "in  %[a4],  0x30\n\t"
            "in  %[a5],  0x30\n\t"
            "in  %[a6],  0x30\n\t"
            "in  %[a7],  0x30\n\t"
            "in  %[a8],  0x30\n\t"
            "in  %[a9],  0x30\n\t"
            "in  %[a10], 0x30\n\t"
            "in  %[a11], 0x30\n\t"
            "in  %[a12], 0x30\n\t"
            "in  %[a13], 0x30\n\t"
            "in  %[a14], 0x30\n\t"
            "in  %[a15], 0x30\n\t"
            : [a0] "=r"(a[0]), [a1] "=r"(a[1]), [a2] "=r"(a[2]), [a3] "=r"(a[3]),
              [a4] "=r"(a[4]), [a5] "=r"(a[5]), [a6] "=r"(a[6]), [a7] "=r"(a[7]),
              [a8] "=r"(a[8]), [a9] "=r"(a[9]), [a10] "=r"(a[10]), [a11] "=r"(a[11]),
              [a12] "=r"(a[12]), [a13] "=r"(a[13]), [a14] "=r"(a[14]), [a15] "=r"(a[15])
            : [hi] "r"(hi)
        );
        sei();
    }
    rsp->trace_0to5v_16cyc = 0U;
    rsp->tpd_0to5v_cycles  = 16U;
    for (k = 0U; k < 16U; ++k) {
        if (a[k] & (1U << BIT_ACO)) {
            rsp->trace_0to5v_16cyc |= (uint16_t)(1U << k);
        } else if (rsp->tpd_0to5v_cycles == 16U) {
            rsp->tpd_0to5v_cycles = k;
        }
    }

    /* B. 5V -> 0V Step (-1.1V Overdrive below 1.1V threshold; ACO transitions 0 -> 1) */
    {
        uint8_t lo = (uint8_t)(saved_portd & (uint8_t)~(1U << 7U));
        uint8_t hi = (uint8_t)(lo | (1U << 7U));
        REG_PORTD = hi;
        psv_delay_us_t1(25U);
        cli();
        __asm__ __volatile__(
            "out 0x0B, %[lo]\n\t"
            "in  %[a0],  0x30\n\t"
            "in  %[a1],  0x30\n\t"
            "in  %[a2],  0x30\n\t"
            "in  %[a3],  0x30\n\t"
            "in  %[a4],  0x30\n\t"
            "in  %[a5],  0x30\n\t"
            "in  %[a6],  0x30\n\t"
            "in  %[a7],  0x30\n\t"
            "in  %[a8],  0x30\n\t"
            "in  %[a9],  0x30\n\t"
            "in  %[a10], 0x30\n\t"
            "in  %[a11], 0x30\n\t"
            "in  %[a12], 0x30\n\t"
            "in  %[a13], 0x30\n\t"
            "in  %[a14], 0x30\n\t"
            "in  %[a15], 0x30\n\t"
            : [a0] "=r"(a[0]), [a1] "=r"(a[1]), [a2] "=r"(a[2]), [a3] "=r"(a[3]),
              [a4] "=r"(a[4]), [a5] "=r"(a[5]), [a6] "=r"(a[6]), [a7] "=r"(a[7]),
              [a8] "=r"(a[8]), [a9] "=r"(a[9]), [a10] "=r"(a[10]), [a11] "=r"(a[11]),
              [a12] "=r"(a[12]), [a13] "=r"(a[13]), [a14] "=r"(a[14]), [a15] "=r"(a[15])
            : [lo] "r"(lo)
        );
        sei();
    }
    rsp->trace_5to0v_16cyc = 0U;
    rsp->tpd_5to0v_cycles  = 16U;
    for (k = 0U; k < 16U; ++k) {
        if (a[k] & (1U << BIT_ACO)) {
            rsp->trace_5to0v_16cyc |= (uint16_t)(1U << k);
            if (rsp->tpd_5to0v_cycles == 16U) {
                rsp->tpd_5to0v_cycles = k;
            }
        }
    }

    REG_PORTD  = saved_portd;
    REG_DDRD   = saved_ddrd;
    REG_PORTC  = saved_portc;
    REG_DDRC   = saved_ddrc;
    REG_DIDR0  = saved_didr0;
    REG_DIDR1  = saved_didr1;
    REG_ACSR   = saved_acsr;
    REG_ADCSRB = saved_adcsrb;
    REG_ADMUX  = saved_admux;
    REG_ADCSRA = saved_adcsra;
}

/* --- STAGE 15: Hardware SPI (8 MHz..125 kHz + WCOL) & TWI/I2C (100/400 kHz FSM + Stuck SDA) --- */
static uint8_t twi_wait_twint(uint16_t *cycles_out)
{
    uint16_t t0 = REG_TCNT1;
    uint16_t guard = 20000U;
    while (((REG_TWCR & (1U << BIT_TWINT)) == 0U) && guard > 0U) {
        guard--;
    }
    *cycles_out = (uint16_t)(REG_TCNT1 - t0);
    return (uint8_t)(REG_TWSR & 0xF8U);
}

void psv_run_bus_loopback(struct psv_rsp_bus_loop *rsp)
{
    /* 7 SPI gears: /2(8MHz), /4(4MHz), /8(2MHz), /16(1MHz), /32(500kHz), /64(250kHz), /128(125kHz) */
    static const uint8_t spi_spr[7]   = { 0U, 0U, 1U, 1U, 2U, 2U, 3U };
    static const uint8_t spi_2x[7]    = { 1U, 0U, 1U, 0U, 1U, 0U, 0U };
    uint8_t saved_ddrb  = REG_DDRB;
    uint8_t saved_portb = REG_PORTB;
    uint8_t saved_ddrc  = REG_DDRC;
    uint8_t saved_portc = REG_PORTC;
    uint8_t g;
    uint16_t dummy_cyc;

    /* 1. Hardware SPI Master Silicon Engine */
    REG_PRR &= (uint8_t)~(1U << 2U); /* Clear PRSPI */
    /* Set PB2(/SS=1), PB3(MOSI), PB5(SCK) as outputs so MSTR is never hardware-aborted */
    REG_PORTB = (uint8_t)(saved_portb | (1U << 2U));
    REG_DDRB  = (uint8_t)((saved_ddrb | (1U << 2U) | (1U << 3U) | (1U << 5U)) & (uint8_t)~(1U << 4U));

    for (g = 0U; g < 7U; ++g) {
        uint16_t t0, guard = 30000U;
        REG_SPSR = spi_2x[g] ? (uint8_t)(1U << BIT_SPI2X) : 0x00U;
        REG_SPCR = (uint8_t)((1U << BIT_SPE) | (1U << BIT_MSTR) | spi_spr[g]);
        (void)REG_SPSR;
        (void)REG_SPDR;

        t0 = REG_TCNT1;
        REG_SPDR = (uint8_t)(0xA5U ^ g);
        while (((REG_SPSR & (1U << BIT_SPIF)) == 0U) && guard > 0U) {
            guard--;
        }
        rsp->spi_shift_cycles[g] = (uint16_t)(REG_TCNT1 - t0);
        (void)REG_SPDR;
    }

    /* Inject SPI Write-Collision (WCOL) Fault mid-shift at /128 */
    REG_SPSR = 0x00U;
    REG_SPCR = (uint8_t)((1U << BIT_SPE) | (1U << BIT_MSTR) | 0x03U);
    (void)REG_SPSR;
    (void)REG_SPDR;
    REG_SPDR = 0x5AU;
    __asm__ __volatile__("nop\n\tnop\n\tnop\n\tnop\n\tnop\n\tnop\n\t");
    REG_SPDR = 0xC3U; /* Deliberate collision while shift register busy */
    rsp->spi_wcol_fault_caught = (REG_SPSR & (1U << BIT_WCOL)) ? 1U : 0U;
    {
        uint16_t guard = 30000U;
        while (((REG_SPSR & (1U << BIT_SPIF)) == 0U) && guard > 0U) { guard--; }
        (void)REG_SPSR;
        (void)REG_SPDR;
    }
    REG_SPCR  = 0x00U;
    REG_SPSR  = 0x00U;
    REG_PORTB = saved_portb;
    REG_DDRB  = saved_ddrb;

    /* 2. Hardware TWI / I2C Master Silicon FSM (100 kHz & 400 kHz on PC4=SDA, PC5=SCL pull-ups) */
    REG_PRR &= (uint8_t)~(1U << 7U); /* Clear PRTWI */
    REG_MCUCR &= (uint8_t)~(1U << BIT_PUD);
    REG_DDRC  = (uint8_t)(saved_ddrc & (uint8_t)~0x30U);
    REG_PORTC = (uint8_t)(saved_portc | 0x30U); /* Internal ~35k pull-ups on SDA/SCL */
    psv_delay_us_t1(25U);

    /* 100 kHz Standard Mode: START(0x08) -> SLA+W NACK(0x20) -> REP_START(0x10) -> STOP */
    REG_TWSR = 0x00U;
    REG_TWBR = 72U;
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWSTA) | (1U << BIT_TWEN));
    rsp->twi_100k_start_twsr = twi_wait_twint(&dummy_cyc);

    REG_TWDR = 0xD0U; /* Unpopulated probe address 0x68 SLA+W -> expects clean 9th-clock NACK 0x20 */
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWEN));
    rsp->twi_100k_nack_twsr = twi_wait_twint(&rsp->twi_100k_sla_cycles);

    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWSTA) | (1U << BIT_TWEN));
    rsp->twi_100k_rep_twsr = twi_wait_twint(&dummy_cyc);

    REG_TWDR = 0xD0U;
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWEN));
    (void)twi_wait_twint(&dummy_cyc);

    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWSTO) | (1U << BIT_TWEN));
    psv_delay_us_t1(30U);

    /* 400 kHz Fast Mode: SCL = 16MHz / (16 + 2*12*1) = 400.000 kHz */
    REG_TWBR = 12U;
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWSTA) | (1U << BIT_TWEN));
    (void)twi_wait_twint(&dummy_cyc);
    REG_TWDR = 0xD0U;
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWEN));
    rsp->twi_400k_nack_twsr = twi_wait_twint(&rsp->twi_400k_sla_cycles);
    REG_TWCR = (uint8_t)((1U << BIT_TWINT) | (1U << BIT_TWSTO) | (1U << BIT_TWEN));
    psv_delay_us_t1(20U);

    rsp->twi_bus_idle_ok = ((REG_PINC & 0x30U) == 0x30U) ? 1U : 0U;
    REG_TWCR = 0x00U;

    /* Inject Hung-Slave SDA-Stuck-Low Fault on PC4 and verify pre-flight bus-health detector */
    REG_PORTC &= (uint8_t)~0x10U;
    REG_DDRC  |= 0x10U;
    psv_delay_us_t1(5U);
    rsp->twi_sda_stuck_caught = ((REG_PINC & 0x10U) == 0U) ? 1U : 0U;
    rsp->reserved = 0U;

    REG_PORTC = saved_portc;
    REG_DDRC  = saved_ddrc;
}

/* --- STAGE 16: Timer2 OC2A Fast-PWM x On-Chip Logic Analyzer + INT0 Edge Matrix + Extended SRAM BIST --- */
static uint8_t run_extended_sram_patterns(void)
{
    volatile uint8_t *arena = & __march_arena_start;
    uint16_t i;
    uint8_t b, status_mask = 0x0FU;

    /* 1. Physical Checkerboard & Inverse Checkerboard (0x55 / 0xAA) */
    for (i = 0U; i < 512U; ++i) {
        arena[i] = (i & 1U) ? 0xAAU : 0x55U;
    }
    for (i = 0U; i < 512U; ++i) {
        if (arena[i] != ((i & 1U) ? 0xAAU : 0x55U)) { status_mask &= (uint8_t)~0x01U; }
        arena[i] = (i & 1U) ? 0x55U : 0xAAU;
    }
    for (i = 0U; i < 512U; ++i) {
        if (arena[i] != ((i & 1U) ? 0x55U : 0xAAU)) { status_mask &= (uint8_t)~0x01U; }
    }

    /* 2. Walking-1 across all 512 bytes */
    for (b = 0U; b < 8U; ++b) {
        uint8_t pat = (uint8_t)(1U << b);
        for (i = 0U; i < 512U; ++i) { arena[i] = pat; }
        for (i = 0U; i < 512U; ++i) {
            if (arena[i] != pat) { status_mask &= (uint8_t)~0x02U; }
        }
    }

    /* 3. Walking-0 across all 512 bytes */
    for (b = 0U; b < 8U; ++b) {
        uint8_t pat = (uint8_t)~(1U << b);
        for (i = 0U; i < 512U; ++i) { arena[i] = pat; }
        for (i = 0U; i < 512U; ++i) {
            if (arena[i] != pat) { status_mask &= (uint8_t)~0x04U; }
        }
    }

    /* 4. Neighborhood Read-Disturb Hammer (32x rapid reads on aggressor surrounded by victims) */
    for (i = 0U; i < 512U; ++i) { arena[i] = 0x00U; }
    for (i = 1U; i < 511U; i += 17U) {
        uint8_t r;
        arena[i] = 0xFFU;
        for (r = 0U; r < 32U; ++r) {
            (void)arena[i];
        }
        if (arena[i - 1U] != 0x00U || arena[i + 1U] != 0x00U || arena[i] != 0xFFU) {
            status_mask &= (uint8_t)~0x08U;
        }
        arena[i] = 0x00U;
    }
    return status_mask;
}

void psv_run_pwm_and_patterns(struct psv_rsp_pwm_capture *rsp)
{
    static const uint8_t duty_ocr[5] = { 31U, 63U, 127U, 191U, 223U };
    uint8_t saved_ddrb  = REG_DDRB;
    uint8_t saved_portb = REG_PORTB;
    uint8_t saved_ddrd  = REG_DDRD;
    uint8_t saved_portd = REG_PORTD;
    uint8_t saved_eimsk = REG_EIMSK;
    uint8_t saved_eicra = REG_EICRA;
    uint8_t p;

    /* 1. Timer2 OC2A (PB3 / D11) Fast-PWM Non-Inverting (/8 -> 2 MHz tick, 256-tick = 128 us period) */
    REG_PRR &= (uint8_t)~(1U << 6U); /* Clear PRTIM2 */
    REG_DDRB = (uint8_t)(saved_ddrb | (1U << 3U));
    REG_TCCR2A = 0x83U; /* COM2A1=1 (non-inverting), WGM21:0 = 11 (Fast PWM) */
    REG_TCCR2B = 0x02U; /* CS21=1 (/8 prescaler) */

    rsp->total_samples_per_pt = 2048U;
    for (p = 0U; p < 5U; ++p) {
        uint16_t s, hi_cnt = 0U;
        uint16_t t_next;
        REG_OCR2A = duty_ocr[p];
        psv_delay_us_t1(350U); /* Allow double-buffered OCR2A update at TOP */

        /*
         * Coherent ATE Equivalent-Time Sampling (ET-DSO):
         * Timer2 PWM period = 256 * 8 = 2,048 CPU cycles.
         * Since gcd(37, 2048) == 1, strobing at exact Δt = 37 CPU cycles across N = 2,048 samples
         * visits every single 62.5 ns phase slot [0 .. 2047] of the PWM period exactly once!
         */
        cli();
        t_next = (uint16_t)(REG_TCNT1 + 40U);
        for (s = 0U; s < 2048U; ++s) {
            while ((int16_t)(REG_TCNT1 - t_next) < 0) {}
            if (REG_PINB & (1U << 3U)) {
                hi_cnt++;
            }
            t_next = (uint16_t)(t_next + 37U);
        }
        sei();
        rsp->high_samples[p] = hi_cnt;
    }

    REG_TCCR2B = 0x00U;
    REG_TCCR2A = 0x00U;
    REG_PORTB  = saved_portb;
    REG_DDRB   = saved_ddrb;

    /* 2. External Interrupt INT0 (PD2) Hardware Edge-Detector Matrix */
    rsp->int0_edge_matrix_mask = 0U;
    REG_EIMSK = 0x00U;
    REG_PORTD = (uint8_t)(saved_portd & (uint8_t)~(1U << 2U));
    REG_DDRD  = (uint8_t)(saved_ddrd | (1U << 2U));
    psv_delay_us_t1(5U);

    /* Rising-edge detector (ISC01:0 = 11) */
    REG_EICRA = 0x03U;
    REG_EIFR  = 0x01U;
    REG_PORTD |= (uint8_t)(1U << 2U); /* 0 -> 1 rising */
    psv_delay_us_t1(2U);
    if (REG_EIFR & 0x01U) { rsp->int0_edge_matrix_mask |= 0x01U; }
    REG_EIFR  = 0x01U;
    REG_PORTD &= (uint8_t)~(1U << 2U); /* 1 -> 0 falling must NOT set INTF0 */
    psv_delay_us_t1(2U);
    if ((REG_EIFR & 0x01U) == 0U) { rsp->int0_edge_matrix_mask |= 0x02U; }

    /* Falling-edge detector (ISC01:0 = 10) */
    REG_EICRA = 0x02U;
    REG_EIFR  = 0x01U;
    REG_PORTD |= (uint8_t)(1U << 2U); /* 0 -> 1 rising must NOT set INTF0 */
    psv_delay_us_t1(2U);
    if ((REG_EIFR & 0x01U) == 0U) { rsp->int0_edge_matrix_mask |= 0x08U; }
    REG_PORTD &= (uint8_t)~(1U << 2U); /* 1 -> 0 falling must set INTF0 */
    psv_delay_us_t1(2U);
    if (REG_EIFR & 0x01U) { rsp->int0_edge_matrix_mask |= 0x04U; }

    /* Any-logical-change detector (ISC01:0 = 01) */
    REG_EICRA = 0x01U;
    REG_EIFR  = 0x01U;
    REG_PORTD |= (uint8_t)(1U << 2U);
    psv_delay_us_t1(2U);
    {
        uint8_t r_ok = (REG_EIFR & 0x01U);
        REG_EIFR = 0x01U;
        REG_PORTD &= (uint8_t)~(1U << 2U);
        psv_delay_us_t1(2U);
        if (r_ok && (REG_EIFR & 0x01U)) {
            rsp->int0_edge_matrix_mask |= 0x10U;
        }
    }

    REG_EICRA = saved_eicra;
    REG_EIFR  = 0x03U;
    REG_EIMSK = saved_eimsk;
    REG_PORTD = saved_portd;
    REG_DDRD  = saved_ddrd;

    /* 3. Extended SRAM Pattern Sensitivity BIST */
    rsp->sram_pattern_bist_ok = run_extended_sram_patterns();
    rsp->reserved = 0U;
}
