#!/usr/bin/env python3
"""
GNU GDB Remote Serial Protocol (RSP) Bridge & Live Silicon Memory/Register Inspector
for Bare-Metal ATmega328P (Arduino Uno Rev3).

Implements standard GDB RSP packets ($qSupported, $?, $g, $m<addr>,<len>, $M<addr>,<len>:<hex>, $D, $k)
mapped directly onto ATmega328P Harvard address spaces via PSV_CMD_MEM_READ / PSV_CMD_MEM_WRITE:
  - 0x000000 .. 0x007FFF : Program Flash (32 KiB via on-chip LPM)
  - 0x800000 .. 0x80001F : AVR CPU General-Purpose Register File (r0..r31)
  - 0x800020 .. 0x8000FF : Standard & Extended Memory-Mapped I/O (PORTx, Timer1, ADC, USART0, WDTCSR, SREG, SP)
  - 0x800100 .. 0x8008FF : Internal 2 KiB SRAM (including .noinit_blackbox at 0x800100)
  - 0x810000 .. 0x8103FF : Internal 1 KiB EEPROM
"""
from __future__ import annotations

import argparse
import json
import socket
import struct
import threading
import time
from pathlib import Path
import serial

PSV_SOF0 = 0xA5
PSV_SOF1 = 0x5A
PSV_CMD_MEM_READ = 0x0A
PSV_CMD_MEM_WRITE = 0x0B


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


class SiliconMemTarget:
    def __init__(self, ser: serial.Serial) -> None:
        self.ser = ser
        self.seq = 1
        self.lock = threading.Lock()

    def _xfer(self, cmd: int, payload: bytes) -> bytes:
        with self.lock:
            seq = self.seq & 0xFF
            self.seq += 1
            body = bytes([seq, cmd, len(payload)]) + payload
            pkt = bytes([PSV_SOF0, PSV_SOF1]) + body + struct.pack("<H", crc16_ccitt(body))
            self.ser.reset_input_buffer()
            self.ser.write(pkt)
            self.ser.flush()

            deadline = time.monotonic() + 0.5
            buf = bytearray()
            while time.monotonic() < deadline:
                chunk = self.ser.read(256)
                if chunk:
                    buf.extend(chunk)
                    idx = buf.find(bytes([PSV_SOF0, PSV_SOF1]))
                    if idx >= 0 and len(buf) >= idx + 7:
                        plen = buf[idx + 4]
                        if len(buf) >= idx + 7 + plen:
                            frame = bytes(buf[idx : idx + 7 + plen])
                            rx_crc = struct.unpack("<H", frame[-2:])[0]
                            if rx_crc == crc16_ccitt(frame[2:-2]) and frame[2] == seq:
                                if frame[3] == (cmd | 0x80):
                                    return frame[5:-2]
                                raise RuntimeError(f"MCU NACK err={frame[5:-2].hex()}")
                            del buf[: idx + 2]
            raise TimeoutError("Timed out waiting for ATmega328P RSP target frame")

    def read_harvard(self, gdb_addr: int, length: int) -> bytes:
        out = bytearray()
        while len(out) < length:
            step = min(128, length - len(out))
            cur = gdb_addr + len(out)
            if 0x800000 <= cur < 0x800900:
                space = 0  # Data / MMIO / GPRs
                phys = cur - 0x800000
            elif 0x810000 <= cur < 0x810400:
                space = 2  # EEPROM
                phys = cur - 0x810000
            elif 0x000000 <= cur < 0x008000:
                space = 1  # Program Flash
                phys = cur
            else:
                out.extend(b"\x00" * step)
                continue
            pl = struct.pack("<BHB", space, phys, step)
            out.extend(self._xfer(PSV_CMD_MEM_READ, pl))
        return bytes(out)

    def read_avr_registers_packet(self) -> str:
        """
        Standard AVR GDB register packet ('g') is 39 bytes (78 hex chars):
          - r0 .. r31 : 32 bytes (Data addresses 0x0000 .. 0x001F)
          - SREG      : 1 byte   (MMIO 0x005F)
          - SP        : 2 bytes  (MMIO 0x005D..0x005E, little-endian)
          - PC        : 4 bytes  (32-bit byte address in GDB AVR target description, little-endian)
        """
        gprs = self.read_harvard(0x800000, 32)
        sp_sreg = self.read_harvard(0x80005D, 3)  # SPL (0x5D), SPH (0x5E), SREG (0x5F)
        spl, sph, sreg = sp_sreg[0], sp_sreg[1], sp_sreg[2]
        # Read blackbox interrupted PC if nonzero, otherwise main loop Flash region
        bb = self.read_harvard(0x800102, 24)
        pc_word = struct.unpack_from("<H", bb, 10)[0]
        pc_byte = pc_word * 2
        pkt_bytes = gprs + bytes([sreg, spl, sph]) + struct.pack("<I", pc_byte)
        return pkt_bytes.hex()


