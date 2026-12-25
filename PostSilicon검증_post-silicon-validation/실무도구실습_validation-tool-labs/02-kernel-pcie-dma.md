# 02. Linux·PCIe·DMA·DDR·RTL 실무 디버깅

[실습실 목차](README.md) · [실행 코드](dma_oracle.c) · [자동화](lab.py)

## 1. 실제 요청은 어디로 이동하는가

~~~mermaid
flowchart LR
    A["Application: read/write/ioctl"] --> D["Linux driver"]
    D --> M["DMA map / IOMMU"]
    D --> R["BAR register / doorbell"]
    M --> E["PCIe endpoint / DMA engine"]
    R --> E
    E --> AX["AXI / DDR controller"]
    AX --> RAM["DDR"]
    E --> IRQ["MSI/MSI-X"]
    IRQ --> D
    D --> A
~~~

애플리케이션의 return code 하나로 이 전체 경로를 검증할 수 없다. 장치 열거, 드라이버 probe, DMA mapping, descriptor fetch, AXI transaction, completion, IRQ, 데이터 비교를 개별 관찰 지점으로 정의한다.

| 증거 | 도구 | 주의 |
| --- | --- | --- |
| PCIe 토폴로지 / 장치 ID | lspci, sysfs | 열거가 되었다고 DMA가 정상인 것은 아니다 |
| BAR 주소와 길이 | lspci -vv, sysfs resource | host resource 주소와 endpoint 내부 주소를 구분 |
| descriptor / DMA buffer | driver logs, trace, GDB | DMA address를 CPU pointer로 간주하지 않는다 |
| 버스 handshake | FPGA ILA / 상용 protocol analyzer | 샘플링 clock과 trigger가 맞아야 한다 |
| IRQ / 완료 | /proc/interrupts, ftrace, driver completion | IRQ count 증가만으로 정확한 데이터 보장 불가 |
| 데이터 무결성 | byte compare, CRC, SHA256 | CRC만으로 원인 위치를 특정할 수 없다 |
| 전기적 특성 | BERT, scope, VNA | lspci에서 확인하는 negotiated 상태와 별개 |

## 2. PCIe 장치가 보이지 않을 때

전용 Linux 시험 호스트에서 읽기 위주 관측부터 시작한다.

~~~bash
uname -a
lspci -nn
lspci -t
lspci -nnk
journalctl -k -b --no-pager | grep -Ei 'pcie|aer|link|dma|iommu'
~~~

lspci -nn은 숫자 vendor/device ID를 보여 주며 -t는 bus topology, -k는 driver/module 정보를 보여 준다. 다음 단계는 실제 BDF를 확인하고 실행한다.

~~~bash
# 아래 주소는 예시이다. 실제 시험 장치의 BDF로 바꾼다.
BDF=0000:01:00.0
lspci -s "$BDF" -vv
python3 lab.py pci "$BDF" > pcie-observed.json
cat "/sys/bus/pci/devices/$BDF/resource"
readlink "/sys/bus/pci/devices/$BDF/driver"
~~~

sysfs resource는 host PCI resource 범위를 표시하는 텍스트이며 resource0 등은 장치 MMIO 접근이 가능한 별도 파일이다. 이 실습에서는 resourceN을 mmap하지 않는다. BAR의 주소와 device 내부 레지스터 오프셋을 합치는 방법은 드라이버/사양에 따라 다르다. vendor/device ID도 bitstream마다 달라질 수 있다.

### PCIe link 상태 예시 (가상 출력)

~~~
LnkCap: Speed 5GT/s, Width x2
LnkSta: Speed 2.5GT/s, Width x1
~~~

이 예시는 장치 측 capability와 실제 negotiated link가 다름을 보여 준다. 즉시 IP 설계 버그라고 결론 내리지 않는다. host root port capability, lane routing, 지원되는 link rate, reference clock, reset timing, firmware/BIOS 정책과 채널 상태를 확인한다. 속도의 단위 GT/s는 초당 transfer이고 애플리케이션의 MB/s와 동일하지 않다. Gen1/Gen2의 8b/10b overhead 및 packet overhead, 데이터 크기 등을 고려한다.

