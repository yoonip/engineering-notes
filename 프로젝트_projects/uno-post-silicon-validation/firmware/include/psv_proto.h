#ifndef UNO_PSV_PROTO_H
#define UNO_PSV_PROTO_H

/*
 * Shared Post-Silicon Validation Wire Protocol ABI (C11 / C++20 / Linux Kernel C)
 *
 * Frame Format (Little-Endian multi-byte fields, Big-Endian CRC-16-CCITT at tail or LE uint16):
 *   Offset  Size  Field
 *   0       1     SOF0 = 0xA5
 *   1       1     SOF1 = 0x5A
 *   2       1     SEQ  (monotonic transaction sequence ID echoed in response)
 *   3       1     CMD  (request opcode; response sets bit 7: CMD | 0x80, or 0xFF on NACK/ERR)
 *   4       1     LEN  (payload length in bytes, 0..192)
 *   5       LEN   PAYLOAD
 *   5+LEN   2     CRC16_LE (CRC-16-CCITT poly=0x1021, init=0xFFFF over bytes [2 .. 4+LEN])
 */

#ifdef __KERNEL__
#include <linux/types.h>
#else
#include <stdint.h>
#endif

#define PSV_SOF0                  0xA5U
#define PSV_SOF1                  0x5AU
#define PSV_MAX_PAYLOAD           192U
#define PSV_RSP_FLAG              0x80U
#define PSV_CMD_ERROR             0xFFU
#define PSV_PROTO_VERSION         0x0102U
#define PSV_BLACKBOX_MAGIC        0x50535642UL /* 'PSVB' */

/* Command Opcodes */
enum psv_cmd_opcode {
    PSV_CMD_PING              = 0x01, /* Echo uptime, boot counter, proto version, reset flags */
    PSV_CMD_SILICON_ID        = 0x02, /* Read signature row (32B), fuses/lock (4B), OSCCAL, boot CRC */
    PSV_CMD_BIST_EXEC         = 0x03, /* Run SRAM March C- (+ fault neg-ctrl), ALU CRC32, EEPROM check */
    PSV_CMD_SYNC_LATENCY      = 0x04, /* Single-cycle 2-FF GPIO sync pipeline + ICP1 IRQ latency/jitter */
    PSV_CMD_PIN_SCAN          = 0x05, /* 18-pin stuck-at / pull-up / parasitic RC rise-time scan */
    PSV_CMD_CLK_WDT_TRIM      = 0x06, /* Measure N periods of 128 kHz WDT RC vs 16 MHz Timer1 */
    PSV_CMD_ADC_SHMOO_PT      = 0x07, /* Pre-discharged Bandgap SAR ADC conversion at (prescaler, delay_us, N) */
    PSV_CMD_TELEMETRY         = 0x08, /* Read Vcc (mV via 1.1V BG), Die Temp raw (ADC8), UART error counters */
    PSV_CMD_UART_MARGIN       = 0x09, /* Temporary UBRR0/U2X0 skew burst test w/ Timer1 hardware failsafe */
    PSV_CMD_MEM_READ          = 0x0A, /* GDB-RSP / debug peek: space (0=Data/MMIO, 1=Flash, 2=EEPROM), addr, len */
    PSV_CMD_MEM_WRITE         = 0x0B, /* GDB-RSP / debug poke: Data/MMIO write (protected bounds) */
    PSV_CMD_CRASH_DUMP_READ   = 0x0C, /* Read .noinit Post-Mortem Blackbox record + optionally clear */
    PSV_CMD_INJECT_FAULT      = 0x0D, /* Armed fault injection: 1=WDT CPU deadlock hang, 2=SRAM bit-flip test */
    PSV_CMD_WORKLOAD_STRESS   = 0x0E  /* Run N ms active ALU+SRAM+Flash torture or Idle sleep & return telemetry */
};

/* Error Codes returned when CMD == PSV_CMD_ERROR (0xFF) */
enum psv_err_code {
    PSV_ERR_NONE              = 0x00,
    PSV_ERR_BAD_CRC           = 0x01,
    PSV_ERR_BAD_LEN           = 0x02,
    PSV_ERR_UNKNOWN_CMD       = 0x03,
    PSV_ERR_BAD_PARAM         = 0x04,
    PSV_ERR_RANGE             = 0x05
};

/* Memory spaces for PSV_CMD_MEM_READ / PSV_CMD_MEM_WRITE */
enum psv_mem_space {
    PSV_MEM_DATA_MMIO         = 0x00, /* 0x0000..0x08FF (CPU regs, I/O, Ext I/O, 2KB SRAM) */
    PSV_MEM_FLASH_PGM         = 0x01, /* 0x0000..0x7FFF (32KB Program Flash via LPM) */
    PSV_MEM_EEPROM            = 0x02  /* 0x0000..0x03FF (1KB EEPROM) */
};

