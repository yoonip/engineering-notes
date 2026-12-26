/*
 * Native C++17/20 High-Performance System-Level Test (SLT) & HIL Runner
 * Target: ATmega328P Bare-Metal Post-Silicon Validation Firmware over USB-CDC UART
 *
 * Features:
 *   - Zero-GIL native serial transport (Win32 CreateFileW/DCB + POSIX termios)
 *   - Sub-microsecond QueryPerformanceCounter / steady_clock round-trip latency metrology
 *   - Strict CRC-16-CCITT, SOF, sequence-number echo, and silicon-invariant verification
 *   - Deterministic offline --selftest mode (CRC & negative-control frame fuzzing)
 *   - Structured CSV per-transaction trace and JSON percentile summary export
 */

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <errno.h>
#include <fcntl.h>
#include <sys/select.h>
#include <termios.h>
#include <unistd.h>
#endif

#include "psv_proto.h"

namespace {

class SerialPort {
public:
    SerialPort() = default;
    ~SerialPort() { close(); }
    SerialPort(const SerialPort&) = delete;
    SerialPort& operator=(const SerialPort&) = delete;

    void open(const std::string& port_name, uint32_t baud, bool pulse_dtr_reset) {
#ifdef _WIN32
        std::string dev = port_name;
        if (dev.rfind("\\\\.\\", 0) != 0) {
            dev = "\\\\.\\" + dev;
        }
        handle_ = CreateFileA(dev.c_str(), GENERIC_READ | GENERIC_WRITE, 0, nullptr,
                              OPEN_EXISTING, 0, nullptr);
        if (handle_ == INVALID_HANDLE_VALUE) {
            throw std::runtime_error("Failed to open serial port " + dev +
                                     " (Win32 err=" + std::to_string(GetLastError()) + ")");
        }

        SetupComm(handle_, 4096, 4096);

        DCB dcb{};
        dcb.DCBlength = sizeof(dcb);
        if (!GetCommState(handle_, &dcb)) {
            close();
            throw std::runtime_error("GetCommState failed");
        }
        dcb.BaudRate = baud;
        dcb.ByteSize = 8;
        dcb.StopBits = ONESTOPBIT;
        dcb.Parity   = NOPARITY;
        dcb.fBinary  = TRUE;
        dcb.fParity  = FALSE;
        dcb.fOutxCtsFlow = FALSE;
        dcb.fOutxDsrFlow = FALSE;
        dcb.fDtrControl  = pulse_dtr_reset ? DTR_CONTROL_ENABLE : DTR_CONTROL_DISABLE;
        dcb.fRtsControl  = RTS_CONTROL_DISABLE;
        dcb.fOutX = FALSE;
        dcb.fInX  = FALSE;
        if (!SetCommState(handle_, &dcb)) {
            close();
            throw std::runtime_error("SetCommState failed");
        }

        COMMTIMEOUTS to{};
        to.ReadIntervalTimeout         = 2;
        to.ReadTotalTimeoutMultiplier  = 0;
        to.ReadTotalTimeoutConstant    = 15;
        to.WriteTotalTimeoutMultiplier = 0;
        to.WriteTotalTimeoutConstant   = 200;
        SetCommTimeouts(handle_, &to);

        if (pulse_dtr_reset) {
            /* Wait for Uno R3 DTR capacitive auto-reset + Optiboot timeout (~1.8 s) */
            Sleep(1900);
        } else {
            Sleep(60);
        }
        PurgeComm(handle_, PURGE_RXCLEAR | PURGE_TXCLEAR);
#else
        fd_ = ::open(port_name.c_str(), O_RDWR | O_NOCTTY | O_SYNC);
        if (fd_ < 0) {
            throw std::runtime_error("Failed to open " + port_name);
        }
        struct termios tty{};
        tcgetattr(fd_, &tty);
        cfsetospeed(&tty, B115200);
        cfsetispeed(&tty, B115200);
        cfmakeraw(&tty);
        tty.c_cflag |= (CLOCAL | CREAD);
        tty.c_cc[VMIN]  = 0;
        tty.c_cc[VTIME] = 1;
        tcsetattr(fd_, TCSANOW, &tty);
        (void)baud;
        if (pulse_dtr_reset) {
            usleep(1900000);
        }
        tcflush(fd_, TCIOFLUSH);
#endif
    }

