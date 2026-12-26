/* SPDX-License-Identifier: GPL-2.0 */
/*
 * Linux 6.x Serdev + Misc Character Device Driver for ATmega328P Post-Silicon Validation DUT
 *
 * Exposes:
 *   - /dev/uno_psv0         : Synchronous typed ioctl ABI (uapi/linux/uno_psv.h) + JSON summary read()
 *   - /sys/class/misc/uno_psv0/{vcc_mv,die_temp_raw,silicon_sig,boot_count,rx_crc_drops}
 *
 * Architecture:
 *   - Uses Linux `serdev` (`struct serdev_device_driver`) for direct kernel-to-UART framing without
 *     userspace tty line-discipline jitter.
 *   - Interrupt/callback-safe byte-wise 8-state CRC-16-CCITT parser protected by spinlock + kfifo,
 *     paired with mutex-serialized synchronous request/response completion via wait_queue_head_t.
 */

#ifdef UNO_PSV_KSHIM
#include "linux_kshim.h"
#else
#include <linux/device.h>
#include <linux/errno.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/kfifo.h>
#include <linux/miscdevice.h>
#include <linux/mod_devicetable.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/serdev.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include <linux/uaccess.h>
#include <linux/wait.h>
#endif

#include "psv_proto.h"
#include "uapi/linux/uno_psv.h"

#define UNO_PSV_DRV_NAME       "uno_psv"
#define UNO_PSV_DEFAULT_BAUD   115200U
#define UNO_PSV_TIMEOUT_MS     400U

enum uno_psv_rx_state {
    K_RX_SOF0 = 0,
    K_RX_SOF1,
    K_RX_SEQ,
    K_RX_CMD,
    K_RX_LEN,
    K_RX_PAYLOAD,
    K_RX_CRC_LO,
    K_RX_CRC_HI
};

struct uno_psv_dev {
    struct serdev_device *serdev;
    struct miscdevice     miscdev;
    struct mutex          cmd_lock;
    spinlock_t            rx_lock;
    wait_queue_head_t     rsp_wq;

    /* Byte-stream parser state */
    enum uno_psv_rx_state rx_state;
    u8                    rx_seq;
    u8                    rx_cmd;
    u8                    rx_len;
    u8                    rx_idx;
    u8                    rx_crc_lo;
    u8                    rx_scratch[3U + PSV_MAX_PAYLOAD];

    /* Completed response mailbox matched against active_seq */
    u8                    active_seq;
    bool                  rsp_ready;
    u8                    rsp_cmd;
    u8                    rsp_len;
    u8                    rsp_payload[PSV_MAX_PAYLOAD];

    /* Driver telemetry & cached sysfs state */
    u32                   tx_frames;
    u32                   rx_frames_ok;
    u32                   rx_crc_drops;
    u32                   rx_len_drops;
    u32                   timeouts;

    u16                   cached_vcc_mv;
    u16                   cached_temp_raw;
    u32                   cached_boot_count;
    u8                    cached_sig[3];
};

