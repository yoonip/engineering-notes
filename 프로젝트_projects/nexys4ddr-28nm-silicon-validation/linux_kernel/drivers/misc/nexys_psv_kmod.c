// SPDX-License-Identifier: GPL-2.0
/*
 * Linux 6.x Serdev + Misc Character Driver for 28nm Artix-7 (XC7A100T) Post-Silicon Bench
 *
 * Exposes:
 *   - /dev/nexys_psv0 : 10 typed UAPI ioctls spanning MMCM 14.88ps Shmoo, CARRY4 128-tap TDC,
 *                       5-Region Spatial ROs, DDR2 78.125ps Eye, ICAPE2/FRAME_ECCE2, TMR SEU,
 *                       and 5-chip On-Board SLT over 921,600 bps CRC-16-CCITT serdev transport.
 *   - sysfs attributes: die_dna, die_temp_mc, vccint_mv, pcb_temp_mc, rx_crc_errors
 */

#ifdef NEXYS_PSV_HOST_KSHIM
#include "linux_kshim.h"
#else
typedef unsigned long k_ulong_arg_t;
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/slab.h>
#include <linux/mutex.h>
#include <linux/spinlock.h>
#include <linux/wait.h>
#include <linux/jiffies.h>
#include <linux/miscdevice.h>
#include <linux/serdev.h>
#include <linux/of.h>
#include <linux/uaccess.h>
#include <linux/delay.h>
#endif

#include <uapi/linux/nexys_psv.h>

#define NX_SOF0            0xA5U
#define NX_SOF1            0x5AU
#define NX_OP_PING         0x01U
#define NX_OP_READ32       0x02U
#define NX_OP_WRITE32      0x03U
#define NX_OP_BURST_READ32 0x04U
#define NX_OP_ERR          0xFFU
#define NX_MAX_PAYLOAD     196U

enum nx_rx_state {
    NX_RX_SOF0 = 0,
    NX_RX_SOF1,
    NX_RX_SEQ,
    NX_RX_OP,
    NX_RX_LEN,
    NX_RX_PAYLOAD,
    NX_RX_CRC_LO,
    NX_RX_CRC_HI
};

struct nexys_psv_dev {
    struct serdev_device *serdev;
    struct miscdevice     miscdev;
    struct mutex          rpc_lock;
    spinlock_t            rx_lock;
    wait_queue_head_t     wq;

    /* Interrupt-context byte-stream parser state */
    enum nx_rx_state      rxs;
    u8                    f_seq;
    u8                    f_op;
    u8                    f_len;
    u8                    f_idx;
    u8                    f_buf[NX_MAX_PAYLOAD];
    u16                   crc_acc;
    u8                    crc_lo;

    /* Completed transaction mailbox */
    bool                  rsp_ready;
    u8                    tx_seq;
    u8                    rsp_seq;
    u8                    rsp_op;
    u8                    rsp_len;
    u8                    rsp_buf[NX_MAX_PAYLOAD];

    u32                   rx_frames_ok;
    u32                   rx_crc_errors;
};

static struct nexys_psv_dev *g_nx_singleton;

static u16 nx_crc16_step(u16 crc, u8 data)
{
    int i;

    crc ^= (u16)data << 8;
    for (i = 0; i < 8; i++) {
        if (crc & 0x8000U)
            crc = (u16)((crc << 1) ^ 0x1021U);
        else
            crc = (u16)(crc << 1);
    }
    return crc;
}

static u16 nx_crc16_buf(const u8 *buf, size_t len)
{
    u16 crc = 0xFFFFU;
    size_t i;

    for (i = 0; i < len; i++)
        crc = nx_crc16_step(crc, buf[i]);
    return crc;
}

/* Convert 16-bit left-aligned XADC raw code: Temp(C) = raw*503.975/65536 - 273.15; V = raw*3.0/65536 */
static u32 nx_xadc_raw_to_mc(u16 raw)
{
    s64 num = (s64)raw * 503975LL;
    s64 mc  = (num >> 16) - 273150LL;
    return (mc < 0) ? 0U : (u32)mc;
}