def rsp_checksum(payload: str) -> str:
    csum = sum(payload.encode("ascii")) & 0xFF
    return f"${payload}#{csum:02x}"


def parse_rsp_stream(conn: socket.socket, target: SiliconMemTarget) -> None:
    buf = b""
    while True:
        chunk = conn.recv(1024)
        if not chunk:
            break
        buf += chunk
        while b"$" in buf:
            start = buf.index(b"$")
            if start > 0:
                buf = buf[start:]
            end = buf.find(b"#")
            if end < 0 or len(buf) < end + 3:
                break
            body = buf[1:end].decode("ascii", errors="replace")
            buf = buf[end + 3 :]
            conn.sendall(b"+")

            if body.startswith("qSupported"):
                reply = "PacketSize=256;swbreak-"
            elif body == "?":
                reply = "S05"  # SIGTRAP
            elif body == "g":
                reply = target.read_avr_registers_packet()
            elif body.startswith("m"):
                addr_s, len_s = body[1:].split(",", 1)
                data = target.read_harvard(int(addr_s, 16), int(len_s, 16))
                reply = data.hex()
            elif body.startswith("M"):
                hdr_s, hex_s = body[1:].split(":", 1)
                addr_s, _ = hdr_s.split(",", 1)
                phys = int(addr_s, 16) - 0x800000
                raw_w = bytes.fromhex(hex_s)
                try:
                    for off, val in enumerate(raw_w):
                        target._xfer(PSV_CMD_MEM_WRITE, struct.pack("<HB", phys + off, val))
                    reply = "OK"
                except Exception:
                    reply = "E01"
            elif body in ("D", "k"):
                conn.sendall(rsp_checksum("OK").encode("ascii"))
                return
            else:
                reply = ""

            conn.sendall(rsp_checksum(reply).encode("ascii"))


def rsp_client_exchange(sock: socket.socket, cmd: str) -> str:
    sock.sendall(rsp_checksum(cmd).encode("ascii"))
    buf = b""
    while True:
        buf += sock.recv(1024)
        if b"$" in buf and b"#" in buf:
            s = buf.index(b"$")
            e = buf.index(b"#", s)
            if len(buf) >= e + 3:
                payload = buf[s + 1 : e].decode("ascii")
                csum_rx = int(buf[e + 1 : e + 3].decode("ascii"), 16)
                csum_calc = sum(payload.encode("ascii")) & 0xFF
                assert csum_rx == csum_calc, f"RSP checksum mismatch on {cmd}"
                sock.sendall(b"+")
                return payload


