/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _UAPI_LINUX_NEXYS_PSV_H
#define _UAPI_LINUX_NEXYS_PSV_H

#include <linux/types.h>
#include <linux/ioctl.h>

#define NEXYS_PSV_IOC_MAGIC  'N'
#define NEXYS_PSV_HW_MAGIC   0x4E583741U /* "NX7A" */

/* 1. Silicon Die Identity & Lock Status */
struct nexys_psv_ioc_die_info {
    __u32 arch_magic;
    __u32 arch_version;
    __u64 fuse_dna_57b;
    __u32 sys_status;
    __u32 uptime_cycles;
};

/* 2. On-Die 12-Bit XADC Voltage Rails & Thermal Droop Catchers */
struct nexys_psv_ioc_xadc_rails {
    __u32 die_temp_mc;       /* Milli-degrees Celsius */
    __u32 vccint_mv;         /* Core 1.0V rail in mV */
    __u32 vccaux_mv;         /* Aux 1.8V rail in mV */
    __u32 vccbram_mv;        /* BRAM 1.0V rail in mV */
    __u32 vccint_min_droop_mv;
    __u32 vccint_max_peak_mv;
};

/* 3. MMCM 14.881-ps Phase Shmoo Single Grid Point */
struct nexys_psv_ioc_shmoo_pt {
    __s16 target_ps_step;    /* Signed fine-PS step (1 step = 14.88095 ps) */
    __u8  path_sel;          /* 0..3 critical-path cone depth */
    __u8  pv_bank_mask;      /* 0x00..0xFF Power-Virus di/dt load */
    __u32 trials;            /* Number of 200 MHz clock trials */
    __u32 timing_errors;     /* Returned timing mismatch count */
    __u32 failing_bits_xor;  /* Returned failing bitmask */
};

/* 4. 128-Tap CARRY4 Picosecond TDC Wavefront Sample */
struct nexys_psv_ioc_tdc128 {
    __u16 ones_sum64;        /* 64-shot accumulated high taps (sub-ps resolution) */
    __u8  leading_edge_tap;  /* 0..128 thermometer edge index */
    __u8  reserved;
    __u32 raw_wavefront[4];  /* 128-bit CARRY4 snapshot */
};

/* 5. 5-Region Intra-Die Spatial Ring-Oscillator Measurement */
struct nexys_psv_ioc_spatial_ro {
    __u32 region_index;      /* [IN] 0..4 physical clock region */
    __u32 edges_10ms;        /* [OUT] RO cycles in 10.000 ms */
    __u32 freq_khz;          /* [OUT] Computed RO frequency in kHz */
};

/* 6. Direct-Silicon DDR2-400 (78.125 ps IDELAYE2) Eye Point */
struct nexys_psv_ioc_ddr2_eye_pt {
    __u8  read_ui_sel;       /* [IN] Coarse 2.50 ns UI slot (0..7) */
    __u8  idelay_tap;        /* [IN] Fine 78.125 ps IDELAYE2 tap (0..31) */
    __u16 burst_count;       /* [IN] Number of BL=4 bursts */
    __u32 total_bit_errors;  /* [OUT] Aggregate bit errors across 16 lanes */
    __u16 lane_errors[16];   /* [OUT] Per-pin DQ[0..15] bit error counts */
};

/* 7. In-Fabric ICAPE2 + FRAME_ECCE2 Silicon Configuration Audit */
struct nexys_psv_ioc_icap_audit {
    __u32 wbstar_test_pattern; /* [IN] Pattern written & read back via ICAPE2 */
    __u32 icap_idcode;         /* [OUT] 0x13631093 / 0x03631093 */
    __u32 icap_stat;           /* [OUT] Configuration STAT register */
    __u32 icap_wbstar_rb;      /* [OUT] Readback WBSTAR value */
    __u32 fecc_status;         /* [OUT] FRAME_ECCE2 syndrome & valid count */
};

/* 8. ISO-26262 TMR Hardware SEU / MBU Fault-Injection Verification */
struct nexys_psv_ioc_tmr_seu {
    __u8  lane_mask;           /* [IN] 0x1=1-lane SEU, 0x3=2-lane MBU */
    __u8  clear_before;        /* [IN] Reset counters prior to injection */
    __u16 heal_latency_cycles; /* [OUT] Measured hardware scrub cycles (1 = 10 ns) */
    __u32 flip_mask;           /* [IN] Bit positions flipped */
    __u32 seu_healed_count;    /* [OUT] Single-lane faults masked & scrubbed */
    __u32 mbu_alarm_count;     /* [OUT] Multi-lane uncorrectable alarms */
    __u32 golden_match_ok;     /* [OUT] 1 = voted output matches golden state */
};

/* 9. Zero-Wire On-Board 5-Chip Peripheral SLT Snapshot */
struct nexys_psv_ioc_multichip {
    __u16 lan8720_phy_id1;     /* 0x0007 */
    __u16 lan8720_phy_id2;     /* 0xC0F1 */
    __u16 eth_rmii_tx_pkts;
    __u16 eth_rmii_rx_ok;
    __u8  adt7420_id;          /* 0xCB */
    __u8  reserved0;
    __s16 adt7420_temp_c_x128; /* 16-bit two's complement (1/128 deg C) */
    __u32 adxl362_ids;         /* 0x..F21DAD */
    __s16 adxl_x;
    __s16 adxl_y;
    __s16 adxl_z;
    __u16 pdm_ones_per_4096;
    __u32 qspi_jedec_id;
    __u32 qspi_sfdp_sig;       /* 0x50444653 ("SFDP") */
};

#define NEXYS_PSV_IOC_GET_DIE_INFO      _IOR(NEXYS_PSV_IOC_MAGIC,  0x01, struct nexys_psv_ioc_die_info)
#define NEXYS_PSV_IOC_READ_XADC_RAILS   _IOR(NEXYS_PSV_IOC_MAGIC,  0x02, struct nexys_psv_ioc_xadc_rails)
#define NEXYS_PSV_IOC_SET_POWER_VIRUS   _IOW(NEXYS_PSV_IOC_MAGIC,  0x03, __u32)
#define NEXYS_PSV_IOC_RUN_SHMOO_PT      _IOWR(NEXYS_PSV_IOC_MAGIC, 0x04, struct nexys_psv_ioc_shmoo_pt)
#define NEXYS_PSV_IOC_SAMPLE_TDC128     _IOR(NEXYS_PSV_IOC_MAGIC,  0x05, struct nexys_psv_ioc_tdc128)
#define NEXYS_PSV_IOC_MEAS_SPATIAL_RO   _IOWR(NEXYS_PSV_IOC_MAGIC, 0x06, struct nexys_psv_ioc_spatial_ro)
#define NEXYS_PSV_IOC_DDR2_EYE_PT       _IOWR(NEXYS_PSV_IOC_MAGIC, 0x07, struct nexys_psv_ioc_ddr2_eye_pt)
#define NEXYS_PSV_IOC_ICAP_AUDIT        _IOWR(NEXYS_PSV_IOC_MAGIC, 0x08, struct nexys_psv_ioc_icap_audit)
#define NEXYS_PSV_IOC_TMR_SEU_INJECT    _IOWR(NEXYS_PSV_IOC_MAGIC, 0x09, struct nexys_psv_ioc_tmr_seu)
#define NEXYS_PSV_IOC_MULTICHIP_SLT     _IOR(NEXYS_PSV_IOC_MAGIC,  0x0A, struct nexys_psv_ioc_multichip)

#endif /* _UAPI_LINUX_NEXYS_PSV_H */