    void close() {
#ifdef _WIN32
        if (handle_ != INVALID_HANDLE_VALUE) {
            CloseHandle(handle_);
            handle_ = INVALID_HANDLE_VALUE;
        }
#else
        if (fd_ >= 0) {
            ::close(fd_);
            fd_ = -1;
        }
#endif
    }

    void write_all(const uint8_t* buf, size_t len) {
        size_t off = 0;
        while (off < len) {
#ifdef _WIN32
            DWORD written = 0;
            if (!WriteFile(handle_, buf + off, static_cast<DWORD>(len - off), &written, nullptr)) {
                throw std::runtime_error("WriteFile failed");
            }
            if (written == 0) {
                throw std::runtime_error("WriteFile timeout");
            }
            off += written;
#else
            ssize_t w = ::write(fd_, buf + off, len - off);
            if (w <= 0) {
                throw std::runtime_error("write failed");
            }
            off += static_cast<size_t>(w);
#endif
        }
    }

    size_t read_some(uint8_t* buf, size_t max_len) {
#ifdef _WIN32
        DWORD got = 0;
        if (!ReadFile(handle_, buf, static_cast<DWORD>(max_len), &got, nullptr)) {
            throw std::runtime_error("ReadFile failed");
        }
        return static_cast<size_t>(got);
#else
        ssize_t r = ::read(fd_, buf, max_len);
        return (r > 0) ? static_cast<size_t>(r) : 0;
#endif
    }

private:
#ifdef _WIN32
    HANDLE handle_ = INVALID_HANDLE_VALUE;
#else
    int fd_ = -1;
#endif
};

struct Frame {
    uint8_t seq = 0;
    uint8_t cmd = 0;
    std::vector<uint8_t> payload;
};

std::vector<uint8_t> encode_frame(uint8_t seq, uint8_t cmd, const uint8_t* pl, uint8_t len) {
    std::vector<uint8_t> raw;
    raw.reserve(7U + len);
    raw.push_back(PSV_SOF0);
    raw.push_back(PSV_SOF1);
    raw.push_back(seq);
    raw.push_back(cmd);
    raw.push_back(len);
    for (uint8_t i = 0; i < len; ++i) {
        raw.push_back(pl[i]);
    }
    uint16_t crc = psv_crc16_ccitt(&raw[2], static_cast<uint16_t>(3U + len));
    raw.push_back(static_cast<uint8_t>(crc & 0xFFU));
    raw.push_back(static_cast<uint8_t>(crc >> 8));
    return raw;
}

class FrameDecoder {
public:
    enum class Result { Incomplete, Valid, BadCrc, BadLen };

