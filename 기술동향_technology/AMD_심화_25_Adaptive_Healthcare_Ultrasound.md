# AMD 기술 혁신 25 — 휴대형 초음파와 의료 AI: Adaptive SoC가 병원 밖으로 영상 진단을 확장하는 방식
> 조사일 2026-12-29. AMD와 협력 기업의 공개 기술 자료에 기초한 독립적인 공학 해설. 의료 조언이나 임상 성능 보증이 아니다. 특정 의료기기의 허가, 정확도 및 적응증은 해당 제품과 규제기관 자료로 판단한다.

## 1. 기술 혁신의 핵심은 더 작은 장비로 더 많은 의료 정보를 얻는 것
초음파 장비는 신체 안에서 반사되는 음파를 전기 신호로 받아 구조와 움직임을 영상화한다. 과거의 대형 카트형 장비는 많은 수신 채널, 신호 처리 자원, 화면 및 전원 장치를 갖추기 위해 공간과 냉각을 필요로 했다. Adaptive SoC는 센서 인터페이스와 병렬 디지털 신호 처리, CPU의 운영체제 및 제어 기능을 소형 시스템에 통합하는 방향을 제공한다.
AMD의 의료 영상 페이지 [1]는 Zynq UltraScale+와 Versal 계열, JESD204B 기반 analog front-end 연결 및 beamforming을 소개한다. Clarius의 휴대형 초음파는 Xilinx Zynq 기반 기술을 활용한 기존 상용화 사례로 소개된다.[2,3] 이것을 2026년에 처음 출시된 장비로 표현하지 않는다. 최근의 새 기술 방향은 2026년 7월 발표된 Ryzen AI Embedded X100의 CPU·GPU·NPU와 통합 메모리를 포함한 의료 영상용 이종 연산이다.[4,5] X100의 사례가 Clarius 제품에 직접 탑재되었다는 확인은 없다.

## 2. 초음파 영상은 카메라 사진과 어떻게 다른가
전기적 excitation에 의해 압전 transducer에서 음파가 발생하고 조직 내부의 경계 및 불균일한 부분에서 일부가 반사된다. 수신된 echo의 도착 시간과 진폭을 바탕으로 영상 정보를 구성한다. 단순 pulse-echo 거리 모델은 d=c×t/2이다. c는 가정한 음속, t는 왕복 시간이다. 예를 들어 연조직의 근사 음속 1540 m/s와 왕복 100 μs를 가정하면 깊이는 약 7.7 cm이다. 실제 조직별 음속, 굴절, 감쇠 및 산란은 더 복잡하다. 이는 교육적 물리 설명이며 실제 의료기기의 거리·안전 설정을 안내하지 않는다.

높은 주파수는 짧은 파장과 세부 구조의 분해능에 유리할 수 있지만 일반적으로 감쇠가 커져 깊은 조직을 관측하는 데 불리할 수 있다. 영상의 spatial resolution, penetration, frame rate 및 signal-to-noise ratio는 동시에 최대로 만들기 어렵다. Transducer 종류, aperture, pulse 형태, 조직의 특성, 수신 chain 및 신호 처리 알고리즘을 종합해야 한다.

~~~mermaid
flowchart LR
 P["Ultrasound transducer"] --> A["Analog front end: receive / convert"]
 A --> S["Digital signal processing / beamforming"]
 S --> I["Image formation / processing"]
 I --> V["Display or authorized wireless transfer"]
 I --> N["Optional AI-assisted interpretation"]
 C["CPU: workflow and controls"] --> S
 C --> V
~~~

논리적 영상 처리 개념도다. 특정 의료기기의 회로 및 음향 출력 제어 설계가 아니다.

## 3. Beamforming이 핵심 계산인 이유
배열 transducer의 여러 소자는 동일한 위치에서 반사된 echo를 서로 다른 시점과 phase로 수신할 수 있다. Delay-and-sum beamforming의 원리는 특정 관측 위치에 대응하는 신호를 시간적으로 정렬하고 적절한 가중치를 적용해 결합하는 것이다. 정렬이 맞는 신호가 더해지면 관심 위치의 신호가 강조될 수 있다. 실제 beamformer는 interpolation, apodization, dynamic focusing, channel calibration 등 다양한 처리를 결합한다.
수신 element 수와 sample rate가 늘어나면 전체 데이터를 처리하는 데 필요한 연산과 memory bandwidth가 크게 증가한다. 가상의 64 channels × 20 MSamples/s × 16-bit라면 raw 수신 데이터는 초당 2.56 GB에 이른다. 이것은 특정 제품의 설정이나 실제 의료 획득 조건이 아니라 병렬 신호 처리의 비용을 설명하는 산술이다. 데이터를 모두 CPU 메모리에 옮긴 후 처리하면 복사 및 memory traffic 비용이 커질 수 있다.

