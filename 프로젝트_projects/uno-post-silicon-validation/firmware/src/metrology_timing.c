#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Stage 3 & Stage 4 Silicon Timing & Clock-Domain Metrology:
 *   1. Single-cycle (62.5 ns) GPIO Pad -> 2-FF Input Synchronizer Pipeline Delay on PB0.
 *   2. Hardware Timer1 Input Capture (ICP1 / PB0) edge latency vs TIMER1_CAPT_vect ISR entry
 *      under quiet execution vs asynchronous Timer0 Compare IRQ contention.
 *   3. 18-Pin physical pad stuck-at & internal ~35 kOhm pull-up parasitic RC rise-time scanner.
 *   4. Dual-Clock Domain Characterization: 16.000 MHz ceramic resonator (Timer1 /1) vs
 *      on-die 128 kHz Watchdog RC oscillator (2,048 WDT cycles per window).
 */

static volatile uint8_t  g_icp1_fired = 0U;
static volatile uint16_t g_icp1_hw_stamp = 0U;
static volatile uint16_t g_icp1_isr_stamp = 0U;

/* Timer1 Input Capture ISR: latches software entry TCNT1 immediately against hardware ICR1 */
ISR(TIMER1_CAPT_vect)
{
    uint16_t sw_now = REG_TCNT1;
    uint16_t hw_icr = REG_ICR1;
    g_icp1_isr_stamp = sw_now;
    g_icp1_hw_stamp = hw_icr;
    g_icp1_fired = 1U;
}

/* Asynchronous Timer0 Compare Match A Contention Generator (fires at prime interval ~37 us) */
ISR(TIMER0_COMPA_vect)
{
    /* Controlled ~32-cycle non-preemptive critical section simulating competing peripheral ISR */
    volatile uint8_t spin = 8U;
    while (spin > 0U) {
        spin--;
    }
}

void psv_measure_sync_and_icp1(const struct psv_req_sync_latency *req,
                               struct psv_rsp_sync_latency *rsp)
{
    uint8_t saved_ddrb = REG_DDRB;
    uint8_t saved_portb = REG_PORTB;
    uint8_t saved_timsk1 = REG_TIMSK1;
    uint8_t saved_tccr1b = REG_TCCR1B;
    uint8_t s0, s1, s2, s3;
    uint8_t hi_val, lo_val;
    uint16_t n = (req->samples == 0U) ? 64U : (req->samples > 250U ? 250U : req->samples);
    uint16_t completed = 0U;
    uint16_t i;

    /* 1. Single-Cycle 2-FF GPIO Input Synchronizer Pipeline Test on PB0 (Pin D8) */
    cli();
    REG_DDRB = (uint8_t)(saved_ddrb | 0x01U);
    lo_val = (uint8_t)(saved_portb & (uint8_t)~0x01U);
    hi_val = (uint8_t)(lo_val | 0x01U);
    REG_PORTB = lo_val;
    __asm__ __volatile__("nop\n\tnop\n\tnop\n\tnop\n\t");

    __asm__ __volatile__(
        "out 0x05, %[hi]\n\t"   /* Cycle 0: Drive PORTB0 = 1 (I/O 0x05) */
        "in  %[p0], 0x03\n\t"   /* Cycle 1 (0 cycles post-OUT): Read PINB (I/O 0x03) */
        "in  %[p1], 0x03\n\t"   /* Cycle 2 (1 cycle  post-OUT): Read PINB */
        "in  %[p2], 0x03\n\t"   /* Cycle 3 (2 cycles post-OUT): Read PINB */
        "in  %[p3], 0x03\n\t"   /* Cycle 4 (3 cycles post-OUT): Read PINB */
        : [p0] "=r" (s0), [p1] "=r" (s1), [p2] "=r" (s2), [p3] "=r" (s3)
        : [hi] "r" (hi_val)
    );
    REG_PORTB = lo_val;
    sei();

