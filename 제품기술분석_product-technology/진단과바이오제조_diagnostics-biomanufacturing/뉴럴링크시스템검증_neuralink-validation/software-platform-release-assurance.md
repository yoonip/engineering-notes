# Neuralink 개발 플랫폼: SDK·Bazel·Nix·HITL·소프트웨어 공급망 및 의료기기 보증

**2026-12-28 | Software Infrastructure / Product Assurance Lead 관점.** [통합 목차](README.md). 공개 채용 자료에 나타난 개발 플랫폼 기술과 안전한 소프트웨어 생명주기 개념을 분석한다. 특정 회사의 네트워크, 인증 설정, 장치 접근 방법, 보안 약점, 공격·검증 절차를 조사하지 않았다. 실제 환경과 독립적인 일반 품질 및 방어적 보안 설계 리뷰다.

## 1. 공개 직무에서 확인되는 업무와 스택

| 공개 자료 | 확인한 업무 | 한계 |
|---|---|---|
| Implant Software [S1] | 이식 장치·충전기 SDK, 빌드 도구, 생산 검사, 설계 검증, 기록·상태 관측 | 실제 SDK API 및 장치 구현 미확인 |
| Infrastructure [S2] | 개발 빌드, HITL 기반, on-premise와 클라우드 인프라 | 실제 배포 구성 미확인 |
| Infrastructure Intern [S3] | Rust·Python, Bazel·Nix, Terraform, Kubernetes, GitLab CI, AWS, Ubuntu·Fedora | 현재 구체적 버전·사용량 미확인 |
| BCI Applications [S4] | Python·Rust·Swift·TypeScript, Bazel, SwiftUI 등 | 제품별 코드·사용자 자료 미확인 |

공개 채용 기술 목록은 조직의 기술 역량과 업무를 보여준다. 전체 기술이 모든 제품에 적용된다는 의미가 아니며 사내 구조나 보안 상태를 추정하지 않는다.

## 2. 왜 SDK와 시험 플랫폼이 필요한가?

SDK(Software Development Kit)는 여러 응용 소프트웨어에 공통 기능을 제공하는 경계를 구성한다. API는 사용자가 볼 수 있는 호출 계약이며 SDK는 문서·라이브러리·예제·검증 도구 등을 포함할 수 있다. 동일 장치에 여러 시험 및 운영 애플리케이션이 연결될 때 인터페이스 버전과 결과 해석의 일관성이 중요하다.

```mermaid
flowchart LR
 A[승인된 기능 명세] --> B[공통 SDK 계약]
 B --> C[연구용 앱]
 B --> D[생산 검사 앱]
 B --> E[설계 검증 도구]
 B --> F[상태 관측 및 기록]
 C --> G[독립 근거 관리]
 D --> G
 E --> G
 F --> G
```

위는 일반 품질 시스템의 개념도이며 Neuralink 실제 SDK 구조가 아니다.

| 개념 | 일반 역할 | 검토 질문 |
|---|---|---|
| API contract | 입력·출력·오류 정의 | 버전 호환성이 명확한가? |
| Serialization | 구조화 데이터 표현 | 범위·단위·schema version |
| Compatibility | 버전 간 동작 관계 | 지원 범위가 검증됐는가? |
| Recorder | 측정·이벤트 기록 | 결측과 시각을 보존하는가? |
| Monitoring | 서비스 상태 요약 | 알림과 실제 기능을 구분하는가? |
| Test adapter | 모의 대상과 시험 연결 | 실제 대상과 모델 차이를 기록하는가? |
| Audit record | 변경 및 근거 추적 | 책임과 변경 이력이 남는가? |

## 3. 빌드의 재현성과 hermeticity

```mermaid
flowchart LR
 A[소스 및 설정 revision] --> B[선언한 의존성]
 B --> C[고정된 도구체인]
 C --> D[빌드]
 D --> E[산출물 digest 및 provenance]
 E --> F[검증 및 검토]
 F --> G[승인된 배포 결정]
```

Hermetic build는 빌드에 영향을 미치는 입력을 선언하고 환경의 비의도적 영향을 줄이는 개념이다. Deterministic build는 같은 입력에서 같은 산출물을 생성하는 성질이다. 완전히 선언된 입력이라도 빌드 시간, 난수, 도구의 비결정적 동작이 산출물에 포함될 수 있다. 두 개념은 관련 있지만 동일하지 않다.