#pragma pack(push, 1)

/* 0x01: PSV_CMD_PING response (16 bytes) */
struct psv_rsp_ping {
    uint16_t proto_version;
    uint8_t  mcusr_raw;         /* Direct MCUSR read at .init0 */
    uint8_t  optiboot_r2;       /* Reset cause preserved by Optiboot in r2 */
    uint32_t boot_count;        /* Monotonic boot count in .noinit */
    uint32_t uptime_ticks;      /* Timer1 overflow ticks (~4.096 ms per tick at 16 MHz) */
    uint16_t rx_frames_ok;
    uint16_t rx_crc_errors;
};

/* 0x02: PSV_CMD_SILICON_ID response (42 bytes) */
struct psv_rsp_silicon_id {
    uint8_t  dev_sig[3];        /* Signature bytes 0x00, 0x02, 0x04 -> 1E 95 0F */
    uint8_t  fuse_low;          /* 0x0000 BLBSET */
    uint8_t  fuse_high;         /* 0x0003 BLBSET */
    uint8_t  fuse_ext;          /* 0x0002 BLBSET */
    uint8_t  lock_bits;         /* 0x0001 BLBSET */
    uint8_t  osccal_factory;    /* REG_OSCCAL at reset */
    uint16_t optiboot_crc16;    /* CRC-16 of live 512B bootloader at 0x7E00..0x7FFF */
    uint8_t  sig_row[32];       /* Full 32-byte factory signature/calibration row [0x00..0x1F] */
};

/* 0x03: PSV_CMD_BIST_EXEC response (20 bytes) */
struct psv_rsp_bist {
    uint16_t sram_bytes_tested; /* 512 bytes dedicated arena */
    uint8_t  march_pass;        /* 1 = all 6 March C- passes clean */
    uint8_t  fault_inject_pass; /* 1 = injected stuck/flip bit caught at exact address */
    uint16_t first_fail_addr;   /* 0x0000 if march_pass == 1 */
    uint32_t alu_golden_sig;    /* Deterministic MUL/CRC/LFSR arithmetic signature (expected 0x9E3779B9-derived) */
    uint16_t flash_app_crc16;   /* CRC-16 over first 8 KiB of Flash */
    uint16_t eeprom_crc16;      /* CRC-16 over first 256 B of EEPROM */
    uint16_t bist_cycles_t1;    /* Execution duration in Timer1/64 ticks (4 us/tick) */
    uint16_t stack_headroom_b;  /* Free bytes between __bss_end/.noinit and current SP */
    uint16_t reserved;
};

/* 0x04: PSV_CMD_SYNC_LATENCY request (2 bytes) & response (22 bytes) */
struct psv_req_sync_latency {
    uint8_t  samples;           /* Number of ICP1 capture trials (1..250) */
    uint8_t  contention_mode;   /* 0 = quiet deterministic, 1 = Timer0 IRQ contention active */
};

struct psv_rsp_sync_latency {
    uint8_t  pinb_t0;           /* PINB bit 0 sampled 0 cycles after OUT PORTB (0 -> 2-FF pipeline!) */
    uint8_t  pinb_t1;           /* PINB bit 0 sampled 1 cycle after OUT PORTB */
    uint8_t  pinb_t2;           /* PINB bit 0 sampled 2 cycles after OUT PORTB */
    uint8_t  pinb_t3;           /* PINB bit 0 sampled 3 cycles after OUT PORTB */
    uint16_t samples_run;
    uint16_t icp_edge_delay_min;  /* (ICR1 - TCNT1_trigger) in 62.5 ns clock cycles */
    uint16_t icp_edge_delay_max;
    uint16_t isr_latency_min;     /* (TCNT1_in_ISR - ICR1) in 62.5 ns clock cycles */
    uint16_t isr_latency_max;
    uint32_t isr_latency_sum;     /* Sum over samples_run for exact sub-cycle mean */
    uint32_t isr_latency_sq_sum;  /* Sum of squares for exact variance/jitter sigma */
};

/* 0x05: PSV_CMD_PIN_SCAN entry (4 bytes per pin x 18 pins = 72 bytes) */
struct psv_pin_entry {
    uint8_t  port_id;           /* 'B'=0, 'C'=1, 'D'=2 */
    uint8_t  bit_idx;           /* 0..7 */
    uint8_t  flags;             /* bit0=pullup_high_ok, bit1=drive_low_ok, bit2=stuck_low, bit3=stuck_high */
    uint8_t  rc_rise_cycles;    /* Cycles (0..255 at 62.5ns) for ~35k pull-up to charge pad from 0V to V_IH */
};