    rsp->pinb_t0 = (uint8_t)(s0 & 0x01U);
    rsp->pinb_t1 = (uint8_t)(s1 & 0x01U);
    rsp->pinb_t2 = (uint8_t)(s2 & 0x01U);
    rsp->pinb_t3 = (uint8_t)(s3 & 0x01U);

    /* 2. Hardware ICP1 Edge Capture vs TIMER1_CAPT_vect ISR Entry Latency */
    rsp->icp_edge_delay_min = 0xFFFFU;
    rsp->icp_edge_delay_max = 0U;
    rsp->isr_latency_min    = 0xFFFFU;
    rsp->isr_latency_max    = 0U;
    rsp->isr_latency_sum    = 0UL;
    rsp->isr_latency_sq_sum = 0UL;

    /* Configure Timer1: Normal free-running /1 (16 MHz), Rising Edge ICP1 (ICES1=1), no noise canceler */
    REG_TCCR1B = (uint8_t)((1U << BIT_ICES1) | (1U << BIT_CS10));
    REG_TIFR1  = (uint8_t)(1U << BIT_ICF1);
    REG_TIMSK1 = (uint8_t)(saved_timsk1 | (1U << BIT_ICIE1));

    if (req->contention_mode) {
        /* Enable asynchronous Timer0 CTC IRQ every 23 * 0.5 us = 11.5 us (~25% IRQ CPU load) */
        REG_TCCR0A = 0x02U; /* WGM01 = CTC */
        REG_OCR0A  = 22U;
        REG_TCNT0  = 0U;
        REG_TIFR0  = 0x07U;
        REG_TIMSK0 = 0x02U; /* OCIE0A */
        REG_TCCR0B = 0x02U; /* CS01 = /8 (2 MHz) */
    }

    for (i = 0U; i < n; ++i) {
        uint16_t t_trig;
        uint16_t spin_guard = 4000U;
        volatile uint8_t skew_ticks = (uint8_t)((i * 7U) % 53U);

        REG_PORTB = lo_val;
        while (skew_ticks > 0U) {
            skew_ticks--;
        }

        g_icp1_fired = 0U;
        REG_TIFR1 = (uint8_t)(1U << BIT_ICF1);

        /* Snapshot TCNT1 right before driving PB0 (ICP1) rising edge */
        t_trig = REG_TCNT1;
        REG_PORTB = hi_val;

        while (!g_icp1_fired && spin_guard > 0U) {
            spin_guard--;
        }
        REG_PORTB = lo_val;

        if (g_icp1_fired) {
            uint16_t edge_d = (uint16_t)(g_icp1_hw_stamp - t_trig);
            uint16_t isr_d  = (uint16_t)(g_icp1_isr_stamp - g_icp1_hw_stamp);

            if (edge_d < rsp->icp_edge_delay_min) { rsp->icp_edge_delay_min = edge_d; }
            if (edge_d > rsp->icp_edge_delay_max) { rsp->icp_edge_delay_max = edge_d; }
            if (isr_d < rsp->isr_latency_min)     { rsp->isr_latency_min = isr_d; }
            if (isr_d > rsp->isr_latency_max)     { rsp->isr_latency_max = isr_d; }

            rsp->isr_latency_sum    += (uint32_t)isr_d;
            rsp->isr_latency_sq_sum += (uint32_t)isr_d * (uint32_t)isr_d;
            completed++;
        }
    }

    if (req->contention_mode) {
        REG_TIMSK0 = 0U;
        REG_TCCR0B = 0U;
        REG_TCCR0A = 0U;
    }

    REG_TIMSK1 = saved_timsk1;
    REG_TCCR1B = saved_tccr1b;
    REG_PORTB  = saved_portb;
    REG_DDRB   = saved_ddrb;

    rsp->samples_run = completed;
}