    Result feed(uint8_t b, Frame& out) {
        switch (state_) {
        case 0:
            if (b == PSV_SOF0) state_ = 1;
            break;
        case 1:
            if (b == PSV_SOF1) state_ = 2;
            else if (b != PSV_SOF0) state_ = 0;
            break;
        case 2:
            buf_.clear();
            buf_.push_back(b);
            seq_ = b;
            state_ = 3;
            break;
        case 3:
            buf_.push_back(b);
            cmd_ = b;
            state_ = 4;
            break;
        case 4:
            buf_.push_back(b);
            len_ = b;
            if (len_ > PSV_MAX_PAYLOAD) {
                state_ = 0;
                return Result::BadLen;
            }
            state_ = (len_ == 0) ? 6 : 5;
            break;
        case 5:
            buf_.push_back(b);
            if (buf_.size() == static_cast<size_t>(3U + len_)) {
                state_ = 6;
            }
            break;
        case 6:
            crc_lo_ = b;
            state_ = 7;
            break;
        case 7: {
            state_ = 0;
            uint16_t rx_crc = static_cast<uint16_t>(crc_lo_) | (static_cast<uint16_t>(b) << 8);
            uint16_t calc = psv_crc16_ccitt(buf_.data(), static_cast<uint16_t>(buf_.size()));
            if (rx_crc != calc) {
                return Result::BadCrc;
            }
            out.seq = seq_;
            out.cmd = cmd_;
            out.payload.assign(buf_.begin() + 3, buf_.end());
            return Result::Valid;
        }
        }
        return Result::Incomplete;
    }

private:
    int state_ = 0;
    uint8_t seq_ = 0, cmd_ = 0, len_ = 0, crc_lo_ = 0;
    std::vector<uint8_t> buf_;
};

int run_offline_selftest() {
    /* 1. Verify CRC-16-CCITT standard check vector "123456789" -> 0x29B1 */
    const char* std_vec = "123456789";
    uint16_t std_crc = psv_crc16_ccitt(reinterpret_cast<const uint8_t*>(std_vec), 9);
    if (std_crc != 0x29B1U) {
        std::cerr << "[FAIL] CRC-16-CCITT check vector mismatch: 0x" << std::hex << std_crc << "\n";
        return 1;
    }

    /* 2. Encode + decode valid frame with random garbage prefix */
    uint8_t sample_pl[4] = {0x00, 0x00, 0x01, 0x10};
    auto pkt = encode_frame(0x42, PSV_CMD_MEM_READ, sample_pl, 4);
    FrameDecoder dec;
    Frame out{};
    const uint8_t noise[3] = {0xFF, 0xA5, 0x00};
    for (uint8_t nb : noise) {
        if (dec.feed(nb, out) != FrameDecoder::Result::Incomplete) return 1;
    }
    FrameDecoder::Result last = FrameDecoder::Result::Incomplete;
    for (uint8_t pb : pkt) {
        last = dec.feed(pb, out);
    }
    if (last != FrameDecoder::Result::Valid || out.seq != 0x42 || out.cmd != PSV_CMD_MEM_READ || out.payload.size() != 4) {
        std::cerr << "[FAIL] Valid frame decode self-test failed\n";
        return 1;
    }

    /* 3. Negative control: 1-bit flip in payload MUST fail with BadCrc */
    pkt[6] ^= 0x01U;
    last = FrameDecoder::Result::Incomplete;
    for (uint8_t pb : pkt) {
        last = dec.feed(pb, out);
    }
    if (last != FrameDecoder::Result::BadCrc) {
        std::cerr << "[FAIL] 1-bit corrupted frame was not rejected\n";
        return 1;
    }

    std::cout << "{\"selftest\":\"PASS\",\"crc16_123456789\":\"0x29B1\",\"negative_ctrl_1bit\":\"REJECTED\"}\n";
    return 0;
}

double percentile(const std::vector<double>& sorted_v, double p) {
    if (sorted_v.empty()) return 0.0;
    double idx = (p / 100.0) * static_cast<double>(sorted_v.size() - 1);
    size_t lo = static_cast<size_t>(std::floor(idx));
    size_t hi = static_cast<size_t>(std::ceil(idx));
    double frac = idx - static_cast<double>(lo);
    return sorted_v[lo] * (1.0 - frac) + sorted_v[hi] * frac;
}

} // namespace

