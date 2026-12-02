# CPU 명령어와 성능 검증 | CPU Instruction and PMU Validation

[학습 목차](../README.md) · [명령어와 프로세서](../기초와실무_core/02-명령어와프로세서_cpu-architecture.md) · [시스템 C와 바이너리 읽기](../기초와실무_core/13-시스템C와바이너리_systems-c-and-binaries.md)

CPU가 같은 입력에서 같은 결과를 내는지 먼저 확인합니다. 그다음 명령 실행 속도, 처리량, 대기 원인을 측정합니다. 예를 들어 덧셈 결과가 틀렸다면 프로그램 상태를 비교하고, 결과는 같지만 실행 시간이 늘었다면 같은 작업에서 명령 수와 사이클 수가 어떻게 변했는지 봅니다.

## 기능 시험에서 비교하는 상태

ISA(명령어 집합 구조)는 소프트웨어가 관측할 수 있는 동작을 정합니다. 명령에 따라 목적 레지스터, 다음 PC(프로그램 카운터), 메모리에 쓴 값, 예외 원인이나 상태 레지스터가 판정 대상이 됩니다. 파이프라인 단계 수나 캐시를 통과하는 데 걸린 시간은 마이크로아키텍처와 시험 조건에 따라 달라집니다.

```mermaid
flowchart LR
  I["명령 바이트와 시작 상태"] --> R["ISA 기준 모델"]
  I --> S["검증 대상 CPU"]
  R --> X["예상 레지스터·PC·메모리·예외"]
  S --> Y["관측 레지스터·PC·메모리·예외"]
  X --> C["처음 달라진 명령과 상태"]
  Y --> C
  S --> P["다른 실행에서 시간·PMU 수집"]
```