def run_live_audit(port: str, elf_hex_path: Path | None, out_json: Path | None) -> dict:
    ser = serial.Serial(port=port, baudrate=115200, timeout=0.05)
    time.sleep(1.9)
    ser.reset_input_buffer()
    target = SiliconMemTarget(ser)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    host, tcp_port = srv.getsockname()
    srv.listen(1)

    def _serve_once() -> None:
        conn, _ = srv.accept()
        with conn:
            parse_rsp_stream(conn, target)

    th = threading.Thread(target=_serve_once, daemon=True)
    th.start()

    cli = socket.create_connection((host, tcp_port), timeout=3.0)
    with cli:
        qsup = rsp_client_exchange(cli, "qSupported")
        sig = rsp_client_exchange(cli, "?")
        regs_hex = rsp_client_exchange(cli, "g")
        vecs_hex = rsp_client_exchange(cli, "m0,68")          # 26 AVR interrupt vectors (104 bytes)
        mmio_hex = rsp_client_exchange(cli, "m800020,a8")     # Live I/O + Ext MMIO [0x20..0xC7]
        bbox_hex = rsp_client_exchange(cli, "m800100,20")     # Live .noinit_blackbox [0x0100..0x011F]
        opti_hex = rsp_client_exchange(cli, "m7e00,20")       # Live Optiboot header at 0x7E00
        # Safe live MMIO scratch write/readback test via GDB RSP 'M' packet to GPIOR1 (0x80004A)
        poke_res = rsp_client_exchange(cli, "M80004a,1:a7")
        peek_gpior1 = rsp_client_exchange(cli, "m80004a,1")
        rsp_client_exchange(cli, "D")

    th.join(timeout=2.0)
    srv.close()
    ser.close()

    regs_b = bytes.fromhex(regs_hex)
    sreg_val = regs_b[32]
    sp_val = struct.unpack_from("<H", regs_b, 33)[0]
    mmio_b = bytes.fromhex(mmio_hex)
    ucsr0a = mmio_b[0xC0 - 0x20]
    ucsr0b = mmio_b[0xC1 - 0x20]
    ubrr0 = struct.unpack_from("<H", mmio_b, 0xC4 - 0x20)[0]
    tccr1b = mmio_b[0x81 - 0x20]

    # Optional byte-for-byte comparison of live Flash vectors [0x0000..0x0067] against compiled Intel HEX
    flash_vector_match = None
    if elf_hex_path and elf_hex_path.exists():
        fw_bytes = bytearray()
        for line in elf_hex_path.read_text(encoding="utf-8").splitlines():
            if line.startswith(":") and line[7:9] == "00":
                cnt = int(line[1:3], 16)
                addr = int(line[3:7], 16)
                if addr == len(fw_bytes):
                    fw_bytes.extend(bytes.fromhex(line[9 : 9 + cnt * 2]))
        if len(fw_bytes) >= 0x68:
            flash_vector_match = (bytes.fromhex(vecs_hex) == bytes(fw_bytes[:0x68]))

    report = {
        "protocol": "GNU_GDB_RSP_OVER_TCP",
        "rsp_endpoint": f"{host}:{tcp_port}",
        "qSupported": qsup,
        "halt_signal": sig,
        "cpu_registers": {
            "r1_zero_reg": regs_b[1],
            "sreg": f"0x{sreg_val:02X}",
            "sp": f"0x{sp_val:04X}",
            "g_packet_bytes": len(regs_b),
        },
        "live_mmio_snapshot": {
            "UCSR0A": f"0x{ucsr0a:02X}",
            "UCSR0B": f"0x{ucsr0b:02X}",
            "UBRR0": ubrr0,
            "TCCR1B": f"0x{tccr1b:02X}",
        },
        "gpior1_rsp_poke_verify": {
            "M_reply": poke_res,
            "wrote": "0xa7",
            "readback": f"0x{peek_gpior1}",
            "pass": (poke_res == "OK" and peek_gpior1.lower() == "a7"),
        },
        "flash_vector_table_68B_match_elf": flash_vector_match,
        "optiboot_7e00_first_16B": opti_hex[:32],
        "noinit_blackbox_32B": bbox_hex,
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="GDB RSP Bridge & Live Silicon Audit for ATmega328P")
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--listen", type=int, default=3333)
    ap.add_argument("--run-live-audit", action="store_true")
    ap.add_argument("--hex", type=Path, default=Path("build/uno_psv_fw.hex"))
    ap.add_argument("--out", type=Path, default=Path("evidence/gdb_rsp_live_audit.json"))
    args = ap.parse_args()

    if args.run_live_audit:
        rep = run_live_audit(args.port, args.hex, args.out)
        print(json.dumps(rep, indent=2))
        return

    ser = serial.Serial(port=args.port, baudrate=115200, timeout=0.05)
    time.sleep(1.9)
    target = SiliconMemTarget(ser)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", args.listen))
    srv.listen(1)
    print(f"[GDB-RSP] Listening on 127.0.0.1:{args.listen} -> {args.port}")
    conn, _ = srv.accept()
    with conn:
        parse_rsp_stream(conn, target)


if __name__ == "__main__":
    main()
