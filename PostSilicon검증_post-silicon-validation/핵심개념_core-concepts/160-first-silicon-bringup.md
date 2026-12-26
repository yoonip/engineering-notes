# 160. First-Silicon Bring-up — 초기 동작 확인의 사고방식

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

first-silicon bring-up은 제작된 SoC와 초기 board에서 기본 전원·clock·reset·debug 접근·firmware 실행을 단계적으로 확인하여 처음으로 요구된 기능 경로를 작동시키는 작업이다. 단순 boot 성공 이상의 가설 분리가 필요하다.

## 2. 내부 구조와 동작

```text
Identify DUT/revision → Power/clock/reset readiness → Debug access / ID → Boot stage → Memory → First peripheral/transaction
```

- 실패 지점을 이전 정상 checkpoint와 최초 비정상 checkpoint 사이로 좁힌다. power fault, reset state, debug transport, BootROM, image, memory initialization 및 OS failure를 혼동하지 않는다.
- golden board/image/reference configuration 및 알려진 errata를 활용해 변수 하나씩 비교한다. board defect와 silicon defect, fixture 및 software 오류를 분리한다.
- 첫 통신 이후에도 negative case, repeat cold/warm boot, error recovery, workload 및 corner validation이 필요하다. 안전한 장비·전원 조건은 실제 사양에 따른다.

## 3. 세 가지 이해 사례

1. debug ID가 읽히지 않으면 CPU core failure를 단정하기 전에 probe transport, power domain, reset 및 access authorization을 고려한다.
2. BootROM 이후 FSBL이 멈추면 image header/entry와 SRAM/DDR 단계의 checkpoint를 분석한다.
3. 부팅 성공 후 PCIe만 실패하면 global boot와 해당 subsystem 초기화·clock/reset·link 설정을 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

DUT ID, board revision, firmware hashes, power/clock/reset 상태, earliest logs, checkpoint, known-good 비교 및 hypothesis를 연결한다. 이 문서는 물리 시험이 아니다.

## 5. 면접에서 설명하기

**질문:** 첫 Linux login에 성공하면 first-silicon validation이 끝나는가?

**답:** 아니다. 기본 bring-up의 중요한 checkpoint일 뿐 각 subsystem과 성능·마진·복구 요구는 별도 검증한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [17-clock-reset](17-clock-reset.md) · [43-debug-jtag](43-debug-jtag.md) · [174-first-failure](174-first-failure.md)

- <https://developer.arm.com/documentation>
- <https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM>

[전체 개념 목차](README.md)
