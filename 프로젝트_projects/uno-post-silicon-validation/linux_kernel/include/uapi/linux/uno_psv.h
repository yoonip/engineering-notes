/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _UAPI_LINUX_UNO_PSV_H
#define _UAPI_LINUX_UNO_PSV_H

#ifdef __KERNEL__
#include <linux/ioctl.h>
#include <linux/types.h>
#else
#include <stdint.h>
#ifdef UNO_PSV_KSHIM
#include "linux_kshim_ioctl.h"
#else
#include <sys/ioctl.h>
#endif
typedef uint8_t  __u8;
typedef uint16_t __u16;
typedef uint32_t __u32;
#endif

#define UNO_PSV_IOC_MAGIC 'P'

struct uno_psv_ioc_ping {
    __u16 proto_version;
    __u8  mcusr_raw;
    __u8  optiboot_r2;
    __u32 boot_count;
    __u32 uptime_ticks;
    __u16 rx_frames_ok;
    __u16 rx_crc_errors;
};

struct uno_psv_ioc_silicon_id {
    __u8  dev_sig[3];
    __u8  fuse_low;
    __u8  fuse_high;
    __u8  fuse_ext;
    __u8  lock_bits;
    __u8  osccal_factory;
    __u16 optiboot_crc16;
    __u8  sig_row[32];
};

struct uno_psv_ioc_bist {
    __u16 sram_bytes_tested;
    __u8  march_pass;
    __u8  fault_inject_pass;
    __u16 first_fail_addr;
    __u32 alu_golden_sig;
    __u16 flash_app_crc16;
    __u16 eeprom_crc16;
    __u16 bist_cycles_t1;
    __u16 stack_headroom_b;
};

struct uno_psv_ioc_telemetry {
    __u16 adc_bg_raw;
    __u16 vcc_mv;
    __u16 adc_temp_raw;
    __u16 ucsr0a_err_cnt;
    __u16 fe0_cnt;
    __u16 dor0_cnt;
    __u16 rx_crc_err_cnt;
    __u32 uptime_ticks;
};

struct uno_psv_ioc_adc_shmoo {
    /* Inputs */
    __u8  adps_code;
    __u8  samples;
    __u16 settle_us;
    __u8  pre_discharge;
    __u8  pad[3];
    /* Outputs */
    __u16 min_code;
    __u16 max_code;
    __u32 sum_codes;
    __u32 sum_sq_codes;
};

struct uno_psv_ioc_crash_dump {
    __u8  clear_after;
    __u8  reserved[3];
    __u32 magic;
    __u32 boot_count;
    __u16 wdt_trap_count;
    __u16 interrupted_pc_word;
    __u16 interrupted_sp;
    __u8  interrupted_sreg;
    __u8  last_cmd_opcode;
    __u8  fault_tag;
    __u8  last_mcusr;
    __u32 trap_tcnt1_ticks;
    __u16 crc16;
};

struct uno_psv_ioc_drv_stats {
    __u32 tx_frames;
    __u32 rx_frames_ok;
    __u32 rx_crc_drops;
    __u32 rx_len_drops;
    __u32 timeouts;
};

struct uno_psv_ioc_bus_loop {
    __u16 spi_shift_cycles[7];
    __u16 twi_100k_sla_cycles;
    __u16 twi_400k_sla_cycles;
    __u8  spi_wcol_fault_caught;
    __u8  twi_100k_start_twsr;
    __u8  twi_100k_rep_twsr;
    __u8  twi_100k_nack_twsr;
    __u8  twi_400k_nack_twsr;
    __u8  twi_bus_idle_ok;
    __u8  twi_sda_stuck_caught;
    __u8  pad;
};

struct uno_psv_ioc_pwm_capture {
    __u16 total_samples_per_pt;
    __u16 high_samples[5];
    __u8  int0_edge_matrix_mask;
    __u8  sram_pattern_bist_ok;
    __u16 pad;
};

#define UNO_PSV_IOC_PING           _IOR(UNO_PSV_IOC_MAGIC,  0x01, struct uno_psv_ioc_ping)
#define UNO_PSV_IOC_GET_SILICON_ID _IOR(UNO_PSV_IOC_MAGIC,  0x02, struct uno_psv_ioc_silicon_id)
#define UNO_PSV_IOC_RUN_BIST       _IOR(UNO_PSV_IOC_MAGIC,  0x03, struct uno_psv_ioc_bist)
#define UNO_PSV_IOC_GET_TELEMETRY  _IOR(UNO_PSV_IOC_MAGIC,  0x04, struct uno_psv_ioc_telemetry)
#define UNO_PSV_IOC_ADC_SHMOO_PT   _IOWR(UNO_PSV_IOC_MAGIC, 0x05, struct uno_psv_ioc_adc_shmoo)
#define UNO_PSV_IOC_GET_CRASH_DUMP _IOWR(UNO_PSV_IOC_MAGIC, 0x06, struct uno_psv_ioc_crash_dump)
#define UNO_PSV_IOC_DRIVER_STATS   _IOR(UNO_PSV_IOC_MAGIC,  0x07, struct uno_psv_ioc_drv_stats)
#define UNO_PSV_IOC_BUS_LOOP       _IOR(UNO_PSV_IOC_MAGIC,  0x08, struct uno_psv_ioc_bus_loop)
#define UNO_PSV_IOC_PWM_CAPTURE    _IOR(UNO_PSV_IOC_MAGIC,  0x09, struct uno_psv_ioc_pwm_capture)

#endif /* _UAPI_LINUX_UNO_PSV_H */
