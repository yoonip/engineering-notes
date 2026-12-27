# 261. TDR — 시간 영역 반사와 임피던스 불연속

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Time Domain Reflectometry는 전송 경로에 시간 변화가 있는 신호를 보내고 반사 응답을 관측해 impedance discontinuity와 위치에 대한 단서를 얻는 측정 방법이다. VNA 주파수 영역 정보와 상호 보완적이다.

## 2. 내부 구조와 동작

```text
Incident step/pulse → Transmission line → Discontinuity → Reflected wave → Time-domain analysis
```

- 단순한 reference impedance Z0에서 reflection coefficient Γ=(ZL−Z0)/(ZL+Z0)로 설명할 수 있다. 실제 분포 network와 여러 reflection에서는 해석이 더 복잡하다.
- 반사 발생 시점의 왕복 delay와 propagation velocity로 불연속 위치를 추정할 수 있다. dielectric, fixture, reference plane 및 velocity factor가 필요하다.
- TDR resolution은 input rise time, measurement bandwidth, noise, calibration 및 channel loss에 영향을 받는다. differential TDR에서는 mode conversion 및 differential impedance도 고려한다.

## 3. 세 가지 이해 사례

1. 가상의 propagation velocity 1.5×10^8 m/s에서 왕복 reflection delay 2 ns라면 거리 d≈vt/2=0.15 m다.
2. 50 Ω 기준에서 Γ=0.2인 단순 load의 ZL=Z0(1+Γ)/(1−Γ)=75 Ω이다.
3. connector 부근의 반사가 큰 경우 trace 전체가 규격 위반인지, fixture/reference plane에 의한 artifact인지 추가 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

reference impedance/plane, stimulus rise time, propagation velocity, fixture/de-embedding, reflection sign, time window 및 uncertainty를 명시한다.

## 5. 면접에서 설명하기

**질문:** TDR로 BER을 직접 측정할 수 있는가?

**답:** 아니다. TDR은 channel discontinuity 분석에 유용하고 BER은 정의된 data transmission 조건에서 별도로 평가한다.

## 6. 관련 개념과 참고 자료

[38-signal-integrity](38-signal-integrity.md) · [146-sparameters](146-sparameters.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [262-vna-calibration](262-vna-calibration.md)

- <https://www.tek.com/en>
- <https://www.keysight.com/us/en/products/network-analyzers.html>

[전체 개념 목차](README.md)
