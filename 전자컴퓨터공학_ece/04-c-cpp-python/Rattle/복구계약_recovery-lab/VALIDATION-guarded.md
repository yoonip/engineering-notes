# 방어적 완료 계약과 범위 변이 재검증 | 2026-12-26

Linux x86-64 GitHub-hosted runner, Bazel 9.3.1, 공식 Rattle 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`, 커뮤니티 사전 빌드 컴파일러 SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. 별도 소스 재빌드는 하지 않았습니다.

| 대상 | 정상 증명/실행 | 비교식 | 변이 |
|---|---|---:|---|
| ranges | PASS | 8 | advance_window의 returns 목표에서 거절 |
| guarded | PASS | 11 | remaining_after의 returns 목표에서 거절 |

기존 ranges 실험은 변이 문자열이 계약과 본문에 모두 나타나 Python selector가 중단됐습니다. 이번 실행은 개행 및 함수 본문의 종료 괄호를 포함해 변경 위치를 유일하게 식별하고 계약을 유지했습니다. guarded에서는 정상 분기의 뺄셈만 변경했습니다. 전체 후속 CI 결론은 success입니다.

```text
PROVED_AND_EXECUTED ranges
error: `advance_window` has goals that its tactic doesn't prove
goal returns, line 24 : ⟦result ≡ (start + chunk, remaining - chunk)⟧
MUTANT_PROOF_REJECTED ranges
PROVED_AND_EXECUTED guarded
error: `remaining_after` has goals that its tactic doesn't prove
goal returns, line 36 : ⟦result ≡ specs.remaining active_epoch report_epoch requested bytes⟧
MUTANT_PROOF_REJECTED guarded
```

검증 당시 파일 SHA-256:

```text
ea5c03ac72d50565d704d4bb619237f8cdbd0f1f72f91c49762e66521e9a6126  .bazelversion
a50599d900bc7916c1a69ff54392763eb6450ec0364e47f2992af108878fce2a  MODULE.bazel
0639ba0c3d8776a37d48a678cc4d4b7380ef551f6fda05bad9c99a2cecf2cf9f  guarded/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  guarded/proofs/Lib.antt
4f9ff3e1b4fbe75d0ace8c9eee89b0f997b4d179e215ffee3eddedb85eb4b39c  guarded/specs/Lib.antt
a2e9dbf6754297729956612f7bf160688a3e547c324ec9d5ddab422597a90f74  guarded/src/main.rt
ebef13845f6377c83028f38d102df7cb587ce169d30bdd042233984619a44fac  ranges/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  ranges/proofs/Lib.antt
88129d80acfc7768907d2043a6dc7f7194dccf72a0ce03dc0049d467f7c6a431  ranges/src/main.rt
```

새 guarded 소스 4개와 기존 ranges 실행 소스의 실제 해시를 대조했습니다. 공통 설정 및 ranges의 기존 검증 기록 해시와도 일치함을 확인했습니다. [최초 실험 기록](VALIDATION.md)은 변경하지 않았습니다. 이 검증은 실제 하드웨어나 DMA를 실행한 결과가 아닙니다.