장치가 전혀 열거되지 않으면 driver가 아니라 먼저 전원, reset/PERST#, refclk, 물리적 연결, link training을 의심한다. 장치가 보이고 driver가 없으면 device ID matching, module ABI, probe error를 확인한다.

## 3. Linux 커널 드라이버의 생명주기

~~~bash
lsmod
modinfo xdma
cat /proc/interrupts
dmesg | tail -n 120
ls -l /dev/xdma* 2>/dev/null
~~~

위 XDMA 이름은 드라이버 버전 및 환경에 따른 예시다. 없는 경우 실패 원인을 조사하며 강제로 다른 드라이버를 로딩하지 않는다. module load, unbind, remove/rescan, FLR, setpci 쓰기는 관리 중인 전용 호스트에서 복구 방법과 영향 범위를 검토한 후 실행한다. root 권한을 이유로 임의 MMIO를 쓰지 않는다.

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| driver not bound | ID 불일치, 모듈 없음 | lspci -nnk, modinfo, driver match table |
| probe에서 -EINVAL | resource / DT / 설정 오류 | kernel log, source, BAR size |
| open에서 -ENOENT | device node 미생성 | ls, udevadm |
| ioctl에서 -ENOTTY | ABI/요청 번호 오류 | strace, 헤더/드라이버 비교 |
| DMA에서 timeout | descriptor, IRQ, completion, 링크 | trace, ILA, AER |
| 데이터 일부만 mismatch | length, boundary, coherency, ordering | first mismatch, direction, sync, waveform |

## 4. DMA와 캐시 일관성

CPU virtual address는 프로세스/커널의 주소이며, CPU physical address는 시스템 물리 주소, DMA/bus address는 장치가 사용하는 주소다. IOMMU나 host bridge가 변환할 수 있다. 주소 값이 우연히 같다고 모든 플랫폼에서 같지는 않다.

~~~mermaid
flowchart LR
  V["CPU virtual"] -->|MMU| P["CPU physical / RAM"]
  DMA["Device DMA address"] -->|IOMMU / bus translation| P
  C["CPU cache"] <--> P
~~~

Linux driver에서 DMA streaming mapping과 coherent allocation의 API를 구분한다. 개념용 의사 코드:

~~~c
/* kernel driver fragment, not a standalone driver.
 * Real error paths, locking, DMA mask setup and hardware ABI required.
 */
dma_addr_t addr = dma_map_single(dev, buf, len, DMA_TO_DEVICE);
if (dma_mapping_error(dev, addr))
    return -EIO;
/* transfer_to_device() is a hypothetical platform-specific operation.
 * Its contract must ensure device DMA has stopped before unmapping.
 */
ret = transfer_to_device(addr, len);
/* If timeout occurs, first stop/quiesce the engine safely.
 * Never unmap a buffer that the device may still be accessing.
 */
if (ret && !device_is_quiesced())
    return recover_without_freeing_mapping(); /* pseudocode */
dma_unmap_single(dev, addr, len, DMA_TO_DEVICE);
return ret;
~~~

함수 세 개는 가상이며 그대로 빌드할 수 없다. 실제 코드에서는 반환 경로와 자원 소유권을 엄밀히 정의한다. DMA_FROM_DEVICE에서는 device가 CPU 메모리로 쓴다. 재사용 streaming buffer는 해당 sync API와 ownership 전환을 따른다. coherent buffer도 descriptor와 doorbell 순서를 위해 요구되는 barrier를 확인한다. 사용자 공간에서 volatile을 붙이는 것으로 캐시 문제를 해결할 수 없다.

### 실제 데이터 검증에 필요한 시험 행렬

| 축 | 예시 | 목적 |
| --- | --- | --- |
| 길이 | 1, 63/64/65, 4095/4096/4097, 1 MiB | byte/캐시라인/페이지 경계 주변 |
| 시작 오프셋 | 0, 1, 63, page-1 (지원 정렬 내) | alignment, boundary |
| 방향 | H2C, C2H, 왕복 | 방향별 엔진/매핑 차이 |
| 패턴 | 0x00, 0xff, AA/55, increment, seeded PRNG | stuck bit, ordering, stale data |
| 부하 | 단일, queue depth 변화, 반복, mixed traffic | race, backpressure, timeout |
| 복구 | 승인된 cold/warm reset, driver 재초기화 | 상태 보존 및 재열거 |
| 환경 | nominal, 승인된 주파수/온도 | 조건 의존 실패 |

