# Cortex-M 시작 코드 및 RAM 검증 | Rust, Assembly, QEMU

[전체 Rust 과정](../README.md) · [앞선 QEMU 펌웨어 실습](../실행검증_qemu-firmware/README.md) · [실제 검증 결과](VALIDATION.md)

이 프로젝트는 리셋 시점의 메모리 초기화 책임을 직접 구현하고 검증합니다. 앞선 QEMU 실습은 .data/.bss 크기가 0인 작은 펌웨어였습니다. 이번에는 초기값이 있는 .data와 초기값이 0이어야 하는 .bss를 실제로 배치한 ELF를 만들어, Rust 진입점 전에 Assembly Reset Handler가 초기화하도록 합니다. Cortex-M3 QEMU lm3s6965evb 모델을 사용합니다. 실제 STM32/Zynq 보드나 DDR 실측은 수행하지 않았습니다.

## 1. 실무 문제와 검증 목표

C/Rust의 전역 데이터가 정상적인 값을 가지려면 부트 또는 시작 코드가 초기화 규약을 지켜야 합니다. ELF 파일의 바이트 배치와 실제 실행 중 RAM 주소는 동일하지 않을 수 있습니다. 이전 리셋의 잔여 데이터가 남아 있는 상황을 결정적으로 재현하기 위해 이 예제의 시작 코드에서 지정한 .data/.bss 범위에 0xdeadbeef를 먼저 기록합니다. 이러한 poison은 오류 검출 실험을 위한 것이며 일반 제품의 시작 코드에서 항상 수행해야 할 동작은 아닙니다.

| 검증 대상 | 정상 상태 | 결함 주입 |
|---|---|---|
| .data | Flash 초기값을 RAM으로 복사 | 복사 루프 생략 |
| .bss | RAM 범위 전체를 0으로 초기화 | zeroing 루프 생략 |
| scratch RAM | 주소 의존 패턴 및 반전 패턴 일치 | 7번 워드의 1비트 반전 |
| 실행 판정 | 종료 코드 0 | 정확한 오류 문자열과 종료 코드 1 |

## 2. 프로젝트 구조

| 파일 | 역할 |
|---|---|
| [Cargo.toml](Cargo.toml) | 정상/결함 feature, panic=abort |
| [.cargo/config.toml](.cargo/config.toml) | Thumb 타깃 링커 옵션 |
| [link.x](link.x) | VMA/LMA, 섹션, 시작·끝 심벌, 스택 여유 |
| [src/main.rs](src/main.rs) | Assembly 초기화, Rust 진입점, volatile RAM 검사, semihosting |
| [src/lib.rs](src/lib.rs) | 호스트에서도 실행하는 독립 패턴 및 오류 위치 참조 모델 |

## 3. 링크 주소 및 초기화

정상 빌드에서 readelf로 확인한 값입니다.

| 구간 | 시작 | 끝(미포함) | 크기 |
|---|---:|---:|---:|
| .data RAM VMA | 0x20000000 | 0x20000004 | 4 B |
| .data Flash LMA | 0x00000604 | 0x00000608 | 4 B |
| .bss RAM VMA | 0x20000004 | 0x20000088 | 132 B |

```text
Flash 0x00000604  .data initial value (LMA)
            |   word copy
            v
RAM   0x20000000  INITIALIZED = 0x12345678  (VMA)
RAM   0x20000004  .bss begins
            |   zero all 132 bytes
RAM   0x20000088  .bss end, exclusive
...
RAM   0x20010000  initial stack pointer
```

.data는 RAM에서 사용할 전역 초기값을 Flash에 저장합니다. 링커의 `AT> FLASH`와 `LOADADDR(.data)`로 그 위치를 표현합니다. .bss는 NOLOAD이며 파일에 132바이트의 초기 0을 저장하는 것이 아니라 시작 코드가 RAM을 초기화합니다. .data/.bss의 범위를 4바이트에 맞추고, 링커 ASSERT로 fixture 크기 및 최소 스택 여유를 요구합니다. 정렬·크기·기호 주소는 이 빌드의 결과이며 다른 빌드의 실제 배치는 별도로 확인해야 합니다.

## 4. Reset Handler의 동작

```text
vector table -> Reset
    -> poison linked .data and .bss (test only)
    -> copy .data from __data_load to [__data_start, __data_end)
    -> clear [__bss_start, __bss_end)
    -> bl rust_entry
    -> inspect initialized data, zeroed data and scratch RAM
    -> semihosting output / exit
```

