# Rattle 복합 복구 계약 증명 기록 | 2026-12-26

GitHub-hosted Ubuntu 24.04 Linux x86-64, Bazel 9.3.1. 공식 Rattle source commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, community prebuilt compiler SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. 독립 컴파일러 재빌드는 수행하지 않았습니다.

| 대상 | 증명 활성 빌드 | 실제 정상 실행 | 구체 비교식 | 변이 검사 |
|---|---|---|---:|---|
| credits | PASS | PASS | 5 | release 사후 조건 거절 확인 |
| epoch | PASS | PASS | 5 | cancel 사후 조건 거절 확인 |
| ranges | PASS | PASS | 8 | 테스트 스크립트 AssertionError, 미수행 |

전체 워크플로는 ranges 변이 생성 스크립트의 오류 때문에 failure로 끝났습니다. 세 정상 모델의 성공은 각 대상의 별도 빌드 및 run 이후 출력한 marker로 확인했습니다. 두 변이의 정상적인 증명 거절도 실제 진단과 사후 조건으로 확인했습니다. 실패한 범위 변이 실험을 성공으로 표시하지 않았습니다.

```text
PROVED_AND_EXECUTED credits
error: `impl-Credits-release` has goals that its tactic doesn't prove
goal returns, line 38 : ⟦self.new ≡ (self.old.0, self.old.1 - count)⟧
MUTANT_PROOF_REJECTED credits

PROVED_AND_EXECUTED epoch
error: `cancel` has goals that its tactic doesn't prove
goal returns, line 50 : ⟦result ≡ pending.0 + 1⟧
MUTANT_PROOF_REJECTED epoch

PROVED_AND_EXECUTED ranges
AssertionError
```

마지막 AssertionError는 Python 변이 생성기의 assertion이며 Rattle의 증명 거절이 아닙니다. 실제 반환 표현 "(start + chunk, remaining - chunk)"이 계약과 본문에 모두 존재해 변경 위치의 유일성이 성립하지 않았습니다.

## 정상 검증 소스 해시

```text
ea5c03ac72d50565d704d4bb619237f8cdbd0f1f72f91c49762e66521e9a6126  .bazelversion
a50599d900bc7916c1a69ff54392763eb6450ec0364e47f2992af108878fce2a  MODULE.bazel
281c9396cb584916462729a7a50a7487c234f8b014e9272b949f188baebd3ee1  credits/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  credits/proofs/Lib.antt
6b99cdea0b18f1402d9aaf9eb390b9f6c6333582a5bac5ea706c32a6ecd4f671  credits/src/main.rt
27414eec10bc3dd55cc411e1e93f12cef8b124e4bbce4a7a830f7676dc293124  epoch/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  epoch/proofs/Lib.antt
e5a84b3be37b4cdd3830bfd88178873bc82275ef5f20ca23357ea00d48df60f9  epoch/src/main.rt
ebef13845f6377c83028f38d102df7cb587ce169d30bdd042233984619a44fac  ranges/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  ranges/proofs/Lib.antt
88129d80acfc7768907d2043a6dc7f7194dccf72a0ce03dc0049d467f7c6a431  ranges/src/main.rt
```

게시한 정상 소스의 11개 파일을 빌드 전 기록된 SHA-256과 대조했습니다. 런타임 비교식과 형식 계약은 서로 다른 검증 층이며, 이 자료는 실제 장치 DMA 및 물리 복구의 시험이나 제품 인증이 아닙니다.
