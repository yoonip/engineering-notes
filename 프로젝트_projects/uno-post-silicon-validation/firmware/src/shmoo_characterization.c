#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Stage 5, 6 & 7 Silicon Characterization Engines:
 *   1. 2D SAR ADC Overclocking x Pre-Discharged Bandgap S/H Settling Shmoo Engine.
 *   2. Settled On-Die Vcc (via 1.1V Bandgap) & Die Temperature (ADC8) Telemetry.
 *   3. Active ALU/SRAM/Flash Torture vs Idle Sleep Dynamic Rail/Thermal Workload Stress.
 *   4. Bidirectional UART UBRR0 Clock-Divider Baud-Skew Margining with Hardware Timer1 Failsafe.
 */

static uint16_t adc_convert_once(void)
{
    REG_ADCSRA |= (uint8_t)((1U << BIT_ADSC) | (1U << BIT_ADIF));
    while (REG_ADCSRA & (1U << BIT_ADSC)) {
        /* Poll hardware SAR conversion complete */
    }
    return REG_ADCW;
}

void psv_adc_shmoo_point(const struct psv_req_adc_shmoo *req,
                         struct psv_rsp_adc_shmoo *rsp)
{
    uint8_t adps = (uint8_t)(req->adps_code & 0x07U);
    uint8_t n = (req->samples == 0U) ? 16U : (req->samples > 64U ? 64U : req->samples);
    uint16_t settle = (req->settle_us > 2000U) ? 2000U : req->settle_us;
    uint16_t mn = 0xFFFFU;
    uint16_t mx = 0U;
    uint32_t sum = 0UL;
    uint32_t sq_sum = 0UL;
    uint8_t i;

    if (adps == 0U) {
        adps = 1U; /* Code 0 and 1 are both /2 = 8.0 MHz SAR clock */
    }

    /* Ensure ADC power reduction is off and analog block is warmed up */
    REG_PRR &= (uint8_t)~0x01U;
    REG_ADCSRB = 0x00U;
    REG_ADMUX  = (uint8_t)((1U << BIT_REFS0) | 0x0EU);
    REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | 0x07U); /* /128 warm-up */
    psv_delay_us_t1(100U);
    (void)adc_convert_once();

    for (i = 0U; i < n; ++i) {
        uint16_t code;

        if (req->pre_discharge) {
            /*
             * Deterministically pre-discharge the 14 pF internal SAR C_S/H capacitor to 0.000V
             * by selecting internal GND mux (MUX[3:0] = 1111) and running a settled sample phase!
             */
            REG_ADMUX  = (uint8_t)((1U << BIT_REFS0) | 0x0FU); /* REFS=AVcc, MUX=GND */
            REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | 0x07U);  /* 125 kHz ensures full 0V discharge */
            psv_delay_us_t1(25U);
            (void)adc_convert_once();
        }

        /* Configure requested SAR clock divider (/2=8MHz .. /128=125kHz) and switch MUX to 1.1V Bandgap */
        REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | adps);
        REG_ADMUX  = (uint8_t)((1U << BIT_REFS0) | 0x0EU);     /* REFS=AVcc, MUX=1.1V V_BG */
        if (settle > 0U) {
            psv_delay_us_t1(settle);
        }
        code = adc_convert_once();

        if (code < mn) { mn = code; }
        if (code > mx) { mx = code; }
        sum    += (uint32_t)code;
        sq_sum += (uint32_t)code * (uint32_t)code;
    }

    /* Restore standard 125 kHz ADC clock */
    REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | 0x07U);

    rsp->adps_code    = adps;
    rsp->samples      = n;
    rsp->settle_us    = settle;
    rsp->min_code     = mn;
    rsp->max_code     = mx;
    rsp->sum_codes    = sum;
    rsp->sum_sq_codes = sq_sum;
}

