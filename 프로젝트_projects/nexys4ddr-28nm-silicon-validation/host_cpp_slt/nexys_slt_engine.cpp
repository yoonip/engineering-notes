/*
 * High-Throughput Native C++17 System-Level Test (SLT) Engine for 28nm XC7A100T Silicon Bench
 * Transport: 921,600 bps CRC-16-CCITT Binary Protocol over FT2232HQ High-Speed UART (COM5)
 *
 * Modes:
 *   --selftest                 : Deterministic offline protocol/CRC/invariant unit verification
 *   --port COM5 --count 2000   : Live 2,000-transaction multi-block SLT burn-in with microsecond ECDF
 */

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static constexpr uint8_t NX_SOF0 = 0xA5;
static constexpr uint8_t NX_SOF1 = 0x5A;
static constexpr uint8_t OP_PING         = 0x01;
static constexpr uint8_t OP_READ32       = 0x02;
static constexpr uint8_t OP_WRITE32      = 0x03;
static constexpr uint8_t OP_BURST_READ32 = 0x04;

static uint16_t crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFU;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint16_t>(data[i]) << 8;
        for (int b = 0; b < 8; ++b) {
            crc = (crc & 0x8000U) ? static_cast<uint16_t>((crc << 1) ^ 0x1021U)
                                  : static_cast<uint16_t>(crc << 1);
        }
    }
    return crc;
}

static std::vector<uint8_t> build_frame(uint8_t seq, uint8_t op, const std::vector<uint8_t> &pl) {
    std::vector<uint8_t> f;
    f.reserve(7 + pl.size());
    f.push_back(NX_SOF0);
    f.push_back(NX_SOF1);
    f.push_back(seq);
    f.push_back(op);
    f.push_back(static_cast<uint8_t>(pl.size()));
    f.insert(f.end(), pl.begin(), pl.end());
    uint16_t crc = crc16_ccitt(&f[2], 3 + pl.size());
    f.push_back(static_cast<uint8_t>(crc & 0xFFU));
    f.push_back(static_cast<uint8_t>(crc >> 8));
    return f;
}