/* 0x06: PSV_CMD_CLK_WDT_TRIM request (1 byte) & response (16 bytes + N*2 uint16 deltas) */
struct psv_req_wdt_trim {
    uint8_t  windows;           /* Number of 16ms WDT periods (2048 WDT cycles each), 1..64 per packet */
};

struct psv_rsp_wdt_trim_hdr {
    uint8_t  windows_captured;
    uint8_t  wdt_prescaler_code; /* 0 = 2048 WDT oscillator cycles nominal */
    uint16_t wdt_cycles_per_win; /* 2048 */
    uint32_t total_cpu_cycles;   /* Sum across all windows */
    uint32_t min_cpu_cycles;     /* Minimum single-window CPU cycle count */
    uint32_t max_cpu_cycles;     /* Maximum single-window CPU cycle count */
    /* Followed by uint16_t residual_cycles[windows_captured]: (cpu_cycles - 262144) signed offset */
};

/* 0x07: PSV_CMD_ADC_SHMOO_PT request (5 bytes) & response (14 bytes) */
struct psv_req_adc_shmoo {
    uint8_t  adps_code;         /* ADPS[2:0] = 1..7 (/2=8MHz .. /128=125kHz) */
    uint16_t settle_us;         /* Delay after switching MUX from GND (0x0F) to 1.1V BG (0x0E), 0..1000 us */
    uint8_t  samples;           /* Conversions per point (1..64) */
    uint8_t  pre_discharge;     /* 1 = force C_sh discharge to MUX=0x0F (GND) before each sample */
};

struct psv_rsp_adc_shmoo {
    uint8_t  adps_code;
    uint8_t  samples;
    uint16_t settle_us;
    uint16_t min_code;
    uint16_t max_code;
    uint32_t sum_codes;
    uint32_t sum_sq_codes;      /* Allows exact mean & std-dev computation on host */
};

/* 0x08: PSV_CMD_TELEMETRY response (18 bytes) */
struct psv_rsp_telemetry {
    uint16_t adc_bg_raw;        /* 1.1V Bandgap raw 10-bit code against AVcc (at 125 kHz settled) */
    uint16_t vcc_mv;            /* Computed Vcc = 1125300 / adc_bg_raw (mV) */
    uint16_t adc_temp_raw;      /* Channel ADC8 against internal 1.1V ref (settled) */
    uint16_t ucsr0a_err_cnt;    /* Cumulative hardware FE0 | DOR0 | UPE0 count */
    uint16_t fe0_cnt;           /* Framing errors */
    uint16_t dor0_cnt;          /* Data overrun errors */
    uint16_t rx_crc_err_cnt;    /* Protocol CRC-16 mismatches */
    uint32_t uptime_ticks;
};

/* 0x0C: Post-Mortem Blackbox Record stored in .noinit SRAM (24 bytes) */
struct psv_crash_blackbox {
    uint32_t magic;             /* PSV_BLACKBOX_MAGIC (0x50535642) */
    uint32_t boot_count;        /* Monotonic across warm/WDT resets */
    uint16_t wdt_trap_count;    /* Incremented each time WDT Stage-1 ISR fires */
    uint16_t interrupted_pc_word; /* Exact 16-bit word PC popped from stack in WDT_vect (byte addr = *2) */
    uint16_t interrupted_sp;    /* Hardware SP at WDT trap entry */
    uint8_t  interrupted_sreg;  /* SREG at WDT trap entry */
    uint8_t  last_cmd_opcode;   /* Last command executing before hang */
    uint8_t  fault_tag;         /* Tag passed to PSV_CMD_INJECT_FAULT */
    uint8_t  last_mcusr;        /* MCUSR + Optiboot r2 merged reset cause on subsequent boot */
    uint32_t trap_tcnt1_ticks;  /* Uptime tick at moment of WDT Stage-1 trap */
    uint16_t crc16;             /* CRC-16-CCITT over preceding 22 bytes */
};

#pragma pack(pop)

/* Portable CRC-16-CCITT (poly 0x1021, init 0xFFFF, no final XOR) */
static inline uint16_t psv_crc16_ccitt(const uint8_t *data, uint16_t len)
{
    uint16_t crc = 0xFFFFU;
    uint16_t i;
    for (i = 0; i < len; ++i) {
        uint8_t b;
        crc ^= (uint16_t)data[i] << 8;
        for (b = 0; b < 8U; ++b) {
            if (crc & 0x8000U) {
                crc = (uint16_t)((crc << 1) ^ 0x1021U);
            } else {
                crc = (uint16_t)(crc << 1);
            }
        }
    }
    return crc;
}

#endif /* UNO_PSV_PROTO_H */
