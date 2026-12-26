# 02. 레지스터·DMA·펌웨어 C — 검증 코드가 먼저 틀리지 않게 만들기

[목차](README.md) · [실행 C 코드](host_models.c)

## 1. 레지스터는 평범한 변수와 다르다

MMIO(Memory-Mapped I/O)는 특정 주소에 대한 read/write가 장치 동작과 연결되는 방식이다. register의 address/width/endianness, RO/RW/W1C/RC, reset value, reserved bit, 접근 전제(전원/clock/reset)를 먼저 확인한다. 임의 주소 또는 /dev/mem을 이용해 실제 장치에 쓰지 않는다.

| 유형 | 의미 | 주의할 버그 |
| --- | --- | --- |
| RO | 읽기 전용 | 쓰기 시 정의되지 않은 동작/무시 |
| RW | 읽기/쓰기 | reserved bit, 동시 변경, register width |
| W1C | 1을 쓰면 해당 상태 bit clear | read-modify-write로 다른 pending bit도 지워질 수 있음 |
| RC | 읽으면 상태가 clear될 수 있음 | 여러 관측자가 읽으면 최초 이벤트가 사라질 수 있음 |
| self-clearing | command bit가 장치에 의해 내려감 | completion과 command accepted 구분 |
| FIFO/data port | 읽기/쓰기가 데이터 이동을 의미 | 상태 확인 없이 접근하면 underrun/overflow |

가상의 W1C 모델:

~~~c
uint32_t next = old & ~(written & writable_w1c_mask);
~~~

old=0x83, mask=0x03, written=0x01이면 next=0x82이다. bit 7은 모델에서 W1C 대상이 아니므로 유지된다. 실제 레지스터에는 이 공식만 적용한다고 안전한 것이 아니다. mixed access type 및 side effect를 반드시 확인한다.

### endian / alignment / width

0x1234ABCD를 little endian byte array로 저장하면 CD AB 34 12 순서다. host_models.c의 load_le/store_le는 바이트별 shift를 사용한다. 포인터 캐스트로 무조건 읽으면 alignment와 strict aliasing, endianness 문제가 생길 수 있다.

~~~c
uint32_t v = (uint32_t)b[0] | ((uint32_t)b[1] << 8)
           | ((uint32_t)b[2] << 16) | ((uint32_t)b[3] << 24);
~~~

이 코드의 b는 일반 RAM의 유효한 4-byte array이다. MMIO register는 사양에 따라 접근 폭·atomicity·byte order가 달라진다.

## 2. Timeout은 모든 장치 검사에 필요하다

~~~mermaid
flowchart TD
  S["Start with deadline"] --> R["Read documented status"]
  R --> E{"Error bit?"}
  E -- yes --> F["FAIL + first status"]
  E -- no --> D{"Done bit?"}
  D -- yes --> V["Validate payload + completion"]
  D -- no --> T{"Deadline expired?"}
  T -- yes --> X["TIMEOUT + safe recovery"]
  T -- no --> R
~~~

가상의 순서 0,0,READY에 대해 최대 3번 poll하면 OK, 최대 2번이면 TIMEOUT이다. READY와 ERROR가 동시에 set되면 예시 정책은 ERROR를 우선한다. 실제 장치의 우선순위는 사양을 따른다.

호스트 모델의 poll 횟수는 실제 시간 제한이 아니다. 운영 코드에서는 monotonic clock deadline, scheduler/yield, sleep/atomic context, timer wrap, IRQ 대기, watchdog을 고려한다. Linux driver의 readl_poll_timeout 등 해당 커널과 컨텍스트의 accessor를 검토한다. timeout이 발생하면 진행 중인 DMA를 중지/격리할 수 있는지 확인하기 전 buffer free/unmap을 하지 않는다.

## 3. BAR/주소 범위 확인: overflow 없는 검사

~~~c
bool range_ok(size_t offset, size_t len, size_t size) {
    return len != 0 && offset <= size && len <= size - offset;
}
~~~

offset+len <= size로만 검사하면 unsigned overflow가 생길 수 있다. 위 식은 offset <= size를 먼저 확인하고 빼기를 사용한다. size=4096일 때 offset=4095,len=1은 참, offset=4096,len=1은 거짓이다. 이 검사는 범위만 확인하며 register access size/alignment, permissions, DMA mask, device address space, 4 KiB protocol boundary 등을 별도로 확인한다.

## 4. Descriptor ring의 개념

~~~mermaid
flowchart LR
    CPU["Producer: prepare descriptor"] --> R["Ring: slot / ownership"]
    R --> B["Doorbell"]
    B --> DEV["Consumer: device"]
    DEV --> C["Completion / IRQ"]
    C --> CPU
~~~

host_models.c는 CAP=8인 single-threaded queue를 push/pop하고 full/empty와 wraparound를 반복 검사한다. 이 모델은 순서와 index 관리만 다룬다. 실제 descriptor format, producer/consumer ownership, phase bit, DMA address, barrier, IRQ, atomicity를 구현하지 않는다. ring full을 처리할 때 기존 요청을 덮어쓰지 않는다. completion이 오지 않은 descriptor와 buffer는 재사용 전에 장치가 멈췄는지 확인한다.

