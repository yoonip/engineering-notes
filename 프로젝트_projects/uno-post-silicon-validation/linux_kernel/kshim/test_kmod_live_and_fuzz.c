/*
 * Native GCC Verification & Live-Hardware Harness for linux_kernel/drivers/misc/uno_psv_kmod.c
 *
 * Compiles the unmodified Linux 6.x kernel driver with `-Wall -Wextra -Werror` and executes:
 *   Part A (Offline deterministic unit & protocol fault-fuzz tests):
 *     1. Valid PING ioctl over 1-byte fragmented serdev RX arrivals
 *     2. Garbage SOF noise flood + valid frame recovery
 *     3. 1-bit CRC-16 corruption -> -ETIMEDOUT + rx_crc_drops increment
 *     4. Oversized LEN (>192) frame -> rx_len_drops increment without buffer overflow
 *     5. MCU NACK error packet (0xFF) -> -EBADMSG mapping
 *     6. Invalid ioctl command -> -ENOTTY & invalid user pointer -> -EFAULT
 *     7. Invalid ADC Shmoo bounds -> -EINVAL
 *   Part B (Optional `--live-port COM4`):
 *     Binds `struct serdev_device` directly to physical ATmega328P silicon on COM4 and exercises
 *     `UNO_PSV_IOC_PING`, `UNO_PSV_IOC_GET_SILICON_ID`, `UNO_PSV_IOC_RUN_BIST`,
 *     `UNO_PSV_IOC_GET_TELEMETRY`, `/dev/uno_psv0` read(), and `/sys/class/misc/uno_psv0/vcc_mv`!
 */

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

#define UNO_PSV_KSHIM 1
#include "linux_kshim.h"

struct miscdevice *g_kshim_registered_misc = NULL;

/* Include the unmodified Linux kernel driver source directly */
#include "../drivers/misc/uno_psv_kmod.c"

static struct serdev_device g_sim_serdev;
static u8   g_last_tx[256];
static int  g_last_tx_len = 0;
static int  g_mock_mode = 0;

#ifdef _WIN32
static HANDLE g_live_com = INVALID_HANDLE_VALUE;
#endif

static int sim_backend_write(struct serdev_device *s, const u8 *buf, size_t cnt)
{
    (void)s;
    if (cnt <= sizeof(g_last_tx)) {
        memcpy(g_last_tx, buf, cnt);
        g_last_tx_len = (int)cnt;
    }
#ifdef _WIN32
    if (g_live_com != INVALID_HANDLE_VALUE) {
        DWORD wr = 0;
        if (!WriteFile(g_live_com, buf, (DWORD)cnt, &wr, NULL) || wr != (DWORD)cnt)
            return -5;
        return (int)wr;
    }
#endif
    return (int)cnt;
}

static void build_wire_rsp(u8 seq, u8 cmd, const void *pl, u8 len, u8 *out, size_t *out_len)
{
    u16 crc;
    out[0] = PSV_SOF0;
    out[1] = PSV_SOF1;
    out[2] = seq;
    out[3] = cmd;
    out[4] = len;
    if (len > 0 && pl != NULL)
        memcpy(&out[5], pl, len);
    crc = psv_crc16_ccitt(&out[2], (u16)(3U + len));
    out[5U + len] = (u8)(crc & 0xFFU);
    out[6U + len] = (u8)(crc >> 8);
    *out_len = 7U + len;
}

