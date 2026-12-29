# SpaceX 실리콘 검증·시스템 소프트웨어·계측·공장 자동화 기술 리더 리뷰

> **제조·소재 심화 자료 (2026-12-29):** [SpaceX 소재·정밀 제조·광학 계측·태양전지·SPC·DOE](스페이스X소재정밀제조와광학계측_spacex-materials-precision-manufacturing-metrology.md)를 별도의 보고서로 추가했습니다.
## ASIC validation / Linux platform / Lab instrumentation / HIL evidence / PCBA & MES / Test data integrity

조사일: **2026-12-29 KST**. SpaceX의 공개 ASIC Validation, OS/Platform, Embedded Software, Hardware Test Automation, PCBA Manufacturing Software 직무 설명과 일반 기술 표준을 조사한 독립 기술 분석이다. 내부 직원의 보고서, 실제 제품 구현, 실물 장비 시험 및 비행 자격 증명이 아니다. 직무 설명은 해당 업무의 공개 근거이지 모든 제품에 동일한 기술이 적용되었다는 증거가 아니다. 표준의 공식 HTML 개요 및 카탈로그를 활용했으며 전문 조항별 적합성 심사는 수행하지 않았다.

- [SpaceX 핵심 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md) · [차세대 컴퓨팅·반도체 제조](스페이스X차세대컴퓨팅과반도체제조_spacex-starmind-silicon-space-systems.md)
- [Starship 검증](스타십V3완전재사용기술리뷰_starship-v3-flight16-engineering-review.md) · [산업 통신](스페이스X지상통신과우주인프라_spacex-industrial-connectivity-and-space-infrastructure.md) · [Starfall 연구](스페이스X스타폴과우주제조_spacex-starfall-microgravity-research.md)
- [오프라인 검증 데이터 실습 코드](spacex-test-evidence-lab.mjs)
- J: 채용 자료의 업무 내용 / S: 공개 산업 표준·문서 / A: 독립 공학 해석 / H: 가상의 지상 소비자 전자제품 실습 / U: 미확인.
- 범위: 민간 전자제품 및 범용 실험실에서 쓰이는 공학 원리, 데이터 검증, 품질 관리. 비공개 운용 정보, 실제 항전 제어·추진·비행·위성망 운용 구현, 외부 시스템 접근 또는 시험은 포함하지 않는다.

## 0. Executive verdict: 검증 기반 자체 기술 플랫폼

이번 조사에서 확인한 중요한 공개 근거는 자체 칩의 검증에 그치지 않고 그 칩을 구동하는 OS/Platform, 테스트 인프라, PCBA 생산 시스템의 업무가 서로 연결된다는 점이다.

| 공개 직무 | 공개적으로 확인한 기술 범위 | 무엇을 입증하지 않는가 |
|---|---|---|
| ASIC Validation Engineer, Silicon Engineering [J01] | 첫 실리콘 구동, FPGA/ASIC 특성 평가, RF·고속 디지털 계측, 테스트 소프트웨어 | 내부 칩의 데이터시트와 실제 판정값 |
| Embedded Software Engineer, OS/Platform [J02] | Linux·Buildroot·U-Boot 유지, 자체 SoC 및 주변장치 드라이버 | 제품별 보드/부트 구조·정확한 ISA |
| Embedded Software Engineer, Starlink [J03] | ARM/RISC-V 등 일반 프로세서·MCU, 소비자 장비 소프트웨어, 가상·실물 시험 | 특정 칩의 코어 수·메모리·회로 |
| Embedded Software Engineer, Laser Mesh Routing [J04] | Linux 플랫폼, 드라이버, DMA 및 캐시 일관성 등 우대 역량 | 실제 위성 라우팅 구현 및 인터페이스 세부 구성 |
| Hardware Test & Automation [J05,J06] | 계측과 DAQ, 재사용 가능한 자동화, 생산 문서 연결 | 실제 시험 장비 구성과 내부 실행 순서 |
| Software Development Test [J07] | HIL/HITL 시험 환경과 CI 연계 | 구체적인 시뮬레이터·제어·운용 구현 |
| Customer Hardware Electrical Test [J08] | 소비자 단말·라우터·전원장치의 개발·생산·신뢰성 시험 | 실측 수율·불량 분포 |
| PCBA Manufacturing Computer Engineering [J09] | SMT 생산 장비, 데이터 교환 및 MES, SQL과 표준 연동 | 실제 공장 시스템의 토폴로지·계정·설정 |
| Manufacturing Software [J10,J11] | 제조 및 엔지니어링 소프트웨어 | 내부 소프트웨어 구조와 생산 데이터 |

[A] 책임 엔지니어의 중심 업무는 여러 계층의 증거가 서로 연결되도록 만드는 일이다. 소프트웨어 개발팀의 기능 시험, 실리콘 검증팀의 실측 결과, 제조팀의 생산 이력, 서비스 운영팀의 현장 결과를 구분하면서도 같은 자산 및 구성으로 추적해야 한다.

~~~mermaid
flowchart LR
    D[설계 및 제품 요구] --> S[실리콘·보드 개발]
    S --> O[OS·드라이버·응용]
    S --> T[실험실 특성 평가]
    O --> T
    T --> P[생산 및 품질 기록]
    P --> F[현장 제품 성과]
    F --> R[독립 기술 리뷰]
    T --> R
    R --> D
~~~

# Part I. 공개 직무로 확인한 실리콘 검증 및 플랫폼 소프트웨어

## 1. ASIC validation의 책임 범위

[J01]은 자체 실리콘과 FPGA가 사용되는 제품군에 대해 검증 인프라를 마련하고, 칩 및 관련 하드웨어의 특성을 평가하는 업무를 설명한다. 고속 인터페이스와 RF 관련 계측 역량, C/C++ 및 Python을 이용한 자동화가 포함된다.

| 개발 단계 | 일반적인 산출물 | 다른 단계와의 차이 |
|---|---|---|
| Design verification | RTL·모델과 요구사항의 검증 기록 | 제작된 칩의 아날로그 특성을 직접 측정하지 않음 |
| Silicon bring-up | 특정 칩·보드의 관측 가능한 초기 동작 기록 | 전체 제품 수명 입증은 아님 |
| Characterization | 측정 조건별 성능 및 분포 | 생산품 전체의 개별 판정과 다름 |
| Product qualification | 정해진 형상과 사용 범위에 대한 적합성 증거 | 매 생산 단위의 수락 시험과 다름 |
| Production test | 다이·패키지·보드 등의 양산 검사 기록 | 개발 탐색의 모든 조건을 반복하는 것은 아님 |
| Field quality | 실제 고객 환경의 오류 및 서비스 품질 | 개발실에서의 결과와 모집단이 다름 |

