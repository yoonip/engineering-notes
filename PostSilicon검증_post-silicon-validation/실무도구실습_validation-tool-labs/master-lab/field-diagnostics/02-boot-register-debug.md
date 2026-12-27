# 02. 부팅 로그·레지스터 명세·JTAG 디버깅

[목차](README.md) · [분석 코드](diagnostics.py)

## 1. 부팅 실패와 UART 무응답

~~~mermaid
flowchart LR
    P["Power rails + reset + clock"] --> R["BootROM"]
    R --> E["Early firmware / FSBL / SPL"]
    E --> B["U-Boot / UEFI / loader"]
    B --> K["Kernel"]
    K --> U["Userspace / service"]
    J["JTAG / PC / fault"] -.-> E
    S["UART / timebase"] -.-> B
    S -.-> K
~~~

플랫폼별 실제 부팅 단계는 다르다. Cortex-M MCU는 BootROM/bootloader 이후 reset handler와 application으로 연결될 수 있다. Cortex-A Zynq의 FSBL/PS init/PL bitstream 및 U-Boot/kernel 순서는 이미지와 BSP에 의존한다.

| 증상 | 처음 확인 | 다음 확인 |
| --- | --- | --- |
| UART 완전 무응답 | board power, reset, clock, UART pins/level | JTAG target state, strap/image |
| 문자 깨짐 | baud, source clock, framing, logic level | scope/logic analyzer, UART config |
| FSBL 이후 중단 | image hash, handoff address, early init | PC/register, DDR/init, linker |
| U-Boot만 출력 | kernel image/DTB/boot args, load addresses | entry/handoff, kernel early log |
| Kernel 이후 멈춤 | kernel log, rootfs, init, driver | crash trace, block device, IRQ |
| warm boot만 실패 | cold/warm 차이, reset domain, retained state | before/after snapshots, stale ownership |

실제 로그가 어느 시점부터 수집됐는지 확인한다. BootROM이 UART를 출력한다는 보장은 없다. UART 설정 오류 가능성도 있다. 로그 누락은 곧바로 CPU failure가 아니다.

## 2. 정규화된 marker 기반 부팅 분석

raw UART log를 그대로 보존한다. 그 위에 신뢰할 수 있는 checkpoint와 오류를 시간순으로 표시한다. 입력은 한 boot epoch에 대한 정규화 marker이며 임의의 U-Boot/Linux 원문을 자동 인식하는 universal parser가 아니다.

~~~json
{
  "expected": ["FSBL", "UBOOT", "KERNEL", "USERSPACE"],
  "lines": [
    "0,STAGE,FSBL",
    "500,STAGE,UBOOT",
    "1000,ERROR,handoff failed"
  ]
}
~~~

~~~bash
python3 diagnostics.py boot demo-001/boot.json
~~~

실제 분석기는 stages=[FSBL,UBOOT], missing=[KERNEL,USERSPACE], first_error at 1000us, status=FAIL을 보고했다. ERROR가 없고 마지막 marker가 누락된 경우 INCOMPLETE로 처리한다. 실제 boot 시간이 이 예제와 같다는 의미는 아니다.

host monotonic timestamp와 UART/target clock을 구분한다. 다른 clock source를 그대로 빼서 latency를 구하지 않는다. boot ID/epoch를 분리하고 reset 이전의 로그를 다음 boot 성공 증거로 사용하지 않는다. 동일 marker가 반복되는 firmware는 strictly ordered unique stage 계약에 맞춰 필요한 checkpoint만 정의한다. serial buffer overflow, log loss, host 접속 시각, early console 설정을 기록한다. 식별할 수 없는 checkpoint는 추측하지 않는다.

## 3. 실제 도구 사용 예 (실물 연결 필요)

~~~bash
# 승인된 serial 장치에서 실제 port와 baud 확인 후:
# python3 -m serial.tools.miniterm /dev/ttyUSB0 115200
# 설치된 OpenOCD 및 target cfg 확인
# openocd -f interface/stlink.cfg -f target/stm32f7x.cfg
# 정확히 같은 firmware ELF를 사용
# arm-none-eabi-gdb firmware.elf
~~~

GDB: target remote localhost:3333, info registers, x/8i $pc, info files, bt. 프로브 attach/halt도 running system에 영향을 줄 수 있다. reset, load, flash erase/write 및 memory write를 일반 진단 명령처럼 자동 실행하지 않는다. STM32F767ZI 예시이며 Zynq/ESP32에 그대로 적용하지 않는다. 이번 host 환경에는 OpenOCD/GDB 및 연결 target이 없었다.

## 4. Register snapshot은 명세와 비교한다

