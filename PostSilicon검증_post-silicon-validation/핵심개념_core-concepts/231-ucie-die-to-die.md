# 231. UCIe & Die-to-Die — chiplet 연결의 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UCIe(Universal Chiplet Interconnect Express)는 package 내부의 die-to-die 연결을 표준화하기 위한 규격 계열이다. physical connection, adapter, protocol mapping 및 package integration의 책임을 구분해야 한다.

## 2. 내부 구조와 동작

```text
Die A protocol/adapter → Die-to-die PHY/link → Package interconnect → Die B PHY/adapter → Protocol
```

- die-to-die interface는 board-level PCIe cable/connector와 다른 physical distance, routing 및 package 조건을 갖는다. 지원 link type, width, speed, mode는 version/profile에 따라 다르다.
- adapter 및 protocol mapping은 상위 transaction을 link에 전달하는 기능을 제공한다. 지원되는 PCIe/CXL 및 streaming mode와 실제 implementation을 확인한다.
- training, error detection/retry, lane repair, power management 및 interoperability 지원 범위는 규격과 제품 구현에 따라 달라진다. package thermal/power 특성도 중요하다.

## 3. 세 가지 이해 사례

1. die A와 B의 link training이 성공해도 상위 protocol의 ordering 또는 coherency requirement를 충족하는지는 별도다.
2. 특정 lane 오류가 반복되면 PHY, package path, clock, training 및 die variation을 분리한다.
3. die별 individual test가 PASS라도 package 조립 후 link 또는 power interaction에서 failure가 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

die/revision, protocol/profile, link width/rate, training/error state, package topology, power/thermal conditions 및 end-to-end transaction evidence를 구분한다.

## 5. 면접에서 설명하기

**질문:** UCIe는 PCIe slot과 동일한 interface인가?

**답:** 아니다. package 내부 chiplet die-to-die connectivity의 표준 계열이며 상위 protocol과 physical transport를 구분해야 한다.

## 6. 관련 개념과 참고 자료

[69-soc-chiplet](69-soc-chiplet.md) · [60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [197-cxl-memory](197-cxl-memory.md)

- <https://www.uciexpress.org/>

[전체 개념 목차](README.md)