/* Measure single-pin pull-up health, stuck-at state, and High-Z -> ~35k pull-up RC rise cycles */
static void probe_single_pin(volatile uint8_t *ddr,
                             volatile uint8_t *port,
                             volatile uint8_t *pin,
                             uint8_t port_id,
                             uint8_t bit_idx,
                             struct psv_pin_entry *out)
{
    uint8_t mask = (uint8_t)(1U << bit_idx);
    uint8_t saved_ddr = *ddr;
    uint8_t saved_port = *port;
    uint8_t flags = 0U;
    uint8_t rise = 0U;
    uint8_t sreg;

    /* Ensure global Pull-Up Disable (PUD) is 0 */
    REG_MCUCR &= (uint8_t)~(1U << BIT_PUD);

    /* Step 1: Discharge pad to 0V (DDR=1, PORT=0) for 15 us and check for Stuck-High */
    *port = (uint8_t)(saved_port & (uint8_t)~mask);
    *ddr  = (uint8_t)(saved_ddr | mask);
    psv_delay_us_t1(15U);
    if ((*pin & mask) == 0U) {
        flags |= 0x02U; /* drive_low_ok */
    } else {
        flags |= 0x08U; /* stuck_high (shorted to Vcc) */
    }

    /* Step 2: Release to High-Z input and immediately enable ~35 kOhm pull-up, counting cycles to V_IH */
    sreg = REG_SREG;
    cli();
    *ddr  = (uint8_t)(saved_ddr & (uint8_t)~mask); /* High-Z at 0V */
    *port = (uint8_t)(saved_port | mask);          /* Enable internal pull-up */
    while (((*pin & mask) == 0U) && (rise < 250U)) {
        rise++;
    }
    REG_SREG = sreg;

    /* Step 3: Wait 40 us steady-state and verify pull-up holds logic HIGH */
    psv_delay_us_t1(40U);
    if ((*pin & mask) != 0U) {
        flags |= 0x01U; /* pullup_high_ok */
    } else {
        flags |= 0x04U; /* stuck_low or strong external pulldown load */
    }

    *port = saved_port;
    *ddr  = saved_ddr;

    out->port_id        = port_id;
    out->bit_idx        = bit_idx;
    out->flags          = flags;
    out->rc_rise_cycles = rise;
}

uint8_t psv_scan_pins(struct psv_pin_entry *entries, uint8_t max_entries)
{
    uint8_t count = 0U;
    uint8_t b;

    /* Port B: PB0..PB5 (Arduino D8..D13; PB6/PB7 are 16 MHz XTAL1/XTAL2) */
    for (b = 0U; b <= 5U && count < max_entries; ++b) {
        probe_single_pin(&REG_DDRB, &REG_PORTB, &REG_PINB, 0U, b, &entries[count++]);
    }
    /* Port C: PC0..PC5 (Arduino A0..A5; PC6 is RESET) */
    for (b = 0U; b <= 5U && count < max_entries; ++b) {
        probe_single_pin(&REG_DDRC, &REG_PORTC, &REG_PINC, 1U, b, &entries[count++]);
    }
    /* Port D: PD2..PD7 (Arduino D2..D7; skip PD0=RXD and PD1=TXD live UART!) */
    for (b = 2U; b <= 7U && count < max_entries; ++b) {
        probe_single_pin(&REG_DDRD, &REG_PORTD, &REG_PIND, 2U, b, &entries[count++]);
    }
    return count;
}

/* --- Stage 4: Dual-Clock Domain Metrology (16 MHz Ceramic Resonator vs 128 kHz WDT RC) --- */
static volatile uint32_t g_wdt_stamp_prev = 0UL;
static volatile uint8_t  g_wdt_edge_idx = 0U;
static volatile uint8_t  g_wdt_target_wins = 0U;
static volatile uint32_t g_wdt_deltas[64];

static inline uint32_t atomic_t1_cycles_32(void)
{
    /* Called inside ISR (interrupts disabled): combine g_t1_overflows + pending TOV1 + TCNT1 */
    uint32_t ovr = g_t1_overflows;
    uint16_t cnt = REG_TCNT1;
    if ((REG_TIFR1 & (1U << BIT_TOV1)) && (cnt < 0x8000U)) {
        ovr += 1UL;
    }
    return (ovr << 16) | (uint32_t)cnt;
}

