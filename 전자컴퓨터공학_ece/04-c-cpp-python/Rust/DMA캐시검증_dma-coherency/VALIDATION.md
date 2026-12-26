# DMA cache model execution record | 2026-12-26

Ubuntu 24.04 Linux x86-64, rustc/Cargo 1.100.1. 최초 실행에서 10개 Debug 및 Release 검사는 통과했으나 Clippy가 모호한 대입 연산자 공백을 지적했습니다. 테스트 코드의 reference[index] = !x 표기를 명확히 한 뒤 최종 실행을 다시 검증했습니다.

| 검사 | 최종 실행 |
|---|---|
| Debug | 10/10 PASS |
| Release | 10/10 PASS |
| Clippy -D warnings | PASS |
| Missing clean CLI | 오류 재현 |
| Missing invalidate CLI | 오류 재현 |
| Managed model CLI | PASS |

독립 배열 비교는 각 프로파일에서 256 × 16 = 4,096개 입력·위치 조합을 실행합니다. 실제 하드웨어 전송 횟수로 해석하지 않습니다.

```text
MISSING_CLEAN_STALE_DETECTED
MISSING_INVALIDATE_STALE_DETECTED
MANAGED_DMA_MODEL_PASS
```

## 검증한 소스 해시

```text
ac50fc5317f1f542ce160c1032b2eabe97c754e228655b0dab01be05ee14791a  Cargo.toml
22540040d244debd0f0a9f2dec1ca6483f18fad00ddcbf126886b5488b0cba00  src/lib.rs
6f29410a46d88cf28b557c928e8642ae3b015dbe3f79529008238c57b93ac709  src/main.rs
0a366903a391fd3b11c6618c8bd7fec67a4985b7f72d675c055d7b4404373828  tests/coherency.rs
```

공개 게시 전 4개 소스 및 설정 파일을 실제 최종 실행 로그와 SHA-256으로 대조했습니다. 실제 물리 DMA/cache/SoC 테스트는 수행하지 않았습니다.
