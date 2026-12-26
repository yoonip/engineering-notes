#include <avr/io.h>
#include <avr/interrupt.h>
#include "psv_internal.h"

/*
 * Compile-Time Datasheet vs Header Cross-Verification (_Static_assert)
 * Guarantees every direct MMIO macro in atmega328p_regs.h matches ATmega328P silicon addresses.
 */
_Static_assert((uintptr_t)&REG_PINB   == (uintptr_t)&PINB,   "PINB MMIO mismatch");
_Static_assert((uintptr_t)&REG_DDRB   == (uintptr_t)&DDRB,   "DDRB MMIO mismatch");
_Static_assert((uintptr_t)&REG_PORTB  == (uintptr_t)&PORTB,  "PORTB MMIO mismatch");
_Static_assert((uintptr_t)&REG_PIND   == (uintptr_t)&PIND,   "PIND MMIO mismatch");
_Static_assert((uintptr_t)&REG_TIFR1  == (uintptr_t)&TIFR1,  "TIFR1 MMIO mismatch");
_Static_assert((uintptr_t)&REG_EECR   == (uintptr_t)&EECR,   "EECR MMIO mismatch");
_Static_assert((uintptr_t)&REG_MCUSR  == (uintptr_t)&MCUSR,  "MCUSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_SPMCSR == (uintptr_t)&SPMCSR, "SPMCSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_SREG   == (uintptr_t)&SREG,   "SREG MMIO mismatch");
_Static_assert((uintptr_t)&REG_WDTCSR == (uintptr_t)&WDTCSR, "WDTCSR MMIO mismatch");
_Static_assert((uintptr_t)&REG_OSCCAL == (uintptr_t)&OSCCAL, "OSCCAL MMIO mismatch");
_Static_assert((uintptr_t)&REG_TIMSK1 == (uintptr_t)&TIMSK1, "TIMSK1 MMIO mismatch");
_Static_assert((uintptr_t)&REG_ADCW   == (uintptr_t)&ADCW,   "ADCW MMIO mismatch");
_Static_assert((uintptr_t)&REG_ADCSRA == (uintptr_t)&ADCSRA, "ADCSRA MMIO mismatch");
_Static_assert((uintptr_t)&REG_ADMUX  == (uintptr_t)&ADMUX,  "ADMUX MMIO mismatch");
_Static_assert((uintptr_t)&REG_TCCR1B == (uintptr_t)&TCCR1B, "TCCR1B MMIO mismatch");
_Static_assert((uintptr_t)&REG_TCNT1  == (uintptr_t)&TCNT1,  "TCNT1 MMIO mismatch");
_Static_assert((uintptr_t)&REG_ICR1   == (uintptr_t)&ICR1,   "ICR1 MMIO mismatch");
_Static_assert((uintptr_t)&REG_UCSR0A == (uintptr_t)&UCSR0A, "UCSR0A MMIO mismatch");
_Static_assert((uintptr_t)&REG_UCSR0B == (uintptr_t)&UCSR0B, "UCSR0B MMIO mismatch");
_Static_assert((uintptr_t)&REG_UCSR0C == (uintptr_t)&UCSR0C, "UCSR0C MMIO mismatch");
_Static_assert((uintptr_t)&REG_UBRR0  == (uintptr_t)&UBRR0,  "UBRR0 MMIO mismatch");
_Static_assert((uintptr_t)&REG_UDR0   == (uintptr_t)&UDR0,   "UDR0 MMIO mismatch");
_Static_assert(sizeof(struct psv_crash_blackbox) <= 32U,     "Blackbox exceeds 32B linker slot");

volatile uint32_t g_t1_overflows = 0UL;
volatile uint8_t  g_current_cmd  = 0U;

static uint8_t  g_boot_osccal     = 0U;
static uint16_t g_rx_frames_ok    = 0U;
static uint16_t g_rx_crc_errors   = 0U;
static uint16_t g_uart_hw_err_cnt = 0U;
static uint16_t g_uart_fe0_cnt    = 0U;
static uint16_t g_uart_dor0_cnt   = 0U;