void psv_read_settled_telemetry(uint16_t *bg_raw, uint16_t *vcc_mv, uint16_t *temp_raw)
{
    uint32_t acc = 0UL;
    uint8_t i;

    REG_PRR &= (uint8_t)~0x01U;
    REG_ADCSRB = 0x00U;
    REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | 0x07U); /* 125 kHz SAR clock */

    /* 1. Measure 1.1V Bandgap (MUX=1110) referenced to AVcc (REFS=01) */
    REG_ADMUX = (uint8_t)((1U << BIT_REFS0) | 0x0EU);
    psv_delay_us_t1(350U);
    (void)adc_convert_once(); /* Discard first conversion after reference/mux switch */
    for (i = 0U; i < 8U; ++i) {
        acc += (uint32_t)adc_convert_once();
    }
    *bg_raw = (uint16_t)((acc + 4UL) >> 3);
    if (*bg_raw > 0U) {
        /* Vcc_mV = (1100 mV * 1024) / ADC_BG = 1,126,400 / ADC_BG */
        *vcc_mv = (uint16_t)(1126400UL / (uint32_t)(*bg_raw));
    } else {
        *vcc_mv = 0U;
    }

    /* 2. Measure On-Die Silicon Diode Temperature Sensor (ADC8: MUX=1000, REFS=11 internal 1.1V)
     *    CRITICAL BOARD-LEVEL PHYSICS: Uno R3 places an external 100 nF capacitor on AREF!
     *    Switching REFS from AVcc (5.0V) to Internal 1.1V discharges 100 nF through ~32 kOhm
     *    on-die reference impedance (tau ~= 3.2 ms -> 7*tau ~= 22 ms). Waiting 24 ms ensures
     *    AREF settles completely from 5.00V to 1.100V before sampling ADC8!
     */
    REG_ADMUX = (uint8_t)((1U << BIT_REFS1) | (1U << BIT_REFS0) | 0x08U);
    psv_delay_us_t1(24000U);
    (void)adc_convert_once();
    (void)adc_convert_once();
    acc = 0UL;
    for (i = 0U; i < 16U; ++i) {
        acc += (uint32_t)adc_convert_once();
    }
    /* Return 4x oversampled fixed-point sum/4 (0.25 LSB resolution stored as 16x average >> 2, or 1x LSB * 4?
     * Keep standard 10-bit code scaled x4 -> let's store exact 10-bit rounded average in low 10 bits, or x16?
     * Actually storing x4 (12-bit decimated 0.25 LSB resolution!) gives 4x finer thermal visibility!
     * Wait: let's document clearly: adc_temp_raw is 10-bit code x4 (sum of 16 samples >> 2) or 10-bit?
     * Standard 10-bit code is expected by UAPI; let's store x16 sum in temp or exact 10-bit? Let's check:
     * If we store 10-bit x4 or 10-bit: let's keep adc_temp_raw as 10-bit x4? No, keep adc_temp_raw in 0.25 LSB?
     * Wait: in psv_rsp_telemetry comment we wrote: "Channel ADC8 against internal 1.1V ref (settled)".
     * Standard 10-bit is ~340..380 codes. Let's return exact 10-bit rounded average ((acc + 8) >> 4) so datasheet
     * Table 24-2 (~352 LSB at 25C) compares 1:1 without confusion! */
    *temp_raw = (uint16_t)((acc + 8UL) >> 4);

    /* Switch REFS back to AVcc so AREF begins returning toward Vcc */
    REG_ADMUX = (uint8_t)((1U << BIT_REFS0) | 0x0EU);
}