### 3.1 FPGA의 구조적 장점
일반 CPU는 명령어를 실행하면서 여러 작업을 시간적으로 분할한다. FPGA에서는 신호 경로를 복수의 pipeline과 DSP 연산기로 구성하여 streaming data를 처리할 수 있다. 입력 샘플이 계속 들어오는 동안 다음 샘플을 처리할 수 있고 필요한 지역 buffer 및 인터페이스를 함께 설계할 수 있다. 단, 실제 throughput과 latency는 clock, resource, routing, memory access, interface 등의 제약을 받는다.
ASIC은 반복 생산의 규모가 크고 기능이 안정되면 높은 에너지 효율과 면적 최적화를 제공할 수 있다. FPGA는 기능과 인터페이스가 변화하는 의료 시스템에서 설계를 조정할 수 있는 장점을 가지지만 전력과 비용 및 검증 복잡성이 남는다. CPU/GPU 중심의 구현은 알고리즘 연구 및 변경에 유리할 수 있다. 시스템의 실제 목적에 따라 분업이 달라진다.

| 연산 계층 | 적합한 역할의 예 | 설계 관점 |
|---|---|---|
| Analog front end | 미약한 신호 획득과 A/D 변환 | 감도, noise, dynamic range |
| FPGA / DSP | 연속적 channel processing, beamforming | 처리율, deterministic pipeline |
| CPU | workflow, 제어, 통신, OS | 응답성, 장애 처리 |
| GPU | 영상 재구성, 병렬 신호 처리와 시각화 | bandwidth, 병렬 효율 |
| NPU | 지원되는 AI 기반 분류·분할 등의 추론 | model support, power, 정확도 |
| Display / network | 의료진에게 결과 전달 | 시간, 보안, 영상의 의미 보존 |

## 4. 2026년의 이종 컴퓨팅 방향: X100과 의료 영상
AMD가 2026년 1월 발표한 Ryzen AI Embedded P100/X100 계열은 Zen 5 CPU, RDNA 3.5 그래픽, XDNA 2 NPU를 통합한다.[4] 7월 X100 발표에는 최대 16 CPU cores, 통합 메모리, 의료 및 산업용 엣지 응용이 소개되었다.[5] AMD의 별도 기술 글 [6]은 초음파의 acquisition coordination, beamforming/visualization 및 AI-assisted workflow를 이종 연산의 적용 사례로 설명한다.
이 기술이 중요한 것은 AI accelerator 하나를 장비에 추가하는 것보다 메모리와 열, 공간의 제약 속에서 기존의 영상 처리와 AI를 함께 운용하는 설계 문제에 접근한다는 점이다. 독립 accelerator를 여러 개 쓰면 각각의 data buffer, 인터페이스, 전원 및 board space를 고려해야 한다. 통합 SoC는 그러한 부담을 줄일 수 있지만 동시 작업의 메모리 경쟁과 장애 격리, 열 관리, 특정 알고리즘의 실제 지원을 함께 검토해야 한다.

## 5. AI가 의료 영상에 제공할 수 있는 기능
AI 기반 image segmentation은 영상에서 특정 구조의 영역을 제안할 수 있다. 품질 보조 기능은 관측된 화면이 필요한 정보를 충분히 포함하는지 판단하도록 도울 수 있다. 영상 분류, measurement assistance, workflow 자동화도 연구·개발 대상이다.
중요한 구분은 AI가 제시하는 후보 또는 추정 결과와 의료진이 임상 정보를 종합해 내리는 판단이다. 영상 품질이 낮거나 학습 자료와 환자군의 특성이 달라지면 AI 출력이 신뢰하기 어려울 수 있다. 특정 병리의 진단 성능을 AMD의 NPU TOPS 또는 beamforming throughput으로 추정하지 않는다.
환자의 연령, 체형, 피부나 조직의 특성, 질환 분포, 장비와 의료진의 사용 방식에 따라 결과가 달라질 수 있다. 의료 AI의 평가에는 intended use, 대표성 있는 임상 자료, false positive/negative, 성능 변화 관리, 설명 가능성 및 전문가 감독이 필요하다.[7]

## 6. 휴대형 장비가 만드는 산업 변화
Clarius처럼 휴대 가능한 형태의 초음파는 병원의 고정 영상실 외부에서도 영상 획득을 가능하게 하는 방향을 보여준다. 가능한 적용 범위에는 일차 의료, 응급 진료 보조, 농어촌·원격 지역의 의료, 이동 진료, 재활 및 전문의의 bedside assessment가 있다. 실제 적용은 의료진 훈련, 해당 기기의 허가, 임상적 필요, 세척·감염 관리 및 진료체계를 따른다.
기존 고성능 카트형 장비는 여러 probe, 높은 처리 자원, 전문 기능 및 정밀 workflow 등 장점이 있다. 휴대형 장비는 접근성, 이동성 및 공간 제약을 줄일 수 있지만 모든 전문 검사를 대체하는 것은 아니다. 중요한 것은 서로 경쟁한다는 단순 구도가 아니라 적합한 장비를 올바른 진료 단계에 배치하는 것이다.