## 2. 실리콘 검증과 시스템 소프트웨어의 연결

자체 칩이 정상 동작해도 이를 사용하는 소프트웨어, 보드, 전원, 연결 장비의 문제가 전체 기능에 영향을 줄 수 있다. J01–J04의 직무 설명은 이러한 협업 영역을 직접 보여 준다.

~~~mermaid
flowchart TB
    A[제품 기능 요구] --> B[칩과 보드의 기능]
    B --> C[플랫폼 소프트웨어]
    C --> D[사용자 기능]
    B --> E[독립 계측]
    C --> F[소프트웨어 시험]
    D --> G[제품 통합 결과]
    E --> H[기술 증거 대조]
    F --> H
    G --> H
~~~

| 관측 증상 | 가능한 일반적 분류 | 결론 전에 확인할 증거 |
|---|---|---|
| 데이터가 불일치함 | 소프트웨어 해석, 전송, 저장, 계측 등 | 기준 데이터·동일 구성·실측 로그 |
| 간헐적으로 느림 | 시스템 부하·스케줄링·대기·계측 | 시간 정의와 분포·제품 형상 |
| 기능이 사라짐 | 장비 구성·변경·연결·소프트웨어 | 버전·재현 범위·관측 정보 |
| 시험 결과가 달라짐 | 실물 편차 또는 시험 환경 차이 | 장비·교정·조건·실험 단위 |

이 표는 범용 소비자 전자제품의 분석 분류이며 특정 SpaceX 제품의 고장 모드나 실제 취약성에 대한 설명이 아니다.

## 3. Linux, Buildroot, U-Boot의 관계

SpaceX OS/Platform 공고 [J02]에는 Linux, Buildroot 및 U-Boot의 자체 유지 관리 업무가 명시된다. 공개 소프트웨어를 기반으로 제품 플랫폼을 개발한다는 근거지만 사내 코드의 내용과 내부 배포 형상은 공개되지 않았다.

| 기술 | 일반 역할 | 구분할 산출물 |
|---|---|---|
| U-Boot | 임베디드 시스템 초기 부팅 및 OS로의 전달 | 부트로더 이미지 및 구성 |
| Linux kernel | 스케줄링·메모리·디바이스·네트워크 등 운영체제 핵심 | 커널 이미지와 드라이버 |
| Devicetree | 하드웨어의 구조와 속성을 OS에 전달하는 데이터 | DT 소스 및 컴파일된 데이터 |
| Root filesystem | 사용자 프로그램·라이브러리·설정의 파일 집합 | rootfs 이미지 |
| Buildroot | 교차 컴파일 도구와 커널·rootfs·부트로더 등을 구성하는 빌드 체계 | 빌드 설정과 배포 이미지 |
| Application | 제품의 실제 사용자 기능을 제공 | 프로그램 및 서비스 |

Buildroot 공식 매뉴얼은 조사 당시 2026.11 문서를 제공하고 있었다 [T01]. 이는 현재 공개된 일반 프로젝트 버전이며 SpaceX가 내부적으로 해당 버전을 사용한다는 뜻은 아니다.

~~~mermaid
flowchart LR
    B[일반 제품 초기 부팅] --> K[커널과 하드웨어 정보]
    K --> R[Root filesystem]
    R --> A[응용 서비스]
    T[빌드·버전·입력 기록] --> B
    T --> K
    T --> R
    A --> V[제품 기능 시험 결과]
~~~

그림은 범용 임베디드 시스템의 교육적 계층 관계다. 실제 SpaceX의 부팅 경로나 신뢰 경계, 내부 설정은 확인되지 않았다.

## 4. ARM과 RISC-V를 정확히 읽기

[J03]은 일반 프로세서와 마이크로컨트롤러의 예로 ARM 및 RISC-V를 언급한다. J02에서도 ARM 임베디드 역량이 우대된다.

| 개념 | 의미 |
|---|---|
| ISA | 소프트웨어가 사용할 수 있는 명령과 시스템 상태의 규격 |
| Microarchitecture | ISA를 실행하는 하드웨어 구현 방식 |
| SoC | 프로세서·메모리 인터페이스·주변장치 등을 통합한 칩 |
| MCU | 임베디드 제어를 위한 마이크로컨트롤러 범주 |
| FPGA | 사용자 정의 디지털 논리를 구성할 수 있는 장치 |
| ASIC | 특정 용도의 집적회로 |

ARM 또는 RISC-V를 사용한다는 직무 정보만으로 특정 위성의 ISA, CPU 모델, 클럭, 메모리, 내부 인터럽트 구조 및 보안 설계를 확정할 수 없다.

## 5. C, C++, Python, Rust의 업무 분담

| 언어 | 일반적으로 유용한 업무 | 주의점 |
|---|---|---|
| C | 저수준 시스템, 임베디드, 운영체제 및 드라이버 | 객체 수명·배열 경계·정수 변환 등 검증 |
| C++ | 복잡한 시스템 소프트웨어·라이브러리 | 메모리 소유권과 인터페이스 규약 |
| Python | 데이터 분석·계측 자동화·시험 도구 | 입력 검증 및 버전·예외 처리 |
| Rust | 시스템 프로그래밍과 소유권 기반 메모리 안전성 | unsafe/FFI, 논리적 오류 및 제품 검증은 여전히 필요 |
| SQL | 생산 및 시험 데이터의 조회·집계 | 트랜잭션, 스키마 및 집계 분모 |

언어의 선택은 특정 제품 환경의 요구와 조직의 검증 범위에 따라 달라진다. 이 표는 공개 공고의 기술을 일반적인 역할에 연결한 독립 분석이다.

## 6. DMA와 Cache Coherency: 메모리 상태 해석

Linux 커널의 DMA API 문서 [T02]는 CPU가 보는 주소와 장치가 사용하는 DMA 주소가 항상 같은 의미는 아니라는 점을 설명한다. J04의 우대 역량에도 DMA 및 캐시 일관성이 포함된다.

| 개념 | 핵심 차이 |
|---|---|
| Virtual address | 프로그램 또는 커널이 사용하는 주소 관점 |
| Physical address | 플랫폼의 물리 메모리 주소 관점 |
| DMA address | 장치의 데이터 전송에 사용되는 주소 관점 |
| Cache | 접근 성능을 위해 복사된 데이터 상태 |
| Coherency | 여러 데이터 관점의 일관성을 유지하는 성질 |
| Ordering | 연산이나 관측 결과가 보이는 순서에 관한 규칙 |
| Ownership | 데이터의 사용 권한 또는 책임 경계 |