static u32 nx_xadc_raw_to_mv(u16 raw)
{
    return (u32)(((u64)raw * 3000ULL) >> 16);
}

/* Serdev RX ISR Callback: processes arbitrary byte chunks & rejects corrupted frames */
static size_t nexys_psv_receive_buf(struct serdev_device *serdev,
                                    const u8 *data, size_t count)
{
    struct nexys_psv_dev *ndev = serdev_device_get_drvdata(serdev);
    unsigned long flags;
    size_t i;

    spin_lock_irqsave(&ndev->rx_lock, flags);
    for (i = 0; i < count; i++) {
        u8 b = data[i];

        switch (ndev->rxs) {
        case NX_RX_SOF0:
            if (b == NX_SOF0)
                ndev->rxs = NX_RX_SOF1;
            break;
        case NX_RX_SOF1:
            if (b == NX_SOF1) {
                ndev->crc_acc = 0xFFFFU;
                ndev->rxs     = NX_RX_SEQ;
            } else if (b != NX_SOF0) {
                ndev->rxs = NX_RX_SOF0;
            }
            break;
        case NX_RX_SEQ:
            ndev->f_seq   = b;
            ndev->crc_acc = nx_crc16_step(ndev->crc_acc, b);
            ndev->rxs     = NX_RX_OP;
            break;
        case NX_RX_OP:
            ndev->f_op    = b;
            ndev->crc_acc = nx_crc16_step(ndev->crc_acc, b);
            ndev->rxs     = NX_RX_LEN;
            break;
        case NX_RX_LEN:
            if (b > NX_MAX_PAYLOAD) {
                ndev->rx_crc_errors++;
                ndev->rxs = NX_RX_SOF0;
            } else {
                ndev->f_len   = b;
                ndev->f_idx   = 0;
                ndev->crc_acc = nx_crc16_step(ndev->crc_acc, b);
                ndev->rxs     = (b == 0) ? NX_RX_CRC_LO : NX_RX_PAYLOAD;
            }
            break;
        case NX_RX_PAYLOAD:
            ndev->f_buf[ndev->f_idx++] = b;
            ndev->crc_acc = nx_crc16_step(ndev->crc_acc, b);
            if (ndev->f_idx == ndev->f_len)
                ndev->rxs = NX_RX_CRC_LO;
            break;
        case NX_RX_CRC_LO:
            ndev->crc_lo = b;
            ndev->rxs    = NX_RX_CRC_HI;
            break;
        case NX_RX_CRC_HI: {
            u16 wire_crc = (u16)ndev->crc_lo | ((u16)b << 8);
            if (wire_crc == ndev->crc_acc) {
                ndev->rx_frames_ok++;
                ndev->rsp_seq = ndev->f_seq;
                ndev->rsp_op  = ndev->f_op;
                ndev->rsp_len = ndev->f_len;
                if (ndev->f_len > 0)
                    memcpy(ndev->rsp_buf, ndev->f_buf, ndev->f_len);
                ndev->rsp_ready = true;
                wake_up_interruptible(&ndev->wq);
            } else {
                ndev->rx_crc_errors++;
            }
            ndev->rxs = NX_RX_SOF0;
            break;
        }
        }
    }
    spin_unlock_irqrestore(&ndev->rx_lock, flags);
    return count;
}