| 사회적 가치 | 가능한 변화 | 조건 |
|---|---|---|
| 의료 접근성 | 고정 장비를 이용하기 어려운 지역에 영상 정보 제공 | 장비 가격, 교육, 의료 인력 |
| 진료 효율 | 의료진이 필요한 시점에 추가 정보 확보 | 임상 프로토콜 및 결과 신뢰도 |
| 환자 이동 감소 | 일부 평가를 현장 또는 bedside에서 수행 | 실제 진료 적응증 |
| 의료 자원 활용 | 전문 영상실과 휴대 장비의 적절한 분업 | 조직 운영, 비용 및 유지보수 |
| 디지털 헬스 | 영상 정보의 안전한 공유와 연구 | 동의, 데이터 보호, 규제 |

## 7. 해결되지 않은 문제와 사회적 위험
더 작고 빠른 장비가 저렴한 의료를 자동으로 보장하지 않는다. Analog front-end와 transducer, 임상 소프트웨어, 제조·인증, 유지보수 및 전문 인력의 비용이 남는다. 배터리 수명, 접촉부 온도, 전자파 및 음향 안전성도 전문 규격과 적용 조건을 충족해야 한다. 의료 데이터를 외부 서비스로 전송할 경우 개인정보 및 법적 요구사항이 생긴다. 장비를 오랜 기간 사용하려면 보안 업데이트와 공급 수명, 교체 가능한 부품 및 지원 체계가 중요하다.
FDA는 AI가 적용된 의료기기를 intended use와 기술 특성에 따른 위험 기반 접근으로 규제한다고 설명한다.[7] 특정 SoC 또는 AI runtime이 지원된다고 해서 완성 의료기기의 허가나 임상적 유효성이 인정되는 것은 아니다.

## 8. 인류에 대한 잠재적 영향
좋은 반도체 기술은 병원의 계산 능력을 높이는 데서 끝나지 않고 필요한 정보를 사람이 있는 곳으로 가져올 수 있다. 의료 자원이 부족한 지역의 접근성 향상과 의료진의 의사결정 보조는 중요한 사회적 잠재력이다. 그러나 필요한 교육과 전문가의 접근을 대체할 목적으로 장비를 보급하면 오진 및 과도한 신뢰의 위험이 커질 수 있다. 기술의 사회적 성공은 출하량이나 연산 성능보다 실제 환자 결과, 적절한 이용 가능성, 안전성 및 장기적 비용으로 판단해야 한다.

## 9. 엔지니어링 리더 관점의 결론
AMD의 Adaptive SoC와 이종 임베디드 AI 기술은 센서 데이터 처리, 영상, AI 추론을 공간·전력·시간 제약 안에서 통합하는 플랫폼 기술이다. 초음파는 이 기술이 인류의 삶과 직접 연결되는 좋은 사례다. 앞으로 의료 영상에서 중요한 혁신은 단순히 더 높은 frame rate나 TOPS가 아니라 장비의 실질적 접근성, 정확한 영상 정보, 의료진의 생산성, 개인정보 보호 및 장기적으로 안전하게 사용할 수 있는 시스템 설계에 있다.

## 공개 자료
1. [AMD — Medical Imaging with Ultrasound](https://www.amd.com/en/solutions/healthcare/edge/ultrasound.html)
2. [AMD — Clarius handheld ultrasound case study](https://www.amd.com/en/resources/case-studies/clarius.html)
3. [Avnet — Clarius takes ultrasounds further (기존 상용화 사례)](https://www.avnet.com/americas/resources/article/clarius-takes-ultrasounds-further/)
4. [AMD Ryzen AI Embedded portfolio, 2026-01-05](https://newsroom.amd.com/news/amd-introduces-ryzen-ai-embedded-processor-portfol/)
5. [AMD X100 Physical AI announcement, 2026-07-23](https://newsroom.amd.com/news/aai-2026-ryzen-ai-embedded-x100/)
6. [AMD X100: consolidating compute, graphics and AI at the edge](https://www.amd.com/en/blogs/2026/amd-ryzen-ai-embedded-x100-series-consolidating-compute.html)
7. [FDA — Super Intelligence-Enabled Medical Devices](https://www.fda.gov/medical-devices/digital-health-center-excellence/super-intelligence-enabled-medical-devices)
