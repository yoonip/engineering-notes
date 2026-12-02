# FPGA 회로와 검증 단계 | FPGA Development and Verification

[하드웨어 실무 목차](README.md) · [디지털 회로와 칩 설계](../기초와실무_core/06-디지털회로와칩설계_digital-and-chip-design.md) · [클록 경계와 리셋 순서](../심화검증_advanced/35-클록경계와리셋순서검증_cdc-rdc-validation.md)

FPGA 프로젝트에서는 RTL이 시뮬레이션에서 맞는지, 합성·배치·배선 이후 제약을 만족하는지, 실제 보드에서 같은 신호가 확인되는지를 다른 도구에서 판단합니다. 장애가 보고되면 RTL 소스만큼 어떤 핀·클록·비트스트림을 썼는지가 중요합니다.

| 단계 | 산출물 | 확인할 질문 |
| --- | --- | --- |
| RTL 작성과 기능 모사 | RTL, 테스트벤치, 파형 | 기대한 값과 상태 전이가 실제 코드에서 일어났는가 |
| 합성과 구현 | 넷리스트, 클록·핀 제약, 타이밍·CDC 보고서 | 올바른 클록·리셋·입출력 경로에 제약을 걸었는가 |
| 보드 디버그 | 비트스트림과 해시, 핀·보드 리비전, 트레이스 | 어떤 신호를 어떤 클록으로 캡처했는가 |
| 통합 | 펌웨어 헤더, 호스트 버전, 입력·기대값·관측값 | 하드웨어와 소프트웨어가 같은 인터페이스 판본을 사용하는가 |

```mermaid
flowchart LR
  D["인터페이스와 판정 규칙"] --> V["RTL 시뮬레이션"]
  V --> S["합성·배치배선과 타이밍"]
  S --> B["승인된 보드 조건에서 확인"]
  B --> O["문제가 시작된 시점과 원시 증거"]
```

보드에 로직 분석 기능을 넣는다면 디버그 클록과 관측 신호의 관계를 확인합니다. 예를 들어 AMD ILA는 트리거를 정하고 내부 신호를 기록하는 도구입니다. 샘플링 클록이 맞아야 파형의 같은 에지를 비교할 수 있습니다. 디버그 코어를 추가하면 구현 조건도 달라질 수 있어 구현 보고서와 캡처의 비트스트림 ID를 연결합니다. [AMD Vivado UG908, ILA](https://docs.amd.com/r/2025.1-English/ug908-vivado-programming-debugging/ILA) · [ILA와 타이밍 고려 사항](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/ILA-Core-and-Timing-Considerations?contentId=~zHh17FdKQzbqdNVfX3MZA)

## 실습 · 멈춘 수신기에 보내던 값 보존하기

한 클록에서 송신은 `valid`, 수신 가능 상태는 `ready`로 나타냅니다. 두 값이 모두 1인 상승 에지에 데이터 한 개가 이동합니다. 수신기가 아직 받을 수 없다면, 송신 중인 값은 데이터가 수락될 때까지 그대로 있어야 합니다. 이 실습은 해당 원리를 보여주는 8비트 버퍼이며 한 클록에서만 동작합니다. 실제 AXI 인터페이스의 전체 요구사항은 별도로 확인합니다. [Arm AMBA AXI 소개, 핸드셰이크](https://documentation-service.arm.com/static/66fd59a21669c0388dca99b7#page=20)

| 관측 단계 | 입력 송신 | 다음 블록의 준비 | 기대 |
| --- | --- | --- | --- |
| 1 | A1 | 아니요 | 빈 버퍼에 A1이 들어옵니다. |
| 2~3 | B2 | 아니요 | B2를 바로 받지 않고 A1을 유지합니다. |
| 4 | B2 | 예 | 한 상승 에지에서 A1을 보내고 B2를 받습니다. |
| 5~6 | 없음 | 조건 변경 | B2를 보내고 빈 상태로 돌아갑니다. |
| 7~8 | C3 이후 리셋 | 아니요 → 예 | 이 실습의 리셋 규칙에 따라 C3를 버립니다. |

[버퍼 SystemVerilog](../실습_examples/fpga-buffer/sample_buffer.sv)와 [테스트벤치](../실습_examples/fpga-buffer/sample_buffer_tb.sv)는 위 계약을 보여 주기 위해 작성한 예제입니다. 카테고리 디렉터리에서 Icarus Verilog로 실행합니다. 테스트벤치는 하강 에지에 입력을 바꾸고, 다음 상승 에지 전의 유효·준비·데이터를 확인합니다.

```sh
iverilog -g2012 -s sample_buffer_tb -o sample_buffer.vvp 실습_examples/fpga-buffer/sample_buffer.sv 실습_examples/fpga-buffer/sample_buffer_tb.sv  # 두 소스로 시뮬레이션을 빌드합니다.
vvp sample_buffer.vvp  # 정체·동시 입출력·리셋을 실행합니다.
```

Icarus Verilog 13.0에서 원본은 `PASS 8 FPGA buffer checks`를 출력했습니다. 별도 사본에서 `else if (in_ready)`를 `else`로 바꾸자 정체 중에 새 입력을 덮어썼고, 테스트벤치가 3단계에서 `FAIL step=3 data`로 멈췄습니다. 실제 칩의 타이밍, 배선, CDC, 장시간 스트레스 조건은 각각의 시험에서 확인합니다. [Icarus Verilog 실행 문서](https://steveicarus.github.io/iverilog/usage/getting_started.html)

## English summary

Follow an FPGA block from RTL simulation to implementation and board observation. The included SystemVerilog buffer and testbench check a stalled receiver, simultaneous input and output, and reset behavior.
