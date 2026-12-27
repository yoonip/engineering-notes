# Rust SerDes BER 신뢰상한과 2차원 Shmoo 분석 | Link characterization

[전체 Rust 학습](../README.md) · [BER 통계와 수치 알고리즘](docs/ber.md) · [Shmoo 격자와 마진](docs/shmoo.md) · [실제 검증 기록](VALIDATION.md)

고속 링크 시험에서 비트 오류 수를 읽는 것과 BER 요구사항을 통계적으로 판정하는 것은 별개입니다. 주어진 노출 비트 수와 오류 수로 이항분포의 단측 상한을 계산하고, 실제로 관측한 좌표만으로 기준점 주변의 연결된 PASS 영역과 축별 마진을 분석합니다.

| 구현 | 필요한 이유 | 소스 |
|---|---|---|
| Zero-error upper bound | 오류 0건과 충분한 노출을 구분 | [ber.rs](src/ber.rs) |
| Nonzero-error upper bound | 관측 BER과 신뢰상한 구분 | [ber.rs](src/ber.rs) |
| Shmoo point classification | 미측정, lock loss, 불충분, 관측 실패 분리 | [grid.rs](src/grid.rs) |
| Four-neighbor flood fill | 분리된 PASS island 제외 | [grid.rs](src/grid.rs) |
| 독립 수치 기준 | 65자리 Decimal context로 이항확률 계산 | [reference.py](tools/reference.py) |

모든 입력은 합성 관측값입니다. 실제 BERT, SerDes 장비, IBERT, 전압·위상 sweep, 물리 신호 측정은 수행하지 않았습니다. 통계 모델의 전제도 실제 측정으로 검증하지 않았습니다.

## 재현

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
cargo build --offline --release
bin=target/release/rust_link_margin_lab

"$bin" ber 1000000000000 0 0.05 1e-12
"$bin" ber 3000000000000 0 0.05 1e-12
"$bin" ber 10000000000000 5 0.05 1e-12

work=$(mktemp -d)
python3 tools/reference.py "$bin" "$work/fixture"
"$bin" grid '-300,-200,-100,0,100,200,300' '-60,-40,-20,0,20,40,60' 0 0 0.05 1e-12 "$work/fixture/shmoo.csv"
```

alpha=0.05는 단측 95% 신뢰수준을 뜻합니다. CLI의 exit 0은 분석이 성공했다는 뜻입니다. BER 판정이 FAIL/INSUFFICIENT이거나 Shmoo에 미측정점이 있어도 분석 자체가 성공하면 0을 반환합니다. 자동 시험에서는 stdout의 STATUS 및 CENTER 등 판정 필드를 별도로 검사해야 합니다. 잘못된 입력/파싱/분석 오류는 exit 2입니다.

## 실제 검증

2026-12-27 Ubuntu 24.04 x86-64에서 Debug 및 Release 각각 10개 테스트, Clippy 경고 금지, 11개 독립 수치 기준 비교 및 49개 예정 측정점의 합성 Shmoo 분석을 확인했습니다. 실제 파일에는 측정점 48개가 있고 한 점은 의도적으로 누락했습니다. 각 수치 비교는 Python Decimal 기준값과 상대 오차 3e-12 이내라는 조건을 검사합니다.

## English

This lab computes numerical one-sided exact-binomial confidence bounds from supplied bit and error counts, then analyzes explicit two-dimensional sampled link-margin grids. Missing or underexposed points cannot bridge qualified regions. A high-precision independent Python reference checks eleven numerical cases. All observations are synthetic, not physical link measurements. Per-point confidence does not imply simultaneous confidence across a sweep.
