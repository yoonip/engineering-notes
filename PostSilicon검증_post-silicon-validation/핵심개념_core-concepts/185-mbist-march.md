# 185. MBIST & March Tests — 임베디드 메모리 제조 시험

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Memory Built-In Self-Test는 chip 내부 memory에 test pattern과 read/write sequence를 적용하고 예상값과 비교하는 DFT mechanism이다. March 알고리즘은 address order와 operation을 체계적으로 구성하여 특정 memory fault를 검출한다.

## 2. 내부 구조와 동작

```text
MBIST controller → Address/data sequence → Memory array → Compare/signature → Fail address/status / repair if supported
```

- March element는 주소 진행 방향과 read/write 동작의 순서로 표현한다. March C-의 일반적 표기는 {⇕(w0); ⇑(r0,w1); ⇑(r1,w0); ⇓(r0,w1); ⇓(r1,w0); ⇕(r0)}다.
- stuck-at, transition, coupling, address decoder 등의 fault model과 검출 범위는 algorithm 및 memory 구조에 따라 다르다. 모든 retention/analog defect를 보장하지 않는다.
- BIRA/BISR 또는 redundancy repair는 지원되는 설계에서 fail memory location을 대체하도록 돕는 별도 기능이다. destructive test와 보존 요구를 구분한다.

## 3. 세 가지 이해 사례

1. March C-의 위 연산은 단순 모델에서 address당 10 operation이다. 실제 MBIST execution cycle은 controller 구조와 overhead에 따라 다르다.
2. address 0에 write하면 address 1의 data도 바뀌는 coupling/alias 문제는 적절한 pattern과 순서가 필요하다.
3. MBIST fail address가 기록되어도 전체 SoC의 CPU cache/DMA path가 실패했다는 뜻은 아니다.

## 4. 실무에서 보는 증거와 오류 판단

memory instance, algorithm/pattern revision, clock/mode, fail address/data, repair configuration 및 coverage를 명시한다. 실제 memory에 파괴적 시험을 하지 않는다.

## 5. 면접에서 설명하기

**질문:** 일반 Linux 메모리 stress와 MBIST는 같은 시험인가?

**답:** 아니다. MBIST는 내부 memory의 test access와 fault model에 초점을 두고 software stress는 시스템 access 경로의 관측 결과다.

## 6. 관련 개념과 참고 자료

[49-dft](49-dft.md) · [114-memory-test-algorithms](114-memory-test-algorithms.md) · [119-secded](119-secded.md) · [184-scan-atpg](184-scan-atpg.md)

- <https://eda.sw.siemens.com/en-US/ic/tessent/>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
