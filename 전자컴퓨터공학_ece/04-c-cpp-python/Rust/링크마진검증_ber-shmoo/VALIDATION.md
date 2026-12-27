# BER 신뢰상한과 Shmoo 실행 검증 | 2026-12-27

GitHub-hosted Ubuntu 24.04 x86-64, rustc 1.100.1, Cargo 1.100.1, Python 3.12.3.

| 검사 | 관측 결과 |
|---|---|
| Debug BER/Grid | 5/5 + 5/5 PASS |
| Release BER/Grid | 5/5 + 5/5 PASS |
| Clippy 경고 금지 | PASS |
| Decimal 독립 비교 | 11/11, 상대오차 3e-12 이하 |
| 합성 격자 | 49 예정점, 48 입력점 |
| PASS 및 기준점 연결 수 | 10 / 9 |
| 축별 관측 span | -100..100 mUI, -20..20 mV |

```text
DECIMAL_REFERENCE_MATCH 1 0 9.50000000e-1
DECIMAL_REFERENCE_MATCH 10 0 2.58865551e-1
DECIMAL_REFERENCE_MATCH 2 1 9.74679434e-1
DECIMAL_REFERENCE_MATCH 10 3 6.06624216e-1
DECIMAL_REFERENCE_MATCH 100 10 1.63717623e-1
DECIMAL_REFERENCE_MATCH 1000 100 1.16991532e-1
DECIMAL_REFERENCE_MATCH 1000000000000 0 2.99573227e-12
DECIMAL_REFERENCE_MATCH 3000000000000 0 9.98577425e-13
DECIMAL_REFERENCE_MATCH 10000000000000 1 4.74386452e-13
DECIMAL_REFERENCE_MATCH 10000000000000 5 1.05130349e-12
DECIMAL_REFERENCE_MATCH 1000000000000000 10 1.69622192e-14
BER_REFERENCE_CASES 11
CENTER PASS
COUNTS pass=10 fail=36 insufficient=1 unlock=1 missing=1
CONNECTED_PASS 9
AXIS phase_mui low=-100 high=100 low_stop=UNLOCK high_stop=MISSING
AXIS threshold_mv low=-20 high=20 low_stop=FAIL high_stop=INSUFFICIENT
SHMOO_REFERENCE_PASS
```

소스 및 설정 SHA-256:

```text
c27addb105f6efe37a85740bb1b72c29a917276b236421cb7c19f44f09a7d014  Cargo.toml
da6020bc995d6969ea14cc425aca229685a3a5d8cdf9e7ef4b5baa29e2b6f441  src/ber.rs
a33ac64bfd3c930ec151d1f1cedf1b0c6c26ff50ec145e392ab3535aac020bf4  src/grid.rs
dc2d91dc48fba59aca3cbbc7cb5af4619ea591049e4dad158d96fda80aa3cfaf  src/lib.rs
5aa335b1ed638909b89a56a1cd82de9e3a97039750bd18ba95c72410b063d7c5  src/main.rs
334ecd96982734d6da564eac92eb6db2a73afe8c85654ee29cf0d05c3334a5e4  tests/ber.rs
2f33a364f37993118b830b9466493de095526d83e0ef6645b4badc13213d43a1  tests/grid.rs
867c573de75e10f685c76dc86510970e16f1aa7669f02317a19cad42410f9b31  tools/reference.py
```

8개 파일의 SHA-256을 원본 실행 기록과 대조했습니다. 물리 링크의 오류 횟수, BER, eye opening이나 전압·타이밍 마진을 측정한 결과가 아닙니다. 수치 구현의 전체 영역의 엄밀한 오차 bound도 증명하지 않았습니다.