모든 register bit가 일정한 것은 아니다. volatile status, reserved field, W1C, clear-on-read, FIFO, write-only, lock/protection state를 구분한다. reset 직후 기대값과 workload 중 정상 status도 다르다. 어떤 phase의 어떤 bit를 비교할 것인지 정의한다.

| 필드 | 의미 | 예 |
| --- | --- | --- |
| width | register 값 폭 | 8/16/32/64 bit |
| mask | 비교 대상 bit만 1 | reserved/dynamic 제외 |
| expected | 지정 상태 기대값 | reset value 또는 test requirement |
| read_safe | 문서 검토 후 capture 가능한지 | RC/FIFO/부작용 register 제외 |
| observed | immutable snapshot | JTAG/vendor diagnostics/driver log |

mask=0x3, expected=0x1, observed=0xf3이라면:

~~~text
expected: 0000 0001
observed: 1111 0011
mask:     0000 0011
xor&mask: 0000 0010
~~~

bit1만 비교 대상에서 불일치한다. mask 밖 bit 차이는 이 시험에서 판정하지 않는다. bit1의 의미는 실제 레지스터 명세를 따른다.

~~~json
{
  "spec": [
    {"name":"STATUS","width":32,"mask":"0x3","expected":"0x1","read_safe":true},
    {"name":"FIFO","width":32,"mask":"0xff","expected":0,"read_safe":false}
  ],
  "observed":{"STATUS":"0xf3"}
}
~~~

~~~bash
python3 diagnostics.py registers demo-001/registers.json
~~~

실제 결과 STATUS FAIL/diff=0x2, FIFO SKIP. register 이름/bit 정의는 가상 예제이다. read_safe는 사용자/명세가 결정한 Boolean metadata다. 분석기가 장치 주소에 접근하여 read safety를 판별하지 않는다. unsafe 또는 mask=0은 SKIP이며 모든 대상이 SKIP이면 INCOMPLETE다. unexpected observed key는 별도 표시한다.

## 5. CMSIS-SVD와 register 정의

SVD는 Arm MCU 계열 주변장치 register 구조를 기술하는 XML 형식이다. vendor header/CMSIS, reference manual, errata와 함께 사용한다.

| SVD element | 역할 |
| --- | --- |
| baseAddress/addressOffset | peripheral base와 register offset |
| size/access | 폭 및 접근 종류 |
| resetValue/resetMask | reset 기대 및 유효 bit |
| fields/bitOffset/bitWidth | bitfield 정의 |
| modifiedWriteValues | one-to-clear 등 write effect |
| readAction | 읽기 후 clear/modify 등 side effect |
| derivedFrom/dim | 상속/반복 구성 |

자동 파싱 전 제품/stepping/revision 및 vendor reference manual을 대조한다. 상속, array expansion, field-level overrides, mixed-access register는 단순 XML tag lookup으로 완전히 해석할 수 없다. 이 과정은 SVD 전체 parser가 아니라 정제된 spec/snapshot 비교다. access=read-write라는 이유만으로 안전성을 결론 내리지 않는다.

## 6. 실제 MMIO C 판단

~~~c
/* 개념 설명: 일반 RAM 모델의 비교 함수. 실제 MMIO accessor가 아니다. */
#include <stdint.h>
int stable_bits_match(uint32_t expected, uint32_t observed, uint32_t mask)
{
    return ((expected ^ observed) & mask) == 0;
}
~~~

Linux device driver는 register width와 endian에 맞는 readl/writel 등 문서화된 accessor와 mapping을 사용한다. 베어메탈은 CMSIS/SoC BSP를 따른다. volatile 하나로 memory ordering, coherency, atomicity가 보장되지 않는다. W1C register에 일반 read-modify-write를 하면 다른 pending bit에 영향을 줄 수 있다. debug register 읽기도 halt, clock/power state, read action 등을 검토한다.

동일 reset/boot image/kernel/bitstream/toolchain/board revision에서 정상과 실패를 비교한다. snapshot phase와 timebase, mask 근거, raw log를 보관한다. first failed stage가 cause라는 결론은 내리지 않는다. PC, fault status, UART, DDR/controller state, 전원/clock/reset 등 독립 증거와 알려진 정상 image를 연결한다.

참고: [CMSIS-SVD register elements](https://arm-software.github.io/CMSIS_5/SVD/html/elem_registers.html), [OpenOCD GDB](https://openocd.org/doc/html/GDB-and-OpenOCD.html), [U-Boot docs](https://docs.u-boot.org/), [Linux Device I/O](https://docs.kernel.org/driver-api/device-io.html), [pySerial](https://pyserial.readthedocs.io/). 실제 hardware tool은 실행하지 않았다.
