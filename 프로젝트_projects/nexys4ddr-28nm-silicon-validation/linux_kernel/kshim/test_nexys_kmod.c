#define NEXYS_PSV_HOST_KSHIM 1
#include "linux_kshim.h"

/* Pull in the exact Linux kernel driver source directly under -Wall -Wextra -Werror */
static size_t nexys_psv_receive_buf(struct serdev_device *serdev, const u8 *data, size_t count);
static struct serdev_device g_kshim_serdev;

static int kshim_pump_serial_rx(struct serdev_device *s, unsigned long timeout_ms)
{
#ifdef _WIN32
    if (s->hSerial && s->hSerial != INVALID_HANDLE_VALUE) {
        DWORD start = GetTickCount();
        u8 buf[256];
        while ((GetTickCount() - start) < (DWORD)timeout_ms) {
            DWORD got = 0;
            if (ReadFile(s->hSerial, buf, sizeof(buf), &got, NULL) && got > 0) {
                nexys_psv_receive_buf(s, buf, (size_t)got);
                /* Check if frame completed */
                break;
            }
            Sleep(1);
        }
        /* Drain any remaining trailing bytes of the packet */
        for (int extra = 0; extra < 15; extra++) {
            DWORD got = 0;
            if (ReadFile(s->hSerial, buf, sizeof(buf), &got, NULL) && got > 0)
                nexys_psv_receive_buf(s, buf, (size_t)got);
            else
                break;
        }
    }
#else
    (void)s; (void)timeout_ms;
#endif
    return 0;
}

#include "../drivers/misc/nexys_psv_kmod.c"

/* --- Offline Mock Responder & 8-Vector Kernel Boundary Fuzz Suite --- */
static int g_mock_mode = 0; /* 0=normal, 1=1B-fragment+noise, 2=flip-CRC, 3=oversize-len, 4=dev-err */

static int mock_tx_hook(struct serdev_device *s, const u8 *buf, size_t len)
{
    u8 rsp[64];
    u8 seq = buf[2];
    u8 op  = buf[3];
    u16 addr = (len >= 7) ? ((u16)buf[5] | ((u16)buf[6] << 8)) : 0;
    u32 val  = 0x80000000U;
    u16 crc;

    if (addr == 0x0000) val = NEXYS_PSV_HW_MAGIC;
    else if (addr == 0x0010) val = 0x718A181FU;
    else if (addr == 0x0014) val = 0x01D06C3AU;
    else if (addr == 0x0018) val = (22000U << 16) | 40000U;
    else if (addr == 0x0100) val = 0x00000000U; /* ps_busy = 0! */

    rsp[0] = 0xA5;
    rsp[1] = 0x5A;
    rsp[2] = seq;
    rsp[3] = (g_mock_mode == 4) ? 0xFFU : (u8)(op | 0x80U);
    rsp[4] = (g_mock_mode == 3) ? 250U  : ((g_mock_mode == 4) ? 2U : 6U);
    rsp[5] = (u8)(addr & 0xFFU);
    rsp[6] = (u8)(addr >> 8);
    rsp[7] = (u8)(val & 0xFFU);
    rsp[8] = (u8)((val >> 8) & 0xFFU);
    rsp[9] = (u8)((val >> 16) & 0xFFU);
    rsp[10]= (u8)((val >> 24) & 0xFFU);
    crc = nx_crc16_buf(&rsp[2], 3U + ((g_mock_mode == 4) ? 2U : 6U));
    if (g_mock_mode == 2)
        crc ^= 0x0001U; /* Single-bit CRC fault */
    if (g_mock_mode == 4) {
        rsp[7] = (u8)(crc & 0xFFU);
        rsp[8] = (u8)(crc >> 8);
        nexys_psv_receive_buf(s, rsp, 9);
        return (int)len;
    }
    rsp[11] = (u8)(crc & 0xFFU);
    rsp[12] = (u8)(crc >> 8);

    if (g_mock_mode == 1) {
        u8 noise[4] = { 0x00, 0xFF, 0xA5, 0x11 };
        nexys_psv_receive_buf(s, noise, sizeof(noise));
        for (size_t i = 0; i < 13; i++)
            nexys_psv_receive_buf(s, &rsp[i], 1);
    } else {
        nexys_psv_receive_buf(s, rsp, 13);
    }
    return (int)len;
}

#ifdef _WIN32
static int win32_live_tx_hook(struct serdev_device *s, const u8 *buf, size_t len)
{
    DWORD written = 0;
    if (!WriteFile(s->hSerial, buf, (DWORD)len, &written, NULL))
        return -EIO;
    return (int)written;
}
#endif

