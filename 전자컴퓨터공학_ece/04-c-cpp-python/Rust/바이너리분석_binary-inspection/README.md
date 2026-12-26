# Rust ELF 및 PCIe 스냅샷 분석 실무 랩

[전체 Rust 과정](../README.md) · [실행 기록](VALIDATION.md)

ELF의 프로그램 헤더와 저장된 PCI Configuration Space를 읽어 실행 이미지의 로드 범위 및 장치 검증 전후 상태를 분석합니다. 실물 장치나 메모리 주소에 쓰지 않는 오프라인 도구입니다.

| 실습 | 코드 | 검사 및 해설 |
|---|---|---|
| ELF32/ELF64 프로그램 헤더 | [elf.rs](src/elf.rs) | [ELF 분석](docs/elf.md) |
| Type-0 BAR, Capability, Link Status, AER | [pcie.rs](src/pcie.rs) | [PCIe 분석 및 기준 비교](docs/pcie.md) |
| 실제 C/Assembly 링크 결과와 GNU readelf 대조 | [compare_readelf.py](tools/compare_readelf.py) | [실행 기록](VALIDATION.md) |
| 합성 PCIe 전후 덤프와 누락·오류 판정 | [generate_fixtures.py](tools/generate_fixtures.py) | [테스트](tests/pcie.rs) |

2026-12-26 Ubuntu 24.04 x86-64에서 Debug/Release 각 16개 테스트 및 Clippy를 통과했습니다. 실제 C17 x86-64 ELF와 GNU assembler/linker로 만든 i386 ELF32의 PT_LOAD 행을 GNU readelf 2.42와 대조했습니다. PCIe 덤프는 Python에서 별도로 생성한 합성 자료이며 실제 장치에서 수집하지 않았습니다.

## 실행 명령

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
cargo build --offline --release

work=$(mktemp -d)
cc -std=c17 -Wall -Wextra -Wpedantic -Werror -no-pie fixtures/sample.c -o "$work/sample64"
as --32 fixtures/sample32.s -o "$work/sample32.o"
ld -m elf_i386 -o "$work/sample32" "$work/sample32.o"
python3 tools/compare_readelf.py target/release/rust_binary_inspection "$work/sample64"
python3 tools/compare_readelf.py target/release/rust_binary_inspection "$work/sample32"

python3 tools/generate_fixtures.py "$work/pci"
target/release/rust_binary_inspection pcie-inspect "$work/pci/before.bin"
target/release/rust_binary_inspection pcie-compare "$work/pci/before.bin" "$work/pci/after-good.bin"
target/release/rust_binary_inspection pcie-compare "$work/pci/before.bin" "$work/pci/after-bad.bin"
target/release/rust_binary_inspection pcie-compare "$work/pci/before.bin" "$work/pci/after-partial.bin"
```

마지막 두 PCI 비교는 각각 종료 코드 1(FAIL), 2(INCOMPLETE)를 의도합니다. 오류나 지원하지 않는 파일 형식은 코드 3을 반환합니다. 정상 분석 또는 비교 성공은 0입니다. 이 실행 환경에서는 생성한 ELF 파일을 분석했으며 해당 파일 자체를 실행하지 않았습니다.

## 적용 범위

ELF 분석기는 프로그램 헤더의 제한된 구조적 검사와 추가 진입점 정책을 적용합니다. relocation, dynamic loader, section header, signature, 실제 메모리 매핑을 구현하지 않습니다. PCIe 도구는 Type-0 snapshot만 처리하고 BAR 크기를 추정하거나 configuration register를 쓰지 않습니다. 전후 AER status의 새 비트를 확인할 뿐 오류 사건의 횟수나 BER을 계산하지 않습니다. 저장된 데이터가 정상 장치에서 읽혔는지 여부도 별도 증거가 필요합니다.

## 참고 자료

- [System V gABI Program Loading](https://gabi.xinuos.com/elf/08-pheader.html)
- [Linux PCI register definitions](https://github.com/torvalds/linux/blob/master/include/uapi/linux/pci_regs.h)
- [GNU Binutils readelf](https://sourceware.org/binutils/docs/binutils/readelf.html)

## English

This offline reference tool validates a bounded subset of ELF program headers and interprets saved PCI type-0 endpoint configuration snapshots. Actual ELF32/ELF64 outputs were cross-checked against GNU readelf. PCI regression scenarios used synthetic binary snapshots, not physical PCI devices. The source, tests, fixture generator, reproduction commands, and observed results are preserved.