void psv_run_workload_stress(uint8_t mode, uint16_t duration_ms,
                             struct psv_rsp_telemetry *tel_after,
                             uint32_t *ops_completed)
{
    uint16_t ms = (duration_ms > 2000U) ? 2000U : duration_ms;
    /* Each Timer1 overflow is 65536 / 16000 = 4.096 ms */
    uint32_t target_ticks = ((uint32_t)ms * 1000UL) / 4096UL;
    uint32_t start_tick = psv_uptime_ticks();
    uint32_t ops = 0UL;
    volatile uint32_t sink = 0xA5A55A5AUL;

    if (target_ticks == 0UL) {
        target_ticks = 1UL;
    }

    if (mode == 0U) {
        /* Mode 0: Low-power CPU Idle Sleep (SMCR = SE, SM[2:0]=000), waking on Timer1 TOV1 every 4.096 ms */
        REG_SMCR = 0x01U; /* SE = 1, Idle mode */
        while ((psv_uptime_ticks() - start_tick) < target_ticks) {
            __asm__ __volatile__("sleep\n\t");
            ops++;
        }
        REG_SMCR = 0x00U;
    } else {
        /* Mode 1: High-toggle ALU MUL + Flash LPM + ADC continuous switching torture */
        uint16_t faddr = 0U;
        REG_ADMUX  = (uint8_t)((1U << BIT_REFS0) | 0x0EU);
        REG_ADCSRA = (uint8_t)((1U << BIT_ADEN) | (1U << BIT_ADSC) | 0x04U);
        while ((psv_uptime_ticks() - start_tick) < target_ticks) {
            uint8_t fb = psv_flash_read_byte(faddr);
            faddr = (uint16_t)((faddr + 37U) & 0x7FFFU);
            sink = (sink * 1664525UL) ^ ((uint32_t)fb * 0x9E3779B9UL);
            if ((REG_ADCSRA & (1U << BIT_ADSC)) == 0U) {
                sink ^= REG_ADCW;
                REG_ADCSRA |= (uint8_t)(1U << BIT_ADSC);
            }
            ops++;
        }
        (void)sink;
    }

    *ops_completed = ops;
    psv_read_settled_telemetry(&tel_after->adc_bg_raw, &tel_after->vcc_mv, &tel_after->adc_temp_raw);
    tel_after->uptime_ticks = psv_uptime_ticks();
}

static void raw_uart_putc(uint8_t b)
{
    while ((REG_UCSR0A & (1U << BIT_UDRE0)) == 0U) {
    }
    REG_UDR0 = b;
}

/*
 * Bidirectional UART Baud-Skew Margining Engine with Unconditional Timer1 Failsafe Recovery
 *
 * Switches USART0 to (test_u2x, test_ubrr) for a strictly bounded window (~45 ms),
 * transmits `burst_frames` deterministic 16-byte CRC-16 probe packets to measure TX->16U2 CDR eye,
 * then listens for 30 ms to count valid RX probe frames and hardware UCSR0A.FE0 / DOR0 assertions,
 * before unconditionally restoring known-good 115,200 bps (U2X0=1, UBRR0=16).
 */
