# AI Glasses, Muse Charm: 배터리와 임베디드 시스템 검증
2026-12-29 | 공개 자료 기반 독립 분석.

## 1. 실제로 확인된 발표
- 2026-06-23 Meta engineering [W1]: 좁은 안경 다리에 맞는 steel-can cell, 약 7mm 폭 수준의 설계와 적층 전극을 설명했다.
- 2026-09 Connect [W2]: AI glasses와 Muse 통합 방향 및 차세대 VR glasses 발표.
- 2026-12-03 [W3]: Muse Charm 휴대형 AI 기기 공개/한정 판매. 2-inch OLED, 5G/Wi-Fi/Bluetooth, 전면 5MP·후면 9MP 카메라, 지문 센서, 최대 24시간 사용 시간(조건부 제조사 주장).
- 2026-12-09 [W4]: AI glasses software power metrics, custom power monitor, 여러 기기의 Perfetto trace를 시간상 연계하는 방식 및 robot QA를 다룬 Meta Tech Podcast의 소개 글. 전체 음성 녹취나 장비 사양을 직접 검증한 것이 아니다.

## 2. 제품 설계: 에너지 예산이 곧 기능 예산

```mermaid
flowchart LR
  B[Battery / protection] --> P[PMIC and rails]
  P --> S[SoC / memory]
  P --> C[Camera / ISP]
  P --> R[Wireless]
  P --> D[Display or audio]
  S <--> C
  S <--> R
  S --> D
  S --> T[Timestamped trace]
  P --> E[External power monitor]
  E --> F[Time-correlated analysis]
  T --> F
```

개념 구성도이며 실제 제품 회로도나 특정 PMIC/SoC part number는 아니다. 착용형 기기는 부피·무게·피부 접촉 온도·사용시간·피크 전력이라는 상충 목표가 있다. camera capture, ISP, AI accelerator, codec, Wi-Fi/5G 송신이 동시에 켜지면 average power보다 transient rail droop가 문제다. battery cell impedance 및 regulator response, board power distribution, power sequencing, thermal enclosure를 함께 검증해야 한다.

### 가상 에너지 계산
300 mAh, 3.8V battery → 1.14 Wh nominal. 유효 에너지 80%라면 0.912 Wh. 24h를 달성하기 위한 평균 부하 38 mW. 실제 Charm/Glasses 배터리 용량이 아니라 가정이다.
Idle 20mW × 90%, camera 300mW × 5%, AI+radio 500mW × 5%라면 평균 58mW, 예상 runtime 15.72h. 실제 상태는 겹칠 수 있고 전원 효율·battery aging/온도·cell cutoff까지 고려해야 한다.

V_load ≈ V_oc−I R_internal. 가상의 3.6V, 0.8A, 0.25Ω이면 3.4V. 여기에 PCB/connector/PMIC transient 및 cutoff가 더해진다. 해당 셀 실측값이 아니다. steel-can 자체가 안전을 자동 보장하지 않는다. 셀 개조나 과충전은 실습 대상에서 제외하고 제조사 승인 조건 내에서 시험한다.

## 3. Power regression localization
정의: E=∫V(t)I(t)dt. power monitor는 기기 전체 또는 지정 rail에서 충분한 대역폭과 샘플링을 사용한다. software trace에는 scheduler, frequency, radio state, camera/ISP event, job id, suspend/resume 등이 들어갈 수 있다. 모든 timestamp는 공통 기준과 drift correction이 필요하다. 단순 샘플 평균을 쓰면 nonuniform interval과 peak를 놓친다.

예시 trace(가상): idle 40mW 10s, capture 450mW 2s, upload 900mW 1s, cleanup 100mW 2s → total 2.4J, duration 15s, average 160mW. 기능 단독 및 동시 사용, battery state별 반복, randomized order, ambient temperature 고정으로 비교한다.

|실패|가설|필요한 근거|
|---|---|---|
|camera 시작 시 재부팅|brownout/PMIC limit|전원 rail과 reset GPIO의 동기 capture|
|OTA 후 idle drain|wakelock/periodic radio activity|sleep residency, wakeup count, power trace|
|음성 지연|radio RTT/codec/inference|단계별 latency timestamps|
|고온 throttling|thermal control|junction/case temp, clocks, QoS|
|BT reconnect 실패|state machine/firmware|state transitions, reconnect duration|
|charge 중 이상|열·충전 정책|승인 charger에서 current/temp 로그|

## 4. Wearable HIL qualification
Hardware-in-the-loop(HIL)는 실제 device와 반복 가능한 외부 자극을 결합한다. robot arm은 화면 터치, 버튼, 자세를 동일하게 반복할 수 있다. 정해진 자극에도 무선·클라우드 결과는 변동하므로 local mock과 실제 서비스 비교 시험을 구분한다. rig는 calibrated power monitor, timestamp trigger, shielded RF test environment(승인 조건), camera chart, acoustic fixture, controlled temperature를 갖춘다. 결함 분류: HW electrical, FW scheduling, OS power policy, cloud/network, mechanical. 예산: startup time, energy/task, latency p95, false wake rate, sleep residency, thermal comfort. 제조사 허용 안전 조건 외 셀 시험은 전문 시설에서만 진행.

## 5. Privacy by design (평가 제안)
카메라·마이크·biometrics의 activation indicator와 실제 capture state의 정합성을 권한이 있는 테스트 기기에서 확인한다. 화면/오디오/센서 로그의 개인정보는 synthetic input으로 대체한다. 데이터 최소화, local vs remote processing, user consent, reset/deletion semantics는 firmware뿐 아니라 backend policy까지 연결된다. 제품의 실제 biometric storage/crypto implementation은 공개 자료로 확정하지 않는다.

## 6. 실습: STM32에서 전력 검증 원리
자신의 STM32 보드에서 baseline idle, periodic UART, timer interrupt, DMA copy, sleep 상태를 비교하는 안전한 실험을 설계할 수 있다. SWD/JTAG 디버거가 deep sleep을 방해할 수 있고 USB/ST-LINK 전력까지 측정하면 target MCU 단독 전력과 다르다. 측정 지점과 firmware version을 명시하고, external monitor가 없다면 실제 mW 대신 event timing/active residency만 보고한다. 실험은 이 repository에서 아직 실시하지 않았다.

## 7. Sources
[W1] https://engineering.fb.com/2026/06/23/production-engineering/how-meta-built-ultra-narrow-batteries-for-ai-glasses-meta-tech-podcast/
[W2] https://about.fb.com/news/2026/09/the-biggest-news-from-connect-2026
[W3] https://about.fb.com/news/2026/12/meet-muse-charm-the-on-the-go-device-made-just-for-your-muse
[W4] https://engineering.fb.com/2026/12/09/production-engineering/battery-life-engineering-for-ai-glasses/
