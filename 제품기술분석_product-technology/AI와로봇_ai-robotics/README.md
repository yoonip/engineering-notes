# AI 서비스와 로봇 / AI services and robotics

대화형 AI, 기기 내 추론, 게임 화면 재구성, 도로 주행과 산업용 로봇을 다룹니다. 제품 이름보다 어떤 계산과 동작을 실제로 수행하는지, 어떤 조건에서 성능을 확인했는지를 중심으로 읽습니다.

기준일은 2026년 10월 20일입니다. 아래 글들은 공식 제품 문서와 연구·외부 시험을 읽은 문헌 분석입니다. 작성자가 제품을 구매하거나 직접 시승·임상·장치 성능 시험을 진행한 결과는 아닙니다. 문서에 명시한 자체 계산은 이해를 위한 예제입니다.

## 문서와 화면을 다루는 AI

| 글 | 살펴보는 차이 |
| --- | --- |
| [ChatGPT와 Claude](챗GPT와클로드_chatgpt-claude.md) | 서비스와 모델, 추론 설정, 도구 실행, 과제 점수와 비용을 구별합니다. |
| [Gemini 4 Argon](제미나이의문맥과입력_gemini.md) | 멀티모달·긴 문맥·MoE와 근거 인용의 정확도를 설명합니다. |
| [기기 내 AI](기기내인공지능_on-device-ai.md) | AFM·Gemini Nano를 통해 양자화, 메모리, 열과 로컬·서버 실행의 차이를 살펴봅니다. |
| [DLSS·FSR·XeSS](신경렌더링과프레임생성_dlss-fsr-xess.md) | 해상도 재구성·생성 프레임·신경 렌더링과 입력 지연을 나누어 비교합니다. |

## 실제 공간에서 움직이는 시스템

| 글 | 살펴보는 차이 |
| --- | --- |
| [Tesla BEV·Occupancy·Data Engine](테슬라BEV공간인식과데이터엔진_tesla-occupancy-data2026.md) | 역사적 AI Day 공간/시간 융합·voxel·UNKNOWN·labeling |
| [Tesla 운전자 모니터링·안전 통계](테슬라운전자모니터링과안전통계_tesla-human-factors2026.md) | Human factors·IIHS 역사적 평가·coverage·exposure 통계 |
| [Tesla Vision·카메라·ISP](테슬라비전카메라ISP검증_tesla-vision-isp2026.md) | 광학·센서 SNR·노출·모션 블러·보정·실리콘 검증 |
| [Tesla FSD·Robotaxi·Cybercab](테슬라FSD와로보택시시스템_tesla-autonomy2026.md) | E2E 모델, ODD, 서비스 운영, 규제와 fleet queue (2026-12-28) |
| [Tesla Optimus 통합 설계](테슬라옵티머스의통합설계와검증_tesla-optimus-engineering2026.md) | 동역학·actuator·열·작업 신뢰도·초기 생산 및 검증 (2026-12-28) |
| [Tesla Reality View — 실시간 생성과 실리콘 검증](테슬라리얼리티뷰의실시간생성과실리콘검증_tesla-reality-view2026.md) | FSD V15.2·UVE·MeanFlow·AI4/AI5, 12/27 AI 리더 발언, 84개 합성 assertion 및 42-case DVP&R. [실험 1](tesla-reality-view-lab.js) · [결과 1](tesla-reality-view-lab-results.json) · [실험 2](tesla-reality-view-evidence-lab.js) · [결과 2](tesla-reality-view-evidence-lab-results.json) · [검증계획](tesla-reality-view-dvpr.csv) |
| [FSD와 Waymo](운전보조와무인운전_fsd-waymo.md) | 감독형 운전 보조와 운전자 없는 서비스의 운행 영역·개입·사고율을 구별합니다. |
| [Tesla Optimus](옵티머스의공장작업_tesla-optimus.md) | 시연과 생산 계획, 자율·원격 조작, 손의 힘과 연속 작업의 어려움을 설명합니다. |
| [Boston Dynamics Atlas](아틀라스의부품운반_boston-dynamics-atlas.md) | 전동 제품형의 하중·배터리와 공장 통합 조건을 살펴봅니다. |
| [Spot의 산업 점검](스팟의공장점검_spot-inspection.md) | 사족보행 플랫폼과 센서·소프트웨어를 결합한 반복 측정의 장기 운용을 읽습니다. |

## 숫자와 출처를 읽는 방법

각 글은 실제 확인한 배포·시험·허가 상태를 구분합니다. 발표한 계획은 인도 실적으로 바꾸지 않고, 최고 사양은 모든 조건의 측정값으로 바꾸지 않습니다. 외부 원시험도 장치·버전·구간과 평가자의 이해관계를 함께 봅니다. 동영상 설명만 확인한 경우 영상을 직접 시청한 것으로 쓰지 않습니다.

기본 비교 원리는 [모델 평가 지표](../../전자컴퓨터공학_ece/46-AI응용에이전트평가_ai-agents-evaluation/해설_notes/모델평가지표_MODEL_EVALUATION.md)에서도 이어서 읽으실 수 있습니다. 각 글의 확인 문제는 본문의 구분과 작은 계산을 다시 확인하도록 구성했습니다.
