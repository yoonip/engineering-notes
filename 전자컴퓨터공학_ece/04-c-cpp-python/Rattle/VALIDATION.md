# Rattle 실제 증명 및 실행 검증

2026-12-25, GitHub-hosted Ubuntu 24.04 x86-64, Bazel 9.3.1, 메모리 약 7.7GiB 및 스왑 18GiB. Rattle 공식 소스는 `3237c1496bb7566637d2bacf51c67d8c984d4e56`에 고정했습니다. 커뮤니티에서 배포한 사전 빌드 컴파일러를 사용했으며 공식 소스 커밋과 바이너리 SHA-256을 검사했습니다. 이 자체는 컴파일러를 독립적으로 소스에서 재빌드했다는 의미가 아닙니다.

- 설치 도구: [CS21B043/setup-rattle 고정 커밋](https://github.com/CS21B043/setup-rattle/tree/0069ff7064be094048f5adb7eee196dafb251533)
- 컴파일러 SHA-256: `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`
- 증명 활성 빌드: //:practice, //contracts:contracts 성공.
- 런타임: 두 실행 파일 모두 종료 상태 0.
- 부정 검사: increment가 x+1 대신 x를 반환하도록 변경하면 증명 단계에서 실패합니다.
- 이전 전체 std 빌드는 제한 시간에 도달했습니다. Core 중심으로 분리하고 임시 호스팅 러너에 스왑을 추가하여 최종 실행에 성공했습니다.

## 실제 로그 발췌

```text
RATTLE_BASIC_PROVED_BUILD_AND_RUNTIME_PASS
error: `increment` has goals that its tactic doesn't prove
goal returns, line 15 : ⟦result ≡ x + 1⟧ where x = args.x, result = args.x
ERROR: Build did NOT complete successfully
RATTLE_MUTANT_REJECTED_DIAGNOSTICS_REVIEW_REQUIRED
RATTLE_CONTRACTS_PROVED_BUILD_AND_RUNTIME_PASS
```

부정 검사는 원본을 임시로 복사하고 변경한 구현만 검사한 뒤 원래 소스를 복원했습니다. 공개 소스는 성공한 양성 검사의 코드입니다. 검증 원본 실행 기록은 저장소 소유자가 접근 가능한 별도 검증 저장소에 있습니다.

## 검증 당시 SHA-256

```text
f861ac80a0b0fb2042a1fd71e91b475a3b3115cdc8e73fda9f436afb5021e950  src/main.rt
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  proofs/Lib.antt
940681c4840e28c043e5be508868032e5cfe7b3f8a6808118d2f003db04868fc  BUILD.bazel
05b070a1b3ce1a75cabf0eb912ebf3a6c7ce19b7c4691a45b6e92576a32fae8e  MODULE.bazel
ea5c03ac72d50565d704d4bb619237f8cdbd0f1f72f91c49762e66521e9a6126  .bazelversion
8f587d504555379191583e0136c6c1894fbb210b6efcc184256b71a50aa1badb  contracts/src/main.rt
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  contracts/proofs/Lib.antt
6de1faa8e41dd54c1296d0801b0a298d0a0fb1d3ecae93ceb4a612f0825a02d3  contracts/BUILD.bazel
```

## 범위 및 한계

검증 자체는 Rattle/AnTT의 논리와 도구에 의존합니다. 함수의 명세가 실무 요구사항을 충분히 표현하는지, 하드웨어·OS·외부 코드가 해당 가정을 만족하는지는 별도의 문제입니다. 실제 MCU·PCIe·DMA·커널 드라이버 검증, 전체 std의 재검증, 안전 인증을 수행한 결과가 아닙니다. 계약을 만족하지 않는 임의 입력에 대한 런타임 거절 검사와 계약을 만족하는 모든 호출에 대한 형식 증명은 구별해야 합니다.