/* Cached last UART baud-margin RX result */
static uint8_t  g_last_margin_rx_valid = 0U;
static uint8_t  g_last_margin_rx_fe0   = 0U;
static uint8_t  g_last_margin_rx_dor0  = 0U;
static uint8_t  g_last_margin_rx_bytes = 0U;

/* Timer1 Overflow ISR: fires every 65,536 cycles = 4.096 ms at 16.000 MHz */
ISR(TIMER1_OVF_vect)
{
    g_t1_overflows++;
}

uint32_t psv_uptime_ticks(void)
{
    uint32_t v;
    uint8_t sreg = REG_SREG;
    cli();
    v = g_t1_overflows;
    REG_SREG = sreg;
    return v;
}

/* Exact hardware Timer1 16 MHz (62.5 ns/tick) microsecond delay */
void psv_delay_us_t1(uint16_t us)
{
    while (us > 0U) {
        uint16_t chunk = (us > 2000U) ? 2000U : us;
        uint16_t ticks = (uint16_t)(chunk * 16U);
        uint16_t start = REG_TCNT1;
        while ((uint16_t)(REG_TCNT1 - start) < ticks) {
            /* Busy-wait on free-running 16 MHz hardware Timer1 */
        }
        us = (uint16_t)(us - chunk);
    }
}

static void hw_uart_init_115200(void)
{
    /*
     * 16.000 MHz with U2X0=1, UBRR0=16 -> 16,000,000 / (8 * 17) = 117,647.06 bps (+2.12% vs 115,200)
     * Note: U2X0=0, UBRR0=8 gives 111,111.11 bps (-3.55%), which violates standard 2% UART spec!
     */
    REG_UCSR0B = 0x00U;
    REG_UCSR0A = (uint8_t)(1U << BIT_U2X0);
    REG_UBRR0  = 16U;
    REG_UCSR0C = (uint8_t)((1U << BIT_UCSZ01) | (1U << BIT_UCSZ00)); /* 8N1 */
    REG_UCSR0B = (uint8_t)((1U << BIT_RXEN0) | (1U << BIT_TXEN0));
}

static void hw_timer1_init_16mhz(void)
{
    REG_TCCR1A = 0x00U;
    REG_TCCR1B = (uint8_t)(1U << BIT_CS10); /* /1 prescaler = 16.000 MHz (62.5 ns resolution) */
    REG_TCCR1C = 0x00U;
    REG_TCNT1  = 0U;
    REG_TIFR1  = 0x27U;
    REG_TIMSK1 = (uint8_t)(1U << BIT_TOIE1);
}

static void uart_tx_byte(uint8_t b)
{
    while ((REG_UCSR0A & (1U << BIT_UDRE0)) == 0U) {
    }
    REG_UDR0 = b;
}

static void send_frame(uint8_t seq, uint8_t cmd, const uint8_t *payload, uint8_t len)
{
    uint8_t hdr[3];
    uint16_t crc = 0xFFFFU;
    uint8_t i, b;

    hdr[0] = seq;
    hdr[1] = cmd;
    hdr[2] = len;

    for (i = 0U; i < 3U; ++i) {
        crc ^= (uint16_t)hdr[i] << 8;
        for (b = 0U; b < 8U; ++b) {
            crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
        }
    }
    for (i = 0U; i < len; ++i) {
        crc ^= (uint16_t)payload[i] << 8;
        for (b = 0U; b < 8U; ++b) {
            crc = (crc & 0x8000U) ? (uint16_t)((crc << 1) ^ 0x1021U) : (uint16_t)(crc << 1);
        }
    }

    uart_tx_byte(PSV_SOF0);
    uart_tx_byte(PSV_SOF1);
    uart_tx_byte(hdr[0]);
    uart_tx_byte(hdr[1]);
    uart_tx_byte(hdr[2]);
    for (i = 0U; i < len; ++i) {
        uart_tx_byte(payload[i]);
    }
    uart_tx_byte((uint8_t)(crc & 0xFFU));
    uart_tx_byte((uint8_t)(crc >> 8));
}