~~~mermaid
flowchart LR
    C[CPU 관점] --> A[일반 메모리 및 주소 계층]
    D[입출력 장치 관점] --> A
    A --> E[검증된 유효 데이터]
    C --> O[관측·로그]
    D --> O
    E --> Q[데이터 무결성 평가]
    O --> Q
~~~

이 그림은 범용 컴퓨터 개념이며 특정 제품의 DMA 매핑, 드라이버 구현, 접근 절차를 설명하지 않는다. 일반 학습 보드의 DMA 실습과 회사 내부의 제품 구성을 구별한다.

## 7. PCIe, Ethernet, SPI, I²C, JTAG

[J01,J04]에서 확인되는 기술을 계층별로 해석한다.

| 인터페이스 | 주요 역할 | 기술 검토 항목 |
|---|---|---|
| PCIe | 컴퓨터 시스템의 고속 주변장치 연결 | 프로토콜·데이터 무결성·실측 조건 |
| Ethernet | 네트워크 데이터 전달 | 링크 및 프로토콜 계층의 분리 |
| SPI | 일반적인 동기식 직렬 주변장치 연결 | 데이터 형식·타이밍의 적용 범위 |
| I²C | 주소 기반 주변장치 버스 | 전기적 호환성과 통신 관측 |
| JTAG | 시험 접근 및 디버깅에 활용되는 표준 계열 | 승인된 시험 환경과 대상의 적합성 |

제품별 인터페이스 연결과 실제 등록 주소, 내부 펌웨어·테스트 접근 상태는 미확인이다. 특정 업체 제품에 대한 접근·디버그·우회 절차를 제공하지 않는다.

## 8. SerDes, NRZ와 PAM4의 데이터 표현

[J01]에는 SerDes의 NRZ/PAM4와 클럭 관련 역량이 명시된다. NRZ는 두 수준, PAM4는 네 수준의 심벌 표현을 이용하는 일반적인 전송 방식이다.

| 개념 | 의미 |
|---|---|
| Bit rate | 초당 비트 수 |
| Symbol rate | 초당 전송 심벌 수 |
| NRZ | 두 수준으로 정보를 표현하는 방식 |
| PAM4 | 네 수준의 심벌을 이용하며 이상적인 표현에서 심벌당 2비트 |
| BER | 정의된 관측에서의 비트 오류율 |
| Eye diagram | 반복 심벌 파형의 중첩을 통해 신호 품질을 보는 표현 |
| Jitter | 전이 또는 타이밍에 관한 변동 |
| FEC | 오류 정정에 사용되는 부호화 |

PAM4가 심벌당 더 많은 정보를 나타낸다고 실제 유효 데이터율이 항상 NRZ의 두 배라는 뜻은 아니다. 부호화, 오류 정정, 프로토콜 오버헤드와 링크 조건을 별도로 고려한다. 여기서는 제품별 주파수·전압·레지스터·링크 튜닝 및 운영 한계를 제공하지 않는다.

## 9. 디버깅 도구의 층위

| 도구 | 일반적 관측 대상 | 한계 |
|---|---|---|
| GDB | 프로그램 상태 및 실행 흐름 | 측정 조건과 최적화·디버그 정보 |
| ftrace | Linux 커널의 이벤트와 함수 관련 추적 | 활성화한 추적 범위의 제한 |
| perf | 성능 이벤트와 실행 분포 | 이벤트 정의 및 샘플링의 제약 |
| eBPF | 승인된 환경의 커널/시스템 관측 등 | 지원 커널·권한·검증 조건 |
| Logic analyzer | 디지털 논리 파형 관측 | 전기 아날로그 특성에는 다른 계측 필요 |
| Oscilloscope | 시간에 따른 전압 신호 | 프로브·대역폭·측정 환경의 영향 |

J04는 커널·사용자 공간 및 네트워크 디버깅 도구의 숙련도를 언급한다. 위 표는 일반 학습 시스템에서의 역할만 다룬다. 어떤 외부 시스템에 대한 탐색, 계측, 접근이나 취약점 재현을 하지 않았다.

# Part II. 계측 및 시험 인프라

## 10. 계측기는 무엇을 측정하는가?

[J01,J05,J06,J08]의 공개 직무에서 확인한 계측기 및 일반적인 역할:

| 기기 | 영문 명칭 | 측정 또는 기능 |
|---|---|---|
| DMM | Digital Multimeter | 전압·전류·저항 등 |
| Oscilloscope | Oscilloscope | 시간축의 전압 파형 |
| DAQ | Data Acquisition | 여러 센서·관측 채널의 데이터 수집 |
| SMU | Source Measure Unit | 전기량 공급 및 측정 기능 |
| VNA | Vector Network Analyzer | 네트워크의 복소 산란 특성 |
| VSG | Vector Signal Generator | 일반적인 시험용 벡터 신호 생성 |
| VSA | Vector Signal Analyzer | 수신 신호의 벡터 및 변조 품질 분석 |
| Spectrum analyzer | Spectrum Analyzer | 주파수 영역의 신호 성분 |
| Electronic load | Electronic Load | 부하 특성 평가용 장비 |
| RF power meter | RF Power Meter | RF 전력 측정 |

계측기의 메뉴 조작이나 스펙만 아는 것과 측정의 타당성을 확보하는 것은 다르다. 사용 목적과 장비 구성, 유효 교정, 프로브·픽스처 및 측정 불확실성의 관계를 기록해야 한다.

## 11. VNA, VSG, VSA, Spectrum Analyzer의 차이

| 검토 물리량 | 적합한 일반 계측 개념 |
|---|---|
| 복소 응답 | 벡터 네트워크 분석 |
| 원하는 시험용 신호 | 벡터 신호 발생 |
| 변조 품질 | 벡터 신호 분석 |
| 주파수 성분 | 스펙트럼 분석 |
| 전력 | 전력계 및 적용 가능한 계측 시스템 |

VNA의 S-parameter는 정해진 기준과 포트에 대한 반사/전달 특성을 나타내고, VSA는 통신 신호 품질 등 다른 측면을 관측한다. 장비 종류가 같더라도 교정·대역·측정 목적과 관측 범위가 다를 수 있다. 실제 Starlink RF 시험의 채널 구성, 시험 신호나 구동 설정은 공개 자료에서 확인하지 않았다.

## 12. VISA와 SCPI는 같은 것이 아니다

IVI Foundation의 공식 설명 [T03,T04,T05]을 바탕으로 계측 소프트웨어의 층위를 구분한다.

