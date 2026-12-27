# 382. NVMe SMART & Health Log — 온도·수명·오류 기록

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NVMe controller가 제공하는 SMART/health 및 error-related log는 storage의 상태와 운영 이력을 관찰하는 interface다. 실제 지원 field, 단위, threshold 및 counter semantics를 규격과 제품 자료에서 확인한다.

## 2. 내부 구조와 동작

```text
Device internal counters/sensors → NVMe log page → Host interpretation → Trend/health assessment
```

- health log는 temperature, available spare, percentage used, media/data integrity error 등 지원 항목을 제공할 수 있다. percentage used는 단순 현재 용량 사용률이 아니다.
- data units read/written은 규격이 정한 단위 및 rounding 규칙이 있다. raw count를 byte 또는 GiB로 그대로 해석하지 않는다.
- unsafe shutdown count, error log, critical warning 및 controller reset history는 서로 다른 event를 표현한다. health log만으로 원인을 확정하지 않는다.

## 3. 세 가지 이해 사례

1. percentage used가 10이라면 사용자의 SSD 공간이 10% 찼다는 뜻이 아니다.
2. media error counter가 증가할 때 workload, temperature, firmware 및 actual I/O result를 함께 분석한다.
3. health warning이 없더라도 application-level silent corruption이나 latency regression을 배제할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

log page revision, field/units, counter epoch, sample timestamps, device identity, temperature/workload, error records 및 payload integrity를 비교한다.

## 5. 면접에서 설명하기

**질문:** SMART가 정상이라면 storage의 모든 데이터가 안전한가?

**답:** 아니다. 건강 상태 지표는 보조 evidence이며 end-to-end integrity와 backup 요구는 별개다.

## 6. 관련 개념과 참고 자료

[57-nvme](57-nvme.md) · [200-storage-persistence](200-storage-persistence.md) · [237-flash-ftl-wear](237-flash-ftl-wear.md) · [286-performance-counters-wrap](286-performance-counters-wrap.md)

- <https://nvmexpress.org/specifications/>

[전체 개념 목차](README.md)
