# 03. SoC·Linux·인터페이스 — 장애가 발생한 층을 좁히기

[목차](README.md)

## 1. Bring-up의 순서와 first failure

전원/clock/reset/boot strap → BootROM/초기화 firmware → bootloader → kernel → device enumeration/probe → functional request → error recovery. 먼저 실패한 층을 확인한 다음 그 위의 기능을 평가한다.

| 단계 | 관측 | 정상 기준의 예 |
| --- | --- | --- |
| Power | rail voltage, current, reset, ref clock | 제품 사양 내 안정화 및 sequence |
| BootROM | boot source, supported debug evidence | 지정 이미지 handoff |
| FSBL/SPL/TF-A/UEFI | UART, PC, image hashes | 초기화 및 다음 단계 |
| Kernel | boot log, DT/ACPI, drivers | rootfs/userspace 및 필요한 probe |
| Device | IDs, resource, driver | 정확한 장치 식별, 기능 enable |
| Workload | data, IRQ, latency | 모든 요구조건 충족 |
| Recovery | reset type, previous state | 안전 상태 및 회복 조건 |

UART 출력이 없는 것이 반드시 CPU halt를 뜻하지 않는다. UART mux, baud/clock, log configuration, voltage level, early console 지원을 확인한다. BootROM이 UART를 제공한다는 가정도 피한다.

## 2. Linux 읽기 전용 기초 인벤토리

~~~bash
uname -a
cat /proc/cmdline
lscpu
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
lsusb -t
lspci -nnk
ip -s link
cat /proc/interrupts
journalctl -k -b --no-pager | tail -n 150
~~~

전용 시험 호스트에서 실행한다. 일부 정보/로그는 권한에 따라 제한된다. 장치/serial number/사내 주소/token 등 공개 전 검토. 단순 인벤토리 결과의 성공은 기능 합격이 아니다.

Device Tree 기반 Linux의 경우:

~~~bash
if [ -d /sys/firmware/devicetree/base ]; then
  dtc -I fs -O dts /sys/firmware/devicetree/base > running.dts
fi
~~~

reg, ranges, compatible, interrupts, interrupt-parent, clocks, resets, dma-coherent 등의 의미를 binding schema와 일치시킨다. DT가 장치 하드웨어를 수정해 주는 것은 아니며 해당 드라이버가 읽는 구성이다. UEFI/ACPI 플랫폼은 table 및 firmware 요구사항을 별도로 확인한다.

## 3. PCIe / CXL

PCIe endpoint는 config space, BAR, link capability/status, interrupt capability를 제공한다. root complex/bridge가 resource를 배치하고 드라이버가 장치에 bind한다. CXL은 지원 링크와 프로토콜 및 host/device 구현이 있어야 하며 일반 PCIe 장치를 모두 CXL이라 부르지 않는다.

~~~bash
lspci -nn
lspci -t
# 아래는 실제 시험 대상 BDF로 교체:
BDF=0000:01:00.0
lspci -s "$BDF" -vv
if [ -d "/sys/bus/pci/devices/$BDF" ]; then
  cat "/sys/bus/pci/devices/$BDF/resource"
  for f in current_link_speed current_link_width; do
    p="/sys/bus/pci/devices/$BDF/$f"
    if [ -r "$p" ]; then printf '%s: ' "$f"; cat "$p"; fi
  done
fi
~~~

LnkCap 최대와 LnkSta negotiated 값을 구분한다. BAR resource는 host 물리 주소 범위이며, driver가 매핑하는 virtual address 및 endpoint 내부 register offset과 다르다. config write, setpci write, remove/rescan/reset, resourceN mmap은 이 예시에서 제외한다. IRQ는 /proc/interrupts와 driver 상태를 함께 본다. AER는 correctable/uncorrectable(non-fatal/fatal) 분류, root port/RCEC 및 firmware ownership 등 지원 조건이 있다. 장치 자체 오류가 AER에 모두 표시되는 것은 아니다.

전송 결과는 completion, 실제 byte count, payload, guard, IRQ, AER delta, throughput, latency를 묶어 분석한다. PCIe protocol analyzer는 transaction/link 관점의 증거를, ILA는 내부 FPGA logic 관점을, BERT/scope는 electrical 관점의 증거를 제공한다.

### CXL/PCIe 실제 전문 검증

지원 플랫폼에서 cxl list, ndctl list 등으로 topology/state를 확인할 수 있다. decoder/region 변경, memory online/offline, device reset은 dedicated test system에서만 수행한다. 지원 여부를 확인하지 않고 명령을 실행하지 않는다. PCI-SIG compliance, CXL Consortium interoperability는 제품과 세대에 적합한 시험 환경 및 절차가 필요하다.

## 4. IRQ / scheduler / kernel trace

~~~bash
cat /proc/interrupts
perf list
# 실행 가능한 host test에 대한 예시:
perf stat -e cycles,instructions -- ./model
strace -f -tt -T -o syscall.log ./model
# trace-cmd 설치 및 kernel tracing support 필요
trace-cmd list -e
~~~