| 층위 | 기술 | 일반 역할 |
|---|---|---|
| 물리/전송 | USB, GPIB, RS-232, LAN 등 | 컴퓨터와 계측기의 정보 전달 |
| I/O API | VISA (Virtual Instrument Software Architecture) | 여러 계측기 인터페이스에 대한 공통적인 접근 모델 |
| 명령 언어 | SCPI (Standard Commands for Programmable Instrumentation) | 계측 명령의 공통 문법과 의미 |
| Driver | IVI 등 계측기 드라이버 | 장비의 기능을 프로그램에 표현 |
| Measurement logic | 테스트 코드 | 요구에 맞는 관측 및 결과의 처리 |
| Evidence layer | 파일·DB·보고서 | 측정과 조건, 결과의 추적성 |

~~~mermaid
flowchart TB
    T[시험 소프트웨어] --> D[계측기 드라이버 추상화]
    D --> M[명령 의미 및 데이터 형식]
    M --> I[계측 I/O]
    I --> E[실험실 계측기]
    E --> R[측정 기록]
    R --> V[검증 및 리뷰]
~~~

SCPI를 지원한다고 모든 모델의 모든 명령·기능이 동일하다는 뜻은 아니다. 실제 계측기 연결 및 구동 명령은 이 연구의 범위가 아니다.

## 13. 계측기 드라이버가 별도 제품인 이유

테스트 코드와 계측기 모델별 동작을 강하게 결합하면 장비 변경이 시험 전체의 변경이 된다. [A] 일반적인 소프트웨어 설계에서는 장비 I/O, 데이터 파싱, 측정 정의, 시험 평가를 논리적으로 구분한다.

| 책임 | 증거 및 검토 질문 |
|---|---|
| 인터페이스 계층 | 데이터 형식과 오류 상태가 명확한가? |
| 계측 추상화 | 측정량·단위와 지원되는 기능이 일치하는가? |
| 결과 파싱 | 결측 또는 비정상 응답을 값 0으로 해석하지 않는가? |
| 계산 | 변환·필터·단위의 근거가 보존되는가? |
| 판정 | 정확히 어느 요구사항 및 버전을 사용했는가? |
| 보고 | 판정뿐 아니라 원시 결과와 제한을 확인할 수 있는가? |

실제 제품과 연결되지 않는 오프라인 모의 데이터를 활용하면 소프트웨어의 계산 로직·입력 검사·오류 분류를 독립적으로 평가할 수 있다.

## 14. Sampling, aliasing, quantization

디지털 계측에서 측정값은 유한한 대역과 표본 및 양자화된 값으로 관측된다. 측정 장비가 보여 주는 값과 물리적 상태가 완전히 같다고 가정하지 않는다.

| 개념 | 의미 |
|---|---|
| Sampling rate | 단위 시간당 관측 횟수 |
| Aliasing | 샘플링 조건에 의해 다른 주파수 성분으로 보이는 현상 |
| Quantization | 연속 값이 유한한 단계로 표현되는 현상 |
| Resolution | 구분 가능한 표시 또는 변환 단계 |
| Bandwidth | 적용되는 주파수 범위 |
| Noise floor | 측정계에서 관측되는 배경 잡음 수준 |
| Timestamp | 기록된 시간 기준 |
| Trigger | 측정 이벤트와 관측의 관계 |

ADC의 비트 수가 늘어난다고 정확도가 같은 비율로 증가하는 것은 아니다. 오프셋·선형성·잡음·기준전압·측정 환경도 영향을 준다.

## 15. NIST의 계측 추적성

NIST의 Metrological Traceability 자료 [T06]는 측정 결과가 문서화된 교정 사슬과 불확실성을 통해 기준과 연결되어야 한다는 점을 설명한다. 장비에 교정 라벨이 붙어 있다는 사실만으로 그 장비를 사용한 모든 측정 결과가 타당한 것은 아니다.

~~~mermaid
flowchart LR
    A[기준 측정] --> B[교정 및 비교 기록]
    B --> C[측정계와 사용 조건]
    C --> D[원시 측정값]
    D --> E[보정 및 불확실성]
    E --> F[보고된 측정 결과]
~~~

| 항목 | 실제 검토 질문 |
|---|---|
| Measurand | 무엇을 측정하는지 정의되었는가? |
| Reference | 기준 자료를 식별하고 있는가? |
| Calibration | 관련 장비·조건 및 이력이 추적되는가? |
| Uncertainty | 측정의 불확실성이 결과에 포함되는가? |
| Validity | 측정이 현재 목적에 적합한가? |

## 16. 허용오차와 측정 불확실성: 판정 예제

[H] 가상의 지상 소비자 전자제품 치수 검사에서 허용 범위를 9.90~10.10 mm, 확장 불확실성을 0.03 mm로 가정한다. 예제 정책은 측정 구간이 허용 범위에 완전히 포함될 때 PASS, 완전히 벗어날 때 FAIL, 경계와 겹칠 때 HOLD를 부여한다.

| 측정값 (mm) | 측정값 ± U (mm) | 단순 교육용 판정 |
|---:|---|---|
| 10.00 | 9.97~10.03 | PASS |
| 10.09 | 10.06~10.12 | HOLD |
| 10.15 | 10.12~10.18 | FAIL |
| 미관측 | — | UNKNOWN |

이 정책은 임의로 정의한 교육용 규칙이다. 실제 ISO/IEC 17025의 모든 판정 규칙을 구현하지 않으며 SpaceX 제품의 승인 조건이 아니다. 실제 제품의 의사결정에는 계약상 결정 규칙, 허용 위험 및 불확실성의 해석을 적용해야 한다.

## 17. Fixture, harness, reference artifact

검증 시스템에서 장비와 검사 대상품 사이의 픽스처 및 연결 장치는 별도의 품질 요소다. 문제를 DUT의 결함으로 단정하기 전에 증거가 어느 부분을 관측하고 있는지 파악해야 한다.

| 구성 | 일반 역할 |
|---|---|
| DUT | Device Under Test |
| Fixture | 대상품을 계측 환경에 연결하고 지지하는 장치 |
| Reference artifact | 비교나 계측계 확인에 사용하는 기준 자산 |
| Harness | 전기 연결의 묶음 |
| Test station | 시험에 사용하는 장비·소프트웨어·자원 집합 |
| Station qualification | 해당 시험 환경의 목적 적합성에 관한 증거 |

실제 우주 하드웨어의 시험 장착 방법이나 장비 구성을 제공하지 않는다. 교육용 전자장비에서도 픽스처의 상태, 개정, 연결 조건과 재검사 기록을 함께 보존하는 것이 중요하다.

## 18. 개발 시험, 자격 시험, 생산 검사

