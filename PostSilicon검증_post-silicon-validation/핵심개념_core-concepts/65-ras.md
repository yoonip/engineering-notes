# 65. RAS — Reliability·Availability·Serviceability

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

신뢰성(Reliability), 가용성(Availability), 정비성(Serviceability)을 향상하기 위한 architecture, error handling 및 진단 체계다. 오류가 발생하지 않는 것, 서비스를 유지·복구하는 것, 원인을 진단하고 교체·수리하는 것은 다른 목표다.

## 2. 구조와 흐름

```text
Fault → Detect/report → Isolate/contain → Correct or recover → Restore service → Diagnose/maintain
```

- reliability는 특정 시간·조건 동안 요구 기능을 유지할 가능성과 관련되고 availability는 요구 서비스가 사용 가능한 상태의 비율과 관련된다. repairable system에서 단순 정상상태 모델은 A≈MTBF/(MTBF+MTTR)로 설명할 수 있다.
- ECC, parity, timeout, watchdog, error reporting, redundancy 및 isolation은 RAS에 기여하는 서로 다른 수단이다. 오류 검출만으로 availability를 보장하지 않는다.
- correctable/uncorrectable error, fatal/nonfatal error 및 containment 정책은 platform과 subsystem에 따라 다르다. firmware·hardware·OS의 reporting 경로를 연결한다.

## 3. 이해를 돕는 사례

1. 단순 모델에서 MTBF=1000 h, MTTR=1 h이면 availability는 약 99.90%다. 실제 시스템의 실패 분포·repair 가정·공통 원인은 별도 고려가 필요하다.
2. correctable ECC error가 누적되는 상황에서 서비스가 계속되더라도 health monitoring과 maintenance 판단이 필요할 수 있다.
3. fatal error 이후 빠른 reboot가 가능하더라도 손상된 데이터를 외부로 전달하지 않도록 containment와 integrity 확인이 필요하다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- error source, severity, affected component, error log, recovery action, downtime, data loss 및 repeat failure를 구분한다.
- 신뢰성 지표를 제한된 개발 시험만으로 과장하지 않는다. 통계적 주장은 충분한 관측량과 명시적 모델이 필요하다.

## 5. 스스로 설명하기

**질문:** ECC가 있으면 RAS가 완성되는가?

**답:** 아니다. ECC는 특정 데이터 오류의 검출·정정 수단이고 RAS는 reporting, containment, recovery, 진단 및 서비스 유지까지 포함한다.

## 6. 관련 개념과 참고 자료

[20-watchdog-timeout](20-watchdog-timeout.md) · [39-ecc-ras](39-ecc-ras.md) · [44-fault-injection](44-fault-injection.md) · [48-error-recovery](48-error-recovery.md)

- [Linux RAS documentation](https://docs.kernel.org/admin-guide/ras.html)
- [Linux EDAC](https://docs.kernel.org/driver-api/edac.html)

[전체 개념 목차](README.md)