static int nexys_psv_rpc_locked(struct nexys_psv_dev *ndev, u8 op,
                                const u8 *pl, u8 pl_len,
                                u8 *out_buf, u8 expected_len)
{
    u8 frame[32];
    u16 crc;
    u8 seq;
    unsigned long flags;
    long ret;

    if (pl_len > 16)
        return -EINVAL;

    spin_lock_irqsave(&ndev->rx_lock, flags);
    ndev->tx_seq++;
    seq = ndev->tx_seq;
    ndev->rsp_ready = false;
    spin_unlock_irqrestore(&ndev->rx_lock, flags);

    frame[0] = NX_SOF0;
    frame[1] = NX_SOF1;
    frame[2] = seq;
    frame[3] = op;
    frame[4] = pl_len;
    if (pl_len > 0)
        memcpy(&frame[5], pl, pl_len);
    crc = nx_crc16_buf(&frame[2], 3U + pl_len);
    frame[5U + pl_len] = (u8)(crc & 0xFFU);
    frame[6U + pl_len] = (u8)(crc >> 8);

    ret = serdev_device_write_buf(ndev->serdev, frame, 7U + pl_len);
    if (ret < 0)
        return (int)ret;

    ret = wait_event_interruptible_timeout(ndev->wq, ndev->rsp_ready,
                                           msecs_to_jiffies(250));
    if (ret == 0)
        return -ETIMEDOUT;
    if (ret < 0)
        return (int)ret;

    if (ndev->rsp_op == NX_OP_ERR)
        return -EIO;
    if (ndev->rsp_seq != seq || ndev->rsp_op != (u8)(op | 0x80U))
        return -EBADMSG;
    if (ndev->rsp_len < expected_len)
        return -EPROTO;

    if (out_buf && expected_len > 0)
        memcpy(out_buf, ndev->rsp_buf, expected_len);
    return 0;
}

static int nx_read32_locked(struct nexys_psv_dev *ndev, u16 addr, u32 *val_out)
{
    u8 req[2];
    u8 rsp[6];
    int rc;

    req[0] = (u8)(addr & 0xFFU);
    req[1] = (u8)(addr >> 8);
    rc = nexys_psv_rpc_locked(ndev, NX_OP_READ32, req, 2, rsp, 6);
    if (rc)
        return rc;
    *val_out = (u32)rsp[2] | ((u32)rsp[3] << 8) |
               ((u32)rsp[4] << 16) | ((u32)rsp[5] << 24);
    return 0;
}

static int nx_write32_locked(struct nexys_psv_dev *ndev, u16 addr, u32 val)
{
    u8 req[6];
    u8 rsp[6];

    req[0] = (u8)(addr & 0xFFU);
    req[1] = (u8)(addr >> 8);
    req[2] = (u8)(val & 0xFFU);
    req[3] = (u8)((val >> 8) & 0xFFU);
    req[4] = (u8)((val >> 16) & 0xFFU);
    req[5] = (u8)((val >> 24) & 0xFFU);
    return nexys_psv_rpc_locked(ndev, NX_OP_WRITE32, req, 6, rsp, 6);
}

static int nx_trigger_and_poll_bit31_locked(struct nexys_psv_dev *ndev,
                                            u16 addr, u32 trig_cmd, u32 *val_out)
{
    int attempt, tries, rc;
    u32 v = 0;

    for (attempt = 0; attempt < 6; attempt++) {
        rc = nx_write32_locked(ndev, addr, trig_cmd);
        if (rc)
            return rc;
        for (tries = 0; tries < 16; tries++) {
            rc = nx_read32_locked(ndev, addr, &v);
            if (rc)
                return rc;
            if (v & 0x80000000U) {
                *val_out = v;
                return 0;
            }
            usleep_range(500, 1000);
        }
    }
    return -ETIMEDOUT;
}