| 분류 | 질문 | 데이터 해석 |
|---|---|---|
| Development test | 설계를 이해하고 개선할 근거가 있는가? | 탐색·문제 발견도 결과 |
| Characterization | 조건별 성능과 분포는 어떤가? | 단일 대표 숫자와 구별 |
| Qualification | 정해진 형상과 적용 범위에 적합한가? | 책임 조직의 근거 및 승인 |
| Acceptance | 특정 생산품이 해당 요구를 만족하는가? | 개체별 기록 |
| Reliability test | 시간에 따른 열화와 상태는 어떤가? | 환경·기간·가정 및 불확실성 |
| Regression | 변경 이후 기존 기능의 결과는 어떤가? | 이전 검증의 적용 범위 |

J06 및 J08은 이러한 시험 인프라의 개발과 제조 지원을 각각 설명한다. 자격 시험의 완료가 모든 신규 형상의 승인으로 자동 확대되는 것은 아니다.

# Part III. 시험 자동화와 소프트웨어 개발

## 19. MIL/SIL/PIL/HIL의 일반 개념

| 기술 | 대표적인 시험 대상 | 일반적 장점과 한계 |
|---|---|---|
| MIL | 개념 또는 수학 모델 | 초기 기능 검토, 실물 차이 존재 |
| SIL | 컴퓨터에서 실행한 소프트웨어 | 반복성 및 자동화, 물리 환경 제한 |
| PIL | 대상 프로세서의 소프트웨어 실행 | 연산 환경 영향, 주변장치 전체는 별개 |
| HIL/HITL | 실제 장치 일부와 시험 환경의 통합 | 물리 인터페이스 관련 증거, 모델 적합성 제한 |
| System test | 해당 제품의 종합 기능 | 전체 구성의 증거, 조건과 비용 제약 |

공개 Starlink HIL 직무 [J07]는 CI에 연계된 시험 인프라 개발을 소개한다. 위 표는 일반적인 검증 분류다. 실제 우주선·위성 환경의 모델, 제어 알고리즘 및 물리적 시험 구성은 본 리뷰에서 제공하지 않는다.

## 20. 시험 시스템의 소프트웨어 구조

~~~mermaid
flowchart TB
    R[교육용 테스트 요청 및 버전] --> P[계획과 입력 검사]
    P --> M[가상 결과 또는 기존 오프라인 데이터]
    M --> E[단위·범위·결측 검사]
    E --> A[결과 및 불확실성 분류]
    A --> S[증거 파일 및 결과 기록]
    S --> V[검토와 회귀 결과 비교]
~~~

이 구조도는 아래 실습 코드에 적용하는 오프라인 데이터 처리 모델이다. 실제 하드웨어 제어, 시험 실행 스케줄러 또는 안전 중요 시스템의 운영 도구가 아니다.

| 원칙 | 의미 |
|---|---|
| Deterministic inputs | 동일 조건과 입력을 명시 |
| Explicit missing state | 누락·미실행·오류를 정상과 구별 |
| Structured result | 결과와 이유를 데이터로 표현 |
| Versioned evidence | 요구·실험·분석 코드와 결과의 연계 |
| Independent review | 계산 결과의 의미와 적용 범위 확인 |

## 21. CI/CD와 하드웨어 시험의 근본 차이

CI/CD는 코드 변경을 통합하고 검증하며 배포를 관리하는 개발 체계다. 실물 시험은 소프트웨어 테스트에 추가로 자산의 가용성, 계측계의 상태, 물리 환경과 형상 추적이 필요하다. [J05,J06,J07]

| 구분 | 소프트웨어 전용 시험 | 실물 장비 포함 시험 |
|---|---|---|
| 반복 조건 | 프로그램 입력 중심 | 제품·장비·환경까지 포함 |
| 실행 자원 | 컴퓨팅 환경 | 제한된 물리 장비와 지원 인력 |
| 실패 해석 | 코드·빌드·의존성 등 | 제품·계측·시설·코드 등 |
| 형상 | 저장소 및 빌드 | 보드·실리콘·소프트웨어·시험 장비 |
| 결과 | 로그 및 산출물 | 물리 측정 및 관측 조건 |

CI에서 자동으로 PASS가 나왔다는 사실이 제품의 공식 자격·안전 승인을 의미하지 않는다. 실제 현장 장비에 자동 연결하는 워크플로는 제공하지 않는다.

## 22. 테스트 케이스, Fixture, Parameterization

pytest 공식 문서 [T07]는 여러 입력 조합을 갖는 테스트와 fixture의 parameterization을 설명한다. 아래 예는 특정 하드웨어가 아닌 단순 단위 변환 검사다.

~~~python
# 독립적인 순수 함수의 교육용 예시
def millivolts_to_volts(value):
    return value / 1000.0

def test_millivolts_to_volts():
    assert millivolts_to_volts(1000) == 1.0
    assert millivolts_to_volts(0) == 0.0
~~~

이 Python 예시는 개념을 설명하기 위한 코드이며 본 작성 과정에서 별도로 실행하지 않았다. 실행 검증된 코드는 후술할 MJS 실습이다. 소프트웨어 fixture와 물리적 fixture는 서로 다른 개념이다.

## 23. 시험 커버리지와 결과의 분모

[H] 가상의 지상 전자제품 품질 연구에서 계획된 항목 8개 중 유효 PASS 4개, FAIL 1개, HOLD 1개, 측정하지 않은 항목 2개가 있다고 가정한다.

| 지표 | 계산 | 결과 |
|---|---|---:|
| 관측 커버리지 | (4+1+1)/8 | 75% |
| 결정된 결과의 커버리지 | (4+1)/8 | 62.5% |
| 전체 계획 대비 PASS | 4/8 | 50% |
| 유효 판정 PASS 비율 | 4/(4+1) | 80% |

실행되지 않은 케이스를 제외하고 PASS 비율만 보고하면 전체 시험 진척을 오해할 수 있다. HOLD와 UNKNOWN은 각각 경계와 자료 부족에 관한 상태이며 실제 물리 결함을 뜻하지 않는다. 실제 SpaceX의 커버리지 또는 판정 규칙은 확인되지 않았다.

## 24. Flaky test, false pass, false fail

| 현상 | 의미 |
|---|---|
| Flaky test | 관련 코드 변화 없이도 결과의 일관성이 부족한 시험 |
| False pass | 적합하지 않은 대상이 적합하다고 잘못 분류됨 |
| False fail | 적합한 대상이 부적합하다고 잘못 분류됨 |
| Infrastructure error | 대상 자체가 아닌 시험 환경의 문제 |
| Inconclusive | 근거 부족 등으로 결론을 내릴 수 없음 |

결과를 반복 실행으로 덮어쓰면 최초 관측의 의미를 잃을 수 있다. 시험 결과의 이력, 시험 환경 및 분석 결론을 보존해야 한다. 실제 회사의 재시도 정책이나 오류 처리 알고리즘을 제시하지 않는다.

