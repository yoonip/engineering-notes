# 레지스터와 인터럽트 드라이버 | Register and Interrupt Drivers

[펌웨어 실무 목차](README.md) · [Linux 커널과 장치 드라이버](../02-리눅스커널과드라이버_linux-kernel-drivers.md) · [DMA 버퍼의 수명과 리셋 경계](../심화검증_advanced/29-DMA버퍼와리셋경계_dma-buffer-lifecycle.md)

드라이버가 제어 레지스터에 값을 쓴 뒤 인터럽트가 왔다고 해서 요청 데이터까지 맞는 것은 아닙니다. 레지스터의 쓰기 의미, 장치가 처리할 시점, 완료를 알리는 방법, 응용이 수신 결과를 쓰기 시작할 시점을 따로 문서화합니다. 하드웨어를 추상화하는 HAL(Hardware Abstraction Layer)을 쓸 때도 같은 계약이 함수 아래에 있습니다.

## 레지스터 표를 읽는 순서

| 항목 | 의미 | 실무에서 보는 근거 |
| --- | --- | --- |
| 대상과 오프셋 | 장치의 주소 공간에서 제어·상태·데이터를 찾는 위치입니다. | 현재 칩 리비전의 참조 설명서, 생성한 헤더·SVD, 실행에 사용한 시스템 주소 표를 대조합니다. |
| 접근 폭과 정렬 | 버스가 지원하는 읽기·쓰기 형식입니다. | 레지스터에 허용하는 폭과 바이트 순서, 접근을 나눠도 되는지 확인합니다. |
| 접근 속성 | RO·RW, W1C, 읽으면 소거되는 필드처럼 값을 갱신하는 규칙입니다. | 필드마다 읽기·쓰기 효과를 확인하고 한 레지스터에 속성이 섞여 있는지 봅니다. |
| 재설정 값과 적용 조건 | 리셋 직후의 값, 전원·클록·보안 도메인에 따른 사용 조건입니다. | 클록 준비, 리셋 해제, 권한, 모드 선택 이후의 관측인지 기록합니다. |
| 완료 조건 | 요청 수락, 데이터 가시성, IRQ 전달, 디스크립터 완료 중 어느 상태인지 나타냅니다. | 원시 상태·요청 세대와 ID·결과 길이와 바이트를 연계합니다. |