기준 모델에는 같은 ISA 프로파일과 확장 기능을 선택합니다. RISC-V의 Sail은 명령의 의미를 기술한 공개 ISA 모델입니다. 공개 호환성 시험은 사양을 기준으로 여러 동작을 확인하는 출발점입니다. 실제 제품에서는 지원하는 ISA 옵션, 리비전, 리셋 상태, 메모리 매핑, 펌웨어에서만 발생하는 조합까지 별도로 시험합니다. [RISC-V Sail 모델](https://github.com/riscv/sail-riscv) · [RISC-V Architectural Certification Tests](https://github.com/riscv/riscv-arch-test)

| 시험 묶음 | 값과 상황을 고르는 방법 | 판정에 남길 상태 |
| --- | --- | --- |
| 정수·논리 | 0, 모든 비트가 1, 부호 경계, 최대·최소 즉시값, 시프트 경계 | 목적 레지스터의 전체 비트, 영향을 받아야 할 상태 |
| 분기·점프 | 분기 성립과 불성립, 순방향과 역방향, 지원하는 명령 길이 | 다음 PC, 링크 레지스터, 분기하지 않은 경우의 다음 명령 |
| 로드·스토어 | 접근 폭, 정렬, 바이트 순서, 버퍼 경계 | 주소, 실제 변경된 바이트, 기대한 예외 여부 |
| 예외와 특권 | 실행 권한이 맞는 정상 경로와 명세에서 예외로 정의한 경로 | 예외 종류, 발생 명령의 PC, 처리기 진입과 사양이 정한 상태 |
| ISA 확장 | 선언된 지원 기능과 대상 바이너리가 요구하는 기능 | CPU 리비전, ISA 옵션, 바이너리가 실제로 사용한 인코딩 |

RISC-V에서 예외나 인터럽트가 M 모드로 전달되면 일반적인 트랩 경로에서는 `mepc`에 해당 명령 주소가, `mcause`에 원인 코드가 기록됩니다. `mtval`의 값은 트랩 종류와 플랫폼 규칙에 맞춰 해석합니다. 로드·스토어에서 자연 정렬되지 않은 접근의 처리도 실행 환경에 따라 달라질 수 있습니다. 시험의 전제에 트랩 전달 대상, 초기 권한, 해당 주소의 종류를 먼저 명시합니다. [RISC-V Machine-Level ISA v1.13](https://docs.riscv.org/reference/isa/priv/machine.html) · [RV32I v2.1 로드·스토어](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html)

길게 실행되는 시험은 마지막 결과만 비교하면 연산 자체의 오차와 앞서 잘못된 입력이 들어간 경우를 구분하기 어렵습니다. 일정 구간마다 CPU를 멈추지 않고 기록하거나, 이미 사용하는 명령 추적 기능에서 필요한 구간을 저장합니다. 작은 순환 기록을 쓸 때는 명령 순번으로 링이 한 바퀴 이상 돌았는지 구분합니다. 한 행에는 시험 ID, 코어 또는 하트, 명령 바이트·PC, 입력 레지스터 또는 초기 상태 식별자, 출력·예외를 둡니다. 첫 불일치가 생기면 앞에 남은 기록과 그때 사용한 바이너리를 함께 보관합니다. 추적 기능으로 속도가 달라질 수 있으므로 기능과 성능 실행의 계측 조건은 각각 남깁니다.

## 계산 예제 · RV32I의 ADDI

RV32I의 `ADDI`는 12비트 즉시값의 부호를 확장해 레지스터에 더하고 결과의 하위 32비트를 남깁니다. 부호가 있는 C의 `int32_t` 덧셈으로 그 동작을 그대로 흉내 내면 `INT32_MAX + 1` 같은 경계에서 C 표준의 정의되지 않은 동작이 생길 수 있습니다. 아래 예제는 부호 없는 정수에 즉시값의 비트 표현을 만든 다음 필요한 폭의 결과를 얻습니다. [RV32I v2.1 정수 레지스터-즉시값 명령](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) · [WG14 N1570 §6.2.5, §6.3.1.3, §6.5](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf)

```c
#include <assert.h>  // 교육용 기대값 검사에 assert 매크로를 사용합니다.
#include <stdint.h>  // 비트 폭이 정해진 정수형과 상수 매크로를 사용합니다.

static uint32_t addi_word(uint32_t rs1, uint32_t imm_field) {  // ADDI의 입력값과 즉시값 비트만 받습니다.
    const uint32_t imm12 = imm_field & UINT32_C(0xfff);  // 비트 AND로 즉시값의 하위 12비트를 남깁니다.
    const uint64_t imm32 = imm12 < UINT32_C(0x800)  // 비트 11이 0이면 양의 즉시값이나 0입니다.
        ? imm12 : (UINT32_C(0xfffff000) | imm12);  // 비트 11이 1이면 위의 20비트를 비트 OR로 채웁니다.
    return (uint32_t)((uint64_t)rs1 + imm32);  // 넓은 폭에서 더한 뒤 하위 32비트만 돌려줍니다.
}

int main(void) {  // 명령의 산술 결과를 손으로 구한 기대값과 비교합니다.
    assert(addi_word(UINT32_C(0x7fffffff), 1) == UINT32_C(0x80000000));  // 부호 해석의 경계를 지납니다.
    assert(addi_word(UINT32_C(0xffffffff), 1) == 0);  // 넘친 비트를 버리면 0입니다.
    assert(addi_word(0, UINT32_C(0xfff)) == UINT32_C(0xffffffff));  // 12비트의 -1을 확장합니다.
    assert(addi_word(1, UINT32_C(0x800)) == UINT32_C(0xfffff801));  // -2048에 1을 더합니다.
    assert(addi_word(0, UINT32_C(0x7ff)) == UINT32_C(0x7ff));  // 양의 즉시값 최대치 2047을 확인합니다.
    return 0;  // 모든 검사가 지나가면 성공 상태로 종료합니다.
}
```

예를 들어 `0x800`의 비트 11이 1이므로 `0xfffff800`으로 확장합니다. 여기에 1을 더하면 `0xfffff801`이며 32비트 2의 보수로는 `−2047`입니다. 이 교육용 C 코드는 산술을 확인합니다. 칩 시험에는 실제 인코딩과 목적 레지스터의 갱신도 포함합니다. 예컨대 `ADDI x0, x1, 1`을 실행한 뒤에는 `x0`가 여전히 0이어야 합니다. 예제의 `assert`를 사용할 때는 `NDEBUG`를 정의하지 않습니다. [RV32I v2.1 프로그래머 모델](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html)

## PMU로 같은 작업의 비용 비교하기

PMU(Performance Monitoring Unit)는 지원하는 하드웨어 사건을 셀 수 있게 합니다. IPC는 같은 측정 범위에서 명령 완료 수를 해당 사이클 수로 나눈 값입니다. IPC의 변화는 명령의 종류, 대기, 분기, 측정 대상에 영향을 받습니다. 한 고정 작업에서 명령 수가 줄면 IPC가 낮아져도 전체 시간이 짧아질 수 있으므로 경과 시간과 같이 봅니다. [Intel Performance Counter Monitor와 core PMU](https://www.intel.com/content/www/us/en/developer/articles/tool/performance-counter-monitor.html) · [Linux perf 이벤트 API](https://man7.org/linux/man-pages/man2/perf_event_open.2.html)

| 가정한 반복 조건 | 완료 명령 수 | 사이클 수 | IPC | 지정한 캐시 이벤트 수 |
| --- | ---: | ---: | ---: | ---: |
| 같은 입력, 이전 빌드 | 6,000,000 | 3,000,000 | 2.0 | 20,000 |
| 같은 입력, 새 빌드 | 6,000,000 | 4,000,000 | 1.5 | 80,000 |

이 표에서 지정한 캐시 이벤트의 천 명령당 발생 수는 약 3.33에서 13.33으로 늘었습니다. 메모리 접근이 늘었는지 볼 이유가 생겼습니다. 캐시 이벤트와 사이클 차이만으로 원인을 확정할 수는 없습니다. 같은 코어 종류와 메모리 배치에서 실행했는지, 사건이 어느 종류의 미스를 세는지, 빌드가 추가 소프트웨어를 실행했는지 대조합니다. 부하를 데이터가 캐시에 들어가는 크기부터 큰 크기까지 바꾸고, 사이클과 경과 시간이 함께 변하는지 비교할 수 있습니다. 표의 숫자는 설명용입니다.

Linux `perf stat`으로 재현용 작업을 같은 조건에서 반복할 수 있습니다. 아래 `workload`는 같은 입력으로 끝나는 실습용 실행 파일의 자리입니다.

```sh
perf list  # 현재 실행 환경이 제공하는 사건 이름을 확인합니다.
perf stat -r 5 -e '{instructions,cycles}' -- ./workload  # 완료 명령과 사이클을 한 그룹으로 요청해 다섯 번 측정합니다.
```

그룹이 하드웨어에 함께 올라갈 수 있는지와 해당 사건이 지원되는지는 출력에서 확인합니다. 사건 수가 계수기 슬롯보다 많아 교대로 측정하면 `perf_event_open`의 활성 시간과 실제 계수 시간을 이용해 추정치를 얻을 수 있습니다. 예를 들어 활성 200 ms 중 150 ms만 실제로 측정했고 750,000건을 셌다면 추정치는 `750,000 × 200 ÷ 150 = 1,000,000`입니다. 이 계산은 측정되지 않은 구간에서도 활동률이 비슷하다는 가정을 사용합니다. 초기화와 본 실행의 속도가 다른 시험에서는 사건을 적게 선택해 다시 측정하거나 구간을 분리합니다. 호스트·게스트, 프로세스·코어, 사용자·커널의 계수 범위도 실행 간에 맞춥니다. [Linux perf-stat 도구 문서](https://github.com/torvalds/linux/blob/master/tools/perf/Documentation/perf-stat.txt) · [time_enabled·time_running 정의](https://man7.org/linux/man-pages/man2/perf_event_open.2.html)

## 확인 문제

반복 실행의 세 번째 단계에서 레지스터가 어긋났고 IPC도 떨어졌습니다. 먼저 기준 모델과 같은 입력·초기 상태에서 명령 바이트를 대조하고, 앞선 분기나 메모리 쓰기 중 처음 갈라지는 위치를 찾습니다. 기능이 맞는 입력과 빌드를 확보한 다음 동일한 작업량으로 성능을 다시 비교합니다.

## English summary

Use the same instruction bytes and initial state to compare the architectural effects of a directed CPU test. A local RV32I ADDI example checks sign extension and wraparound. The PMU section explains how to compare completed instructions, cycles, and multiplexed event counts in a separate performance run.
