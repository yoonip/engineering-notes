# 16. SerDes — 고속 직렬 송수신

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Serializer/Deserializer는 여러 병렬 비트를 고속 직렬 신호로 바꾸고 수신 측에서 다시 병렬 데이터로 복원한다. 채널 손실·jitter·noise·clock recovery가 링크 오류에 직접 영향을 준다.

## 2. 구조와 흐름

```text
TX data → Serializer/PLL → Channel → RX equalization/CDR → Deserializer → Error checker
```

- NRZ는 두 레벨로 symbol당 1 bit, PAM4는 네 레벨로 이상적으로 symbol당 2 bit를 전달한다. symbol rate와 bit rate, protocol coding/FEC overhead를 구분한다.
- TX pre-emphasis/de-emphasis, RX CTLE/DFE 등의 equalization은 채널의 주파수 의존 손실과 ISI를 줄인다. 설정이 과도하거나 부적합하면 오히려 성능을 해칠 수 있다.
- PRBS는 정해진 의사 난수 패턴을 송신하고 수신 결과를 비교하는 방식이다. eye diagram은 시간·전압 여유를 표현하고 BER은 관측 bit 수 대비 오류 bit 수다. lock 상태와 payload 정확성은 별개다.

## 3. 이해를 돕는 사례

1. 6.25 Gbit/s에서 600초 동안 유효한 관측을 했고 오류가 0개라면 N=3.75×10^12 bits다. 독립·정상 오류율의 Poisson 근사에서 95% 단측 상한은 약 3/N=8×10^-13이며 BER=0을 증명한 것이 아니다.
2. 같은 line rate에서 lane 0만 오류가 많다면 공통 clock 문제와 lane별 channel/equalization/connector 문제를 분리해 본다.
3. eye가 넓어져도 FEC 적용 여부와 측정 조건이 다르면 이전 BER과 직접 비교하기 어렵다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- line rate, coding, PRBS polynomial, lock, 오류 카운터 reset/wrap, 실제 유효 관측 시간 및 측정 경로를 명확히 한다.
- 내부 loopback PASS와 실제 외부 채널 PASS를 동일하게 기록하지 않는다.

## 5. 스스로 설명하기

**질문:** 10분 동안 bit error가 0이면 완벽한 링크인가?

**답:** 아니다. 제한된 조건과 관측량에서 오류가 없었다는 의미이며 통계적 상한과 시험 범위를 함께 설명한다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [38-signal-integrity](38-signal-integrity.md) · [40-shmoo](40-shmoo.md) · [42-characterization](42-characterization.md)

- [AMD transceiver documentation](https://docs.amd.com/)
- [IEEE 802.3 Ethernet](https://www.ieee802.org/3/)

[전체 개념 목차](README.md)
