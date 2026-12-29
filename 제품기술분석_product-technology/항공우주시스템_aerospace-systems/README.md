# 항공우주 시스템 | Aerospace systems

재사용 발사체·위성 통신·항공 터보팬을 살펴봅니다. 제품 사양과 함께 추진·열·안테나·통신 경로·반복 운용의 조건을 설명합니다. 기존 글의 자료 확인일은 2026-10-20이며, Starship V3 Flight 16 후속 심화 리뷰는 2026-12-28 기준입니다.

| 분석 글 | 처음 이해할 원리 | 비교하며 읽을 항목 |
| --- | --- | --- |
| [Falcon 9](팰컨나인의회수와재비행_falcon9_2026.md) | 로켓 방정식, 귀환 추진제, 유도·항법·제어 | 회수와 재비행, 탑재량과 회수 방식, New Glenn |
| [Starship](스타십의궤도비행과재사용_starship2026.md) | 단계식 연소, 궤도 에너지, 재진입 열보호 | Flight 14의 실제 결과, 완전 재사용 목표, 독립 모형 |
| [Starship V3 Flight 16 — 완전 재사용 기술 리더 리뷰](스타십V3완전재사용기술리뷰_starship-v3-flight16-engineering-review.md) | 시스템 아키텍처, V3 변경, 회수·재비행·검증 | F1~16, V3 항전·추진·TPS·FAA 조사·HLS·산업화·NASA 표준·품질·계측·통계 (52장 통합판, 2026-12-28) |
| [Starship 공개 근거·산업 품질 실습 코드](starship-evidence-and-quality-lab.mjs) | 공개 사건 집계·가상 계측·제조·수명 데이터 | JavaScript V8 자체 시험 29 PASS; 실제 기체 성능 모델 아님 |
| [Starlink](위성인터넷의용량과가입자속도_starlink2026.md) | 위상 배열, 저궤도 지연, PoP·DNS·CDN | V3 위성과 V5 단말, 사양과 독립 망 측정 |
| [SpaceX 핵심 기술 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md) | Falcon·Dragon·Starlink·Mobile·광통신·반도체·검증 | 43장 통합 기술 리더 리뷰, 2026-12-28 |
| [SpaceX 공개 사양 및 통신 품질 실습 코드](spacex-portfolio-evidence-lab.mjs) | 공표 제원 산술·가상 전력/지연 데이터 | V8 자체 시험 28 PASS; 실물/네트워크 측정 아님 |
| [SpaceX 차세대 컴퓨팅과 반도체 제조](스페이스X차세대컴퓨팅과반도체제조_spacex-starmind-silicon-space-systems.md) | Starmind·AI1·Terafab·PLP·XBAW·실리콘 검증·태양전지·EVA | 35장 심화 리뷰, 2026-12-28 |
| [차세대 기술 오프라인 실습](spacex-nextgen-engineering-lab.mjs) | 단말 제원·가상 수율·메모리 병목·오류 기록 분석 | V8 자체 시험 25 PASS, 실제 제품 검증 아님 |
| [SpaceX 산업용 통신과 우주 인프라](스페이스X지상통신과우주인프라_spacex-industrial-connectivity-and-space-infrastructure.md) | Aviation·Maritime·내환경 전자·Wi-Fi·Enterprise·SLA·USDV·연구 수송 | 33장 독립 기술 리뷰, 2026-12-28 |
| [산업용 통신 서비스 품질 실습](spacex-industrial-service-quality-lab.mjs) | 공개 설치 대수·가상 가용성·시간 구간·결측 검증 | V8 자체 시험 31 PASS; 실제 SLA 판정 아님 |
| [SpaceX Starfall·우주 제조와 민간 과학](스페이스X스타폴과우주제조_spacex-starfall-microgravity-research.md) | Starfall·COSMOS·BentoBox·Varda·ZBLAN·Fram2·SOMA·Haven-1·과학 데이터 | 41장 독립 리뷰, 2026-12-28 |
| [연구 데이터와 재료 품질 실습](spacex-research-evidence-lab.mjs) | 가상 쌍 비교·독립 표본·수율·결측·광학 손실 | V8 자체 시험 28 PASS; 실제 우주 또는 의료 연구 아님 |
| [SpaceX 실리콘 검증·OS·시험 자동화·제조 소프트웨어](스페이스X실리콘검증과시험자동화_spacex-silicon-validation-test-infrastructure.md) | ASIC validation·Linux·U-Boot·Buildroot·계측·HIL·SMT·MES·IPC-CFX | 39장 독립 기술 리뷰, 2026-12-29 |
| [오프라인 검증 증거 및 제조 기록 실습](spacex-test-evidence-lab.mjs) | 가상 측정 불확실성·검증 커버리지·중복/충돌·OEE | V8 자체 시험 35 PASS; 실제 회사 장비 검증 아님 |
| [SpaceX 소재·정밀 제조·광학 계측](스페이스X소재정밀제조와광학계측_spacex-materials-precision-manufacturing-metrology.md) | 소재·접합·NDE·AM·광학 가공·태양전지·공급 품질·MSA·SPC·DOE | 37장 독립 기술 리뷰, 2026-12-29 |
| [제조 통계 및 계측 실습](spacex-manufacturing-metrology-lab.mjs) | 가상 Cp/Cpk·DOE·영상 분류·지상 교육용 PV | V8 자체 시험 36 PASS; 실제 장비나 생산 공정 검증 아님 |
| [Kyber Galaxy — 우주 AI 데이터센터의 미래](스페이스X와엔비디아_KyberGalaxy_우주AI데이터센터의미래.md) | SpaceX×NVIDIA 2026-12-01 신기술, AI 아키텍처·에너지·열·통신·경제성 | 28장 심층 기술 소개, 응용·산업·인류 영향·환경·한계 (2026-12-29) |
| [항공 터보팬](항공터보팬의추력과정비_turbofan-engines.md) | 운동량 추력, 바이패스 유동, 팬과 터빈의 회전수 | LEAP·PW1100G, 인증·인도·정비 지시, 수소·전기 추진 |

각 글에 원자료 링크, 기초 용어, 자체 계산과 확인 문제 세 개를 넣었습니다. SpaceX 등 제조사의 제품·임무 설명과 NASA 자료, DLR의 독립 분석, 대학 연구진의 망 측정, 전문 해설·직접 인터뷰의 역할을 구분합니다. 영상을 모두 시청하거나 실물을 시험한 것처럼 쓰지 않았으며 확인한 자료 형태를 본문에 밝힙니다.

날짜가 있는 시험은 그때의 기체·단말·지역을 대상으로 합니다. 사전 계획표와 실제 결과, 단일 시연과 반복 운용, 최대 공유 용량과 사용자 체감 성능을 따로 읽으시면 비교가 쉬워집니다.

관련 원리는 [우주 탐사와 정밀 관측 논문](../../논문해설_papers/우주와관측_space-observation/README.md), 센서·연산·통신의 연결은 [제품·기술 분석 전체](../README.md)에서 이어집니다.

## English

These analyses examine reusable launchers, satellite Internet and aviation turbofans. Each combines public product evidence with foundational explanations, worked calculations and three study questions. Actual mission outcomes, simulations, marketing targets, reservations and repeated operation are treated as different evidence. Sources were checked on 20 October 2026.