static void uno_psv_feed_rx_byte(struct uno_psv_dev *udev, u8 b)
{
    switch (udev->rx_state) {
    case K_RX_SOF0:
        if (b == PSV_SOF0)
            udev->rx_state = K_RX_SOF1;
        break;

    case K_RX_SOF1:
        if (b == PSV_SOF1)
            udev->rx_state = K_RX_SEQ;
        else if (b != PSV_SOF0)
            udev->rx_state = K_RX_SOF0;
        break;

    case K_RX_SEQ:
        udev->rx_seq = b;
        udev->rx_scratch[0] = b;
        udev->rx_state = K_RX_CMD;
        break;

    case K_RX_CMD:
        udev->rx_cmd = b;
        udev->rx_scratch[1] = b;
        udev->rx_state = K_RX_LEN;
        break;

    case K_RX_LEN:
        udev->rx_len = b;
        udev->rx_scratch[2] = b;
        udev->rx_idx = 0;
        if (b > PSV_MAX_PAYLOAD) {
            udev->rx_len_drops++;
            udev->rx_state = K_RX_SOF0;
        } else if (b == 0) {
            udev->rx_state = K_RX_CRC_LO;
        } else {
            udev->rx_state = K_RX_PAYLOAD;
        }
        break;

    case K_RX_PAYLOAD:
        udev->rx_scratch[3U + udev->rx_idx] = b;
        udev->rx_idx++;
        if (udev->rx_idx >= udev->rx_len)
            udev->rx_state = K_RX_CRC_LO;
        break;

    case K_RX_CRC_LO:
        udev->rx_crc_lo = b;
        udev->rx_state = K_RX_CRC_HI;
        break;

    case K_RX_CRC_HI: {
        u16 wire_crc = (u16)udev->rx_crc_lo | ((u16)b << 8);
        u16 calc_crc = psv_crc16_ccitt(udev->rx_scratch, (u16)(3U + udev->rx_len));
        udev->rx_state = K_RX_SOF0;
        if (wire_crc != calc_crc) {
            udev->rx_crc_drops++;
            break;
        }
        udev->rx_frames_ok++;
        if (udev->rx_seq == udev->active_seq && !udev->rsp_ready) {
            udev->rsp_cmd = udev->rx_cmd;
            udev->rsp_len = udev->rx_len;
            if (udev->rx_len > 0)
                memcpy(udev->rsp_payload, &udev->rx_scratch[3], udev->rx_len);
            udev->rsp_ready = true;
            wake_up_interruptible(&udev->rsp_wq);
        }
        break;
    }
    }
}

static size_t uno_psv_serdev_receive_buf(struct serdev_device *serdev,
                                         const u8 *buf, size_t count)
{
    struct uno_psv_dev *udev = serdev_device_get_drvdata(serdev);
    unsigned long flags;
    size_t i;

    spin_lock_irqsave(&udev->rx_lock, flags);
    for (i = 0; i < count; ++i)
        uno_psv_feed_rx_byte(udev, buf[i]);
    spin_unlock_irqrestore(&udev->rx_lock, flags);

    return count;
}

static const struct serdev_device_ops uno_psv_serdev_ops = {
    .receive_buf  = uno_psv_serdev_receive_buf,
    .write_wakeup = serdev_device_write_wakeup,
};

static int uno_psv_transact(struct uno_psv_dev *udev, u8 cmd,
                            const void *req_pl, u8 req_len,
                            void *rsp_pl, u8 expected_rsp_len)
{
    u8 tx_pkt[7U + PSV_MAX_PAYLOAD];
    unsigned long flags;
    u16 crc;
    u8 seq;
    int ret;
    long wret;

    if (req_len > PSV_MAX_PAYLOAD)
        return -EINVAL;

    mutex_lock(&udev->cmd_lock);

    spin_lock_irqsave(&udev->rx_lock, flags);
    udev->active_seq = (u8)((udev->active_seq + 1U) & 0xFFU);
    seq = udev->active_seq;
    udev->rsp_ready = false;
    spin_unlock_irqrestore(&udev->rx_lock, flags);

    tx_pkt[0] = PSV_SOF0;
    tx_pkt[1] = PSV_SOF1;
    tx_pkt[2] = seq;
    tx_pkt[3] = cmd;
    tx_pkt[4] = req_len;
    if (req_len > 0 && req_pl != NULL)
        memcpy(&tx_pkt[5], req_pl, req_len);

    crc = psv_crc16_ccitt(&tx_pkt[2], (u16)(3U + req_len));
    tx_pkt[5U + req_len] = (u8)(crc & 0xFFU);
    tx_pkt[6U + req_len] = (u8)(crc >> 8);

    ret = serdev_device_write_buf(udev->serdev, tx_pkt, 7U + req_len);
    if (ret < 0) {
        mutex_unlock(&udev->cmd_lock);
        return ret;
    }
    udev->tx_frames++;

    wret = wait_event_interruptible_timeout(udev->rsp_wq, udev->rsp_ready,
                                            msecs_to_jiffies(UNO_PSV_TIMEOUT_MS));
    if (wret == 0) {
        udev->timeouts++;
        mutex_unlock(&udev->cmd_lock);
        return -ETIMEDOUT;
    }
    if (wret < 0) {
        mutex_unlock(&udev->cmd_lock);
        return (int)wret;
    }

    if (udev->rsp_cmd == PSV_CMD_ERROR) {
        mutex_unlock(&udev->cmd_lock);
        return -EBADMSG;
    }
    if (udev->rsp_cmd != (u8)(cmd | PSV_RSP_FLAG) || udev->rsp_len != expected_rsp_len) {
        mutex_unlock(&udev->cmd_lock);
        return -EPROTO;
    }

    if (expected_rsp_len > 0 && rsp_pl != NULL)
        memcpy(rsp_pl, udev->rsp_payload, expected_rsp_len);

    mutex_unlock(&udev->cmd_lock);
    return 0;
}