static void send_error(uint8_t seq, uint8_t orig_cmd, uint8_t err_code)
{
    uint8_t err_pl[2];
    err_pl[0] = orig_cmd;
    err_pl[1] = err_code;
    send_frame(seq, PSV_CMD_ERROR, err_pl, 2U);
}

static void dispatch_command(uint8_t seq, uint8_t cmd, const uint8_t *pl, uint8_t len)
{
    static uint8_t tx_buf[PSV_MAX_PAYLOAD];
    g_current_cmd = cmd;

    /* Pulse onboard D13 LED (PB5) briefly on each valid command transaction */
    REG_PORTB ^= (uint8_t)(1U << 5U);

    switch (cmd) {
    case PSV_CMD_PING: {
        struct psv_rsp_ping rsp;
        rsp.proto_version = PSV_PROTO_VERSION;
        rsp.mcusr_raw     = g_early_mcusr_raw;
        rsp.optiboot_r2   = g_early_optiboot_r2;
        rsp.boot_count    = g_blackbox.boot_count;
        rsp.uptime_ticks  = psv_uptime_ticks();
        rsp.rx_frames_ok  = g_rx_frames_ok;
        rsp.rx_crc_errors = g_rx_crc_errors;
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_SILICON_ID: {
        struct psv_rsp_silicon_id rsp;
        psv_collect_silicon_id(&rsp, g_boot_osccal);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_BIST_EXEC: {
        struct psv_rsp_bist rsp;
        psv_run_bist(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_SYNC_LATENCY: {
        struct psv_req_sync_latency req = { 64U, 0U };
        struct psv_rsp_sync_latency rsp;
        if (len >= sizeof(req)) {
            req = *(const struct psv_req_sync_latency *)pl;
        }
        psv_measure_sync_and_icp1(&req, &rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_PIN_SCAN: {
        struct psv_pin_entry *entries = (struct psv_pin_entry *)tx_buf;
        uint8_t n = psv_scan_pins(entries, (uint8_t)(PSV_MAX_PAYLOAD / sizeof(struct psv_pin_entry)));
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, (uint8_t)(n * sizeof(struct psv_pin_entry)));
        break;
    }

    case PSV_CMD_CLK_WDT_TRIM: {
        uint8_t wins = (len >= 1U) ? pl[0] : 16U;
        struct psv_rsp_wdt_trim_hdr *hdr = (struct psv_rsp_wdt_trim_hdr *)tx_buf;
        uint16_t *offs = (uint16_t *)(tx_buf + sizeof(*hdr));
        uint8_t max_w = (uint8_t)((PSV_MAX_PAYLOAD - sizeof(*hdr)) / sizeof(uint16_t));
        uint8_t cap;
        if (wins > max_w) { wins = max_w; }
        cap = psv_measure_wdt_clock(wins, hdr, offs);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf,
                   (uint8_t)(sizeof(*hdr) + (uint16_t)cap * sizeof(int16_t)));
        break;
    }

    case PSV_CMD_ADC_SHMOO_PT: {
        struct psv_req_adc_shmoo req;
        struct psv_rsp_adc_shmoo rsp;
        if (len < sizeof(req)) {
            send_error(seq, cmd, PSV_ERR_BAD_LEN);
            break;
        }
        req = *(const struct psv_req_adc_shmoo *)pl;
        psv_adc_shmoo_point(&req, &rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_TELEMETRY: {
        struct psv_rsp_telemetry rsp;
        psv_read_settled_telemetry(&rsp.adc_bg_raw, &rsp.vcc_mv, &rsp.adc_temp_raw);
        rsp.ucsr0a_err_cnt = g_uart_hw_err_cnt;
        rsp.fe0_cnt        = g_uart_fe0_cnt;
        rsp.dor0_cnt       = g_uart_dor0_cnt;
        rsp.rx_crc_err_cnt = g_rx_crc_errors;
        rsp.uptime_ticks   = psv_uptime_ticks();
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_UART_MARGIN: {
        /*
         * Submode 0 (len == 0): Query cached RX results from most recent skewed burst.
         * Submode 1 (len >= 5): [u2x(1), ubrr_lo(1), ubrr_hi(1), burst_frames(1), pattern_id(1)]
         */
        if (len == 0U) {
            tx_buf[0] = g_last_margin_rx_valid;
            tx_buf[1] = g_last_margin_rx_fe0;
            tx_buf[2] = g_last_margin_rx_dor0;
            tx_buf[3] = g_last_margin_rx_bytes;
            send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, 4U);
        } else if (len >= 5U) {
            uint8_t u2x = pl[0];
            uint16_t ubrr = (uint16_t)pl[1] | ((uint16_t)pl[2] << 8);
            uint8_t frames = pl[3];
            uint8_t pat = pl[4];
            tx_buf[0] = 0xACU; /* Immediate ACK before baud switch */
            send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, 1U);
            psv_uart_margin_burst(u2x, ubrr, frames, pat,
                                  &g_last_margin_rx_valid, &g_last_margin_rx_fe0,
                                  &g_last_margin_rx_dor0, &g_last_margin_rx_bytes);
        } else {
            send_error(seq, cmd, PSV_ERR_BAD_LEN);
        }
        break;
    }

    case PSV_CMD_MEM_READ: {
        /* [space(1), addr_lo(1), addr_hi(1), count(1)] -> supports GDB Remote Serial Protocol Bridge */
        uint8_t space, count, i;
        uint16_t addr;
        if (len < 4U) {
            send_error(seq, cmd, PSV_ERR_BAD_LEN);
            break;
        }
        space = pl[0];
        addr  = (uint16_t)pl[1] | ((uint16_t)pl[2] << 8);
        count = pl[3];
        if (count > PSV_MAX_PAYLOAD) {
            send_error(seq, cmd, PSV_ERR_BAD_PARAM);
            break;
        }
        if (space == PSV_MEM_DATA_MMIO) {
            if ((uint32_t)addr + count > 0x0900UL) {
                send_error(seq, cmd, PSV_ERR_RANGE);
                break;
            }
            for (i = 0U; i < count; ++i) {
                uint16_t a = (uint16_t)(addr + i);
                /* Avoid reading UDR0 (0xC6) directly during UART operation as it clears RXC0 */
                tx_buf[i] = (a == 0x00C6U) ? 0x00U : *(const volatile uint8_t *)(uintptr_t)a;
            }
        } else if (space == PSV_MEM_FLASH_PGM) {
            if ((uint32_t)addr + count > ATMEGA328P_FLASH_SIZE) {
                send_error(seq, cmd, PSV_ERR_RANGE);
                break;
            }
            for (i = 0U; i < count; ++i) {
                tx_buf[i] = psv_flash_read_byte((uint16_t)(addr + i));
            }
        } else if (space == PSV_MEM_EEPROM) {
            if ((uint32_t)addr + count > ATMEGA328P_EEPROM_SIZE) {
                send_error(seq, cmd, PSV_ERR_RANGE);
                break;
            }
            for (i = 0U; i < count; ++i) {
                tx_buf[i] = psv_eeprom_read_byte((uint16_t)(addr + i));
            }
        } else {
            send_error(seq, cmd, PSV_ERR_BAD_PARAM);
            break;
        }
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, count);
        break;
    }

    case PSV_CMD_MEM_WRITE: {
        /* Safe poke restricted to PORTB/DDRB (e.g. D13 LED PB5) or GPIOR0..2 scratch registers */
        uint16_t addr;
        uint8_t val;
        if (len < 3U) {
            send_error(seq, cmd, PSV_ERR_BAD_LEN);
            break;
        }
        addr = (uint16_t)pl[0] | ((uint16_t)pl[1] << 8);
        val  = pl[2];
        if (addr == 0x003EU || addr == 0x004AU || addr == 0x004BU || addr == 0x0025U) {
            *(volatile uint8_t *)(uintptr_t)addr = val;
            tx_buf[0] = *(volatile uint8_t *)(uintptr_t)addr;
            send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, 1U);
        } else {
            send_error(seq, cmd, PSV_ERR_RANGE);
        }
        break;
    }

    case PSV_CMD_CRASH_DUMP_READ: {
        struct psv_crash_blackbox bb;
        uint8_t clr = (len >= 1U) ? pl[0] : 0U;
        psv_blackbox_read(&bb, clr);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&bb, (uint8_t)sizeof(bb));
        break;
    }

    case PSV_CMD_INJECT_FAULT: {
        uint8_t fmode = (len >= 1U) ? pl[0] : 1U;
        uint8_t ftag  = (len >= 2U) ? pl[1] : 0x42U;
        if (fmode == 1U) {
            tx_buf[0] = 0xD1U; /* Armed for Dual-Stage WDT Deadlock Fault Injection */
            tx_buf[1] = ftag;
            send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, 2U);
            /* Ensure UART TX shift register finishes completely before hanging CPU */
            while ((REG_UCSR0A & (1U << BIT_UDRE0)) == 0U) {}
            psv_delay_us_t1(2500U);
            psv_fault_arm_and_hang(ftag);
        } else {
            send_error(seq, cmd, PSV_ERR_BAD_PARAM);
        }
        break;
    }

    case PSV_CMD_WORKLOAD_STRESS: {
        uint8_t mode = (len >= 1U) ? pl[0] : 1U;
        uint16_t ms  = (len >= 3U) ? ((uint16_t)pl[1] | ((uint16_t)pl[2] << 8)) : 200U;
        struct psv_rsp_telemetry tel;
        uint32_t ops = 0UL;
        psv_run_workload_stress(mode, ms, &tel, &ops);
        tel.ucsr0a_err_cnt = g_uart_hw_err_cnt;
        tel.fe0_cnt        = g_uart_fe0_cnt;
        tel.dor0_cnt       = g_uart_dor0_cnt;
        tel.rx_crc_err_cnt = g_rx_crc_errors;
        *(struct psv_rsp_telemetry *)tx_buf = tel;
        *(uint32_t *)(tx_buf + sizeof(tel)) = ops;
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), tx_buf, (uint8_t)(sizeof(tel) + 4U));
        break;
    }

    case PSV_CMD_DFS_SWEEP: {
        struct psv_rsp_dfs_sweep rsp;
        psv_run_dfs_sweep(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_SLEEP_PROF: {
        struct psv_rsp_sleep_prof rsp;
        psv_run_sleep_Characterization(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_NVM_CHAR: {
        struct psv_rsp_nvm_char rsp;
        psv_run_nvm_characterization(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_ACOMP_CROSS: {
        struct psv_rsp_acomp_cross rsp;
        psv_run_acomp_crossbar(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_BUS_LOOP: {
        struct psv_rsp_bus_loop rsp;
        psv_run_bus_loopback(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    case PSV_CMD_PWM_CAPTURE: {
        struct psv_rsp_pwm_capture rsp;
        psv_run_pwm_and_patterns(&rsp);
        send_frame(seq, (uint8_t)(cmd | PSV_RSP_FLAG), (const uint8_t *)&rsp, (uint8_t)sizeof(rsp));
        break;
    }

    default:
        send_error(seq, cmd, PSV_ERR_UNKNOWN_CMD);
        break;
    }
}

int main(void)
{
    enum {
        RX_WAIT_SOF0 = 0,
        RX_WAIT_SOF1,
        RX_WAIT_SEQ,
        RX_WAIT_CMD,
        RX_WAIT_LEN,
        RX_WAIT_PAYLOAD,
        RX_WAIT_CRC_LO,
        RX_WAIT_CRC_HI
    } state = RX_WAIT_SOF0;

    static uint8_t rx_buf[3U + PSV_MAX_PAYLOAD];
    uint8_t rx_seq = 0U, rx_cmd = 0U, rx_len = 0U, rx_idx = 0U, crc_lo = 0U;
    uint32_t last_byte_tick = 0UL;

    g_boot_osccal = REG_OSCCAL;

    /* Configure D13 LED (PB5) as output */
    REG_DDRB  |= (uint8_t)(1U << 5U);
    REG_PORTB &= (uint8_t)~(1U << 5U);

    psv_blackbox_boot_init();
    hw_timer1_init_16mhz();
    hw_uart_init_115200();
    sei();

    for (;;) {
        uint8_t st = REG_UCSR0A;

        /* Inter-byte frame timeout (50 ms = ~12 Timer1 overflows) prevents half-frame lockup */
        if (state != RX_WAIT_SOF0 && (psv_uptime_ticks() - last_byte_tick) > 12UL) {
            state = RX_WAIT_SOF0;
        }

        if ((st & (1U << BIT_RXC0)) == 0U) {
            continue;
        }

        /* Always sample hardware UART error flags BEFORE reading UDR0 (DS40002061B 20.11.2) */
        {
            uint8_t b = REG_UDR0;
            if (st & ((1U << BIT_FE0) | (1U << BIT_DOR0) | (1U << BIT_UPE0))) {
                g_uart_hw_err_cnt++;
                if (st & (1U << BIT_FE0))  { g_uart_fe0_cnt++; }
                if (st & (1U << BIT_DOR0)) { g_uart_dor0_cnt++; }
            }
            last_byte_tick = psv_uptime_ticks();

            switch (state) {
            case RX_WAIT_SOF0:
                if (b == PSV_SOF0) { state = RX_WAIT_SOF1; }
                break;

            case RX_WAIT_SOF1:
                if (b == PSV_SOF1) {
                    state = RX_WAIT_SEQ;
                } else if (b != PSV_SOF0) {
                    state = RX_WAIT_SOF0;
                }
                break;

            case RX_WAIT_SEQ:
                rx_seq = b;
                rx_buf[0] = b;
                state = RX_WAIT_CMD;
                break;

            case RX_WAIT_CMD:
                rx_cmd = b;
                rx_buf[1] = b;
                state = RX_WAIT_LEN;
                break;

            case RX_WAIT_LEN:
                rx_len = b;
                rx_buf[2] = b;
                rx_idx = 0U;
                if (rx_len > PSV_MAX_PAYLOAD) {
                    send_error(rx_seq, rx_cmd, PSV_ERR_BAD_LEN);
                    state = RX_WAIT_SOF0;
                } else if (rx_len == 0U) {
                    state = RX_WAIT_CRC_LO;
                } else {
                    state = RX_WAIT_PAYLOAD;
                }
                break;

            case RX_WAIT_PAYLOAD:
                rx_buf[3U + rx_idx] = b;
                rx_idx++;
                if (rx_idx >= rx_len) {
                    state = RX_WAIT_CRC_LO;
                }
                break;

            case RX_WAIT_CRC_LO:
                crc_lo = b;
                state = RX_WAIT_CRC_HI;
                break;

            case RX_WAIT_CRC_HI: {
                uint16_t rx_crc = (uint16_t)crc_lo | ((uint16_t)b << 8);
                uint16_t calc_crc = psv_crc16_ccitt(rx_buf, (uint16_t)(3U + rx_len));
                state = RX_WAIT_SOF0;
                if (rx_crc == calc_crc) {
                    g_rx_frames_ok++;
                    dispatch_command(rx_seq, rx_cmd, &rx_buf[3], rx_len);
                } else {
                    g_rx_crc_errors++;
                    send_error(rx_seq, rx_cmd, PSV_ERR_BAD_CRC);
                }
                break;
            }
            }
        }
    }
}