strace는 syscall, perf는 PMU/CPU profiling, ftrace는 kernel events/functions를 관찰한다. eBPF는 지원 커널, 권한, BTF 등 제약을 확인한다. tracing이 타이밍을 변경할 수 있으므로 instrumented/non-instrumented 결과를 비교한다. kdump/crash/drgn은 실제 vmcore 및 정확한 vmlinux/symbols가 있어야 한다. KUnit은 kernel 내부의 독립 unit test, kselftest는 실행 중인 kernel의 인터페이스를 검증하는 용도에 적합하다. 모두 제품의 전체 실리콘 qualification을 대체하지 않는다.

## 5. DDR / ECC / cache / IOMMU

~~~bash
free -h
ls /sys/devices/system/edac/mc 2>/dev/null
# 승인된 시험 호스트, 충분한 메모리 및 별도 설치가 있을 때만
# memtester 32M 1
# stress-ng --cpu 2 --timeout 30s --metrics-brief
~~~

memtester는 할당된 범위만 검사한다. DDR PHY training margin, timing per lane, retention, refresh, ECC injection은 controller/PHY 사양·전용 도구가 필요하다. RAS counter가 보이지 않으면 unsupported인지 확인한다. counter before/after를 비교할 때 reset/wrap을 고려한다. IOMMU fault는 address, requester/stream ID, access type, mapping lifetime과 연결한다.

## 6. USB, UART, SPI, I2C, GPIO, CAN

| 버스 | 첫 도구 | 다음 도구 / 실무 판정 |
| --- | --- | --- |
| UART | serial terminal, pySerial | logic analyzer: baud, framing, actual bytes |
| I2C | i2cdetect -l | approved transaction, analyzer: start/ACK/STOP, pull-up |
| SPI | spidev, GPIO/driver status | analyzer: CPOL/CPHA, CS, clock, RX/TX |
| GPIO | gpioinfo (libgpiod) | scope: voltage/time/edge, line ownership |
| USB | lsusb -t, kernel log | usbmon/Wireshark: URB, controller/device, analyzer electrical |
| CAN | ip -details link, candump | isolated authorized CAN network, error state/timing |
| Ethernet | ip -s link, ethtool | iperf3/TCP/UDP, Wireshark, MAC/PHY counters |

i2cdetect의 address scanning은 장치에 실제 transaction을 보낼 수 있으므로 unknown bus에서 무작정 실행하지 않는다. SPI/GPIO 쓰기 및 CAN 송신도 승인된 대상과 safe state를 확인한다. usbmon capture는 payload 및 개인 정보가 포함될 수 있다. logic analyzer의 voltage threshold, sample rate, ground reference를 확인한다.

~~~bash
i2cdetect -l
gpioinfo
lsusb -t
ip -details link
# 실제 NIC 이름으로 교체
# ethtool eth0
# ethtool -S eth0
~~~

일부 도구 설치/권한 필요. 동일 event의 physical waveform, protocol decode, driver timestamp, application 결과를 연결한다.

## 7. NVMe / eMMC / UFS / 파일시스템

~~~bash
lsblk -o NAME,TYPE,SIZE,MODEL,MOUNTPOINTS
findmnt
# 지원 NVMe 및 권한이 있을 때
# nvme list
# nvme smart-log /dev/nvme0
~~~

파일의 지속성, storage controller error, power-loss recovery, throughput/latency는 서로 다른 요구사항이다. 운영 디스크 raw write, format/sanitize, firmware update는 금지한다. fio는 전용 임시 파일을 대상으로 제한된 테스트만 설계한다. 파일시스템이 제공하는 flush/fsync와 device write cache 정책, 실제 power-cut fixture를 구분한다. UFS/DDR/HBM의 내부 PHY/프로토콜 검증은 별도 전문 장비/사양을 필요로 한다.

## 8. Architecture compliance와 제품 기능 검증

Arm SystemReady, BSA/BBR ACS는 지정된 64-bit Arm system/firmware requirements를 검증하는 공개 시험 스위트다. Cortex-M7이나 Zynq-7000에 그대로 적용하는 일반 시험이 아니다. 지원 band, specification, release/tag, image/UEFI/OS 조건과 대상 기능을 확인한다. Arm ASCT는 지원 Arm Linux 플랫폼의 시스템 구성과 memory performance 등을 분석하는 데 사용할 수 있다. RISC-V architecture test, UEFI SCT도 해당 사양과 시험환경에서만 의미가 있다. compliance 통과는 모든 product feature/field workload의 정상 동작을 보증하지 않는다.

공식 자료: [Linux PCI sysfs](https://docs.kernel.org/PCI/sysfs-pci.html), [PCIe AER](https://docs.kernel.org/PCI/pcieaer-howto.html), [ftrace](https://docs.kernel.org/trace/ftrace.html), [KUnit](https://docs.kernel.org/dev-tools/kunit/index.html), [Kernel testing guide](https://docs.kernel.org/dev-tools/testing-overview.html), [usbmon](https://docs.kernel.org/usb/usbmon.html), [SPI userspace](https://docs.kernel.org/spi/spidev.html), [Arm SystemReady](https://github.com/ARM-software/arm-systemready), [BSA ACS](https://github.com/ARM-software/bsa-acs), [Arm ASCT](https://github.com/Arm/asct).

모든 hardware/kernel command는 적용 예시이며 이번 작업에서 해당 타깃에 실행하지 않았다.