SVD는 주변 장치와 레지스터를 기계가 읽을 수 있게 표현하는 형식입니다. 오프셋, 접근 속성, 쓰기·읽기 효과에 대한 필드를 담을 수 있습니다. 생성 헤더가 맞지 않거나 설명에 예외가 있다면 해당 칩 리비전의 참조 설명서와 정오표를 확인합니다. [Arm CMSIS-SVD, register와 field](https://arm-software.github.io/CMSIS_5/SVD/html/elem_registers.html)

Linux 커널에서 MMIO(Memory-Mapped I/O)는 장치 자원을 매핑한 뒤 적절한 접근자와 순서 규칙을 사용합니다. C 포인터의 `volatile`은 접근이 컴파일 과정에서 생략되는 문제와 관련됩니다. 장치까지 쓰기가 도착했는지, DMA 버퍼의 내용이 다른 주체에게 보이는지는 버스와 메모리 API의 계약으로 확인합니다. 특히 필수적인 쓰기가 게시된 채 남아 있을 수 있는 구성에서는 임의의 상태 레지스터를 읽기 전에 커널 문서와 장치가 정한 순서·안전한 읽기 지점을 확인해야 합니다. 읽기 자체가 상태를 바꾸는 레지스터가 있기 때문입니다. [Linux 장치 I/O와 posted writes](https://docs.kernel.org/driver-api/device-io.html) · [Linux DMA API HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html)

## IRQ 발생부터 응용 완료까지

```mermaid
flowchart LR
  A["장치 원인 상태"] --> M["장치별 IRQ 조건"]
  M --> I["인터럽트 컨트롤러와 CPU"]
  I --> H["ISR에서 원인 확인과 필요한 확인 응답"]
  H --> Q["작업 큐 또는 스레드에 전달"]
  Q --> V["ID·상태·수신 데이터 검증"]
```

장치 상태와 인터럽트 컨트롤러의 대기 상태는 서로 다른 위치의 증거입니다. 레벨 방식에서는 장치의 원인이 남으면 요청이 계속 들어올 수 있습니다. 완료와 오류가 같은 IRQ를 쓰면 원인 상태를 각각 판정합니다. 서비스 루틴은 해당 드라이버가 소유한 상태만 처리하고 시간이 오래 걸리는 복사·해석은 설계에 맞춰 후속 작업으로 넘깁니다. Linux에서 스레드형 IRQ를 쓰는 경우 즉시 실행되는 핸들러와 후속 스레드의 역할이 나뉠 수 있습니다. 실제 top-half에서 대기할 수 있는지, 콜백이 어느 실행 문맥에서 호출되는지는 인터페이스를 확인합니다. [Linux Generic IRQ, request_threaded_irq](https://docs.kernel.org/core-api/genericirq.html)

| 상황 | 관측 순서 | 다음 판단 |
| --- | --- | --- |
| 장치 상태는 완료인데 ISR 번호가 늘지 않습니다. | 장치의 소스 마스크·지정한 IRQ·라우팅을 확인하고 같은 시간축에서 CPU의 기록을 봅니다. | 장치가 일을 끝냈을 가능성과 인터럽트가 전달됐는지를 나눕니다. |
| ISR 진입이 계속되는데 요청 번호는 하나입니다. | 원인 플래그, 트리거 방식, 확인 응답과 재진입 사이의 값, 동일 비트의 추가 사건 여부를 봅니다. | 인터럽트 횟수를 완료 건수로 바로 세지 않습니다. |
| ISR에서는 완료, 응용에서는 이전 값 | ID, 완료 처리 방식, 큐 세대, 버퍼의 소유권·가시성을 확인합니다. | IRQ 말고 결과의 길이와 내용도 검증합니다. |
| 폴링이 너무 일찍 끝납니다. | 준비와 동작 시작을 구분하고 시간 단위·마감·타이머 기준을 확인합니다. | 반복 횟수, 지연, 실제 경과 시간을 기록합니다. |

## 오프라인 실습 · W1C에서 두 원인을 구별하기

다음 가상 레지스터의 비트 0은 완료, 비트 1은 오류입니다. 두 필드는 W1C(Write One to Clear)라서 1을 쓴 비트만 소거됩니다. 두 상태가 모두 들어온 상황에서 완료만 처리하기로 했다면 오프라인 모델의 기대 상태는 `10₂`입니다. 장치 레지스터가 섞인 경우에는 이 단순 모델의 쓰기를 실제 하드웨어에 그대로 적용하지 않고 해당 레지스터의 계약을 읽습니다. [Arm CMSIS-SVD, modifiedWriteValues와 readAction](https://arm-software.github.io/CMSIS_5/SVD/html/elem_registers.html)

```c
#include <stdint.h>  // 가상 상태 레지스터를 32비트로 표현합니다.
#include <stdio.h>   // 비교 결과를 표준 출력에 표시합니다.

static uint32_t w1c_result(uint32_t state, uint32_t value) {  // W1C 레지스터의 쓰기 효과를 계산합니다.
    return state & ~value;  // 쓴 값에 1이 있는 필드만 상태에서 지웁니다.
}

int main(void) {  // 같은 장치 상태에 두 쓰기 방식을 적용합니다.
    const uint32_t done = UINT32_C(1) << 0;  // 완료 비트를 정합니다.
    const uint32_t error = UINT32_C(1) << 1;  // 오류 비트를 정합니다.
    const uint32_t before = done | error;  // 상태에는 두 원인이 모두 들어 있습니다.
    uint32_t copied = w1c_result(before, before | done);  // 잘못된 읽기·수정·쓰기입니다.
    uint32_t targeted = w1c_result(before, done);  // 처리한 완료 비트만 쓰는 예입니다.
    puts(copied == 0u ? "RMW=REPRODUCED" : "RMW=MISSED");  // 오류까지 사라지는지 확인합니다.
    puts(targeted == error ? "MASK=PASS" : "MASK=FAIL");  // 처리하지 않은 오류가 남는지 확인합니다.
    return copied == 0u && targeted == error ? 0 : 1;  // 두 경계의 기대값을 모두 확인합니다.
}
```

실습 코드의 로컬 실행 결과는 `RMW=REPRODUCED`와 `MASK=PASS`입니다. 같은 비트가 여러 번 발생했을 때 한 상태 비트만으로 건수를 복원할 수는 없습니다. 장치가 제공한다면 큐·완료 인덱스·오류 카운터를 함께 봅니다. 실제 장애 기록에는 주소와 접근 폭, 초기 값, 읽기·쓰기 순서, 다른 원인의 보존 여부를 넣습니다.

## English summary

A device driver needs a register contract, interrupt ownership, and a separate data-completion check. The offline W1C exercise shows how a read-modify-write can erase an unrelated cause.