4 KiB 경계는 PCIe 및 여러 버스/메모리의 중요한 검증 경계이지만, 실제 요청 분할과 정렬 제한은 해당 IP/프로토콜/driver 규격을 따른다. 지원하지 않는 길이는 정상 거절되는지를 시험해야지 억지로 전송하지 않는다.

## 5. 실제 실행할 수 있는 C 데이터 검사기

[소스](dma_oracle.c)는 malloc으로 source/destination을 만들고, index별 결정적 패턴을 계산해 memcpy를 통해 이동시킨다. 이 단계는 host mock이며 장치 통신이 아니다.

~~~bash
gcc -std=c11 -O2 -g -Wall -Wextra -Werror dma_oracle.c -o oracle
./oracle 64
./oracle 4096
./oracle 4096 4095
echo "$?"
~~~

세 번째 명령은 일부러 마지막 byte의 1bit를 바꾼다. 반환 코드 1과 first=4095가 정확히 검출되어야 한다. 정상 전송뿐 아니라 실패를 제대로 찾는지(negative test)가 매우 중요하다. 무조건 PASS하는 검증기는 유용하지 않다.

실제로 물리 DMA에 연결할 때는 memcpy를 장치별 검증된 adapter로 바꿔야 한다. 승인된 전송 주소/정렬/길이, API direction, blocking/non-blocking 계약, completion 확인, short transfer, EINTR, timeout 복구, 데이터 ownership를 확인한다. 전송마다 seed 또는 unique tag를 바꾸고 untouched guard region을 확인하면 stale buffer 및 overrun을 더 잘 찾을 수 있다. 현재 sample은 해당 개선을 구현한 물리 시험기가 아니다.

## 6. latency와 IRQ 추적

~~~bash
strace -tt -T -f -o syscalls.log ./oracle 4096
perf list
perf stat -e cycles,instructions -- ./oracle 1048576
# trace-cmd가 설치되고 커널 기능과 권한을 지원할 때:
trace-cmd list -e
~~~

strace는 syscall 관점, perf는 지원 PMU 카운터/CPU sampling 관점, ftrace는 커널 내부 event 관점이다. 호스트 oracle의 perf 결과가 DMA throughput이 되지는 않는다. 실제 드라이버에서는 submit/completion 구간을 monotonic clock으로 측정하고, buffer preparation과 cache sync 포함 여부를 적는다. ftrace/trace-cmd recording은 별도 승인한 전용 호스트에서 event 이름과 시간 제한을 정한 뒤 실행한다.

실제 전송의 latency는 평균만 제시하면 tail failure가 숨는다. 반복 수, p50/p95/p99, max, timeout count, transfer bytes, queue depth, CPU affinity, CPU freq, warmup을 함께 기록한다. 실패를 제거한 후 percentile을 계산한다면 실패 건수를 별도 표시한다.

## 7. AXI/ILA에서 뭘 확인하는가

- AW: write address, W: write data, B: write response.
- AR: read address, R: read data.
- 각 채널은 VALID/READY handshake와 독립적인 타이밍을 가진다. READY=0인 stall 자체는 정상적으로 허용될 수 있다.
- AXI master는 해당 채널에서 VALID가 유지되고 READY가 낮은 동안 관련 payload를 안정적으로 유지해야 한다. burst length와 마지막 beat, response, 주소와 ID를 같이 관찰한다.

~~~systemverilog
// Illustrative SVA: apply in the correct ACLK/reset domain.
// Add this assertion only where AXI W channel signals are valid.
property stable_write_payload_when_stalled;
  @(posedge aclk) disable iff (!aresetn)
    wvalid && !wready |=> wvalid && $stable({wdata, wstrb, wlast});
endproperty
assert property (stable_write_payload_when_stalled);
~~~