[실행 Assembly와 Rust 코드](src/main.rs)에서 `ldr r0, =__data_load`는 링커가 정한 Flash 주소를 레지스터에 넣습니다. r1은 RAM의 현재 목적지, r2는 RAM 끝 주소이며 cmp와 bhs로 반열린 범위 끝에서 종료합니다. ldr/str의 post-index #4는 워드 단위로 주소를 증가시킵니다. .bss는 같은 경계 구조에서 0을 저장합니다. `bl rust_entry` 이전에는 Rust 함수를 호출하지 않습니다.

skip_data와 skip_bss feature는 Assembly의 .if 조건으로 지정한 루프를 생략합니다. 다른 초기화는 정상적으로 수행합니다. 결함 variant에서 읽는 변수는 u32 및 u32 배열이므로 모든 비트 패턴이 정수 표현으로 유효하며, 고의로 초기값을 잘못 만든 데이터를 검사합니다. 잘못된 시작 코드를 실물 보드에서 사용하지 않습니다.

## 5. RAM 패턴 검사

SCRATCH는 .bss에 배치한 32개 u32의 독점 저장 영역입니다. Rust에서 raw pointer로 각 워드를 volatile read/write합니다. 인터럽트나 DMA가 같은 메모리를 동시에 수정하지 않는다는 조건입니다. volatile은 해당 접근을 보존하는 데 사용하며 스레드 동기화나 장치 캐시 일관성을 제공하지 않습니다.

- 예제 A: 32개 워드 전체가 초기 0인지 확인합니다.
- 예제 B: `(index * 0x9e3779b9) XOR 0xa5a55a5a`의 32비트 wrapping 패턴과 그 반전 패턴을 각각 저장한 후 대조합니다.
- 예제 C: 첫 번째 패턴에서 index 7의 한 비트를 반전하고 해당 검사에서 실패해야 합니다.
- 호스트 검사는 32워드 × 32비트의 1,024개 단일 비트 변이를 모두 검사합니다.

이는 주소 의존 패턴과 단일 비트 오류 검출의 작은 실습입니다. 실제 MBIST, March C-, DRAM training, ECC 또는 물리 셀의 stuck-at/coupling fault 커버리지 인증이 아닙니다.

## 6. 재현

Ubuntu에서 Rust/Cargo, readelf, qemu-system-arm이 필요합니다. 실제 검증 버전은 rustc 1.100.1, QEMU 8.2.2입니다.

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
rustup target add thumbv7m-none-eabi
for variant in normal skip_data skip_bss inject_ram; do
    features=firmware
    if [ "$variant" != normal ]; then features="firmware,$variant"; fi
    cargo build --offline --release --target thumbv7m-none-eabi --features "$features" || break
    image=target/thumbv7m-none-eabi/release/firmware
    sha256sum "$image"
    readelf -lW "$image"
    timeout 20s qemu-system-arm -M lm3s6965evb -display none -serial none -monitor none -semihosting-config enable=on,target=native -kernel "$image"
    code=$?
    printf 'variant=%s exit=%s\n' "$variant" "$code"
done
```

정상 실행은 0, 세 결함 실행은 1이어야 하며 각각 아래 진단이 나와야 합니다. 종료 코드 124(timeout), 2(예외), 3(panic)는 기대한 검출 성공과 다릅니다.

| variant | 관측 marker |
|---|---|
| normal | DATA_COPY_PASS / BSS_ZERO_PASS / RAM_PATTERN_PASS / STARTUP_MEMORY_PASS |
| skip_data | DATA_INIT_FAIL |
| skip_bss | BSS_INIT_FAIL |
| inject_ram | RAM_FAULT_INJECTED / RAM_VERIFY_FAIL |

## 7. 적용 한계와 참고 자료

실제 부트 코드는 보드의 메모리 맵, 벡터 테이블의 전체 IRQ 수, 시스템 클록·FPU·MPU·캐시, watchdog, 전원 및 reset 종류, TrustZone/보호영역 등도 고려합니다. 이 예제는 에뮬레이터에서 지정된 .data/.bss/stack 및 scratch 데이터만 사용합니다. 실제 장치의 메모리 주소를 임의로 검사하지 않습니다.

- [QEMU Stellaris 모델](https://www.qemu.org/docs/master/system/arm/stellaris.html)
- [GNU ld Output Section LMA](https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html)
- [Arm semihosting ABI](https://github.com/ARM-software/abi-aa/blob/main/semihosting/semihosting.rst)
- [Rust volatile read](https://doc.rust-lang.org/std/ptr/fn.read_volatile.html)

## English

This Cortex-M3 QEMU lab executes assembly startup code that copies initialized RAM data and zeros .bss before entering Rust. A deterministic dirty-memory fixture and a bounded scratch-RAM pattern test expose three separately compiled faults. Actual linked ELF addresses, source and binary hashes, logs, and exit status are recorded. The work is emulator validation, not physical silicon or memory-BIST qualification.
