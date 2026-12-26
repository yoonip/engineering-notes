# 116. DDR PHY Training — DQS·샘플링·레벨링

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DDR PHY는 controller command/data를 실제 고속 memory interface의 신호로 변환한다. training은 signal delay, strobe timing, voltage threshold 등 지원 설정을 조정하여 유효한 sampling window를 확보하는 과정이다.

## 2. 내부 구조와 동작

```text
Controller initialization → DRAM mode setup → PHY training/search → Select margins → Normal traffic
```

- DQS는 DDR 데이터와 관련된 source-synchronous strobe다. DQ와 DQS의 상대 timing, read/write direction 및 lane별 지연이 중요하다.
- write leveling, read gate training, read/write deskew 및 Vref training 등의 지원 여부와 절차는 DDR 세대와 PHY에 따라 다르다.
- training PASS는 training algorithm이 기준을 만족하는 설정을 찾았다는 뜻이다. 실제 데이터 패턴, PVT, frequency switch 및 long-term behavior는 별도 검증이 필요하다.

## 3. 세 가지 이해 사례

1. 한 byte lane만 training window가 작다면 lane별 routing, DQS alignment, signal integrity 또는 설정 차이를 살핀다.
2. 온도가 올라간 뒤 데이터 오류가 발생하면 초기 training 시점의 margin과 현재 조건, retraining 지원을 확인한다.
3. training register가 성공 상태여도 이후 특정 read/write workload에서 오류가 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

training stage, per-lane tap/window, frequency, Vref, temperature, memory part configuration 및 error pattern을 구분한다.

## 5. 면접에서 설명하기

**질문:** DDR training과 DRAM memory pattern test는 동일한가?

**답:** 아니다. training은 interface timing/설정을 맞추는 절차이고 pattern test는 선택된 메모리 접근의 데이터 정확성을 확인한다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [38-signal-integrity](38-signal-integrity.md) · [40-shmoo](40-shmoo.md) · [41-pvt](41-pvt.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
