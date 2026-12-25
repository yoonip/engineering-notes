# Rattle 고급 증명 및 실행 기록 | 2026-12-25

GitHub-hosted Linux x86-64에서 공식 Rattle 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`, 커뮤니티 사전 빌드 컴파일러 SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`, Bazel 9.3.1로 증명 활성화 빌드와 실제 실행을 진행했습니다. 컴파일러의 독립 소스 재빌드는 수행하지 않았습니다.

| 대상 | 학습 주제 | 런타임 비교식 | 실제 결과 |
|---|---:|---:|---|
| ownership | 6 | 13 | PROVED_AND_EXECUTED |
| manual | 2 | 5 | PROVED_AND_EXECUTED |
| loops | 3 | 9 | PROVED_AND_EXECUTED |

전체 스테이징 워크플로의 결론은 실패입니다. 별도 빌드 대상 arithmetic은 Bool import 누락, generic_async는 trait method의 종료/패닉 계약 위치 제약으로 실패했습니다. 세 성공 대상은 서로 독립적으로 빌드하고 실행했으며, 각 대상의 명시적인 성공 표시와 실행 종료를 확인했습니다. 이 기록은 그 세 대상만 다룹니다. 실패 대상의 코드는 이 과정에서 제외했습니다.

```text
PROVED_AND_EXECUTED ownership
PROVED_AND_EXECUTED manual
PROVED_AND_EXECUTED loops
```

27개의 비교식은 세 프로그램의 main에 들어 있는 구체적 검사이며, 형식 증명은 그 비교식의 실행과 별도로 함수 계약 및 해당 불변식을 확인합니다. 보드 실측은 포함하지 않습니다.

## 검증 소스 SHA-256

```text
ea5c03ac72d50565d704d4bb619237f8cdbd0f1f72f91c49762e66521e9a6126  .bazelversion
70eb412845843f5e37e9da189af1f054a9d24110cd609d926dc642c05ad54b7c  MODULE.bazel
943541a4395eb7c5a52249123d6eea093579efe99f9fb5bfca5ee99bdc5658b7  ownership/BUILD.bazel
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  ownership/proofs/Lib.antt
d9c6bde6605eef101b4965ad6af4e8ff772a6f74dd7b3cbb47eba1b7e36be5b0  ownership/src/main.rt
af5ba706abbce4caf394510539f6caeafc11b0563d175efe59ad2c4e2850a4ca  manual/BUILD.bazel
5ed9077906a4161ff3d2d414324e0721cecd64504125f0716a1583133dcda67c  manual/proofs/Lib.antt
7adae03894acd96475d32fa754f8419ca2878e5d0ca672d852d10654575907b7  manual/specs/Lib.antt
4cbfb9248abf50196e2a63faecac3795aeabde6aff77605d3bb8c674761fc8d4  manual/src/main.rt
a8620cec4ad43320f5f831b09d24a08a34f80389fa17296c7f487997ae486523  loops/BUILD.bazel
2aa36b1cdc1227b0ecb9f91fef6eeec313fc104a99bf917eb7e17d204189a059  loops/proofs/Invariants.antt
24e82b583806c68ea74ac941ecfc520565b0177c4fa8bf7edc2d8073eaa7659f  loops/proofs/Lib.antt
d608ea2974f880e192bc4b57fac2835a3ca58735371d1f68c30702453552bf60  loops/src/main.rt
```

[기계 판독 결과](VALIDATION.json)