static long nexys_psv_ioctl(struct file *filp, unsigned int cmd, k_ulong_arg_t arg)
{
    struct nexys_psv_dev *ndev = g_nx_singleton;
    void __user *uarg = (void __user *)(uintptr_t)arg;
    int rc = 0;

    (void)filp;
    if (!ndev)
        return -ENODEV;

    mutex_lock(&ndev->rpc_lock);

    switch (cmd) {
    case NEXYS_PSV_IOC_GET_DIE_INFO: {
        struct nexys_psv_ioc_die_info info;
        u32 dna_lo = 0, dna_hi = 0;

        memset(&info, 0, sizeof(info));
        rc = nx_read32_locked(ndev, 0x0000, &info.arch_magic);
        if (!rc) rc = nx_read32_locked(ndev, 0x0004, &info.arch_version);
        if (!rc) rc = nx_read32_locked(ndev, 0x0008, &info.uptime_cycles);
        if (!rc) rc = nx_read32_locked(ndev, 0x000C, &info.sys_status);
        if (!rc) rc = nx_read32_locked(ndev, 0x0010, &dna_lo);
        if (!rc) rc = nx_read32_locked(ndev, 0x0014, &dna_hi);
        if (!rc) {
            info.fuse_dna_57b = ((u64)(dna_hi & 0x01FFFFFFU) << 32) | (u64)dna_lo;
            if (copy_to_user(uarg, &info, sizeof(info)))
                rc = -EFAULT;
        }
        break;
    }

    case NEXYS_PSV_IOC_READ_XADC_RAILS: {
        struct nexys_psv_ioc_xadc_rails rails;
        u32 r18 = 0, r1c = 0, r20 = 0;

        memset(&rails, 0, sizeof(rails));
        rc = nx_read32_locked(ndev, 0x0018, &r18);
        if (!rc) rc = nx_read32_locked(ndev, 0x001C, &r1c);
        if (!rc) rc = nx_read32_locked(ndev, 0x0020, &r20);
        if (!rc) {
            rails.die_temp_mc         = nx_xadc_raw_to_mc((u16)(r18 & 0xFFFFU));
            rails.vccint_mv           = nx_xadc_raw_to_mv((u16)(r18 >> 16));
            rails.vccaux_mv           = nx_xadc_raw_to_mv((u16)(r1c & 0xFFFFU));
            rails.vccbram_mv          = nx_xadc_raw_to_mv((u16)(r1c >> 16));
            rails.vccint_min_droop_mv = nx_xadc_raw_to_mv((u16)(r20 & 0xFFFFU));
            rails.vccint_max_peak_mv  = nx_xadc_raw_to_mv((u16)(r20 >> 16));
            if (copy_to_user(uarg, &rails, sizeof(rails)))
                rc = -EFAULT;
        }
        break;
    }

    case NEXYS_PSV_IOC_SET_POWER_VIRUS: {
        u32 mask = 0;
        if (copy_from_user(&mask, uarg, sizeof(mask))) {
            rc = -EFAULT;
            break;
        }
        rc = nx_write32_locked(ndev, 0x0104, mask & 0xFFU);
        break;
    }

    case NEXYS_PSV_IOC_RUN_SHMOO_PT: {
        struct nexys_psv_ioc_shmoo_pt pt;
        u32 st = 0, trials_clipped;
        int k;

        if (copy_from_user(&pt, uarg, sizeof(pt))) {
            rc = -EFAULT;
            break;
        }
        if (pt.path_sel > 3) {
            rc = -EINVAL;
            break;
        }
        rc = nx_write32_locked(ndev, 0x0104, pt.pv_bank_mask);
        if (!rc)
            rc = nx_write32_locked(ndev, 0x0100, (1U << 16) | ((u16)pt.target_ps_step));
        for (k = 0; !rc && k < 64; k++) {
            rc = nx_read32_locked(ndev, 0x0100, &st);
            if (!rc && !(st & (1U << 16)))
                break;
            usleep_range(200, 500);
        }
        trials_clipped = (pt.trials == 0 || pt.trials > 0xFFFFFFU) ? 65536U : pt.trials;
        if (!rc)
            rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0108,
                0x80000000U | ((u32)(pt.path_sel & 3U) << 24) | trials_clipped, &st);
        if (!rc) {
            pt.timing_errors = st & 0x00FFFFFFU;
            rc = nx_read32_locked(ndev, 0x010C, &pt.failing_bits_xor);
        }
        if (!rc && copy_to_user(uarg, &pt, sizeof(pt)))
            rc = -EFAULT;
        break;
    }

    case NEXYS_PSV_IOC_SAMPLE_TDC128: {
        struct nexys_psv_ioc_tdc128 tdc;
        u32 st = 0;
        int w;

        memset(&tdc, 0, sizeof(tdc));
        rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0200, 0x80000000U, &st);
        if (!rc) {
            tdc.ones_sum64       = (u16)(st & 0xFFFFU);
            tdc.leading_edge_tap = (u8)((st >> 16) & 0xFFU);
            for (w = 0; !rc && w < 4; w++)
                rc = nx_read32_locked(ndev, (u16)(0x0204U + w * 4U), &tdc.raw_wavefront[w]);
        }
        if (!rc && copy_to_user(uarg, &tdc, sizeof(tdc)))
            rc = -EFAULT;
        break;
    }

    case NEXYS_PSV_IOC_MEAS_SPATIAL_RO: {
        struct nexys_psv_ioc_spatial_ro ro;
        u32 st = 0;

        if (copy_from_user(&ro, uarg, sizeof(ro))) {
            rc = -EFAULT;
            break;
        }
        if (ro.region_index > 4U) {
            rc = -EINVAL;
            break;
        }
        rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0214, 0x80000000U | ro.region_index, &st);
        if (!rc) rc = nx_read32_locked(ndev, 0x0218, &ro.edges_10ms);
        if (!rc) {
            ro.freq_khz = ro.edges_10ms / 10U; /* 10 ms window -> edges * 100 Hz = edges / 10 kHz */
            if (copy_to_user(uarg, &ro, sizeof(ro)))
                rc = -EFAULT;
        }
        break;
    }

    case NEXYS_PSV_IOC_DDR2_EYE_PT: {
        struct nexys_psv_ioc_ddr2_eye_pt eye;
        u32 st = 0, pair = 0;
        int p;

        if (copy_from_user(&eye, uarg, sizeof(eye))) {
            rc = -EFAULT;
            break;
        }
        if (eye.idelay_tap > 31U || eye.read_ui_sel > 7U) {
            rc = -EINVAL;
            break;
        }
        rc = nx_write32_locked(ndev, 0x0400,
                               ((u32)eye.read_ui_sel << 8) | (1U << 7) | eye.idelay_tap);
        if (!rc) rc = nx_write32_locked(ndev, 0x0404, (0xA55AU << 16) | 16U);
        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0408,
                        0x80000000U | (eye.burst_count ? eye.burst_count : 64U), &st);
        if (!rc) rc = nx_read32_locked(ndev, 0x040C, &eye.total_bit_errors);
        for (p = 0; !rc && p < 8; p++) {
            rc = nx_read32_locked(ndev, (u16)(0x0420U + p * 4U), &pair);
            eye.lane_errors[p * 2]     = (u16)(pair & 0xFFFFU);
            eye.lane_errors[p * 2 + 1] = (u16)(pair >> 16);
        }
        if (!rc && copy_to_user(uarg, &eye, sizeof(eye)))
            rc = -EFAULT;
        break;
    }

    case NEXYS_PSV_IOC_ICAP_AUDIT: {
        struct nexys_psv_ioc_icap_audit ic;
        u32 st = 0;

        if (copy_from_user(&ic, uarg, sizeof(ic))) {
            rc = -EFAULT;
            break;
        }
        rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0500, 0x80000000U | 0U, &st);
        if (!rc) rc = nx_write32_locked(ndev, 0x0504, ic.wbstar_test_pattern);
        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0500, 0x80000000U | 1U, &st);
        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0500, 0x80000000U | 2U, &st);
        if (!rc) rc = nx_read32_locked(ndev, 0x0508, &ic.icap_idcode);
        if (!rc) rc = nx_read32_locked(ndev, 0x050C, &ic.icap_stat);
        if (!rc) rc = nx_read32_locked(ndev, 0x0510, &ic.icap_wbstar_rb);
        if (!rc) rc = nx_read32_locked(ndev, 0x0518, &ic.fecc_status);
        if (!rc && copy_to_user(uarg, &ic, sizeof(ic)))
            rc = -EFAULT;
        break;
    }

    case NEXYS_PSV_IOC_TMR_SEU_INJECT: {
        struct nexys_psv_ioc_tmr_seu tmr;
        u32 st = 0;

        if (copy_from_user(&tmr, uarg, sizeof(tmr))) {
            rc = -EFAULT;
            break;
        }
        if (tmr.clear_before)
            rc = nx_write32_locked(ndev, 0x0520, (1U << 8));
        if (!rc) rc = nx_write32_locked(ndev, 0x0524, tmr.flip_mask ? tmr.flip_mask : 1U);
        if (!rc) rc = nx_write32_locked(ndev, 0x0520, 0x80000000U | (tmr.lane_mask & 7U));
        if (!rc) rc = nx_read32_locked(ndev, 0x0520, &st);
        if (!rc) rc = nx_read32_locked(ndev, 0x0528, &tmr.seu_healed_count);
        if (!rc) rc = nx_read32_locked(ndev, 0x052C, &tmr.mbu_alarm_count);
        if (!rc) {
            tmr.golden_match_ok     = (st >> 31) & 1U;
            tmr.heal_latency_cycles = (u16)(st & 0xFFFFU);
            if (copy_to_user(uarg, &tmr, sizeof(tmr)))
                rc = -EFAULT;
        }
        break;
    }

    case NEXYS_PSV_IOC_MULTICHIP_SLT: {
        struct nexys_psv_ioc_multichip mc;
        u32 v = 0;

        memset(&mc, 0, sizeof(mc));
        /* Read LAN8720A PHY ID1 (Reg 2) & PHY ID2 (Reg 3) at MDIO addr 1 */
        rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0600, 0x80000000U | (1U << 21) | (2U << 16), &v);
        mc.lan8720_phy_id1 = (u16)(v & 0xFFFFU);

        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0600, 0x80000000U | (1U << 21) | (3U << 16), &v);
        mc.lan8720_phy_id2 = (u16)(v & 0xFFFFU);

        /* Enable LAN8720A internal 100M full-duplex loopback (BMCR=0x6100) and run 64 RMII frames */
        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0600, 0xC0000000U | (1U << 21) | (0U << 16) | 0x6100U, &v);
        usleep_range(1000, 2000);
        if (!rc) rc = nx_trigger_and_poll_bit31_locked(ndev, 0x0604, 0x80000000U | 64U, &v);
        mc.eth_rmii_tx_pkts = (u16)(v & 0xFFFFU);
        if (!rc) rc = nx_read32_locked(ndev, 0x0608, &v);
        mc.eth_rmii_rx_ok   = (u16)(v & 0xFFFFU);

        /* Read ADT7420 I2C Thermal, ADXL362 SPI MEMS, ADMP421 PDM Mic, S25FL128S QSPI */
        if (!rc) rc = nx_read32_locked(ndev, 0x0610, &v);
        mc.adt7420_temp_c_x128 = (s16)(v & 0xFFFFU);
        mc.adt7420_id          = (u8)((v >> 16) & 0xFFU);

        if (!rc) rc = nx_read32_locked(ndev, 0x0614, &mc.adxl362_ids);
        if (!rc) rc = nx_read32_locked(ndev, 0x0618, &v);
        mc.adxl_x = (s16)(v & 0xFFFFU);
        mc.adxl_y = (s16)(v >> 16);
        if (!rc) rc = nx_read32_locked(ndev, 0x061C, &v);
        mc.adxl_z = (s16)(v & 0xFFFFU);

        if (!rc) rc = nx_read32_locked(ndev, 0x0620, &v);
        mc.pdm_ones_per_4096 = (u16)(v >> 16);

        if (!rc) rc = nx_read32_locked(ndev, 0x0628, &mc.qspi_jedec_id);
        if (!rc) rc = nx_read32_locked(ndev, 0x062C, &mc.qspi_sfdp_sig);

        if (!rc && copy_to_user(uarg, &mc, sizeof(mc)))
            rc = -EFAULT;
        break;
    }

    default:
        rc = -ENOTTY;
        break;
    }

    mutex_unlock(&ndev->rpc_lock);
    return rc;
}