## 25. 로그 형상 및 관측의 데이터 구조

| 데이터 필드 | 의미 |
|---|---|
| case_id | 계획된 시험의 고유 ID |
| evidence_id | 실제 관측 자료의 식별자 |
| unit_id | 특정 일반 전자제품 또는 가상 자산 |
| baseline | 적용된 설계·소프트웨어 구성 |
| method_revision | 시험/분석 방법의 버전 |
| measured_value / unit | 값과 물리량 단위 |
| uncertainty | 해당 관측의 불확실성 |
| disposition | PASS/FAIL/HOLD/UNKNOWN 등 |
| raw_reference | 원시 기록의 출처 |
| limitation | 알려진 관측·해석 제약 |

일련번호와 시험 방법을 연결하면 동일한 결과인지 다른 조건의 결과인지 확인할 수 있다. 실제 제품의 비공개 로그나 고객 식별 데이터는 사용하지 않는다.

## 26. 시간과 이벤트의 해석

| 개념 | 의미 |
|---|---|
| Wall clock | 실제 달력 시간 기준 |
| Monotonic time | 경과 시간 계산에 적합한 단조 시간 기준 |
| Event time | 사건이 관측된 시각 |
| Ingestion time | 기록 시스템에 수신된 시각 |
| Duration | 정의된 시작·끝 사이의 경과 시간 |
| Ordering | 데이터의 순서와 일관성 |

서로 다른 장비에서 시간 값이 비슷하다고 반드시 같은 물리 사건이라고 결론 내릴 수 없다. 출처·시계·동기화 불확실성·수집 지연을 구별해야 한다. 실제 시스템의 시간 동기화 방법이나 통신 타이밍은 공개 자료에서 확인되지 않았다.

# Part IV. PCBA 생산 및 제조 데이터

## 27. SMT 라인과 PCBA의 일반 제조 흐름

[J09]은 Starlink PCBA 생산에서 인쇄·검사·배치·리플로우·자동 광학검사·검사 장비와 MES의 데이터 교환을 다루는 역할을 설명한다.

~~~mermaid
flowchart LR
    A[PCB와 부품 자재] --> B[일반 SMT 조립]
    B --> C[광학·전기 검사]
    C --> D[제조 및 품질 기록]
    D --> E[제품 인도 및 추적성]
    D --> F[제조 공정 개선]
~~~

| 단계/기술 | 일반적 역할 |
|---|---|
| PCB | 전기적 연결 및 물리적 지지용 기판 |
| PCBA | 부품을 실장한 회로기판 조립품 |
| Solder paste printing | 접속 재료를 기판에 적용하는 제조 공정 |
| SPI | 이 문맥에서는 Solder Paste Inspection, 솔더 페이스트 검사 |
| Placement | 전자부품 배치 |
| Reflow | 접속 재료를 열적으로 처리하는 조립 공정 |
| AOI | Automated Optical Inspection |
| ICT | In-Circuit Test, 회로 수준의 전기 검사 |
| FCT | Functional Circuit Test 등 기능 중심 검사 |

SPI는 임베디드 통신 문맥의 Serial Peripheral Interface와 생산 문맥의 Solder Paste Inspection이 같은 약자를 사용하는 사례다. 실제 제조 설비의 동작값이나 공정 조건은 분석하지 않는다.

## 28. IPC-CFX: 생산 시스템의 데이터 의미

IPC-2591의 공식 개요 [T08]와 ANSI 카탈로그 [T09]를 확인했다. 조사 당시 ANSI는 **IPC 2591-2026 v2.1**을 최신으로 표시했다. 개별 공장에서 어떤 버전을 사용 중인지는 J09만으로 확인되지 않는다.

CFX(Connected Factory Exchange)는 전자 조립 제조의 설비·공정과 상위 시스템 사이의 정보 교환을 표준화하는 목적의 규격이다.

| 데이터 종류 | 일반적인 의미 |
|---|---|
| Product identity | 생산품 식별 |
| Process status | 공정 단계 및 상태 |
| Quality result | 검사 결과와 조건 |
| Material identity | 자재 및 로트 |
| Equipment status | 생산 장비의 관측 상태 |
| Traceability | 제조·자재·검사 이력의 연결 |

위 목록은 정보 범주의 교육적 설명이며 실제 CFX 메시지 구조를 구현한 코드나 SpaceX의 공장 인터페이스 사양이 아니다. 최신 표준의 전체 유료 전문은 검토하지 않았다.

## 29. IPC-HERMES-9852, OPC UA, MQTT, MES

| 명칭 | 목적과 일반적인 범위 |
|---|---|
| IPC-HERMES-9852 | SMT 생산 장비 간 PCB 정보와 제조 흐름 관련 연동 표준 |
| SMEMA | 전통적인 장비 간 연결 방식/표준 계열 |
| IPC-CFX | 제조 공정과 상위 시스템의 정보 교환 |
| OPC UA | 산업 데이터의 의미 모델과 상호운용을 위한 프레임워크 |
| MQTT | 메시지 발행/구독을 사용하는 통신 프로토콜 |
| REST | 자원 중심 소프트웨어 인터페이스 설계 방식 |
| MES | Manufacturing Execution System, 생산 실행 및 이력 관리 |
| ERP | 기업 자원 및 업무 관리 |

Hermes의 공식 자료 [T10,T11]와 OPC Foundation의 공개 개요 [T12]를 대조했다. J09에 해당 용어가 등장하나 SpaceX가 모든 장비에 동일한 방식·버전·설정을 적용한다고 주장할 수 없다. 실제 공장 네트워크 및 설비에 연결하거나 탐색하는 방법은 포함하지 않는다.

## 30. MES와 제조 품질의 데이터 모델

~~~mermaid
flowchart TB
    A[제품 정의 및 개정] --> B[생산 자산 ID]
    M[자재·로트 정보] --> B
    B --> P[공정 결과 기록]
    B --> T[검사 결과 기록]
    P --> Q[품질 이력]
    T --> Q
    Q --> R[생산 및 품질 리뷰]
~~~

| 엔티티 | 키의 의미 | 관리해야 할 관계 |
|---|---|---|
| Product revision | 설계 개정 ID | 요구와 검사 |
| Material lot | 공급 및 자재 로트 | 사용된 생산품 |
| Unit | 개별 생산품 ID | 공정 및 결과 이력 |
| Process event | 개별 기록 ID | 해당 자산·공정 |
| Inspection result | 검사 자료 ID | 해당 자산·시험 방법 |
| Disposition | 품질 판단 기록 | 판단 근거와 책임 |

