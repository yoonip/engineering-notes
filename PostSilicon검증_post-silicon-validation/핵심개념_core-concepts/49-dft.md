# 49. DFT — Scan·MBIST·LBIST

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Design for Testability는 제조된 회로의 내부 상태를 관측·제어해 제조 결함을 효율적으로 검출할 수 있도록 설계 단계에서 test 구조를 추가하는 분야다. post-silicon 기능 검증과 겹치는 부분이 있지만 목표가 다르다.

## 2. 구조와 흐름

```text
Test controller/pattern → Scan chains or BIST → Capture response → Signature/compare → Fault coverage
```

- scan chain은 test mode에서 scan flip-flop 등을 shift register처럼 연결해 내부 상태의 제어·관측성을 높인다. shift와 capture의 clock 조건을 구분한다.
- ATPG(Automatic Test Pattern Generation)는 stuck-at, transition 등의 fault model을 대상으로 검출 pattern을 생성한다. fault coverage는 해당 model과 대상 logic의 범위를 반영한다.
- MBIST는 embedded memory의 fault 검출을 위해 memory access sequence를 수행하는 자체 시험 구조다. LBIST는 logic의 pattern 생성·response compaction 등을 이용할 수 있다. repair 지원은 제품에 따라 별개다.

## 3. 이해를 돕는 사례

1. 가상의 stuck-at-0 fault는 정상적으로 1이 전달되어야 할 node가 0에 고정되는 fault model이다. 실제 모든 물리 결함의 모델은 아니다.
2. MBIST의 March 계열 pattern은 주소 방향과 read/write sequence를 이용해 memory cell·coupling 등의 특정 fault를 자극한다.
3. scan pattern PASS라도 boot, protocol interaction, real workload 등의 system-level behavior는 별도 검증 대상이다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- fault model, scan coverage, memory instance, test mode, pattern set, test clock 및 fail signature를 구별한다.
- 실제 scan/MBIST 실행에는 설계·test access 권한과 관련 IP·장비가 필요하다. 공개 개념 설명은 산업용 시험 수행 결과가 아니다.

## 5. 스스로 설명하기

**질문:** DFT와 post-silicon validation의 차이는?

**답:** DFT는 특히 제조 결함 검출을 위한 test 구조와 접근성에 초점을 두고 validation은 제작된 칩의 기능·성능·상호작용·corner 요구를 폭넓게 검증한다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [39-ecc-ras](39-ecc-ras.md) · [50-ate-slt](50-ate-slt.md) · [66-osat-yield](66-osat-yield.md)

- [IEEE Standards Association](https://standards.ieee.org/)
- [Siemens Tessent](https://eda.sw.siemens.com/en-US/ic/tessent/)

[전체 개념 목차](README.md)