## 5. DMA와 cache coherency

CPU virtual / CPU physical / device DMA 주소는 다르다. Linux dma_map_single과 dma_alloc_coherent는 device 관점의 주소·ownership을 관리하는 API이다. coherent라는 단어가 모든 ordering을 자동 보장하는 것은 아니다. descriptor 초기화와 ownership/doorbell 사이에는 해당 문서의 memory ordering 규칙이 필요하다.

C volatile은 compiler access와 관련되며 cache flush, DMA sync 또는 CPU 간 synchronization의 대체가 아니다. Cortex-M7 D-cache를 DMA와 공유하는 상황에서는 해당 STM32/Arm 문서에 따라 clean/invalidate 및 cache-line alignment/ownership을 정한다. Linux에서는 raw cache instruction으로 DMA API를 우회하지 않는다. 실제 cache line size, MPU/MMU memory attributes, shareability, alignment를 확인한다.

## 6. 데이터 무결성: 정상, 경계값, 오류 주입

~~~bash
gcc -std=c11 -O2 -g -Wall -Wextra -Werror -Wconversion -Wshadow host_models.c -o model
./model
~~~

코드는 각각 1,63,64,65,4095,4096,4097,1048576 bytes를 생성한다. 참조 패턴은 index와 seed에 의존한다. 16-byte guard를 앞뒤에 두고 복사 뒤 payload, CRC, guard를 검사한다. 마지막 byte를 의도적으로 flip하여 mismatch를 검출한다.

| pattern | 목적 | 제한 |
| --- | --- | --- |
| 0x00 / FF | 간단한 상태, stuck-bit 후보 | 특정 ordering 오류에 약함 |
| AA / 55 | alternating bit pattern | address alias 검출은 별도 |
| index | 주소/순서 변화 관측 | 반복 주기 및 폭 주의 |
| seeded PRNG | transaction별 데이터 다양화 | seed/algorithm 고정, golden 독립성 |
| guard | 예상 범위 밖 쓰기 탐지 | guard 바깥 전체 메모리 안전 보장 아님 |
| CRC32 | 빠른 무결성 요약 | 충돌 가능; first mismatch 위치는 별도 비교 |

CRC32의 known-answer test는 문자열 123456789 → 0xCBF43926 (CRC-32/ISO-HDLC 계열 구현)이다. 실제 DMA 무결성 판정에는 독립 참조 및 전체 byte 비교를 우선하고 CRC/SHA256은 보조 증거로 사용한다. host_models.c의 source와 destination은 RAM이며 memcpy는 실제 DMA가 아니다. 동일 구현을 두 번 실행한 결과만으로 독립 golden reference가 확보되지는 않는다.

## 7. 실제 DMA를 연결할 때 필요한 어댑터 계약

| 항목 | 필수 내용 |
| --- | --- |
| open | 특정 BDF/driver/device node/ABI 확인 |
| buffer | lifetime, ownership, alignment, allowed size, guards |
| submit | direction, approved offset, byte count, descriptor |
| completion | IRQ/poll, deadline, exact completed bytes |
| compare | independent pattern, first mismatch, CRC |
| cleanup | timeout 시 quiesce/recovery, DMA 종료 확인, unmap |
| report | before/after state, AER delta, test ID, versions |

short read/write, EINTR, EAGAIN, 반환값의 의미는 driver ABI에 따라 처리한다. 같은 요청을 무조건 재시도하면 최초 실패 증거 또는 장치 상태가 달라질 수 있다. 실제 XDMA / DMAengine / bare-metal DMA마다 adapter가 다르다. 이 문서는 승인되지 않은 물리 장치 쓰기를 자동화하지 않는다.

## 8. IRQ와 reset 도중의 경계 조건

IRQ handler의 acknowledge 순서, interrupt masking/unmasking, pending clear, completion ownership, spurious IRQ, shared IRQ를 구분한다. reset domain은 CPU, bus, peripheral, PHY, retention 등을 포함할 수 있다. cold reset, warm reset, FLR, soft reset의 실제 영향 범위는 사양에 따라 다르다. reset 중 outstanding transaction과 이전 completion을 어떻게 처리할지 요구사항에 명시한다.

## 9. 추가 테스트 설계 문제

- payload 길이 0/정렬 위반/최대+1의 거절, 정상 상태 보존을 시험한다.
- ring full에서 요청 거절 후 completion을 회수하여 정상 전송으로 복구되는지 시험한다.
- 첫 mismatch 위치와 source/destination/seed를 기록한다.
- IRQ가 없고 데이터 완료가 있는 경우, IRQ만 있고 데이터 mismatch인 경우를 구분한다.
- hardware watchdog과 host timeout을 별도 기록한다.
- sanitizer와 두 compiler의 최적화 수준에서 검사기를 반복한다.

[Linux device I/O](https://docs.kernel.org/driver-api/device-io.html) · [DMA API howto](https://docs.kernel.org/core-api/dma-api-howto.html) · [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [CMSIS](https://arm-software.github.io/CMSIS_6/latest/General/index.html).

실제 수행한 것은 host model C 검사이다. physical MMIO, cache coherency, DMA, IRQ, reset 자체를 시험한 것은 아니다.
