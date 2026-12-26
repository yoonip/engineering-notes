# Rust Cortex-M SysTick 예외 전달과 벡터 테이블 검증

[전체 Rust 과정](../README.md) · [실제 실행 기록](VALIDATION.md) · [이전 시작 코드 실습](../시작코드검증_startup-memory/README.md)

## 1. 검증 목적

타이머 레지스터를 설정했다고 실제 인터럽트 핸들러가 호출됐다는 뜻은 아닙니다. counter enable, interrupt enable, CPU interrupt mask, vector-table 연결, ISR 실행, 완료 판정을 분리해 확인해야 합니다.

이 프로젝트는 Rust no_std 펌웨어를 ARM Cortex-M3용 ELF로 링크하고 QEMU lm3s6965evb에서 실제 실행합니다. SysTick은 Cortex-M의 core exception 15이며 외부 peripheral IRQ 또는 PCIe MSI/MSI-X는 아닙니다.

## 2. 레지스터 계약

| 레지스터 | 주소 | 이 실습에서의 역할 |
|---|---|---|
| SYST_CSR | 0xe000e010 | ENABLE bit0, TICKINT bit1, CLKSOURCE bit2 |
| SYST_RVR | 0xe000e014 | 24비트 reload 값 |
| SYST_CVR | 0xe000e018 | current 값 초기화 |

정상 설정은 RVR=1023, CSR=7입니다. reload 함수는 ticks-1의 24비트 표현 가능성을 확인하며, reload=0이 유용한 주기 인터럽트를 보장한다는 의미는 아닙니다. 실제 정상 펌웨어는 1024를 입력합니다. QEMU의 virtual time을 사용하므로 물리 clock의 주파수·지터·ISR latency는 측정하지 않습니다.

## 3. 벡터 테이블과 링크

```text
0x00  Initial MSP
0x04  Reset Handler (exception 1)
0x08  NMI vector
...
0x38  PendSV vector (exception 14)
0x3c  SysTick vector (exception 15)
```

링커 스크립트는 이 실습에 필요한 core vector 16개, 총 64바이트를 만듭니다. 일반 제품의 실제 외부 IRQ 벡터 전체를 제공하지 않으며, 사용하지 않는 core slot도 제품별 예외/예약 규약을 따라 추가 구성해야 합니다.

[link.x](link.x)의 KEEP은 .systick_vector에 들어 있는 실제 함수 포인터를 linker garbage collection에서 보존합니다. 정상 빌드는 SysTick을, wrong_vector 빌드는 별도의 WrongTimerHandler를 같은 15번 slot에 연결합니다. 단순히 정상 ISR 안에 오류 분기를 추가하는 방식이 아니라 링크 시점의 실제 vector entry를 바꿉니다.

정상 ELF에서 확인한 값:

| 필드 | 관측값 |
|---|---|
| Initial MSP | 0x20010000 |
| Reset vector | 0x00000041 |
| SysTick vector | 0x00000077 |
| SysTick 명령어 시작 주소 | 0x00000076 (Thumb bit 제외) |

ELF와 벡터의 하위 bit는 Thumb 상태를 나타냅니다. 위 값은 특정 정상 빌드의 결과입니다.

## 4. 시작 코드와 ISR 순서

```text
Reset
  -> CPSID i (interrupt mask)
  -> zero linked .bss
  -> Rust entry
  -> CSR=0 / RVR=1023 / CVR=0
  -> enable timer and TICKINT
  -> DSB, ISB, CPSIE i, ISB
  -> exception 15
  -> vector lookup and ISR execution
  -> atomic counter increment
  -> disable timer on third exception
  -> mask and snapshot counter
  -> exact result / bounded failure
```

[실행 코드](src/main.rs)의 COUNT는 AtomicU32이며 ISR과 thread-mode 코드가 같은 값을 접근합니다. Relaxed는 개별 카운터 값의 원자성을 위한 것이고, 별도 payload를 공개하는 동기화가 아닙니다. 복합 데이터 handoff에는 추가적인 memory-ordering 계약이 필요합니다.

ISR은 정상 variant에서 타이머를 세 번째 호출에 disable합니다. 주 프로그램은 제한된 instruction loop에서 COUNT를 확인하고, 로컬 interrupt를 mask한 뒤 최종 값을 읽습니다. 이는 결정적 실행 판정이며 wall-clock timeout 또는 실시간 성능 측정과 구별합니다. QEMU 명령의 외부 timeout은 에뮬레이터 hang을 별도로 방지합니다.

## 5. 두 종류의 결함 주입

| 빌드 | 차이 | 정상적인 테스트 판정 |
|---|---|---|
| firmware | TICKINT=1, 정상 vector | 3회 ISR 실행 및 exit 0 |
| firmware,no_tickint | TICKINT=0, counter enable 유지 | ISR 0회, 명시적 timeout, exit 1 |
| firmware,wrong_vector | vector 15에 다른 handler 주소 연결 | 잘못된 handler 진입 확인, exit 2 |

TICKINT 누락과 vector 연결 오류는 원인이 다릅니다. 두 결함 모두를 정상 빌드와 분리해 실행합니다. 부정 빌드가 잘못된 정상 marker를 출력하면 통과로 인정하지 않습니다.

## 6. 재현

Ubuntu의 Rust/Cargo, qemu-system-arm, readelf가 필요합니다. 타깃은 thumbv7m-none-eabi입니다.

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
rustup target add thumbv7m-none-eabi

for variant in normal no_tickint wrong_vector; do
    features=firmware
    if [ "$variant" != normal ]; then features="firmware,$variant"; fi
    cargo build --offline --release --target thumbv7m-none-eabi --features "$features" || break
    image=target/thumbv7m-none-eabi/release/firmware
    sha256sum "$image"
    readelf -x .vector_table "$image"
    timeout 20s qemu-system-arm -M lm3s6965evb -icount shift=0,align=off,sleep=off -display none -serial none -monitor none -semihosting-config enable=on,target=native -kernel "$image"
    code=$?
    printf 'variant=%s exit=%s\n' "$variant" "$code"
done
```

정상 0, no_tickint 1, wrong_vector 2와 정확한 진단 marker를 확인합니다. Semihosting은 QEMU에서의 출력·종료 수단이며 일반 보드 UART나 장치 인터럽트 처리와는 다릅니다.

## 7. 실무 적용 범위

실제 Cortex-M 보드에서는 VTOR, clock tree, NVIC의 IRQ priority/enable/pending, device interrupt source의 acknowledge, exception stacking, 공유 데이터 동기화, ISR bounded execution, watchdog 등을 검토합니다. 이 실습은 SysTick core exception만 실제 에뮬레이션한 것이므로 물리 NVIC IRQ, 인터럽트 지연, jitter, interrupt storm, PCIe MSI-X, GIC 검증을 수행하지 않았습니다.

- [QEMU Stellaris board model](https://www.qemu.org/docs/master/system/arm/stellaris.html)
- [Arm CMSIS Core SysTick functions](https://arm-software.github.io/CMSIS_6/latest/Core/group__SysTick__gr.html)
- [Arm semihosting ABI](https://github.com/ARM-software/abi-aa/blob/main/semihosting/semihosting.rst)

## English

This no_std Cortex-M3 firmware checks actual SysTick exception delivery in QEMU, with an atomic ISR counter, an interrupt-disabled variant, and a separately linked wrong-vector variant. The normal vector dump, observed exit codes and hashes are preserved. The lab does not measure real hardware interrupt latency or validate external IRQ/MSI delivery.