void psv_wdt_metrology_tick_isr(void)
{
    uint32_t now = atomic_t1_cycles_32();
    if (g_wdt_edge_idx == 0U) {
        g_wdt_stamp_prev = now;
        g_wdt_edge_idx = 1U;
    } else if ((uint8_t)(g_wdt_edge_idx - 1U) < g_wdt_target_wins) {
        uint8_t slot = (uint8_t)(g_wdt_edge_idx - 1U);
        g_wdt_deltas[slot] = now - g_wdt_stamp_prev;
        g_wdt_stamp_prev = now;
        g_wdt_edge_idx++;
        if (slot + 1U >= g_wdt_target_wins) {
            /* Disarm WDT interrupt cleanly once requested windows are collected */
            g_wdt_metrology_active = 0U;
            __asm__ __volatile__(
                "ldi r18, %[unl]\n\t"
                "sts 0x60, r18\n\t"
                "sts 0x60, __zero_reg__\n\t"
                :
                : [unl] "M" ((1U << BIT_WDCE) | (1U << BIT_WDE))
                : "r18", "memory"
            );
        }
    }
}

uint8_t psv_measure_wdt_clock(uint8_t windows,
                              struct psv_rsp_wdt_trim_hdr *hdr,
                              uint16_t *offsets_from_min_out)
{
    uint8_t n = (windows == 0U) ? 16U : (windows > 64U ? 64U : windows);
    uint8_t i;
    uint32_t guard_start;

    cli();
    g_wdt_edge_idx = 0U;
    g_wdt_target_wins = n;
    g_wdt_metrology_active = 1U;

    /* Arm WDT in Interrupt-Only Mode (WDE=0, WDIE=1, WDP=0000 -> 2,048 WDT cycles per window) */
    {
        uint8_t cfg = (uint8_t)((1U << BIT_WDIF) | (1U << BIT_WDIE));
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
    }
    sei();

    /* Wait for (n + 1) WDT edges with hardware timeout guard (~30 ms per window max) */
    guard_start = psv_uptime_ticks();
    while (g_wdt_metrology_active) {
        if ((psv_uptime_ticks() - guard_start) > ((uint32_t)(n + 4U) * 10UL)) {
            cli();
            g_wdt_metrology_active = 0U;
            __asm__ __volatile__(
                "ldi r18, %[unl]\n\t"
                "sts 0x60, r18\n\t"
                "sts 0x60, __zero_reg__\n\t"
                :
                : [unl] "M" ((1U << BIT_WDCE) | (1U << BIT_WDE))
                : "r18", "memory"
            );
            sei();
            break;
        }
    }

    {
        uint8_t captured = (g_wdt_edge_idx > 1U) ? (uint8_t)(g_wdt_edge_idx - 1U) : 0U;
        uint32_t sum = 0UL;
        uint32_t mn = 0xFFFFFFFFUL;
        uint32_t mx = 0UL;

        for (i = 0U; i < captured; ++i) {
            uint32_t d = g_wdt_deltas[i];
            sum += d;
            if (d < mn) { mn = d; }
            if (d > mx) { mx = d; }
        }
        if (captured == 0U) { mn = 0UL; }
        for (i = 0U; i < captured; ++i) {
            uint32_t off = g_wdt_deltas[i] - mn;
            offsets_from_min_out[i] = (off > 65535UL) ? 65535U : (uint16_t)off;
        }

        hdr->windows_captured   = captured;
        hdr->wdt_prescaler_code = 0U;
        hdr->wdt_cycles_per_win = 2048U;
        hdr->total_cpu_cycles   = sum;
        hdr->min_cpu_cycles     = mn;
        hdr->max_cpu_cycles     = mx;
        return captured;
    }
}
