# Rust 반도체·임베디드 검증 모델 | 156–180

[전체 Rust 학습](../README.md) · [검증 기록](VALIDATION.md)

`#![no_std]` 라이브러리로 레지스터 값, 주소 계산, 오류 정정, 프로토콜의 논리 상태와 검증 판정 모델을 구현합니다. 각 주제는 실제 문제의 원리, 코드, 두 가지 실행 검사, 실무 활용 및 적용 한계를 설명합니다. 힙 할당과 운영체제 의존 없이 동작하는 순수 함수와 상태 모델입니다. 실제 MMIO 접근, 장치 드라이버, 오실로스코프 측정 또는 보드 실행은 수행하지 않습니다.

| 장 | 내용 | 학습 주제 |
|---|---|---|
| [01 레지스터·메모리 계약](chapters/01-register-memory.md) | 접근 폭·정렬, reset mask, RW/RO 정책, sign extension, 상태 인코딩, BAR aperture | 156–161 |
| [02 무결성·ECC·CDC 모델](chapters/02-integrity-cdc.md) | Gray code, parity, Hamming, SECDED, PRBS31, 오류 비트 집계 | 162–167 |
| [03 인터페이스 검증](chapters/03-interfaces.md) | AXI4 INCR 경계, READY/VALID, AXI-Lite AW/W, UART, I2C, SPI | 168–173 |
| [04 계측·검증 판정](chapters/04-validation-metrics.md) | 분주, 순환 타이머, 보정, Shmoo, 온도 안정 창, 부트 순서, 최종 상태 | 174–180 |

## 검증 및 재현

2026-12-25 Linux x86-64에서 50개 테스트를 Debug 및 Release 각각 실행했고 Clippy 경고 금지 검사를 통과했습니다. 동일 소스를 ARMv7E-M, AArch64 bare-metal, RV32IMAC용 라이브러리로 실제 크로스 컴파일한 뒤 `readelf`로 ELF 오브젝트의 Machine 필드를 확인했습니다. 타깃의 실행 파일 링크·부팅·실물 동작은 검증하지 않았습니다.

```bash
rustc --version
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
rustup target add thumbv7em-none-eabihf aarch64-unknown-none riscv32imac-unknown-none-elf
for target in thumbv7em-none-eabihf aarch64-unknown-none riscv32imac-unknown-none-elf; do
    cargo build --offline --release --target "$target"
    readelf -h "target/$target/release/librust_target_lab.rlib"
done
```

readelf는 Rust 메타데이터 파일을 ELF로 읽을 수 없다는 메시지를 표시할 수 있습니다. CI는 아카이브 내부 오브젝트의 Machine 필드를 별도로 검사합니다. 각 모델의 계약은 그 모델에 대한 검증이며 전체 프로토콜 사양 준수나 실물 안전 인증을 의미하지 않습니다.

## 참고

- [Rust 플랫폼 지원](https://doc.rust-lang.org/rustc/platform-support.html)
- [Arm AMBA AXI 공식 사양 IHI 0022H](https://developer.arm.com/documentation/ihi0022/h/) — 4KiB 경계 및 독립 채널에 관한 모델의 출발점입니다.

[소스](src/lib.rs) · [실행 기록](VALIDATION.json)
