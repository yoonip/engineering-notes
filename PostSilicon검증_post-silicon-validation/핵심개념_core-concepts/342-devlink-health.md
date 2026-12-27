# 342. Devlink Health & Device Recovery — 드라이버의 상태 관측

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux devlink health reporter는 지원 network/device driver 등이 health event를 보고하고 diagnostic dump 및 recovery를 제공하도록 돕는 interface다. hardware error, firmware health, driver state 및 recovery를 연결할 수 있으나 지원 범위는 구현별이다.

## 2. 내부 구조와 동작

```text
Device/firmware/driver anomaly → Health reporter → Diagnostic evidence → Optional recover → Verify restored service
```

- reporter는 error event와 dump/diagnostic 정보를 정의할 수 있다. 어떤 condition이 보고되는지 해당 driver implementation 및 documentation을 확인한다.
- 자동 recovery와 manual recovery 지원 여부 및 policy는 reporter마다 다를 수 있다. recovery는 reset scope와 service impact를 고려해야 한다.
- health state가 정상으로 돌아와도 최초 error의 root cause가 해결된 것과는 다르다. raw dump와 failure history를 보존한다.

## 3. 세 가지 이해 사례

1. NIC firmware timeout 뒤 reporter가 dump를 수집하면 queue state와 firmware status를 함께 분석할 수 있다.
2. recovery 이후 packet transfer가 재개되어도 lost/duplicate data 및 outstanding request 처리 요구를 별도로 검증한다.
3. driver에 reporter가 없는 경우 일반 log와 device counter를 사용해야 할 수 있으며 이를 DUT FAIL로 간주하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

reporter/device identity, driver/firmware version, error event, dump capture time, recovery policy/action, reset scope, service/data integrity 및 recurrence를 기록한다.

## 5. 면접에서 설명하기

**질문:** health recovery count가 증가하는 것은 정상 동작의 증거인가?

**답:** 복구가 수행되었다는 evidence일 수 있지만 최초 error의 빈도와 서비스 영향은 별도로 분석해야 한다.

## 6. 관련 개념과 참고 자료

[48-error-recovery](48-error-recovery.md) · [65-ras](65-ras.md) · [174-first-failure](174-first-failure.md) · [199-ethernet-dma-napi](199-ethernet-dma-napi.md)

- <https://docs.kernel.org/networking/devlink/devlink-health.html>

[전체 개념 목차](README.md)
