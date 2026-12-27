# Rust Scatter-Gather 디스크립터 설계와 대용량 데이터 무결성 검사

[전체 Rust 과정](../README.md) · [주소 분할 해설](docs/scatter-gather.md) · [데이터 비교 해설](docs/integrity.md) · [실제 실행 기록](VALIDATION.md)

하나의 논리적 데이터 스트림이 여러 DMA 주소 구간에 흩어져 있는 상황에서, 장치가 처리할 수 있는 디스크립터 크기·정렬·주소 폭·경계 조건을 반영해 전송 계획을 구성합니다. 별도의 스트리밍 비교기는 전송 전후의 파일을 비교해 손상 위치, 바이트 및 비트 오류 수, 길이 불일치를 구분합니다.

| 모듈 | 구현 | 시험 |
|---|---|---|
| Scatter-Gather 계획 | [src/sg.rs](src/sg.rs) | [tests/sg.rs](tests/sg.rs) |
| 대용량 바이너리 비교 | [src/compare.rs](src/compare.rs) | [tests/compare.rs](tests/compare.rs) |
| CLI | [src/main.rs](src/main.rs) | 실제 종료 코드·로그 검사 |
| 독립 데이터 생성 및 기준 비교 | [tools/fixtures.py](tools/fixtures.py) | Python 4 MiB fixture |

주소는 이미 매핑되었다고 가정하는 추상 DMA 주소입니다. 물리 주소 접근·IOMMU 설정·실제 장치 디스크립터 제출은 하지 않습니다. 4 KiB는 이 실습의 설정값이며 모든 DMA 엔진에 공통인 디스크립터 경계라는 뜻은 아닙니다.

## 실행

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
cargo build --offline --release
bin=target/release/rust_sg_integrity

"$bin" plan 1024 4096 4 0xffffffff 100 0x1ff0:48 0x1000:4
work=$(mktemp -d)
python3 tools/fixtures.py "$work/fixture"
"$bin" compare "$work/fixture/expected.bin" "$work/fixture/expected.bin"
"$bin" compare "$work/fixture/expected.bin" "$work/fixture/actual.bin"
"$bin" compare "$work/fixture/expected.bin" "$work/fixture/short.bin"
```

정상은 exit 0, 내용 또는 길이 불일치는 exit 1, 입력·계획·I/O 오류는 exit 2입니다. 마지막 두 비교는 의도적으로 실패해야 합니다.

## 실제 결과

2026-12-26 Linux x86-64에서 Debug와 Release 각각 11개 테스트 및 Clippy 경고 금지를 통과했습니다. 16,384개 주소 분할 조합과 65,536개 바이트 쌍을 검사했습니다. 독립 Python 생성기가 만든 4 MiB 데이터의 세 위치에 주입한 11개 비트 오류를 실제 CLI가 검출했습니다. 이 결과는 호스트 파일 비교와 주소 계획의 검증이며 물리 전송 처리량이나 BER 측정은 아닙니다.

## English

This lab plans scatter-gather descriptors for already-mapped DMA address segments under explicit alignment, address-mask, boundary and maximum-length restrictions. A separate verifier checks exact ordered byte coverage. The streaming binary comparator handles short reads and reports length discrepancies, paired-byte errors, differing bits and representative offsets. Real host CLI runs were cross-checked with independent Python fixtures; no physical DMA was performed.
