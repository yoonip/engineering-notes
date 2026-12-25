# Rattle 복합 시스템 계약 추가 검증 | 2026-12-25

공식 Rattle 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`에 대응하는 커뮤니티 사전 빌드 바이너리 SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`를 검사했습니다. Linux x86-64 GitHub-hosted runner, Bazel 9.3.1, 증명 활성 빌드입니다. 컴파일러를 별도로 소스에서 재빌드하지는 않았습니다.

| 독립 대상 | 주제 수 | 런타임 비교식 | 관측 결과 |
|---|---:|---:|---|
| arithmetic | 8 | 23 | PROVED_AND_EXECUTED |
| generic_async (Trait만) | 1 | 2 | PROVED_AND_EXECUTED |
| ring_contract | 3 | 9 | PROVED_AND_EXECUTED |
| dma_lifecycle | 1 | 5 | PROVED_AND_EXECUTED |
| async_value | 제외 | 미실행 | 증명 실패 |

초기 실행에서 발생한 Bool import 누락은 std.Bool의 Bool import 추가로 수정했습니다. Trait의 선언에 total을 직접 붙였던 문제는 구현의 종료 계약과 호출 대상의 total_if/panics_only_if를 일반 호출 함수가 전달하는 구조로 수정했습니다. 두 대상 모두 실제 재검증을 통과했습니다.

async_value는 별도의 실행 대상으로 분리했으나 poll_value의 Future Drop 경로에서 drop-future-allowed 증명 의무를 해결하지 못했습니다. 전체 스테이징 워크플로의 결론은 failure입니다. 실패한 소스는 공개하지 않았고, 각각 독립적으로 증명과 실제 실행을 성공한 네 대상만 이 자료에 포함합니다.

## 실제 실행 로그 발췌

```text
PROVED_AND_EXECUTED arithmetic
PROVED_AND_EXECUTED generic_async
error: `poll_value` has goals that its tactic doesn't prove
goal drop-future-allowed
FAILED_TARGET async_value
PROVED_AND_EXECUTED ring_contract
PROVED_AND_EXECUTED dma_lifecycle
```

성공한 네 실행 대상은 main의 39개 비교식을 평가하여 종료 코드 0을 반환했습니다. 형식 증명은 입력 전제와 명세의 수학적 관계를 검사하는 별도 단계입니다. DMA 모형은 선형 토큰의 소비와 상태/ID/길이 보존을 다루며 장치의 실제 전송, 전역 자원 할당기, MMIO, cache coherency 및 동시성까지 증명하지 않습니다. 링의 점유량 모델은 빈 슬롯을 하나 유지하는 큐의 산술 계약입니다.

## 검증 당시 소스 및 빌드 설정 SHA-256

```text
ea5c03ac72d50565d704d4bb619237f8cdbd0f1f72f91c49762e66521e9a6126  .bazelversion
70eb412845843f5e37e9da189af1f054a9d24110cd609d926dc642c05ad54b7c  MODULE.bazel
66ab5f0495f0db0016795d25b7aef8edc1efccbaa7b13b70777dad0a4390fd0f  arithmetic/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  arithmetic/proofs/Lib.antt
3d7892e5ffbb0ad6596bd959bc3552f796da7415e48d693fcbc3477329dfa172  arithmetic/specs/Lib.antt
a6f7336901a14aea0ce4706d82f252376d77ec3aa3720265e4aba96dd737f2d3  arithmetic/src/main.rt
63ff8d2f8c3478712d48e16dd52a6f3184c50cba6ecf4efba1a1ec2dccd54c65  dma_lifecycle/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  dma_lifecycle/proofs/Lib.antt
7c2573302c8d2ad3396966ee4eca711ae656ad6063d407684dccae87969d4d84  dma_lifecycle/src/main.rt
790bbf1e1d943f49c31accd0f6900a39c18dfcff5d96dcb64dd4b09757ae941f  generic_async/BUILD.bazel
2424b0c1ff7beb7598c10cd1ad5c12ba502e3e56764f34bdae0fcb9377bf81a4  generic_async/proofs/Lib.antt
c6534e3cebb4741a1c6215f3aa6720d2dd82c37cf3310aa811d6a1a7bc3ada0a  generic_async/src/main.rt
a3db7919610b63eb7e579b297094fc229673d4c06bd47e9dfe87569ef04a4bfc  ring_contract/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  ring_contract/proofs/Lib.antt
f8bc701183a987e31223826497505760312e1e12e94461d60899340b03a6c07f  ring_contract/specs/Lib.antt
42ca8db7aff484001efa4e233dbc07ec36ef9adaaca1a852a6a59405ed23a9bc  ring_contract/src/main.rt
```

성공 대상의 소스 14개 파일을 로그와 대조한 뒤 게시했고 공통 MODULE.bazel 및 .bazelversion은 기존 검증본과 같습니다. 초기의 [검증 기록](VALIDATION.md)은 그대로 유지합니다.
