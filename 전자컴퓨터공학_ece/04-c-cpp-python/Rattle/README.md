# Rattle | 형식 명세와 실행 검증

[상위 언어 학습](../README.md) · [Rust 학습](../Rust/README.md) · [실제 검증 기록](VALIDATION.md)

Rattle의 Rust와 유사한 실행 코드와 AnTT 논리 명세를 함께 읽고, 함수가 전제하는 조건과 반환값 또는 상태 변화의 보장을 구분합니다. 여기서는 공식 소스의 특정 커밋을 기준으로 직접 작성한 연습 예제를 실제 증명 활성 빌드와 실행으로 확인했습니다. AI 지원으로 작성된 학습 자료이며 Anthropic의 공식 튜토리얼이나 외부 채점 기록은 아닙니다.

## 학습 순서

| 번호 | 주제 | 자료 |
| --- | --- | --- |
| 01 | 정수의 안전한 확장 변환 | [기본 계약](01-기본계약_basic-contracts.md) |
| 02 | 증가 연산과 오버플로 사전 조건 | [기본 계약](01-기본계약_basic-contracts.md) |
| 03 | 버퍼 범위와 끝 주소 증명 | [기본 계약](01-기본계약_basic-contracts.md) |
| 04 | 언더플로 없는 뺄셈 | [기본 계약](01-기본계약_basic-contracts.md) |
| 05 | 두 배 연산의 입력 제한 | [기본 계약](01-기본계약_basic-contracts.md) |
| 06 | 상수의 결과 계약 | [계약과 증명 II](contracts/README.md) |
| 07 | 정수 나눗셈과 몫 | [계약과 증명 II](contracts/README.md) |
| 08 | 나머지와 정렬 | [계약과 증명 II](contracts/README.md) |
| 09 | 좁히는 정수 변환 | [계약과 증명 II](contracts/README.md) |
| 10 | 가변 제수 | [계약과 증명 II](contracts/README.md) |
| 11 | 두 배 연산의 범위 | [계약과 증명 II](contracts/README.md) |
| 12 | 분기별 보장 | [계약과 증명 II](contracts/README.md) |
| 13 | 공유 참조의 now | [계약과 증명 II](contracts/README.md) |
| 14 | 가변 참조의 old/new | [계약과 증명 II](contracts/README.md) |
| 15 | prove!의 중간 의무 | [계약과 증명 II](contracts/README.md) |

## Rattle의 주요 표현

| 표현 | 의미 |
| --- | --- |
| `requires { P }` | 검증된 호출자가 입증할 사전 조건입니다. 자동 런타임 검사가 아닙니다. |
| `ensures { Q }` | 반환한다면 결과 또는 상태가 만족하는 사후 조건입니다. |
| `result` | 사후 조건에서 반환값을 나타냅니다. |
| `≡` | AnTT 명세에서 사용하는 등식입니다. 실행 코드의 `==`와 구별합니다. |
| `#[total]` | 문서의 실행 모델에서 panic이 없고 스레드 기아가 없으면 종료함을 요구합니다. 모든 시스템 자원 고갈까지 막는다는 뜻은 아닙니다. |
| `x.now`, `x.old`, `x.new` | 참조 대상의 논리적 값, 가변 차용 전후 상태를 표현합니다. |
| `prove! { P }` | 코드 중간에 논리적 사실을 입증하는 의무를 추가합니다. |
| `proofs/Lib.antt` | 이 예에서는 기본 증명 tactic인 auto를 지정합니다. |

증명은 계약의 정확성에 의존합니다. 예를 들어 상한만 요구하는 clamp100의 계약은 출력값이 100 이하임을 보장하지만 그것만으로 일반적인 clamp의 모든 의미를 명세하지는 않습니다. 런타임 예제는 별도의 구체적 입력을 검사합니다.

## 재현

공식 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`의 Rattle 도구 및 Bazel 9.3.1이 필요합니다. 공식 설치 설명에 따라 준비한 Rattle Bazel 작업 공간의 절대 경로를 RATTLE_WORKSPACE에 지정한 뒤 이 디렉터리에서 실행합니다.

```bash
bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" //:practice
bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" //:practice
bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" //contracts:contracts
bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" //contracts:contracts
```

두 실행 파일은 모든 내부 비교가 성공하면 종료 상태 0을 반환합니다. 검증 당시 Core 중심 빌드를 사용하여 전체 표준 라이브러리 빌드와 분리했습니다. 실행 소스 15개 함수의 형식 증명 및 두 실행 파일의 정상 종료를 확인했습니다. 초기 5개 함수 중 2개는 하나의 구체적 런타임 입력만 실행했으며 문서의 두 번째 입력은 계약에서 도출한 연습값으로 명시했습니다.

## 고급 학습

[복합 산술·선형 타입·직접 증명·반복문 불변식](고급증명_advanced-proofs/README.md)에서 독립적인 산술 명세, 구조체의 Model과 ghost 필드, 선형 자원 소비, 직접 작성한 AnTT 증명, 반복문 종료 측도, Trait 계약, DMA 범위 분할·순환 큐 및 선형 버퍼 수명 주기를 다룹니다. 실제 증명 활성 빌드와 실행에 성공한 독립 대상만 연결합니다.

[복합 복구 계약: 크레딧·세대 번호·버퍼 분할](복구계약_recovery-lab/README.md) — 고정 용량의 자원 보존과 선형 reset 복구, 여러 범위 연산의 합성을 증명합니다. 최초 세 정상 모델과 후속 방어적 완료 보고 모델의 증명·실행 및 네 변이의 정적 거절을 확인했습니다. 초기 범위 변이 생성기 오류와 후속 성공은 별도 기록했습니다.

## 후속 학습 범위

Trait 법칙, 비동기 계약, 락 순서, unsafe 및 외부 함수의 증명은 별도의 학습 범위입니다. 비동기 예제는 Future의 Drop 경로 증명 의무를 해결하지 못해 아직 공개 성공 목록에 포함하지 않았습니다. 모든 Rattle 프로그램이나 실제 장치 동작의 증명을 의미하지 않습니다.

## 공식 자료

- [공식 저장소](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
- [Guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
- [Threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
