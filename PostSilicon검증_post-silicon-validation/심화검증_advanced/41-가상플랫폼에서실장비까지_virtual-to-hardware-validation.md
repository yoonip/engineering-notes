# 가상 플랫폼에서 실장비까지 | From Virtual Platforms to Hardware Tests

[심화 검증 목차](README.md) · [시험 설계와 실패 분석](../기초와실무_core/08-시험설계와실패분석_test-design-and-debug.md) · [호환성 행렬과 회귀 판정](32-호환성행렬과회귀판정_compatibility-and-regressions.md)

가상 장치에서 펌웨어가 부팅되면 해당 가상 모델과 코드가 정한 경로가 동작했다는 근거가 생깁니다. 실제 칩에서 같은 일을 시험하려면 입력과 기대 출력은 최대한 유지하고, 모델에 없던 클록·전원·물리 입출력과 시간을 별도로 측정합니다.

## 시험 환경별 관측 범위

| 환경 | 관측하기 좋은 것 | 다음 단계에서 확인할 것 |
| --- | --- | --- |
| 순수 소프트웨어 단위 시험 | 파서, 정수 산술, 상태 전이와 예외 처리 | 대상 ISA와 드라이버·장치 계약 |
| ISA 또는 시스템 에뮬레이터 | 부팅 흐름, 명령과 예외, 모델에 구현된 장치와 드라이버 | 주소 설정, 타이밍, 모델이 생략한 주변 장치 동작, 실제 칩의 리비전 |
| RTL 시뮬레이션과 FPGA | 클록별 상태, 명세 구현, 도메인 사이의 거래 | 칩 제조 후의 셀·배선 지연, 전력·아날로그 특성, 실제 보드 환경 |
| 실제 컨트롤러를 연결한 HIL | 가상 센서·환경 입력을 물리 인터페이스로 주고, 실제 컨트롤러의 출력과 시간 경계를 확인 | 모형의 타당성, 치구 지연, 실제 센서·플랜트와 환경 조건 |
| 최종 실리콘과 시스템 | 전원, 물리 링크, 열·제조 편차와 실제 워크로드 | 표본의 대표성, 반복과 측정 오차, 지원 조건 전체의 범위 |

QEMU 시스템 에뮬레이션은 CPU, 메모리, 장치를 포함한 가상 머신 모델을 제공합니다. 지원되는 보드와 주변 장치는 대상별로 다릅니다. Renode는 가상 플랫폼 시험에서 로그와 주변 장치 상태를 이용한 자동 검사 방법을 문서화합니다. HIL(Hardware-in-the-Loop)은 실제 제어기에 시뮬레이션한 외부 시스템의 입출력을 연결합니다. 측정 범위는 실제로 연결한 하드웨어와 시뮬레이션한 범위에 따라 달라집니다. [QEMU 시스템 에뮬레이션 개요](https://www.qemu.org/docs/master/system/introduction.html) · [QEMU 테스트 구성](https://www.qemu.org/docs/master/devel/testing/main.html) · [Renode 공식 테스트 가이드](https://renode.readthedocs.io/en/latest/introduction/testing.html) · [NI HIL 구성과 신호 경로](https://www.ni.com/en/solutions/transportation/hardware-in-the-loop/hardware-in-the-loop--hil--test-system-architectures.html)

```mermaid
flowchart TD
  R["요구사항과 독립 기대값"] --> M["가상 모델의 상태와 출력"]
  R --> H["실장비의 상태와 출력"]
  M --> C["공통 관측점에서 첫 차이 대조"]
  H --> C
  C --> A["모델의 가정·소프트웨어·실제 경계 추적"]
```

## 장치가 준비되는 경계를 시험하는 예

가상의 장치 사양에 초기화 이후 준비 표시가 올라오면 요청을 받아야 하고, 그전에는 명시된 준비 오류를 반환해야 한다고 적습니다. 시스템 시험의 별도 목표는 리셋에서 첫 정상 응답까지 40 ms 이내입니다.

| 실행 | 관측 | 무엇을 추가로 확인할까요 |
| --- | --- | --- |
| 소프트웨어 상태 모델 | 준비 표시 전은 지정 오류, 표시 후는 성공 | 두 판정에 독립 기대값을 두고 경계 입력을 더합니다. |
| 가상 장치 | 성공과 오류가 명세와 일치하고, 모델상 준비에 10 ms | 그 시간은 모델 설정을 따릅니다. 실측 지연의 근거로 사용하지 않습니다. |
| 실장비 | 준비 38 ms, 그 뒤 첫 요청이 43 ms에 완료 | 기능 요구는 통과했지만 40 ms 목표는 3 ms 초과입니다. |
| 실장비 대조 | 클록이 다르게 구성된 환경에서 준비 22 ms, 완료 27 ms | 다른 차이가 없는지 확인하고 실제 클록·전원과 장치 초기화 상태를 함께 봅니다. |

같은 시험 ID에서 입력 바이트와 예상 오류를 동일하게 유지하면 어느 관측점에서 달라졌는지 비교할 수 있습니다. 가상 장치에서 항상 준비되는 모델만 있다면 준비 오류를 확인할 표본이 빠집니다. 필요한 상태가 문서화됐는지 확인하고, 해당 환경에서 관찰할 수 없는 조건은 미실행으로 남깁니다. [Linux 커널 자체 시험과 건너뛰기](https://docs.kernel.org/dev-tools/kselftest.html)

실험 기록에는 대상 및 모델의 버전, 기기나 치구의 리비전, 가상 시간 또는 실시간 사용 여부, 시험 데이터, 판정 기준, 직접 관찰한 결과를 적습니다. 가상 환경에서 미리 좁힌 실패를 하드웨어에서 재현하면, 모델이 일치하지 않은 조건과 물리 환경의 측정값을 함께 보관합니다.

## English summary

Unit tests, emulation, FPGA tests, HIL, and final-system tests cover different parts of a design. A worked readiness case keeps the same functional oracle and checks physical timing separately.