[A] 장비에서 나온 데이터가 DB에 도착했다는 사실이 완전한 제조 추적성을 의미하지 않는다. 제품과 자재, 결과의 식별이 연결되어야 하며 원인 불명의 중복과 결측은 별도로 표시해야 한다.

## 31. 데이터베이스와 트랜잭션

SQLite의 공식 문서는 단일 트랜잭션의 변경이 함께 반영되거나 함께 반영되지 않는 원자성의 의미를 설명한다 [T13].

| 원칙 | 일반적인 의미 |
|---|---|
| Atomicity | 하나의 논리적 변경이 모두 적용되거나 적용되지 않음 |
| Consistency | 정의된 제약 조건이 유지되는 상태 |
| Isolation | 동시 작업이 정의된 격리 규칙에 따라 동작 |
| Durability | 완료된 변경의 지속성에 관한 보장 |
| Foreign key | 관련 레코드의 참조 관계 |
| Unique key | 중복 식별자의 방지 |
| Audit history | 변경·결과의 이력과 출처 |

SQLite 예시는 일반 데이터베이스 원리의 학습 자료이며 SpaceX가 해당 DB를 사용한다는 증거가 아니다. 실습에서는 실제 생산 DB에 접근하지 않고 동일한 기본 원리를 가상 기록 검증으로 설명한다.

## 32. Idempotency와 중복 이벤트

[H] 가상 사무용 전자제품의 제조 이벤트 E01이 같은 내용으로 두 번 저장될 때 같은 기록을 하나로 세는 정책을 정의할 수 있다. 동일 ID에 서로 다른 제품/상태가 기록되면 두 번째 기록을 신뢰한다고 가정하지 않고 **충돌**로 구분한다.

| 상황 | 독립 실습의 처리 |
|---|---|
| 새 이벤트 ID | 고유 관측으로 집계 |
| 동일 ID와 동일 내용 | 중복 관측으로 표시 |
| 동일 ID와 다른 내용 | 충돌로 거절 |
| 미등록 제품 ID | 참조 무결성 오류 |
| 필수 필드 누락 | 입력 오류 |

이 규칙은 단순한 오프라인 교육 예시이며 실제 공장 이벤트의 네트워크 전달 방식이나 복구 구현은 아니다.

## 33. 생산 수율과 장비 가동 지표

| 지표 | 해석 |
|---|---|
| FPY | 최초 검사 합격 비율 |
| Final yield | 재작업 이후 최종 합격 비율 |
| WIP | 생산 중 재공품 |
| Cycle time | 정의한 제조 작업의 소요 시간 |
| Throughput | 기간 내 완료된 산출물 |
| OEE | 설비의 가용성·성능·품질의 곱으로 보는 일반 지표 |
| Traceability completeness | 필요한 이력 연결이 갖추어진 비율 |

[H] 가상 생산 설비에서 가용성 90%, 성능 95%, 품질 98%라면 단순 OEE=0.90×0.95×0.98=83.79%이다. 각 구성 요소의 정의와 기준 속도, 관측 기간이 합의되어야 의미가 있다. 실제 SpaceX 생산 설비의 OEE나 생산 수율은 공개 자료에서 확인되지 않았다.

## 34. 직무 간 협업에서 요구되는 검증 산출물

| 조직 | 전달할 증거 |
|---|---|
| Silicon design | 기능과 제품 개정 정보, 확인된 제한 |
| Platform software | 구성·버전·회귀 결과 |
| Validation | 측정 조건, 결과, 적용 범위 |
| Hardware/PCBA | 생산품 식별·보드 개정·제조 자료 |
| Manufacturing | 공정 상태 및 자재 추적성 |
| Quality | 불량 분류, 판단 근거, 예외 |
| Product/Operations | 실제 고객 제품의 관측 정보 |

각 팀이 사용하는 기록의 단위와 의미가 동일하지 않을 수 있다. 기술 리더는 숫자만 통합하는 것이 아니라 분모와 형상, 적용 범위, 데이터의 출처가 맞는지 확인해야 한다.

# Part V. 실행 가능한 독립 실습 및 전문 출처

## 35. 로컬 데이터 검증 실습의 구조

[spacex-test-evidence-lab.mjs](spacex-test-evidence-lab.mjs)에는 가상 지상 소비자 전자제품의 치수 결과, 계획 대비 관측 커버리지, 생산 이벤트 ID 중복 및 충돌, OEE 산술의 입력 검사를 구현한다.

~~~bash
node spacex-test-evidence-lab.mjs
~~~

Node.js 18 이상, 외부 라이브러리 없음. 실제 측정 장비 및 네트워크와 연결하지 않으며 비행·제어·실물 시험 실행이나 자동 승인에 사용하지 않는다.

### 35.1 오프라인 코드의 실제 실행 결과

작성 과정의 V8 JavaScript 실행 환경에서 저장한 코드와 동일한 함수 및 가상 입력을 직접 실행했다. Node.js CLI를 별도로 실행하거나 실제 계측기·회사 제품을 연결하지 않았다. 모든 측정값은 가상의 일반 지상 소비자 전자제품 치수 검사 예시이다. 수치 판정의 경계에서 부동소수점 오차를 피하기 위해 코드에서는 정수 µm 단위를 사용한다.

| 관측 및 계산 | 결과 |
|---|---:|
| 전체 계획 | 8 |
| PASS | 4 |
| FAIL | 1 |
| HOLD | 1 |
| UNKNOWN | 1 |
| NOT_RUN | 1 |
| 관측 커버리지 | 75.00% |
| 결정된 결과의 커버리지 | 62.50% |
| 전체 계획 대비 PASS | 50.00% |
| 결정된 결과 중 PASS 비율 | 80.00% |
| 가상 입력 제조 이벤트 | 3 |
| 고유 제조 이벤트 | 2 |
| 동일 내용 중복 이벤트 | 1 |
| 가상 OEE | 83.79% |

**자체 시험 35개 PASS / 0개 FAIL.** 경계값과 불확실성, 결측 및 미실행 구분, 정수 범위 초과, 잘못된 분모, 중복·충돌 이벤트 및 OEE 입력의 일관성을 검사했다.

35개 검사 결과는 프로그램 로직의 테스트 결과이며 제품 합격률, 회사의 실제 운영 수치, 생산 승인 또는 실제 실리콘 검증 성과가 아니다. 예제의 임의 치수 기준과 판정 규칙은 산업용·우주용 제품의 실제 규격을 나타내지 않는다.

## 36. 기술 리더 관점의 읽기 경로