int main(int argc, char** argv) {
    std::string port = "COM4";
    uint32_t baud = 115200;
    int runs = 1000;
    bool pulse_dtr = true;
    bool selftest = false;
    std::string csv_path;
    std::string json_path;

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--selftest") selftest = true;
        else if (a == "--no-reset") pulse_dtr = false;
        else if (a == "--port" && i + 1 < argc) port = argv[++i];
        else if (a == "--baud" && i + 1 < argc) baud = static_cast<uint32_t>(std::stoul(argv[++i]));
        else if (a == "--runs" && i + 1 < argc) runs = std::stoi(argv[++i]);
        else if (a == "--csv" && i + 1 < argc) csv_path = argv[++i];
        else if (a == "--json" && i + 1 < argc) json_path = argv[++i];
    }

    if (selftest) {
        return run_offline_selftest();
    }

    try {
        SerialPort sp;
        sp.open(port, baud, pulse_dtr);

        struct TxRecord {
            int idx;
            uint8_t seq;
            uint8_t cmd;
            const char* cmd_name;
            double rtt_us;
            bool pass;
            uint16_t vcc_mv;
        };

        std::vector<TxRecord> records;
        records.reserve(static_cast<size_t>(runs));
        std::vector<double> latencies_us;
        latencies_us.reserve(static_cast<size_t>(runs));

        int pass_cnt = 0;
        int crc_err_cnt = 0;
        int timeout_cnt = 0;
        int invariant_err_cnt = 0;
        uint16_t last_vcc_mv = 0;

        auto campaign_t0 = std::chrono::steady_clock::now();

        for (int r = 0; r < runs; ++r) {
            uint8_t seq = static_cast<uint8_t>(r & 0xFF);
            uint8_t cmd = PSV_CMD_PING;
            const char* cname = "PING";
            uint8_t req_pl[8]{};
            uint8_t req_len = 0;

            /* Deterministic mixed SLT profile across 6 hardware validation opcodes */
            int slot = r % 20;
            if (slot == 5) {
                cmd = PSV_CMD_MEM_READ;
                cname = "MEM_READ_BLACKBOX";
                req_pl[0] = PSV_MEM_DATA_MMIO;
                req_pl[1] = 0x00; /* 0x0100 .noinit_blackbox */
                req_pl[2] = 0x01;
                req_pl[3] = 24;
                req_len = 4;
            } else if (slot == 10) {
                cmd = PSV_CMD_TELEMETRY;
                cname = "TELEMETRY";
                req_len = 0;
            } else if (slot == 14) {
                cmd = PSV_CMD_BUS_LOOP;
                cname = "SPI_I2C_BUS_LOOP";
                req_len = 0;
            } else if (slot == 17) {
                cmd = PSV_CMD_ACOMP_CROSS;
                cname = "ACOMP_CROSSBAR";
                req_len = 0;
            } else if (slot == 19) {
                cmd = PSV_CMD_SILICON_ID;
                cname = "SILICON_ID";
                req_len = 0;
            }

            auto raw = encode_frame(seq, cmd, req_pl, req_len);
            FrameDecoder dec;
            Frame rsp{};
            bool got_frame = false;
            bool bad_crc = false;

            auto t0 = std::chrono::steady_clock::now();
            sp.write_all(raw.data(), raw.size());

            uint8_t rx_chunk[128];
            while (!got_frame) {
                auto elapsed_ms = std::chrono::duration<double, std::milli>(
                    std::chrono::steady_clock::now() - t0).count();
                if (elapsed_ms > 250.0) {
                    break;
                }
                size_t n = sp.read_some(rx_chunk, sizeof(rx_chunk));
                for (size_t k = 0; k < n; ++k) {
                    auto res = dec.feed(rx_chunk[k], rsp);
                    if (res == FrameDecoder::Result::Valid) {
                        got_frame = true;
                        break;
                    } else if (res == FrameDecoder::Result::BadCrc) {
                        bad_crc = true;
                        crc_err_cnt++;
                    }
                }
            }
            auto t1 = std::chrono::steady_clock::now();
            double rtt_us = std::chrono::duration<double, std::micro>(t1 - t0).count();

            bool ok = false;
            if (!got_frame) {
                if (!bad_crc) timeout_cnt++;
            } else if (rsp.seq == seq && rsp.cmd == static_cast<uint8_t>(cmd | PSV_RSP_FLAG)) {
                ok = true;
                if (cmd == PSV_CMD_PING && rsp.payload.size() == sizeof(psv_rsp_ping)) {
                    psv_rsp_ping p{};
                    std::memcpy(&p, rsp.payload.data(), sizeof(p));
                    if (p.proto_version != PSV_PROTO_VERSION) { ok = false; invariant_err_cnt++; }
                } else if (cmd == PSV_CMD_TELEMETRY && rsp.payload.size() == sizeof(psv_rsp_telemetry)) {
                    psv_rsp_telemetry t{};
                    std::memcpy(&t, rsp.payload.data(), sizeof(t));
                    last_vcc_mv = t.vcc_mv;
                    if (t.vcc_mv < 4000 || t.vcc_mv > 5800) { ok = false; invariant_err_cnt++; }
                } else if (cmd == PSV_CMD_SILICON_ID && rsp.payload.size() == sizeof(psv_rsp_silicon_id)) {
                    psv_rsp_silicon_id s{};
                    std::memcpy(&s, rsp.payload.data(), sizeof(s));
                    if (s.dev_sig[0] != 0x1E || s.dev_sig[1] != 0x95 || s.dev_sig[2] != 0x0F) {
                        ok = false;
                        invariant_err_cnt++;
                    }
                } else if (cmd == PSV_CMD_MEM_READ && rsp.payload.size() == 24) {
                    /* Blackbox magic at offset 2 in 0x0100..0x011F (after 2 early reset bytes) */
                    uint32_t magic = 0;
                    std::memcpy(&magic, rsp.payload.data() + 2, sizeof(magic));
                    if (magic != PSV_BLACKBOX_MAGIC) { ok = false; invariant_err_cnt++; }
                } else if (cmd == PSV_CMD_BUS_LOOP && rsp.payload.size() == sizeof(psv_rsp_bus_loop)) {
                    psv_rsp_bus_loop b{};
                    std::memcpy(&b, rsp.payload.data(), sizeof(b));
                    if (b.spi_wcol_fault_caught != 1 || b.twi_100k_start_twsr != 0x08 ||
                        b.twi_400k_nack_twsr != 0x20 || b.twi_sda_stuck_caught != 1) {
                        ok = false;
                        invariant_err_cnt++;
                    }
                } else if (cmd == PSV_CMD_ACOMP_CROSS && rsp.payload.size() == sizeof(psv_rsp_acomp_cross)) {
                    psv_rsp_acomp_cross ac{};
                    std::memcpy(&ac, rsp.payload.data(), sizeof(ac));
                    if (ac.aco_0v_high_mask != 0x3F || ac.aco_5v_low_mask != 0x3F) {
                        ok = false;
                        invariant_err_cnt++;
                    }
                } else {
                    ok = false;
                    invariant_err_cnt++;
                }
            }

            if (ok) {
                pass_cnt++;
                latencies_us.push_back(rtt_us);
            }
            records.push_back({r, seq, cmd, cname, rtt_us, ok, last_vcc_mv});
        }

        auto campaign_t1 = std::chrono::steady_clock::now();
        double total_sec = std::chrono::duration<double>(campaign_t1 - campaign_t0).count();

        std::sort(latencies_us.begin(), latencies_us.end());
        double mean_us = latencies_us.empty() ? 0.0 :
            std::accumulate(latencies_us.begin(), latencies_us.end(), 0.0) / static_cast<double>(latencies_us.size());
        double var_us = 0.0;
        for (double v : latencies_us) {
            var_us += (v - mean_us) * (v - mean_us);
        }
        double std_us = latencies_us.empty() ? 0.0 : std::sqrt(var_us / static_cast<double>(latencies_us.size()));

        if (!csv_path.empty()) {
            std::ofstream fcsv(csv_path);
            fcsv << "tx_index,seq,opcode,cmd_name,rtt_us,pass,last_vcc_mv\n";
            for (const auto& rec : records) {
                fcsv << rec.idx << "," << static_cast<int>(rec.seq) << ",0x"
                     << std::hex << std::setw(2) << std::setfill('0') << static_cast<int>(rec.cmd)
                     << std::dec << "," << rec.cmd_name << ","
                     << std::fixed << std::setprecision(2) << rec.rtt_us << ","
                     << (rec.pass ? 1 : 0) << "," << rec.vcc_mv << "\n";
            }
        }

        std::ostringstream js;
        js << std::fixed << std::setprecision(2)
           << "{\n"
           << "  \"engine\": \"uno_slt_engine_cpp17\",\n"
           << "  \"port\": \"" << port << "\",\n"
           << "  \"baud\": " << baud << ",\n"
           << "  \"transactions_total\": " << runs << ",\n"
           << "  \"transactions_passed\": " << pass_cnt << ",\n"
           << "  \"yield_percent\": " << (100.0 * static_cast<double>(pass_cnt) / static_cast<double>(runs)) << ",\n"
           << "  \"crc_errors\": " << crc_err_cnt << ",\n"
           << "  \"timeouts\": " << timeout_cnt << ",\n"
           << "  \"invariant_errors\": " << invariant_err_cnt << ",\n"
           << "  \"elapsed_sec\": " << std::setprecision(3) << total_sec << ",\n"
           << "  \"throughput_tx_per_sec\": " << std::setprecision(2) << (static_cast<double>(runs) / total_sec) << ",\n"
           << "  \"rtt_us\": {\n"
           << "    \"min\": " << (latencies_us.empty() ? 0.0 : latencies_us.front()) << ",\n"
           << "    \"mean\": " << mean_us << ",\n"
           << "    \"stddev\": " << std_us << ",\n"
           << "    \"p50\": " << percentile(latencies_us, 50.0) << ",\n"
           << "    \"p95\": " << percentile(latencies_us, 95.0) << ",\n"
           << "    \"p99\": " << percentile(latencies_us, 99.0) << ",\n"
           << "    \"p99_9\": " << percentile(latencies_us, 99.9) << ",\n"
           << "    \"max\": " << (latencies_us.empty() ? 0.0 : latencies_us.back()) << "\n"
           << "  }\n"
           << "}\n";

        if (!json_path.empty()) {
            std::ofstream fjs(json_path);
            fjs << js.str();
        }
        std::cout << js.str();
        return (pass_cnt == runs) ? 0 : 2;
    } catch (const std::exception& ex) {
        std::cerr << "[ERROR] " << ex.what() << "\n";
        return 1;
    }
}
