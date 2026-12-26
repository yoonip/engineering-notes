# 166. Reliability & Qualification — HTOL·온도 사이클·가속 시험

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

reliability qualification은 정의된 제품의 사용 조건과 신뢰성 목표에 대한 평가 프로그램이다. HTOL, temperature cycling, humidity stress 등은 특정 failure mechanism을 자극하기 위한 대표적 시험 종류이며 조건·규격은 제품별로 다르다.

## 2. 내부 구조와 동작

```text
Qualification plan → Samples + defined stress → Monitor/failure criteria → Failure analysis → Qualification decision
```

- HTOL(High Temperature Operating Life)은 정의된 고온 및 동작 stress 조건에서 수명 관련 신뢰성을 평가하는 시험 범주다. temperature cycling은 열팽창 차이와 반복 변화에 관련된 mechanism을 자극할 수 있다.
- accelerated testing은 가속 모델과 실제 사용 조건의 관계를 전제로 한다. 모든 failure mechanism이 동일 가속 법칙을 따른다고 가정하지 않는다.
- qualification, production screening, system functional validation 및 field reliability는 각각 목적과 sample/기간/판정 기준이 다르다.

## 3. 세 가지 이해 사례

1. 가상 stress test의 1000 h 무고장 결과를 acceleration factor 없이 제품 사용 1000 h 이상의 어떤 수명 보장으로 환산할 수 없다.
2. 온도 사이클 뒤 간헐 연결 문제가 발생하면 package/interconnect mechanism과 fixture 영향을 구분한다.
3. production screening에서 발견한 초기 defect 비율과 장기 field failure rate는 다른 통계다.

## 4. 실무에서 보는 증거와 오류 판단

qualification standard/plan, sample lot, stress conditions, readout schedule, failure criteria, censoring, failure analysis 및 acceleration assumptions를 기록한다.

## 5. 면접에서 설명하기

**질문:** HTOL PASS면 제품이 절대로 노화 고장을 내지 않는가?

**답:** 아니다. 정해진 sample·조건·기간 및 failure mechanism에 대한 평가 결과다.

## 6. 관련 개념과 참고 자료

[41-pvt](41-pvt.md) · [65-ras](65-ras.md) · [163-statistical-sampling](163-statistical-sampling.md) · [167-aging-mechanisms](167-aging-mechanisms.md)

- <https://www.jedec.org/standards-documents>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
