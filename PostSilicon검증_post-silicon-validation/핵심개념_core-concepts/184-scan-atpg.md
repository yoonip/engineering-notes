# 184. Scan & ATPG — 제조 결함 패턴 생성과 검출률

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

scan은 내부 sequential state의 controllability와 observability를 높이는 DFT 구조이고 ATPG는 해당 test 구조와 fault model을 이용해 결함을 검출할 pattern을 생성한다. 제조 test의 coverage는 functional validation coverage와 다르다.

## 2. 내부 구조와 동작

```text
Scan chain / test mode → Shift input → Capture functional response → Shift output / compare → Fault coverage
```

- stuck-at, transition 등의 fault model은 서로 다른 결함 추상화를 사용한다. pattern 수, untestable fault 및 compression 등의 조건이 coverage를 결정한다.
- scan shift와 capture의 clock, enable 및 reset/power 조건이 다를 수 있다. capture에서 at-speed 조건을 사용하는 시험의 의미를 구분한다.
- signature/compaction과 diagnosis는 failure localization에 도움을 줄 수 있지만 alias 가능성 및 test access 범위가 존재한다.

## 3. 세 가지 이해 사례

1. 가상 fault list 1000개 중 950개를 검출한 경우 raw detected/total 비율은 95%다. 공식 coverage의 untestable 처리 방식은 별도로 명시한다.
2. scan path가 끊어지면 이후 pattern response가 광범위하게 잘못될 수 있어 scan integrity와 logic fault를 구분한다.
3. stuck-at test PASS라도 at-speed timing-related defect가 남을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

fault model, total/detected/untestable 분류, scan topology, pattern revision, test clocks, compression/diagnosis 및 physical evidence를 확인한다.

## 5. 면접에서 설명하기

**질문:** ATPG coverage 99%는 모든 system function의 99%를 검증했다는 뜻인가?

**답:** 아니다. 정의된 fault model과 대상 logic의 coverage다.

## 6. 관련 개념과 참고 자료

[49-dft](49-dft.md) · [50-ate-slt](50-ate-slt.md) · [170-coverage](170-coverage.md) · [175-fault-models](175-fault-models.md)

- <https://eda.sw.siemens.com/en-US/ic/tessent/>
- <https://standards.ieee.org/>

[전체 개념 목차](README.md)