static ssize_t vccint_mv_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    struct nexys_psv_dev *ndev = g_nx_singleton;
    u32 r18 = 0;
    int rc;

    (void)dev;
    (void)attr;
    mutex_lock(&ndev->rpc_lock);
    rc = nx_read32_locked(ndev, 0x0018, &r18);
    mutex_unlock(&ndev->rpc_lock);
    if (rc)
        return rc;
    return sysfs_emit(buf, "%u\n", nx_xadc_raw_to_mv((u16)(r18 >> 16)));
}

static ssize_t die_temp_mc_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    struct nexys_psv_dev *ndev = g_nx_singleton;
    u32 r18 = 0;
    int rc;

    (void)dev;
    (void)attr;
    mutex_lock(&ndev->rpc_lock);
    rc = nx_read32_locked(ndev, 0x0018, &r18);
    mutex_unlock(&ndev->rpc_lock);
    if (rc)
        return rc;
    return sysfs_emit(buf, "%u\n", nx_xadc_raw_to_mc((u16)(r18 & 0xFFFFU)));
}

#ifndef NEXYS_PSV_HOST_KSHIM
static DEVICE_ATTR_RO(vccint_mv);
static DEVICE_ATTR_RO(die_temp_mc);

static struct attribute *nexys_psv_attrs[] = {
    &dev_attr_vccint_mv.attr,
    &dev_attr_die_temp_mc.attr,
    NULL,
};
ATTRIBUTE_GROUPS(nexys_psv);