| 기술 | 일반적 역할 |
|---|---|
| Bazel | 대상·의존성 그래프 및 빌드 실행 |
| Nix | 선언된 패키지·환경 및 의존성 |
| GitLab CI | 빌드 및 시험 워크플로 실행 |
| Docker | 프로세스·환경 배포 단위 |
| Kubernetes | 컨테이너화된 서비스 운영 |
| Terraform | 선언형 인프라 자원 관리 |
| Rust/Python | 시스템 도구 및 자동화 |
| Linux | 빌드·운용 플랫폼 |

이 표는 공개 직무의 도구 명칭과 역할을 일반적으로 설명한다. 실제 회사의 구성 파일이나 접근 정보를 제공하지 않는다.

## 4. CI와 물리 시험 자원의 차이

일반 소프트웨어 테스트는 여러 작업자가 병렬로 실행할 수 있지만 물리 시험 장비는 수량·상태·교정·유지관리의 제약을 받는다. HITL 워크플로에서 장비의 유효 상태와 시험 결과를 분리해야 한다.

| 문제 | 검토할 정보 |
|---|---|
| 시험대 부족 | 대기 시간과 시험 예약 |
| 장비 교정 만료 | 유효한 장비 목록 및 교정 근거 |
| 실행 환경 불일치 | software / fixture / device revision |
| 결과 누락 | 시험 계획 대비 실제 완료 |
| flaky test | 동일 조건 반복의 결과 변동 |
| 시험 중단 | 중단과 요구 실패의 구분 |
| 회귀 | 동일한 데이터 및 조건에서 비교 |
| 물리 장비 고장 | 검사 대상 오류와 장비 오류 구분 |

가상 연구소의 소프트웨어 시험이 8개이고 각 10분이며 4개 독립 작업자가 완전 병렬 실행할 수 있다면 20분이다. 물리 시험대가 한 개라면 동일 시간 가정에서도 80분이다. 병렬 실행 비용과 교정·준비·대기·장치 공유는 생략한 산술이다.

## 5. 상태 관측과 운영 품질

```mermaid
flowchart TD
 A[일반 테스트 실행] --> B[Metrics]
 A --> C[Logs]
 A --> D[Traces]
 B --> E[버전 및 시험 ID와 연계]
 C --> E
 D --> E
 E --> F[독립 품질 검토]
```

Metrics는 수치 요약, logs는 개별 사건, traces는 분산 작업의 시간적 관계에 관한 자료다. Metric이 양호하더라도 결측 자료가 많거나 중요 사건이 기록되지 않았으면 증거가 불완전하다.

| 지표 | 의미 | 제한 |
|---|---|---|
| Success rate | 완료된 기능 또는 시험의 성공률 | 계획한 분모를 명시 |
| Availability | 정의된 서비스의 사용 가능 시간 | 임상 기능 가용성 전체와 다름 |
| Error budget | 정의된 서비스 목표의 오류 여유 | 안전 중요 요구를 임의로 완화할 수 없음 |
| MTTR | 문제의 평균 복구 시간 | 복구 정의 및 미해결 사건 |
| Tail latency | 상위 지연 분포 | 결측 및 중단 구간 포함 필요 |
| Coverage | 기록 또는 검사 범위 | 위험 근거의 충분성 별도 |

## 6. 2026 FDA 사이버보안 지침과 품질 시스템

FDA의 2026년 2월 최종 지침 [S5]은 의료기기 사이버보안 설계·라벨링·시장 제출 문서 및 FD&C Act Section 524B 관련 권고를 다룬다. 2025-06-27판을 대체한 개정판이다. 공개 페이지의 소개를 검토했으며 본문 PDF의 상세 요구를 직접 분석하지 않았다. 특정 Neuralink 장치의 법적 분류, 규정 준수 여부, 보안 검증 결과를 확인한 것은 아니다.

NIST SSDF v1.1 [S6]은 소프트웨어 생명주기에 보안 개발 관행을 통합하는 일반 가이드다. 실제 기업에서 어떻게 적용할지는 제품 범위와 품질 절차에 따라 판단한다.