void kshim_pump_serdev_rx(unsigned long timeout_ms)
{
#ifdef _WIN32
    if (g_live_com != INVALID_HANDLE_VALUE) {
        DWORD t0 = GetTickCount();
        u8 chunk[64];
        struct uno_psv_dev *udev = serdev_device_get_drvdata(&g_sim_serdev);
        while (!udev->rsp_ready && (GetTickCount() - t0) < (DWORD)timeout_ms) {
            DWORD got = 0;
            if (ReadFile(g_live_com, chunk, sizeof(chunk), &got, NULL) && got > 0) {
                g_sim_serdev.ops->receive_buf(&g_sim_serdev, chunk, (size_t)got);
            }
        }
        return;
    }
#else
    (void)timeout_ms;
#endif

    if (g_last_tx_len < 7)
        return;

    {
        u8 req_seq = g_last_tx[2];
        u8 req_cmd = g_last_tx[3];
        u8 wire[256];
        size_t wlen = 0;

        if (g_mock_mode == 0 && req_cmd == PSV_CMD_PING) {
            /* Mode 0: Valid PING delivered 1 byte at a time (fragmentation test) */
            struct psv_rsp_ping p = { PSV_PROTO_VERSION, 0x01, 0x01, 7UL, 1234UL, 10U, 0U };
            size_t i;
            build_wire_rsp(req_seq, (u8)(PSV_CMD_PING | PSV_RSP_FLAG), &p, sizeof(p), wire, &wlen);
            for (i = 0; i < wlen; ++i)
                g_sim_serdev.ops->receive_buf(&g_sim_serdev, &wire[i], 1);
        } else if (g_mock_mode == 1) {
            /* Mode 1: Garbage noise + oversized LEN frame + valid TELEMETRY response */
            const u8 garbage[] = { 0x00, 0xFF, 0xA5, 0x00, 0xA5, 0x5A, 0x99, 0x88, 250 };
            struct psv_rsp_telemetry t = { 226, 4984, 355, 0, 0, 0, 0, 999UL };
            g_sim_serdev.ops->receive_buf(&g_sim_serdev, garbage, sizeof(garbage));
            build_wire_rsp(req_seq, (u8)(PSV_CMD_TELEMETRY | PSV_RSP_FLAG), &t, sizeof(t), wire, &wlen);
            g_sim_serdev.ops->receive_buf(&g_sim_serdev, wire, wlen);
        } else if (g_mock_mode == 2) {
            /* Mode 2: 1-bit corrupted CRC -> must drop and timeout */
            struct psv_rsp_ping p = { PSV_PROTO_VERSION, 0, 0, 1UL, 1UL, 1U, 0U };
            build_wire_rsp(req_seq, (u8)(PSV_CMD_PING | PSV_RSP_FLAG), &p, sizeof(p), wire, &wlen);
            wire[6] ^= 0x04U;
            g_sim_serdev.ops->receive_buf(&g_sim_serdev, wire, wlen);
        } else if (g_mock_mode == 3) {
            /* Mode 3: MCU returns PSV_CMD_ERROR (0xFF) -> -EBADMSG */
            u8 err_pl[2] = { req_cmd, PSV_ERR_BAD_CRC };
            build_wire_rsp(req_seq, PSV_CMD_ERROR, err_pl, 2U, wire, &wlen);
            g_sim_serdev.ops->receive_buf(&g_sim_serdev, wire, wlen);
        }
    }
}

static int run_offline_kernel_driver_tests(void)
{
    struct file filp;
    struct uno_psv_ioc_ping ping_out;
    struct uno_psv_ioc_telemetry tel_out;
    struct uno_psv_ioc_adc_shmoo bad_shmoo;
    struct uno_psv_ioc_drv_stats st_out;
    long rc;

    memset(&g_sim_serdev, 0, sizeof(g_sim_serdev));
    g_sim_serdev.backend_write = sim_backend_write;
    if (uno_psv_probe(&g_sim_serdev) != 0 || g_kshim_registered_misc == NULL) {
        fprintf(stderr, "[FAIL] uno_psv_probe failed\n");
        return 1;
    }
    filp.private_data = g_kshim_registered_misc;

    /* Test 1: Fragmented 1-byte serdev RX PING */
    g_mock_mode = 0;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PING, (uintptr_t)&ping_out);
    if (rc != 0 || ping_out.proto_version != PSV_PROTO_VERSION || ping_out.boot_count != 7UL) {
        fprintf(stderr, "[FAIL] Test 1 PING failed rc=%ld\n", rc);
        return 1;
    }

    /* Test 2: Noise + oversized length rejection + valid TELEMETRY recovery */
    g_mock_mode = 1;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_GET_TELEMETRY, (uintptr_t)&tel_out);
    if (rc != 0 || tel_out.vcc_mv != 4984U) {
        fprintf(stderr, "[FAIL] Test 2 TELEMETRY recovery failed rc=%ld\n", rc);
        return 1;
    }

    /* Test 3: 1-bit CRC corruption -> -ETIMEDOUT */
    g_mock_mode = 2;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PING, (uintptr_t)&ping_out);
    if (rc != -ETIMEDOUT) {
        fprintf(stderr, "[FAIL] Test 3 bad CRC expected -ETIMEDOUT, got %ld\n", rc);
        return 1;
    }

    /* Test 4: MCU NACK -> -EBADMSG */
    g_mock_mode = 3;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PING, (uintptr_t)&ping_out);
    if (rc != -EBADMSG) {
        fprintf(stderr, "[FAIL] Test 4 MCU NACK expected -EBADMSG, got %ld\n", rc);
        return 1;
    }

    /* Test 5: Invalid ioctl -> -ENOTTY, Bad user ptr -> -EFAULT, Invalid Shmoo param -> -EINVAL */
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, 0xDEADBEEFU, 0UL);
    if (rc != -ENOTTY) return 1;

    g_mock_mode = 0;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PING, (uintptr_t)KSHIM_BAD_USER_PTR);
    if (rc != -EFAULT) return 1;

    memset(&bad_shmoo, 0, sizeof(bad_shmoo));
    bad_shmoo.adps_code = 9; /* Out of [1..7] */
    bad_shmoo.samples = 16;
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_ADC_SHMOO_PT, (uintptr_t)&bad_shmoo);
    if (rc != -EINVAL) return 1;

    /* Verify driver accounting stats */
    rc = g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_DRIVER_STATS, (uintptr_t)&st_out);
    if (rc != 0 || st_out.rx_crc_drops != 1U || st_out.rx_len_drops != 1U || st_out.timeouts != 1U) {
        fprintf(stderr, "[FAIL] Driver stats mismatch: crc=%u len=%u to=%u\n",
                st_out.rx_crc_drops, st_out.rx_len_drops, st_out.timeouts);
        return 1;
    }

    uno_psv_remove(&g_sim_serdev);
    free(serdev_device_get_drvdata(&g_sim_serdev));
    return 0;
}

