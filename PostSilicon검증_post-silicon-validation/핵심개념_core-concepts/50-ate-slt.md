# 50. ATE & SLT — 자동 시험 장비와 시스템 수준 시험

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

ATE(Automatic Test Equipment)는 DUT에 정의된 electrical stimulus를 제공하고 응답을 측정·판정하는 장비·환경이다. SLT(System-Level Test)는 제품을 시스템과 유사한 동작 환경에서 실행해 기능·상호작용을 확인한다.

## 2. 구조와 흐름

```text
Manufactured DUT → Electrical/structural tests on ATE → Functional/system workload on SLT (flow varies) → Result/bin
```

- ATE는 digital pattern, parametric measurement, timing, voltage 및 pin별 resource 등을 사용할 수 있다. 실제 구성은 device와 test program에 따라 달라진다.
- wafer sort와 packaged final test는 각각 공정 단계와 DUT 접촉 방식·환경 등이 다르다. handler, prober, load board, socket 및 multisite test 개념이 연결된다.
- SLT는 boot, software workload, interface 및 복합 system behavior를 확인하는 데 활용될 수 있다. ATE와 SLT는 coverage와 test time·cost에서 상호 보완적이다.

## 3. 이해를 돕는 사례

1. ATE scan test를 통과한 DUT가 system-level boot에서만 실패한다면 구조 시험 coverage와 시스템 초기화 상호작용을 구분한다.
2. 동일 DUT에서 특정 socket에서만 fail이 증가한다면 device defect와 contact/fixture 문제를 분리한다.
3. ATE fail과 SLT fail의 일치율을 평가할 때 sample pairing, 조건, failure bin 및 false reject/escape 정의가 필요하다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- test program revision, lot/DUT ID, fixture, test temperature, limits, bin code, retest policy 및 correlation을 기록한다.
- 일반 개발 보드에서 수행하는 기능 시험을 생산 ATE 또는 산업용 SLT 시험이라고 주장하지 않는다.

## 5. 스스로 설명하기

**질문:** ATE와 SLT 중 하나만 있으면 모든 칩 결함을 찾을 수 있는가?

**답:** 아니다. 서로 다른 test access와 workload를 사용하며 요구 coverage, 비용 및 품질 목표에 맞는 결합이 필요하다.

## 6. 관련 개념과 참고 자료

[41-pvt](41-pvt.md) · [42-characterization](42-characterization.md) · [49-dft](49-dft.md) · [66-osat-yield](66-osat-yield.md)

- [Advantest](https://www.advantest.com/)
- [Teradyne semiconductor test](https://www.teradyne.com/semiconductor-test/)
- [JEDEC standards](https://www.jedec.org/standards-documents)

[전체 개념 목차](README.md)