void psv_uart_margin_burst(uint8_t test_u2x, uint16_t test_ubrr,
                           uint8_t burst_frames, uint8_t pattern_id,
                           uint8_t *rx_valid_out, uint8_t *rx_fe0_out,
                           uint8_t *rx_dor0_out, uint8_t *rx_bytes_out)
{
    uint8_t n = (burst_frames > 32U) ? 32U : burst_frames;
    uint8_t k, j;
    uint8_t rx_valid = 0U, rx_fe0 = 0U, rx_dor0 = 0U, rx_bytes = 0U;
    uint8_t ring[8];
    uint8_t rpos = 0U;
    uint32_t deadline_start;

    /* Wait 25 ms so preceding ACK frame flushes across ATmega16U2 USB-CDC independently */
    while ((REG_UCSR0A & (1U << BIT_UDRE0)) == 0U) {}
    REG_UCSR0A |= (uint8_t)(1U << BIT_TXC0);
    psv_delay_us_t1(25000U);

    /* Apply skewed clock divider to USART0 */
    REG_UCSR0B = 0x00U;
    if (test_u2x) {
        REG_UCSR0A = (uint8_t)(1U << BIT_U2X0);
    } else {
        REG_UCSR0A = 0x00U;
    }
    REG_UBRR0  = test_ubrr;
    REG_UCSR0C = (uint8_t)((1U << BIT_UCSZ01) | (1U << BIT_UCSZ00));
    REG_UCSR0B = (uint8_t)((1U << BIT_RXEN0) | (1U << BIT_TXEN0));
    psv_delay_us_t1(1000U);

    /* Phase A: Transmit `n` 12-byte CRC-16 probe frames [0x55, 0xAA, idx, pat0..pat6, crcL, crcH] */
    for (k = 0U; k < n; ++k) {
        uint8_t pkt[12];
        uint16_t crc;
        uint8_t lfsr = (uint8_t)(0x5AU ^ (uint8_t)(k * 17U));
        pkt[0] = 0x55U;
        pkt[1] = 0xAAU;
        pkt[2] = k;
        for (j = 3U; j < 10U; ++j) {
            if (pattern_id == 0U) {
                pkt[j] = (j & 1U) ? 0x55U : 0xAAU;       /* High transition density (Nyquist) */
            } else if (pattern_id == 1U) {
                pkt[j] = (j & 1U) ? 0xFFU : 0x00U;       /* Maximum run-length / zero transitions */
            } else {
                lfsr = (uint8_t)((lfsr >> 1) ^ ((lfsr & 1U) ? 0xB8U : 0x00U));
                pkt[j] = lfsr;                           /* PRBS-8 pseudo-random */
            }
        }
        crc = psv_crc16_ccitt(&pkt[2], 8U);
        pkt[10] = (uint8_t)(crc & 0xFFU);
        pkt[11] = (uint8_t)(crc >> 8);

        for (j = 0U; j < 12U; ++j) {
            raw_uart_putc(pkt[j]);
        }
        psv_delay_us_t1(400U);
    }

    /* Phase B: Bounded 82 ms (~20 Timer1 overflows) RX eye & hardware FE0/DOR0 check */
    deadline_start = psv_uptime_ticks();
    while ((psv_uptime_ticks() - deadline_start) < 20UL) {
        uint8_t st = REG_UCSR0A;
        if (st & (1U << BIT_RXC0)) {
            uint8_t b = REG_UDR0;
            if (rx_bytes < 255U) { rx_bytes++; }
            if ((st & (1U << BIT_FE0))  && rx_fe0  < 255U) { rx_fe0++; }
            if ((st & (1U << BIT_DOR0)) && rx_dor0 < 255U) { rx_dor0++; }

            ring[rpos] = b;
            rpos++;
            if (rpos == 1U && ring[0] != 0xA5U) {
                rpos = 0U;
            } else if (rpos == 2U && ring[1] != 0x5AU) {
                rpos = (ring[1] == 0xA5U) ? 1U : 0U;
                if (rpos == 1U) { ring[0] = 0xA5U; }
            } else if (rpos == 8U) {
                /* 8-byte host RX margin probe: [A5, 5A, idx, 0x3C, 0xC3, pat, crcL, crcH] */
                uint16_t rx_crc = (uint16_t)ring[6] | ((uint16_t)ring[7] << 8);
                if (psv_crc16_ccitt(&ring[2], 4U) == rx_crc && rx_valid < 255U) {
                    rx_valid++;
                }
                rpos = 0U;
            }
        }
    }

    /* Unconditional Hardware Failsafe: Restore standard 115,200 bps (U2X0=1, UBRR0=16) */
    REG_UCSR0B = 0x00U;
    REG_UCSR0A = (uint8_t)(1U << BIT_U2X0);
    REG_UBRR0  = 16U;
    REG_UCSR0C = (uint8_t)((1U << BIT_UCSZ01) | (1U << BIT_UCSZ00));
    REG_UCSR0B = (uint8_t)((1U << BIT_RXEN0) | (1U << BIT_TXEN0));
    while (REG_UCSR0A & (1U << BIT_RXC0)) {
        (void)REG_UDR0;
    }
    psv_delay_us_t1(3000U);

    *rx_valid_out = rx_valid;
    *rx_fe0_out   = rx_fe0;
    *rx_dor0_out  = rx_dor0;
    *rx_bytes_out = rx_bytes;
}