#ifdef UNO_PSV_KSHIM
static long uno_psv_ioctl(struct file *filp, unsigned int cmd, uintptr_t arg)
#else
static long uno_psv_ioctl(struct file *filp, unsigned int cmd, unsigned long arg)
#endif
{
    struct uno_psv_dev *udev = container_of(filp->private_data, struct uno_psv_dev, miscdev);
    void __user *uarg = (void __user *)(uintptr_t)arg;
    int ret;

    switch (cmd) {
    case UNO_PSV_IOC_PING: {
        struct psv_rsp_ping fw_rsp;
        struct uno_psv_ioc_ping k_out;
        ret = uno_psv_transact(udev, PSV_CMD_PING, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        k_out.proto_version = fw_rsp.proto_version;
        k_out.mcusr_raw     = fw_rsp.mcusr_raw;
        k_out.optiboot_r2   = fw_rsp.optiboot_r2;
        k_out.boot_count    = fw_rsp.boot_count;
        k_out.uptime_ticks  = fw_rsp.uptime_ticks;
        k_out.rx_frames_ok  = fw_rsp.rx_frames_ok;
        k_out.rx_crc_errors = fw_rsp.rx_crc_errors;
        udev->cached_boot_count = fw_rsp.boot_count;
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_GET_SILICON_ID: {
        struct psv_rsp_silicon_id fw_rsp;
        struct uno_psv_ioc_silicon_id k_out;
        ret = uno_psv_transact(udev, PSV_CMD_SILICON_ID, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        memset(&k_out, 0, sizeof(k_out));
        memcpy(k_out.dev_sig, fw_rsp.dev_sig, 3);
        k_out.fuse_low       = fw_rsp.fuse_low;
        k_out.fuse_high      = fw_rsp.fuse_high;
        k_out.fuse_ext       = fw_rsp.fuse_ext;
        k_out.lock_bits      = fw_rsp.lock_bits;
        k_out.osccal_factory = fw_rsp.osccal_factory;
        k_out.optiboot_crc16 = fw_rsp.optiboot_crc16;
        memcpy(k_out.sig_row, fw_rsp.sig_row, 32);
        memcpy(udev->cached_sig, fw_rsp.dev_sig, 3);
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_RUN_BIST: {
        struct psv_rsp_bist fw_rsp;
        struct uno_psv_ioc_bist k_out;
        ret = uno_psv_transact(udev, PSV_CMD_BIST_EXEC, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        k_out.sram_bytes_tested = fw_rsp.sram_bytes_tested;
        k_out.march_pass        = fw_rsp.march_pass;
        k_out.fault_inject_pass = fw_rsp.fault_inject_pass;
        k_out.first_fail_addr   = fw_rsp.first_fail_addr;
        k_out.alu_golden_sig    = fw_rsp.alu_golden_sig;
        k_out.flash_app_crc16   = fw_rsp.flash_app_crc16;
        k_out.eeprom_crc16      = fw_rsp.eeprom_crc16;
        k_out.bist_cycles_t1    = fw_rsp.bist_cycles_t1;
        k_out.stack_headroom_b  = fw_rsp.stack_headroom_b;
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_GET_TELEMETRY: {
        struct psv_rsp_telemetry fw_rsp;
        struct uno_psv_ioc_telemetry k_out;
        ret = uno_psv_transact(udev, PSV_CMD_TELEMETRY, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        memset(&k_out, 0, sizeof(k_out));
        k_out.adc_bg_raw     = fw_rsp.adc_bg_raw;
        k_out.vcc_mv         = fw_rsp.vcc_mv;
        k_out.adc_temp_raw   = fw_rsp.adc_temp_raw;
        k_out.ucsr0a_err_cnt = fw_rsp.ucsr0a_err_cnt;
        k_out.fe0_cnt        = fw_rsp.fe0_cnt;
        k_out.dor0_cnt       = fw_rsp.dor0_cnt;
        k_out.rx_crc_err_cnt = fw_rsp.rx_crc_err_cnt;
        k_out.uptime_ticks   = fw_rsp.uptime_ticks;
        udev->cached_vcc_mv   = fw_rsp.vcc_mv;
        udev->cached_temp_raw = fw_rsp.adc_temp_raw;
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_ADC_SHMOO_PT: {
        struct uno_psv_ioc_adc_shmoo k_io;
        struct psv_req_adc_shmoo fw_req;
        struct psv_rsp_adc_shmoo fw_rsp;
        if (copy_from_user(&k_io, uarg, sizeof(k_io)))
            return -EFAULT;
        if (k_io.adps_code < 1 || k_io.adps_code > 7 || k_io.samples == 0 || k_io.samples > 64)
            return -EINVAL;
        fw_req.adps_code     = k_io.adps_code;
        fw_req.settle_us     = k_io.settle_us;
        fw_req.samples       = k_io.samples;
        fw_req.pre_discharge = k_io.pre_discharge;
        ret = uno_psv_transact(udev, PSV_CMD_ADC_SHMOO_PT, &fw_req, sizeof(fw_req),
                               &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        k_io.min_code     = fw_rsp.min_code;
        k_io.max_code     = fw_rsp.max_code;
        k_io.sum_codes    = fw_rsp.sum_codes;
        k_io.sum_sq_codes = fw_rsp.sum_sq_codes;
        if (copy_to_user(uarg, &k_io, sizeof(k_io)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_GET_CRASH_DUMP: {
        struct uno_psv_ioc_crash_dump k_io;
        struct psv_crash_blackbox fw_bb;
        u8 clr;
        if (copy_from_user(&k_io, uarg, sizeof(k_io)))
            return -EFAULT;
        clr = k_io.clear_after ? 1U : 0U;
        ret = uno_psv_transact(udev, PSV_CMD_CRASH_DUMP_READ, &clr, 1U, &fw_bb, sizeof(fw_bb));
        if (ret)
            return ret;
        k_io.magic               = fw_bb.magic;
        k_io.boot_count          = fw_bb.boot_count;
        k_io.wdt_trap_count      = fw_bb.wdt_trap_count;
        k_io.interrupted_pc_word = fw_bb.interrupted_pc_word;
        k_io.interrupted_sp      = fw_bb.interrupted_sp;
        k_io.interrupted_sreg    = fw_bb.interrupted_sreg;
        k_io.last_cmd_opcode     = fw_bb.last_cmd_opcode;
        k_io.fault_tag           = fw_bb.fault_tag;
        k_io.last_mcusr          = fw_bb.last_mcusr;
        k_io.trap_tcnt1_ticks    = fw_bb.trap_tcnt1_ticks;
        k_io.crc16               = fw_bb.crc16;
        if (copy_to_user(uarg, &k_io, sizeof(k_io)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_DRIVER_STATS: {
        struct uno_psv_ioc_drv_stats st;
        unsigned long flags;
        spin_lock_irqsave(&udev->rx_lock, flags);
        st.tx_frames    = udev->tx_frames;
        st.rx_frames_ok = udev->rx_frames_ok;
        st.rx_crc_drops = udev->rx_crc_drops;
        st.rx_len_drops = udev->rx_len_drops;
        st.timeouts     = udev->timeouts;
        spin_unlock_irqrestore(&udev->rx_lock, flags);
        if (copy_to_user(uarg, &st, sizeof(st)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_BUS_LOOP: {
        struct psv_rsp_bus_loop fw_rsp;
        struct uno_psv_ioc_bus_loop k_out;
        int i;
        ret = uno_psv_transact(udev, PSV_CMD_BUS_LOOP, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        memset(&k_out, 0, sizeof(k_out));
        for (i = 0; i < 7; ++i)
            k_out.spi_shift_cycles[i] = fw_rsp.spi_shift_cycles[i];
        k_out.twi_100k_sla_cycles   = fw_rsp.twi_100k_sla_cycles;
        k_out.twi_400k_sla_cycles   = fw_rsp.twi_400k_sla_cycles;
        k_out.spi_wcol_fault_caught = fw_rsp.spi_wcol_fault_caught;
        k_out.twi_100k_start_twsr   = fw_rsp.twi_100k_start_twsr;
        k_out.twi_100k_rep_twsr     = fw_rsp.twi_100k_rep_twsr;
        k_out.twi_100k_nack_twsr    = fw_rsp.twi_100k_nack_twsr;
        k_out.twi_400k_nack_twsr    = fw_rsp.twi_400k_nack_twsr;
        k_out.twi_bus_idle_ok       = fw_rsp.twi_bus_idle_ok;
        k_out.twi_sda_stuck_caught  = fw_rsp.twi_sda_stuck_caught;
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    case UNO_PSV_IOC_PWM_CAPTURE: {
        struct psv_rsp_pwm_capture fw_rsp;
        struct uno_psv_ioc_pwm_capture k_out;
        int i;
        ret = uno_psv_transact(udev, PSV_CMD_PWM_CAPTURE, NULL, 0, &fw_rsp, sizeof(fw_rsp));
        if (ret)
            return ret;
        memset(&k_out, 0, sizeof(k_out));
        k_out.total_samples_per_pt  = fw_rsp.total_samples_per_pt;
        for (i = 0; i < 5; ++i)
            k_out.high_samples[i]   = fw_rsp.high_samples[i];
        k_out.int0_edge_matrix_mask = fw_rsp.int0_edge_matrix_mask;
        k_out.sram_pattern_bist_ok  = fw_rsp.sram_pattern_bist_ok;
        if (copy_to_user(uarg, &k_out, sizeof(k_out)))
            return -EFAULT;
        return 0;
    }

    default:
        return -ENOTTY;
    }
}

static ssize_t uno_psv_read(struct file *filp, char __user *buf, size_t count, loff_t *ppos)
{
    struct uno_psv_dev *udev = container_of(filp->private_data, struct uno_psv_dev, miscdev);
    struct psv_rsp_telemetry tel;
    char summary[160];
    int len, ret;

    if (*ppos > 0)
        return 0;

    ret = uno_psv_transact(udev, PSV_CMD_TELEMETRY, NULL, 0, &tel, sizeof(tel));
    if (ret)
        return ret;

    udev->cached_vcc_mv   = tel.vcc_mv;
    udev->cached_temp_raw = tel.adc_temp_raw;

    len = scnprintf(summary, sizeof(summary),
                    "sig=%02x%02x%02x vcc_mv=%u temp_raw=%u tx=%u rx_ok=%u crc_drops=%u\n",
                    udev->cached_sig[0], udev->cached_sig[1], udev->cached_sig[2],
                    tel.vcc_mv, tel.adc_temp_raw,
                    udev->tx_frames, udev->rx_frames_ok, udev->rx_crc_drops);

    if (count < (size_t)len)
        len = (int)count;
    if (copy_to_user(buf, summary, (size_t)len))
        return -EFAULT;

    *ppos += len;
    return len;
}

static const struct file_operations uno_psv_fops = {
    .owner          = THIS_MODULE,
    .unlocked_ioctl = uno_psv_ioctl,
    .read           = uno_psv_read,
    .llseek         = no_llseek,
};

/* --- sysfs telemetry attributes (/sys/class/misc/uno_psv0/<attr>) --- */
static ssize_t vcc_mv_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    struct uno_psv_dev *udev = dev_get_drvdata(dev);
    struct psv_rsp_telemetry tel;
    (void)attr;
    if (uno_psv_transact(udev, PSV_CMD_TELEMETRY, NULL, 0, &tel, sizeof(tel)) == 0) {
        udev->cached_vcc_mv   = tel.vcc_mv;
        udev->cached_temp_raw = tel.adc_temp_raw;
    }
    return sysfs_emit(buf, "%u\n", udev->cached_vcc_mv);
}
static DEVICE_ATTR_RO(vcc_mv);

static ssize_t die_temp_raw_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    struct uno_psv_dev *udev = dev_get_drvdata(dev);
    (void)attr;
    return sysfs_emit(buf, "%u\n", udev->cached_temp_raw);
}
static DEVICE_ATTR_RO(die_temp_raw);

static ssize_t rx_crc_drops_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    struct uno_psv_dev *udev = dev_get_drvdata(dev);
    (void)attr;
    return sysfs_emit(buf, "%u\n", udev->rx_crc_drops);
}
static DEVICE_ATTR_RO(rx_crc_drops);

static struct attribute *uno_psv_attrs[] = {
    &dev_attr_vcc_mv.attr,
    &dev_attr_die_temp_raw.attr,
    &dev_attr_rx_crc_drops.attr,
    NULL,
};
ATTRIBUTE_GROUPS(uno_psv);

static int uno_psv_probe(struct serdev_device *serdev)
{
    struct uno_psv_dev *udev;
    int ret;

    udev = devm_kzalloc(&serdev->dev, sizeof(*udev), GFP_KERNEL);
    if (!udev)
        return -ENOMEM;

    udev->serdev = serdev;
    mutex_init(&udev->cmd_lock);
    spin_lock_init(&udev->rx_lock);
    init_waitqueue_head(&udev->rsp_wq);
    serdev_device_set_drvdata(serdev, udev);
    serdev_device_set_client_ops(serdev, &uno_psv_serdev_ops);

    ret = serdev_device_open(serdev);
    if (ret)
        return ret;

    serdev_device_set_baudrate(serdev, UNO_PSV_DEFAULT_BAUD);
    serdev_device_set_flow_control(serdev, false);

    udev->miscdev.minor  = MISC_DYNAMIC_MINOR;
    udev->miscdev.name   = "uno_psv0";
    udev->miscdev.fops   = &uno_psv_fops;
    udev->miscdev.groups = uno_psv_groups;

    ret = misc_register(&udev->miscdev);
    if (ret) {
        serdev_device_close(serdev);
        return ret;
    }
    if (udev->miscdev.this_device)
        dev_set_drvdata(udev->miscdev.this_device, udev);

    return 0;
}

static void uno_psv_remove(struct serdev_device *serdev)
{
    struct uno_psv_dev *udev = serdev_device_get_drvdata(serdev);
    misc_deregister(&udev->miscdev);
    serdev_device_close(serdev);
}

static const struct of_device_id uno_psv_of_match[] = {
    { .compatible = "uno-psv,atmega328p-dut" },
    { /* sentinel */ }
};
MODULE_DEVICE_TABLE(of, uno_psv_of_match);

static struct serdev_device_driver uno_psv_driver = {
    .probe  = uno_psv_probe,
    .remove = uno_psv_remove,
    .driver = {
        .name           = UNO_PSV_DRV_NAME,
        .of_match_table = uno_psv_of_match,
    },
};

module_serdev_device_driver(uno_psv_driver);

MODULE_AUTHOR("Yoon IlPyung <149454436+yoonip@users.noreply.github.com>");
MODULE_DESCRIPTION("Linux serdev/misc driver for ATmega328P post-silicon validation DUT");
MODULE_LICENSE("GPL");