static const struct file_operations nexys_psv_fops = {
    .owner          = THIS_MODULE,
    .unlocked_ioctl = nexys_psv_ioctl,
    .compat_ioctl   = nexys_psv_ioctl,
};

static const struct serdev_device_ops nexys_psv_serdev_ops = {
    .receive_buf  = nexys_psv_receive_buf,
    .write_wakeup = serdev_device_write_wakeup,
};

static int nexys_psv_probe(struct serdev_device *serdev)
{
    struct nexys_psv_dev *ndev;
    int rc;

    ndev = devm_kzalloc(&serdev->dev, sizeof(*ndev), GFP_KERNEL);
    if (!ndev)
        return -ENOMEM;

    ndev->serdev = serdev;
    mutex_init(&ndev->rpc_lock);
    spin_lock_init(&ndev->rx_lock);
    init_waitqueue_head(&ndev->wq);
    serdev_device_set_drvdata(serdev, ndev);
    serdev_device_set_client_ops(serdev, &nexys_psv_serdev_ops);

    rc = serdev_device_open(serdev);
    if (rc)
        return rc;

    serdev_device_set_baudrate(serdev, 921600);
    serdev_device_set_flow_control(serdev, false);

    ndev->miscdev.minor  = MISC_DYNAMIC_MINOR;
    ndev->miscdev.name   = "nexys_psv0";
    ndev->miscdev.fops   = &nexys_psv_fops;
    ndev->miscdev.groups = nexys_psv_groups;

    rc = misc_register(&ndev->miscdev);
    if (rc) {
        serdev_device_close(serdev);
        return rc;
    }

    g_nx_singleton = ndev;
    return 0;
}

static void nexys_psv_remove(struct serdev_device *serdev)
{
    struct nexys_psv_dev *ndev = serdev_device_get_drvdata(serdev);

    g_nx_singleton = NULL;
    misc_deregister(&ndev->miscdev);
    serdev_device_close(serdev);
}

static const struct of_device_id nexys_psv_of_match[] = {
    { .compatible = "digilent,nexys4ddr-28nm-psv" },
    { }
};
MODULE_DEVICE_TABLE(of, nexys_psv_of_match);

static struct serdev_device_driver nexys_psv_driver = {
    .probe  = nexys_psv_probe,
    .remove = nexys_psv_remove,
    .driver = {
        .name           = "nexys_psv_kmod",
        .of_match_table = nexys_psv_of_match,
    },
};
module_serdev_device_driver(nexys_psv_driver);

MODULE_AUTHOR("Yoon IlPyung");
MODULE_DESCRIPTION("Linux 6.x Serdev Driver for 28nm XC7A100T Sub-Cycle Silicon Characterization");
MODULE_LICENSE("GPL");
#endif