#ifdef _WIN32
static int run_live_hardware_kmod_test(const char *port_name, const char *json_out)
{
    char dev_path[64];
    DCB dcb;
    COMMTIMEOUTS to;
    struct file filp;
    struct uno_psv_ioc_ping ping_out;
    struct uno_psv_ioc_silicon_id sid_out;
    struct uno_psv_ioc_bist bist_out;
    struct uno_psv_ioc_telemetry tel_out;
    struct uno_psv_ioc_bus_loop bus_out;
    struct uno_psv_ioc_pwm_capture pwm_out;
    struct uno_psv_ioc_drv_stats st_out;
    char chardev_buf[160];
    char sysfs_vcc[64];
    loff_t pos = 0;
    ssize_t rlen;

    snprintf(dev_path, sizeof(dev_path), "\\\\.\\%s", port_name);
    g_live_com = CreateFileA(dev_path, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, 0, NULL);
    if (g_live_com == INVALID_HANDLE_VALUE) {
        fprintf(stderr, "[ERROR] Failed to open live port %s\n", dev_path);
        return 2;
    }
    memset(&dcb, 0, sizeof(dcb));
    dcb.DCBlength = sizeof(dcb);
    GetCommState(g_live_com, &dcb);
    dcb.BaudRate = 115200;
    dcb.ByteSize = 8;
    dcb.StopBits = ONESTOPBIT;
    dcb.Parity   = NOPARITY;
    dcb.fBinary  = TRUE;
    dcb.fDtrControl = DTR_CONTROL_ENABLE;
    SetCommState(g_live_com, &dcb);

    memset(&to, 0, sizeof(to));
    to.ReadIntervalTimeout = 2;
    to.ReadTotalTimeoutConstant = 15;
    to.WriteTotalTimeoutConstant = 200;
    SetCommTimeouts(g_live_com, &to);

    Sleep(1900);
    PurgeComm(g_live_com, PURGE_RXCLEAR | PURGE_TXCLEAR);

    memset(&g_sim_serdev, 0, sizeof(g_sim_serdev));
    g_sim_serdev.backend_write = sim_backend_write;
    if (uno_psv_probe(&g_sim_serdev) != 0) {
        CloseHandle(g_live_com);
        return 2;
    }
    filp.private_data = g_kshim_registered_misc;

    if (g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PING, (uintptr_t)&ping_out) != 0 ||
        g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_GET_SILICON_ID, (uintptr_t)&sid_out) != 0 ||
        g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_RUN_BIST, (uintptr_t)&bist_out) != 0 ||
        g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_GET_TELEMETRY, (uintptr_t)&tel_out) != 0 ||
        g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_BUS_LOOP, (uintptr_t)&bus_out) != 0 ||
        g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_PWM_CAPTURE, (uintptr_t)&pwm_out) != 0) {
        fprintf(stderr, "[FAIL] Live kernel driver ioctl transaction failed\n");
        CloseHandle(g_live_com);
        return 2;
    }

    memset(chardev_buf, 0, sizeof(chardev_buf));
    rlen = g_kshim_registered_misc->fops->read(&filp, chardev_buf, sizeof(chardev_buf) - 1, &pos);
    if (rlen <= 0) {
        CloseHandle(g_live_com);
        return 2;
    }
    /* Strip trailing newline for JSON cleanliness */
    if (chardev_buf[rlen - 1] == '\n') chardev_buf[rlen - 1] = '\0';

    memset(sysfs_vcc, 0, sizeof(sysfs_vcc));
    vcc_mv_show(g_kshim_registered_misc->this_device, &dev_attr_vcc_mv, sysfs_vcc);
    if (strlen(sysfs_vcc) > 0 && sysfs_vcc[strlen(sysfs_vcc) - 1] == '\n')
        sysfs_vcc[strlen(sysfs_vcc) - 1] = '\0';

    g_kshim_registered_misc->fops->unlocked_ioctl(&filp, UNO_PSV_IOC_DRIVER_STATS, (uintptr_t)&st_out);

    if (json_out != NULL) {
        FILE *fp = fopen(json_out, "w");
        if (fp) {
            fprintf(fp,
                "{\n"
                "  \"driver\": \"uno_psv_kmod.c (Linux 6.x serdev + miscdevice)\",\n"
                "  \"offline_fuzz_tests\": \"PASS (7/7)\",\n"
                "  \"live_port\": \"%s\",\n"
                "  \"ioctl_silicon_sig\": \"%02X %02X %02X\",\n"
                "  \"ioctl_bist_march_pass\": %u,\n"
                "  \"ioctl_bist_fault_inject_pass\": %u,\n"
                "  \"ioctl_alu_golden_sig\": \"0x%08X\",\n"
                "  \"ioctl_vcc_mv\": %u,\n"
                "  \"ioctl_spi_8mhz_cycles\": %u,\n"
                "  \"ioctl_spi_wcol_caught\": %u,\n"
                "  \"ioctl_twi_400k_nack_twsr\": \"0x%02X\",\n"
                "  \"ioctl_int0_edge_mask\": \"0x%02X\",\n"
                "  \"ioctl_sram_pattern_mask\": \"0x%02X\",\n"
                "  \"sysfs_vcc_mv\": \"%s\",\n"
                "  \"chardev_read\": \"%s\",\n"
                "  \"driver_stats\": {\"tx\": %u, \"rx_ok\": %u, \"crc_drops\": %u, \"timeouts\": %u}\n"
                "}\n",
                port_name,
                sid_out.dev_sig[0], sid_out.dev_sig[1], sid_out.dev_sig[2],
                bist_out.march_pass, bist_out.fault_inject_pass, bist_out.alu_golden_sig,
                tel_out.vcc_mv,
                bus_out.spi_shift_cycles[0], bus_out.spi_wcol_fault_caught,
                bus_out.twi_400k_nack_twsr, pwm_out.int0_edge_matrix_mask, pwm_out.sram_pattern_bist_ok,
                sysfs_vcc, chardev_buf,
                st_out.tx_frames, st_out.rx_frames_ok, st_out.rx_crc_drops, st_out.timeouts);
            fclose(fp);
        }
    }

    uno_psv_remove(&g_sim_serdev);
    free(serdev_device_get_drvdata(&g_sim_serdev));
    CloseHandle(g_live_com);
    g_live_com = INVALID_HANDLE_VALUE;
    return 0;
}
#endif

int main(int argc, char **argv)
{
    const char *live_port = NULL;
    const char *json_out = NULL;
    int i;

    for (i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--live-port") == 0 && i + 1 < argc)
            live_port = argv[++i];
        else if (strcmp(argv[i], "--json") == 0 && i + 1 < argc)
            json_out = argv[++i];
    }

    if (run_offline_kernel_driver_tests() != 0)
        return 1;

    printf("{\"kmod_offline_unit_and_fuzz\":\"PASS\",\"tests_passed\":7}\n");

#ifdef _WIN32
    if (live_port != NULL) {
        int rc = run_live_hardware_kmod_test(live_port, json_out);
        if (rc != 0)
            return rc;
        printf("{\"kmod_live_hardware_ioctl_sysfs\":\"PASS\",\"port\":\"%s\"}\n", live_port);
    }
#endif
    return 0;
}