static uint32_t le32(const uint8_t *p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

#ifdef _WIN32
class Win32SerialLink {
    HANDLE h_ = INVALID_HANDLE_VALUE;
    std::vector<uint8_t> rx_buf_;
    uint8_t seq_ = 0;

public:
    explicit Win32SerialLink(const std::string &port, uint32_t baud = 921600) {
        std::string dev = "\\\\.\\" + port;
        h_ = CreateFileA(dev.c_str(), GENERIC_READ | GENERIC_WRITE, 0, nullptr,
                         OPEN_EXISTING, 0, nullptr);
        if (h_ == INVALID_HANDLE_VALUE) {
            throw std::runtime_error("Cannot open serial port " + port);
        }
        DCB dcb{};
        dcb.DCBlength = sizeof(dcb);
        GetCommState(h_, &dcb);
        dcb.BaudRate = baud;
        dcb.ByteSize = 8;
        dcb.Parity   = NOPARITY;
        dcb.StopBits = ONESTOPBIT;
        SetCommState(h_, &dcb);

        COMMTIMEOUTS to{ 1, 1, 5, 1, 10 };
        SetCommTimeouts(h_, &to);
        PurgeComm(h_, PURGE_RXCLEAR | PURGE_TXCLEAR);
    }

    ~Win32SerialLink() {
        if (h_ != INVALID_HANDLE_VALUE) CloseHandle(h_);
    }

    bool transact(uint8_t op, const std::vector<uint8_t> &pl,
                  std::vector<uint8_t> &rsp_out, double &rtt_us, bool &crc_fail) {
        crc_fail = false;
        uint8_t seq = ++seq_;
        auto tx = build_frame(seq, op, pl);

        auto t0 = std::chrono::steady_clock::now();
        DWORD written = 0;
        if (!WriteFile(h_, tx.data(), static_cast<DWORD>(tx.size()), &written, nullptr) ||
            written != tx.size()) {
            return false;
        }

        uint8_t tmp[256];
        auto deadline = t0 + std::chrono::milliseconds(150);
        while (std::chrono::steady_clock::now() < deadline) {
            DWORD got = 0;
            if (ReadFile(h_, tmp, sizeof(tmp), &got, nullptr) && got > 0) {
                rx_buf_.insert(rx_buf_.end(), tmp, tmp + got);
            }
            while (rx_buf_.size() >= 7) {
                if (rx_buf_[0] != NX_SOF0) {
                    rx_buf_.erase(rx_buf_.begin());
                    continue;
                }
                if (rx_buf_[1] != NX_SOF1) {
                    rx_buf_.erase(rx_buf_.begin());
                    continue;
                }
                uint8_t rlen = rx_buf_[4];
                if (rlen > 196) {
                    rx_buf_.erase(rx_buf_.begin(), rx_buf_.begin() + 2);
                    crc_fail = true;
                    continue;
                }
                size_t total = 7 + static_cast<size_t>(rlen);
                if (rx_buf_.size() < total) break;

                uint16_t calc = crc16_ccitt(&rx_buf_[2], 3 + rlen);
                uint16_t wire = static_cast<uint16_t>(rx_buf_[5 + rlen]) |
                                (static_cast<uint16_t>(rx_buf_[6 + rlen]) << 8);
                uint8_t rseq = rx_buf_[2];
                uint8_t rop  = rx_buf_[3];
                rsp_out.assign(rx_buf_.begin() + 5, rx_buf_.begin() + 5 + rlen);
                rx_buf_.erase(rx_buf_.begin(), rx_buf_.begin() + total);

                auto t1 = std::chrono::steady_clock::now();
                rtt_us = std::chrono::duration<double, std::micro>(t1 - t0).count();

                if (calc != wire) {
                    crc_fail = true;
                    return false;
                }
                return (rseq == seq) && (rop == static_cast<uint8_t>(op | 0x80U));
            }
        }
        return false;
    }

    bool read32(uint16_t addr, uint32_t &val, double &rtt_us, bool &crc_fail) {
        std::vector<uint8_t> pl{ static_cast<uint8_t>(addr & 0xFF), static_cast<uint8_t>(addr >> 8) };
        std::vector<uint8_t> rsp;
        if (!transact(OP_READ32, pl, rsp, rtt_us, crc_fail) || rsp.size() < 6) return false;
        val = le32(&rsp[2]);
        return true;
    }

    bool write32(uint16_t addr, uint32_t wval, uint32_t &rb_val, double &rtt_us, bool &crc_fail) {
        std::vector<uint8_t> pl{
            static_cast<uint8_t>(addr & 0xFF), static_cast<uint8_t>(addr >> 8),
            static_cast<uint8_t>(wval & 0xFF), static_cast<uint8_t>((wval >> 8) & 0xFF),
            static_cast<uint8_t>((wval >> 16) & 0xFF), static_cast<uint8_t>((wval >> 24) & 0xFF)
        };
        std::vector<uint8_t> rsp;
        if (!transact(OP_WRITE32, pl, rsp, rtt_us, crc_fail) || rsp.size() < 6) return false;
        rb_val = le32(&rsp[2]);
        return true;
    }
};
#endif

static int run_selftest() {
    const char *vec = "123456789";
    uint16_t std_crc = crc16_ccitt(reinterpret_cast<const uint8_t *>(vec), 9);
    if (std_crc != 0x29B1U) return 1;

    auto f = build_frame(0x12, OP_READ32, { 0x18, 0x00 });
    if (f.size() != 9 || f[0] != 0xA5 || f[1] != 0x5A) return 2;
    uint16_t check = crc16_ccitt(&f[2], 5);
    uint16_t wire  = static_cast<uint16_t>(f[7]) | (static_cast<uint16_t>(f[8]) << 8);
    if (check != wire) return 3;

    std::printf("{\"cpp_slt_selftest\":\"PASS\",\"crc16_std\":\"0x%04X\",\"frame_len\":%zu}\n",
                std_crc, f.size());
    return 0;
}

int main(int argc, char **argv) {
    std::string port;
    std::string csv_out;
    std::string json_out;
    int count = 2000;

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--selftest") return run_selftest();
        if (a == "--port" && i + 1 < argc) port = argv[++i];
        else if (a == "--count" && i + 1 < argc) count = std::atoi(argv[++i]);
        else if (a == "--csv" && i + 1 < argc) csv_out = argv[++i];
        else if (a == "--json" && i + 1 < argc) json_out = argv[++i];
    }

#ifdef _WIN32
    if (port.empty()) return run_selftest();

    try {
        Win32SerialLink link(port, 921600);
        struct Rec { int idx; const char *kind; double rtt_us; bool pass; };
        std::vector<Rec> recs;
        recs.reserve(count);
        std::vector<double> rtts;
        rtts.reserve(count);

        int pass_cnt = 0;
        int crc_errs = 0;
        int inv_errs = 0;

        auto t_start = std::chrono::steady_clock::now();

        for (int i = 0; i < count; ++i) {
            double rtt = 0.0;
            bool cfail = false;
            bool ok = false;
            const char *kind = "PING";
            int slot = i % 20;

            if (slot == 0) {
                kind = "DIE_DNA_VERIFY";
                uint32_t lo = 0;
                ok = link.read32(0x0010, lo, rtt, cfail) && (lo != 0);
            } else if (slot == 4) {
                kind = "XADC_RAILS";
                uint32_t v = 0;
                ok = link.read32(0x0018, v, rtt, cfail);
                uint32_t mv = ((uint64_t)(v >> 16) * 3000ULL) >> 16;
                if (ok && (mv < 920 || mv > 1080)) { ok = false; inv_errs++; }
            } else if (slot == 8) {
                kind = "BURST_SYS_REGS";
                std::vector<uint8_t> rsp;
                ok = link.transact(OP_BURST_READ32, { 0x00, 0x00, 0x06, 0x00 }, rsp, rtt, cfail);
                if (ok && (rsp.size() != 24 || le32(&rsp[0]) != 0x4E583741U)) { ok = false; inv_errs++; }
            } else if (slot == 12) {
                kind = "TMR_SEU_1CYC_HEAL";
                uint32_t rb = 0;
                ok = link.write32(0x0520, 0x80000001U, rb, rtt, cfail);
                if (ok && ((rb >> 31) != 1U)) { ok = false; inv_errs++; }
            } else if (slot == 16) {
                kind = "MULTICHIP_SENSORS";
                uint32_t adt = 0;
                ok = link.read32(0x0610, adt, rtt, cfail);
                if (ok && (((adt >> 16) & 0xFFU) != 0xCBU)) { ok = false; inv_errs++; }
            } else if (slot == 19) {
                kind = "SCRATCH_COHERENCE";
                uint32_t pat = 0x5A000000U | static_cast<uint32_t>(i);
                uint32_t rb = 0;
                ok = link.write32(0x0028, pat, rb, rtt, cfail);
                if (ok && rb != pat) { ok = false; inv_errs++; }
            } else {
                kind = "PING_921K";
                std::vector<uint8_t> rsp;
                ok = link.transact(OP_PING, {}, rsp, rtt, cfail);
                if (ok && (rsp.size() < 12 || le32(&rsp[0]) != 0x4E583741U)) { ok = false; inv_errs++; }
            }

            if (cfail) crc_errs++;
            if (ok) {
                pass_cnt++;
                rtts.push_back(rtt);
            }
            recs.push_back({ i, kind, rtt, ok });
        }

        double wall_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
        std::sort(rtts.begin(), rtts.end());
        auto pct = [&](double q) -> double {
            if (rtts.empty()) return 0.0;
            size_t idx = static_cast<size_t>(q * static_cast<double>(rtts.size() - 1));
            return rtts[idx];
        };

        double yield = 100.0 * static_cast<double>(pass_cnt) / static_cast<double>(count);

        if (!csv_out.empty()) {
            std::ofstream cf(csv_out);
            cf << "tx_index,tx_type,rtt_us,pass\n";
            for (const auto &r : recs) {
                cf << r.idx << "," << r.kind << "," << std::fixed << std::setprecision(2)
                   << r.rtt_us << "," << (r.pass ? 1 : 0) << "\n";
            }
        }

        std::ostringstream js;
        js << std::fixed << std::setprecision(2)
           << "{\n"
           << "  \"port\": \"" << port << "\",\n"
           << "  \"baud_hz\": 921600,\n"
           << "  \"total_transactions\": " << count << ",\n"
           << "  \"passed_transactions\": " << pass_cnt << ",\n"
           << "  \"crc_errors\": " << crc_errs << ",\n"
           << "  \"invariant_errors\": " << inv_errs << ",\n"
           << "  \"yield_percent\": " << yield << ",\n"
           << "  \"wall_time_s\": " << wall_s << ",\n"
           << "  \"tx_per_sec\": " << (static_cast<double>(count) / (wall_s > 0 ? wall_s : 1.0)) << ",\n"
           << "  \"rtt_us\": {\n"
           << "    \"min\": " << pct(0.0) << ",\n"
           << "    \"p50\": " << pct(0.50) << ",\n"
           << "    \"p95\": " << pct(0.95) << ",\n"
           << "    \"p99\": " << pct(0.99) << ",\n"
           << "    \"p999\": " << pct(0.999) << ",\n"
           << "    \"max\": " << pct(1.0) << "\n"
           << "  }\n"
           << "}\n";

        if (!json_out.empty()) {
            std::ofstream jf(json_out);
            jf << js.str();
        }
        std::cout << js.str();
        return (pass_cnt == count && crc_errs == 0 && inv_errs == 0) ? 0 : 4;
    } catch (const std::exception &e) {
        std::fprintf(stderr, "SLT Error: %s\n", e.what());
        return 5;
    }
#else
    return run_selftest();
#endif
}