int main(int argc, char **argv)
{
    struct nexys_psv_dev ndev;
    struct nexys_psv_ioc_die_info dinfo;
    struct nexys_psv_ioc_spatial_ro sro;
    struct nexys_psv_ioc_ddr2_eye_pt eye;
    char sysfs_buf[128];
    int passed = 0;

    memset(&ndev, 0, sizeof(ndev));
    memset(&g_kshim_serdev, 0, sizeof(g_kshim_serdev));
    ndev.serdev = &g_kshim_serdev;
    g_kshim_serdev.drvdata = &ndev;
    g_kshim_serdev.tx_hook = mock_tx_hook;
    g_nx_singleton = &ndev;

    /* Test 1: 1-byte fragmented stream with leading bus noise */
    g_mock_mode = 1;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)&dinfo) == 0 &&
        dinfo.arch_magic == NEXYS_PSV_HW_MAGIC)
        passed++;
    else return 1;

    /* Test 2: 1-bit CRC error rejection -> -ETIMEDOUT */
    g_mock_mode = 2;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)&dinfo) == -ETIMEDOUT &&
        ndev.rx_crc_errors >= 1)
        passed++;
    else return 2;

    /* Test 3: Oversized payload frame length (>196B) rejected */
    g_mock_mode = 3;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)&dinfo) == -ETIMEDOUT)
        passed++;
    else return 3;

    /* Test 4: Device error frame 0xFF -> -EIO */
    g_mock_mode = 4;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)&dinfo) == -EIO)
        passed++;
    else return 4;

    /* Test 5: Bad user pointer -> -EFAULT */
    g_mock_mode = 0;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)KSHIM_BAD_USER_PTR) == -EFAULT)
        passed++;
    else return 5;

    /* Test 6: Invalid ioctl cmd -> -ENOTTY */
    if (nexys_psv_ioctl(NULL, 0xDEADBEEFU, (uintptr_t)&dinfo) == -ENOTTY)
        passed++;
    else return 6;

    /* Test 7: Out-of-range spatial RO index (>4) -> -EINVAL */
    memset(&sro, 0, sizeof(sro));
    sro.region_index = 9;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_MEAS_SPATIAL_RO, (uintptr_t)&sro) == -EINVAL)
        passed++;
    else return 7;

    /* Test 8: Out-of-range IDELAYE2 tap (>31) -> -EINVAL + offline sysfs attributes */
    memset(&eye, 0, sizeof(eye));
    eye.idelay_tap = 40;
    if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_DDR2_EYE_PT, (uintptr_t)&eye) == -EINVAL &&
        vccint_mv_show(NULL, NULL, sysfs_buf) > 0 &&
        die_temp_mc_show(NULL, NULL, sysfs_buf) > 0)
        passed++;
    else return 8;

    printf("{\"kmod_offline_fuzz_tests\":\"PASS\",\"tests_passed\":%d}\n", passed);

#ifdef _WIN32
    if (argc >= 3 && strcmp(argv[1], "--live-port") == 0) {
        char port_path[64];
        snprintf(port_path, sizeof(port_path), "\\\\.\\%s", argv[2]);
        HANDLE h = CreateFileA(port_path, GENERIC_READ | GENERIC_WRITE, 0, NULL,
                               OPEN_EXISTING, 0, NULL);
        if (h == INVALID_HANDLE_VALUE) {
            fprintf(stderr, "Failed to open live port %s\n", argv[2]);
            return 10;
        }
        DCB dcb;
        memset(&dcb, 0, sizeof(dcb));
        dcb.DCBlength = sizeof(dcb);
        GetCommState(h, &dcb);
        dcb.BaudRate = 921600;
        dcb.ByteSize = 8;
        dcb.Parity   = NOPARITY;
        dcb.StopBits = ONESTOPBIT;
        SetCommState(h, &dcb);

        COMMTIMEOUTS to = { 2, 1, 15, 1, 20 };
        SetCommTimeouts(h, &to);
        PurgeComm(h, PURGE_RXCLEAR | PURGE_TXCLEAR);

        g_kshim_serdev.hSerial = h;
        g_kshim_serdev.tx_hook = win32_live_tx_hook;

        struct nexys_psv_ioc_xadc_rails rails;
        struct nexys_psv_ioc_tdc128 tdc;
        struct nexys_psv_ioc_icap_audit icap;
        struct nexys_psv_ioc_tmr_seu tmr;
        struct nexys_psv_ioc_multichip mc;

        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_GET_DIE_INFO, (uintptr_t)&dinfo) != 0 ||
            dinfo.arch_magic != NEXYS_PSV_HW_MAGIC)
            return 11;
        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_READ_XADC_RAILS, (uintptr_t)&rails) != 0)
            return 12;
        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_SAMPLE_TDC128, (uintptr_t)&tdc) != 0)
            return 13;

        memset(&icap, 0, sizeof(icap));
        icap.wbstar_test_pattern = 0x005A3C00U;
        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_ICAP_AUDIT, (uintptr_t)&icap) != 0)
            return 14;

        memset(&tmr, 0, sizeof(tmr));
        tmr.clear_before = 1;
        tmr.lane_mask    = 0x1; /* Single-lane SEU */
        tmr.flip_mask    = 0xA5A55A5AU;
        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_TMR_SEU_INJECT, (uintptr_t)&tmr) != 0)
            return 15;

        if (nexys_psv_ioctl(NULL, NEXYS_PSV_IOC_MULTICHIP_SLT, (uintptr_t)&mc) != 0)
            return 16;

        vccint_mv_show(NULL, NULL, sysfs_buf);
        CloseHandle(h);

        printf("{\"kmod_live_hardware\":\"PASS\",\"port\":\"%s\",\"magic\":\"0x%08X\","
               "\"dna_57b\":\"0x%015llX\",\"vccint_mv\":%u,\"die_temp_mc\":%u,"
               "\"icap_idcode\":\"0x%08X\",\"icap_wbstar_rb\":\"0x%08X\","
               "\"tmr_seu_healed\":%u,\"tmr_golden_ok\":%u,"
               "\"lan8720_id2\":\"0x%04X\",\"eth_rx_ok\":%u,"
               "\"adt7420_id\":\"0x%02X\",\"adxl362_ids\":\"0x%08X\",\"qspi_sfdp\":\"0x%08X\"}\n",
               argv[2], dinfo.arch_magic, (unsigned long long)dinfo.fuse_dna_57b,
               rails.vccint_mv, rails.die_temp_mc,
               icap.icap_idcode, icap.icap_wbstar_rb,
               tmr.seu_healed_count, tmr.golden_match_ok,
               mc.lan8720_phy_id2, mc.eth_rmii_rx_ok,
               mc.adt7420_id, mc.adxl362_ids, mc.qspi_sfdp_sig);
    }
#endif
    return 0;
}