| 직무 및 학습 주제 | 공개 근거 | 공부할 일반 기술 |
|---|---|---|
| Silicon validation | J01 | 특성 평가, RF·디지털 계측, 데이터 품질 |
| Linux platform | J02,J03,J04 | 커널·부트로더·메모리 및 디바이스 |
| Test automation | J05–J07 | 테스트 소프트웨어, 버전·기록·검증 |
| Consumer hardware | J08 | 전기·환경 시험의 목적 및 품질 |
| PCBA manufacturing | J09–J11 | SMT 개념, 데이터 모델과 MES |
| Metrology | T03–T06 | 계측 표준, 추적성 및 불확실성 |
| Software quality | T07,T13 | 테스트 방법, DB의 일관성과 오류 처리 |
| Industrial standards | T08–T12 | 제조 정보 교환 및 호환성 |

이 경로는 공개된 실제 업무의 기술을 학습 자료로 재구성한 것이며 채용 합격이나 특정 제품에 대한 업무 자격을 보장하지 않는다.

## 37. 공개 직무 및 공식 기술 자료

확인일 2026-12-29. 직무 페이지가 이후 만료되거나 변경될 수 있다. 아래 공개 직무는 조사 시점의 내용만을 반영한다. 회사 내부 소프트웨어, 시험 결과 및 실제 장비에는 접근하지 않았다. 표준의 유료 전문은 입수하지 않았다.

| ID | 출처 | 확인 범위 |
|---|---|---|
| J01 | [SpaceX ASIC Validation Engineer](https://job-boards.greenhouse.io/spacex/jobs/8997366002) | 실리콘 특성 평가·계측·고속 I/O |
| J02 | [SpaceX Embedded Software Engineer, OS/Platform](https://job-boards.greenhouse.io/spacex/jobs/8752935002) | Linux·Buildroot·U-Boot·자체 SoC |
| J03 | [SpaceX Embedded Software Engineer](https://job-boards.greenhouse.io/spacex/jobs/8960569002) | 일반 프로세서·소프트웨어·제품 검증 |
| J04 | [SpaceX Embedded Software Engineer, Laser Mesh Routing](https://job-boards.greenhouse.io/spacex/jobs/8852117002) | 시스템 소프트웨어, 공개 우대 기술 |
| J05 | [SpaceX Hardware Test & Automation](https://job-boards.greenhouse.io/spacex/jobs/8565155002) | 자동화 및 데이터 분석 |
| J06 | [SpaceX Software Engineer, Development Test](https://job-boards.greenhouse.io/spacex/jobs/8943795002) | 개발 및 자격시험 소프트웨어 |
| J07 | [SpaceX Software Development Test Engineer](https://job-boards.greenhouse.io/spacex/jobs/8675233002) | HIL/HITL 및 CI 시험 환경 |
| J08 | [SpaceX Sr. Electrical Test Development Engineer, Customer Hardware](https://job-boards.greenhouse.io/spacex/jobs/8700278002) | 소비자 전자제품의 시험 개발 |
| J09 | [SpaceX Manufacturing Engineer, PCBA, Computer Engineering](https://job-boards.greenhouse.io/spacex/jobs/8944674002) | SMT 및 MES 정보 교환 |
| J10 | [SpaceX Software Engineer, PCBA](https://job-boards.greenhouse.io/spacex/jobs/8584271002) | 제조 소프트웨어 |
| J11 | [SpaceX Software Engineer, Manufacturing Infrastructure](https://job-boards.greenhouse.io/spacex/jobs/8848613002) | 공장 소프트웨어 개발 방향 |
| J12 | [SpaceX Hardware Test Automation Engineer](https://job-boards.greenhouse.io/spacex/jobs/8945159002) | DAQ, 계측, 자동화 |
| J13 | [SpaceX Avionics Test Lab](https://job-boards.greenhouse.io/spacex/jobs/8974906002) | 환경 및 기능 검사 업무의 존재 |
| T01 | [Buildroot 2026.11 User Manual](https://www.buildroot.net/downloads/manual/manual.html) | 임베디드 Linux 빌드 시스템 |
| T02 | [Linux kernel DMA API documentation](https://www.kernel.org/doc/html/latest/core-api/dma-api.html) | DMA 주소의 개념 |
| T03 | [IVI Foundation](https://www.ivifoundation.org/) | 계측 표준 및 I/O |
| T04 | [IVI SCPI Standard](https://www.ivifoundation.org/About-IVI/scpi.html) | 계측 명령 언어의 일반 설명 |
| T05 | [IVI Specification Downloads](https://www.ivifoundation.org/specifications/) | VISA 및 계측 표준의 공개 목록 |
| T06 | [NIST Metrological Traceability](https://www.nist.gov/metrology/metrological-traceability) | 추적성·교정·불확실성 |
| T07 | [pytest parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html) | 공개 테스트 기능 |
| T08 | [IPC-2591 Connected Factory Exchange](https://www.electronics.org/ipc-2591-connected-factory-exchange-cfx) | 규격의 목적 |
| T09 | [ANSI IPC 2591-2026 v2.1](https://webstore.ansi.org/standards/ipc/ipc25912026v2) | 카탈로그에 표시된 버전 |
| T10 | [The Hermes Standard](https://www.the-hermes-standard.info/) | SMT 장비의 정보 교환 |
| T11 | [ANSI IPC HERMES-9852-2024](https://webstore.ansi.org/standards/ipc/ipchermes98522024) | 공개 카탈로그 |
| T12 | [OPC Foundation OPC UA](https://opcfoundation.org/about/opc-technologies/opc-ua/) | 정보 모델 및 상호운용 |
| T13 | [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html) | 트랜잭션 원자성 개념, 문서 범위는 rollback mode |
| T14 | [Linux and the Devicetree](https://docs.kernel.org/devicetree/usage-model.html) | 하드웨어 설명 데이터의 역할 |

## 38. 최종 기술 판단

SpaceX의 공개 직무를 보면 자체 ASIC의 성능을 실측하는 검증 역량, Linux 플랫폼의 개발, 다양한 전자제품의 시험 환경, PCBA 생산과 데이터 추적이 별도의 전문 업무이면서 연결되어 있음을 확인할 수 있다. 이 구분이 기술 리더의 시선이다.

**가장 중요한 질문은 결과가 PASS인가가 아니라 어떤 제품 구성과 측정 조건 및 검증 범위에서 PASS였는가이다.** 해당 증거가 실제 다른 제품·형상·고객 환경에 적용되는지도 별도 판단해야 한다.

이 글의 일반 설계 개념과 오프라인 가상 데이터의 결과는 실제 SpaceX의 비공개 시험·반도체 회로·공장 구현·제품 자격을 증명하지 않는다. 공개 채용 공고 및 표준을 기반으로 독립적인 실무 학습 자료를 작성했다.

[항공우주 목차](README.md) · [오프라인 실행 코드](spacex-test-evidence-lab.mjs)