| 방어적 품질 영역 | 리드가 확인할 근거 |
|---|---|
| Asset inventory | 관리되는 소프트웨어와 책임 경계 |
| SBOM | 외부 구성 요소 및 버전의 문서화 |
| Provenance | 출처·빌드·검토 이력 |
| Least privilege | 정당한 역할에 필요한 접근 범위 |
| Data minimization | 필요한 데이터만 수집 및 보존 |
| Integrity | 승인된 변경과 배포의 근거 |
| Confidentiality | 승인 범위에 따른 자료 보호 |
| Availability | 정당한 사용 기능의 지속성 |
| Vulnerability handling | 승인된 보고·평가·개선 절차 |
| Update governance | 변경의 위험 및 검증 근거 |
| Privacy | 사용 동의 및 개인정보 목적 제한 |
| Postmarket quality | 승인된 장기 품질 및 안전 감시 |

이 문서는 회사 제품에 대한 침투 테스트, 취약점 재현, 악용, 디버그 접근·우회 또는 장치 통신 절차를 제공하지 않는다. SBOM은 소프트웨어 구성표이며 안전성 또는 취약점 부재의 인증서가 아니다.

## 7. 연구 데이터를 다루는 개인정보 설계

신경 신호·음성·사용 기록은 개인에 관한 정보를 담을 가능성이 있다. 비식별화는 단순히 이름을 지우는 것 이상의 검토가 필요하다. 목적 제한, 보존기간, 접근 승인, 공개 범위, 연구 동의와 품질 감사를 구분한다.

```mermaid
flowchart LR
 A[승인된 목적] --> B[필요한 최소 자료]
 B --> C[승인된 접근 및 보존]
 C --> D[검토된 분석 결과]
 D --> E[공개 가능 범위의 독립 심사]
```

학습 성능 향상이라는 목적이 데이터의 모든 활용을 자동으로 정당화하지 않는다. 데이터 플랫폼에서 분석자가 자료를 볼 수 있는 것과 환자 자료의 활용이 승인된 것은 다르다.

## 8. 릴리스 증거와 책임

| ID | 검토 항목 | 산출물 |
|---|---|---|
| S01 | 요구 명세 | 승인된 기능과 경계 |
| S02 | API 버전 | 호환성 근거 |
| S03 | 소스 | revision 및 review |
| S04 | 빌드 환경 | toolchain 및 의존성 |
| S05 | 산출물 | hash와 provenance |
| S06 | 구성요소 | SBOM 및 책임 |
| S07 | 단위·통합 시험 | 결과 및 조건 |
| S08 | 물리 시험 | fixture·장치·교정 |
| S09 | 데이터 관리 | 목적 제한 및 동의 |
| S10 | 관측·기록 | 누락·오류·시간 |
| S11 | 이상 및 미해결 문제 | 기록과 위험 검토 |
| S12 | 변경 영향 | 영향 범위와 재검증 |
| S13 | 승인 | 독립 권한 및 결정 |
| S14 | 운영 및 지원 | 품질 감시 근거 |
| S15 | 보안 관리 | 방어적 품질 기록 |
| S16 | 문서 보존 | 버전·책임·추적성 |

## 9. 출처 및 한계

- [S1] [Neuralink Software Engineer, Implant](https://job-boards.greenhouse.io/neuralink/jobs/6569010003).
- [S2] [Neuralink Software Engineer, Infrastructure](https://job-boards.greenhouse.io/neuralink/jobs/6584996003).
- [S3] [Neuralink Software Engineer Intern, Infrastructure](https://job-boards.greenhouse.io/neuralink/jobs/5469298003).
- [S4] [Neuralink BCI Applications](https://job-boards.greenhouse.io/neuralink/jobs/6596365003).
- [S5] [FDA Cybersecurity in Medical Devices, February 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/cybersecurity-medical-devices-quality-management-system-considerations-and-content-premarket).
- [S6] [NIST SP 800-218 SSDF v1.1](https://csrc.nist.gov/Pubs/sp/800/218/Final).
- [S7] [FDA QMSR](https://www.fda.gov/medical-devices/postmarket-requirements-devices/quality-management-system-regulation-qmsr).

실제 Neuralink의 네트워크나 클라우드 구성, SDK 원본, 보안 구조와 평가, SBOM, CI 설정, 내부 시험 결과 또는 환자 기록에 접근하지 않았다. 공개 자료와 일반 방어적 소프트웨어 품질 원칙을 연결한 독립 리뷰다.