이 assertion은 시뮬레이션/지원 formal 검증 예시이다. 현재 물리 bitstream에 넣어서 실행한 것이 아니다. ILA는 구현된 FPGA의 내부 digital capture를 얻으며, trigger 이전/이후의 제한된 샘플만 저장한다. clock domain이 다르면 캡처 정렬과 synchronizer 관측 위치를 신중히 선택한다. 시뮬레이션 VCD/FSDB와 ILA 실측 파형을 별도 evidence로 저장한다.

### Vivado Tcl을 이용한 인벤토리 예

~~~tcl
# 설치 버전의 Vivado Hardware Manager 문서와 실제 연결 확인 후 실행.
open_hw_manager
connect_hw_server
get_hw_targets
# 아래 명령은 승인된 target을 선택해 open_hw_target 한 뒤 사용한다.
get_hw_devices
get_hw_ilas
~~~

여러 보드가 연결되면 첫 번째 장치를 무조건 고르지 않는다. cable/target을 정확히 확인한다. bitstream programming, debug probe 설정 변경, VIO 출력 제어는 별도 승인한다.

## 8. DDR·CPU·RAS 시험

~~~bash
# 읽기 위주 인벤토리
lscpu
free -h
ls /sys/devices/system/edac/mc 2>/dev/null
# 테스트 호스트에 충분한 메모리가 있을 때, 별도 패키지 필요
memtester 32M 1
stress-ng --cpu 2 --timeout 30s --metrics-brief
~~~

memtester는 할당된 일부 RAM에 대한 패턴 시험이고 DDR PHY의 모든 lane/timing을 검증하지 못한다. DDR controller ECC, training, PHY margin, bank/row/column address mapping은 플랫폼이 제공하는 공식 관측 경로를 이용한다. EDAC/RAS를 지원하지 않는 칩에서 counter가 없는 것은 ECC 오류 0의 증거가 아니다. rasdaemon log와 kernel event, 실제 주소/시간을 묶는다. CE(정정 가능)와 UE(정정 불가능)를 구분하며 실제 fault injection은 사양·격리 환경·복구 절차가 확보된 경우만 수행한다.

### kselftest와 dmatest 구분

kselftest는 부팅한 Linux 커널의 다양한 코드 경로를 시험한다. dmatest는 지원 DMAengine 채널의 특정 전송 능력을 시험한다. 모든 PCIe XDMA 드라이버가 DMAengine 채널로 노출되는 것은 아니다. kselftest의 일부 항목은 장치 상태와 권한에 영향을 주므로 해당 테스트의 README를 검토하고 전용 장비에서 실행한다.

## 9. 실제 디버그 문서의 예시 형식

| 항목 | 예시 (가상 데이터) |
| --- | --- |
| 요구사항 | 4 KiB C2H payload는 전체 바이트가 일치하고 승인된 시간 내 완료 |
| 조건 | 특정 보드/이미지 hash, Gen2 x2, 온도/부하 기록 |
| 정상 | 4096 bytes, 0 mismatch, completion 확인 |
| 실패 | first mismatch 0x1000 또는 전송 끝 주변 (길이 범위를 반드시 대조) |
| 근거 | app JSON, driver trace, ILA, AER delta, 이전/이후 상태 |
| 가설 | length/offset, cache sync, descriptor, IRQ, link error |
| next action | 정상/실패 길이 및 정렬을 하나씩 바꾸어 비교 |

first mismatch가 length 이상이면 검증기 자체의 출력/정의 오류도 검사한다. 단 하나의 trace로 근본 원인 확정이라고 쓰지 않는다.

## 공식 자료

[PCI sysfs](https://docs.kernel.org/PCI/sysfs-pci.html) · [DMA mapping](https://docs.kernel.org/core-api/dma-api-howto.html) · [dmatest](https://docs.kernel.org/driver-api/dmaengine/dmatest.html) · [ftrace](https://docs.kernel.org/trace/ftrace.html) · [kselftest](https://docs.kernel.org/dev-tools/kselftest.html) · [AMD XDMA driver](https://github.com/Xilinx/dma_ip_drivers) · [Vivado UG908](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging) · [Arm AMBA](https://developer.arm.com/Architectures/AMBA).

이 문서의 실물 명령 및 kernel/RTL 예시는 적용 지침이다. 호스트 코드의 실제 검증 범위는 [목차](README.md#실제-수행한-검증-기록)를 참고한다.
