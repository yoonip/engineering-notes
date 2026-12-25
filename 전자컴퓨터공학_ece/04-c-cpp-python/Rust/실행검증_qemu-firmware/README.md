# Rust Cortex-M 펌웨어 부팅과 오류 주입 | QEMU

[전체 Rust 학습](../README.md) · [실제 검증 기록](VALIDATION.md) · [펌웨어 소스](src/main.rs) · [링커 스크립트](link.x)

이 프로젝트는 이전의 no_std 오브젝트 크로스 컴파일에서 한 단계 나아가, 실제 ARM Thumb 실행 파일을 링크하고 QEMU의 Cortex-M3에서 시작하여 정상 종료 및 결함 주입 실패까지 확인합니다. 실제 STM32F767ZI나 Zynq 보드에서 실행한 결과는 아닙니다. Stellaris LM3S6965EVB의 에뮬레이션 메모리 맵을 사용하며, 보드별 부트 ROM, 클록, DDR, 실제 주변장치, 하드웨어 타이밍은 검증 범위 밖입니다.

## 1. 실무 문제와 검증 목표

일반 호스트 테스트가 통과해도 펌웨어가 올바른 주소에 배치되어 시작하는지, CPU가 실제 타깃 명령어를 수행하는지, 오류 발생 시 시험 시스템이 실패를 판정하는지 알 수 없습니다. 이를 구분하기 위해 다음 계층을 별도로 검증합니다.

| 계층 | 검사 대상 | 성공 조건 |
|---|---|---|
| 호스트 단위 검사 | CRC, 프레임 길이, 복사 결과 | Debug와 Release 각 3개 통과 |
| ELF 링크 | Flash, SRAM, 벡터 테이블, Reset 심벌 | ARM ELF 및 벡터 확인 |
| 에뮬레이터 실행 | Reset 진입, CRC 및 프레임 검사 | 정상 종료 코드 0 |
| 결함 주입 | 복사 후 1비트 반전 | 오류 로그, 종료 코드 1, PASS 로그 없음 |

## 2. 실행 환경과 프로젝트 구조

| 파일 | 역할 |
|---|---|
| Cargo.toml | firmware와 inject_fault feature, panic=abort |
| .cargo/config.toml | Thumb 타깃에 링커 스크립트 전달 |
| link.x | Flash/SRAM 위치, Reset 벡터, 코드 섹션 |
| src/lib.rs | 호스트와 펌웨어가 함께 사용하는 no_std 검사 함수 |
| src/main.rs | 진입점, panic/exception 처리, semihosting, 결함 주입 |

CPU는 Cortex-M3, 타깃은 thumbv7m-none-eabi입니다. QEMU 8.2.2의 lm3s6965evb 모델에서 실행했습니다. 공식 QEMU 설명에 따른 Flash 256 KiB와 SRAM 64 KiB를 사용합니다.

```text
Flash 0x00000000
  +0x00   초기 MSP = 0x20010000
  +0x04   Reset 벡터 (Thumb bit 포함)
  +0x08   나머지 architectural exception vectors
          .text / .rodata / ARM unwind 관련 섹션

SRAM  0x20000000 ... 0x2000ffff
          스택은 높은 주소에서 낮은 주소로 성장
```

검증 당시 ELF의 entry point는 0x57이었습니다. 벡터 덤프의 00000120과 57000000은 각각 little-endian word 0x20010000, 0x00000057입니다. 주소 0x57은 Thumb 상태를 나타내는 하위 비트를 포함합니다. 이 값은 해당 빌드의 관측 결과이며 이후 컴파일러/코드 변경에 따라 달라질 수 있습니다.

## 3. 시작 코드와 링크 계약

```ld
/* QEMU lm3s6965evb: 256 KiB flash, 64 KiB SRAM. No STM32 layout assumed. */
MEMORY
{
    FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 256K
    RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}

ENTRY(Reset)
SECTIONS
{
    .vector_table ORIGIN(FLASH) : ALIGN(4)
    {
        LONG(ORIGIN(RAM) + LENGTH(RAM));
        LONG(Reset | 1);
        /* 14 remaining architectural exception vectors. */
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
    } > FLASH

    .text : ALIGN(4) { *(.text .text.*) *(.rodata .rodata.*) } > FLASH
    .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } > FLASH
    .ARM.exidx : { *(.ARM.exidx* .gnu.linkonce.armexidx.*) } > FLASH
    .data : ALIGN(4) { *(.data .data.*) } > RAM AT> FLASH
    .bss (NOLOAD) : ALIGN(4) { *(.bss .bss.*) *(COMMON) } > RAM

    /DISCARD/ : { *(.eh_frame .eh_frame.*) *(.comment) }
}
/* This deliberately tiny startup does not initialize .data or .bss. */
ASSERT(SIZEOF(.data) == 0, "nonempty .data requires startup initialization")
ASSERT(SIZEOF(.bss) == 0, "nonempty .bss requires startup initialization")
```

ENTRY(Reset)는 링커의 ELF 진입점을 지정합니다. Cortex-M의 벡터 테이블 첫 두 워드는 초기 MSP와 Reset Handler 주소입니다. 이 프로젝트는 .data 복사와 .bss 초기화를 구현하지 않는 작은 시작 코드입니다. 따라서 링커에서 두 섹션의 크기가 0인지 강제합니다. 비어 있지 않으면 정상적인 런타임 초기화를 추가하기 전까지 빌드를 허용하지 않습니다. 실제 제품의 초기화 코드에서는 FPU, VTOR, 클록, 메모리 초기화, 인터럽트 벡터 등의 추가 책임이 생길 수 있습니다.

## 4. CRC와 프레임 계약

[실행 구현](src/lib.rs)은 CRC-16/CCITT-FALSE(다항식 0x1021, 초기값 0xffff, 반사 없음, 최종 XOR 0)를 계산합니다. 사용자 정의 프레임은 길이 1바이트, payload, little-endian CRC 2바이트입니다. CRC는 우발적 오류 검출용이며 인증이나 보안 부팅을 대신하지 않습니다.

예제 A: ASCII 123456789의 알려진 CRC 0x29b1을 비교합니다.  
예제 B: 길이를 포함한 전체 프레임에 한 비트씩 오류를 주입해 거절하는지 호스트에서 검사합니다.  
예제 C: 실제 QEMU 펌웨어는 정상 프레임과 마지막 바이트가 잘린 프레임을 각각 검사합니다.

길이 검사를 먼저 수행한 뒤 슬라이스를 얻으므로 입력 헤더가 짧을 때의 잘못된 인덱스 접근을 막습니다. 실제 부트 이미지 포맷이나 U-Boot의 FIT 파서는 아닙니다.

## 5. 결함 주입과 실패 판정

```rust
#![no_std]
#![no_main]
#![deny(unsafe_op_in_unsafe_fn)]

use core::{arch::asm,hint::black_box,panic::PanicInfo};
use rust_qemu_firmware::{copy_checked,crc16,integrity,parse_frame};

// Only local semihosted console output and process exit are used.
fn write0(message:&'static [u8]){
    debug_assert_eq!(message.last(),Some(&0));
    // SAFETY: all call sites pass a static NUL-terminated byte string;
    // QEMU is launched with semihosting enabled.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x04_u32=>_,inout("r1") message.as_ptr()=>_,options(nostack));}
}
fn exit(code:u32)->!{
    let block=[0x20026_u32,code];
    // SAFETY: SYS_EXIT_EXTENDED receives a readable two-word argument block.
    // The block remains live throughout this semihosting operation.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x20_u32=>_,inout("r1") block.as_ptr()=>_,options(nostack));}
    loop {core::hint::spin_loop();}
}
fn require(ok:bool, failure:&'static[u8]){
    if !ok {write0(failure);exit(1);}
}

#[no_mangle]
pub extern "C" fn Reset()->!{
    write0(b"QEMU_RESET_ENTERED\n\0");

    // black_box prevents the fixed fixtures from being reduced to constants
    // by the optimizer. The checks execute on the emulated CPU.
    let payload=black_box(&b"123456789"[..]);
    require(crc16(payload)==0x29b1,b"QEMU_CRC_FAIL\n\0");
    let frame=black_box(&b"\x09123456789\xb1\x29"[..]);
    require(parse_frame(frame)==Ok(payload),b"QEMU_FRAME_FAIL\n\0");
    require(parse_frame(&frame[..frame.len()-1]).is_err(),b"QEMU_TRUNCATION_FAIL\n\0");
    write0(b"QEMU_CRC_AND_FRAME_PASS\n\0");

    let source=black_box([0x55,0xaa,0,255]);
    let mut destination=[0_u8;4];
    require(copy_checked(&source,&mut destination),b"QEMU_COPY_FAIL\n\0");
    if cfg!(feature="inject_fault") {
        destination[black_box(2)]^=1;
        write0(b"QEMU_FAULT_INJECTED\n\0");
    }
    require(integrity(&source,&destination),b"QEMU_INTEGRITY_FAIL\n\0");
    write0(b"QEMU_FIRMWARE_PASS\n\0");
    exit(0)
}

#[no_mangle]
pub extern "C" fn DefaultHandler()->!{
    write0(b"QEMU_UNEXPECTED_EXCEPTION\n\0");exit(2)
}

#[panic_handler]
fn panic(_:&PanicInfo)->!{
    write0(b"QEMU_PANIC\n\0");exit(3)
}
```

Reset에서 첫 로그가 관측되어야 시작이 확인됩니다. black_box를 사용하여 고정 테스트 데이터가 컴파일러의 단순한 상수 평가로 완전히 제거되지 않도록 합니다. 복사 후 inject_fault feature가 켜진 경우 destination의 한 비트를 반전합니다. integrity가 이를 검출하면 오류 문자열을 출력하고 코드 1로 종료합니다. 정상 variant는 코드 0을 반환합니다.

semihosting은 대상 프로그램이 에뮬레이터 또는 디버거에 요청을 전달하는 인터페이스입니다. 이 예에서는 SYS_WRITE0(0x04) 및 SYS_EXIT_EXTENDED(0x20)만 사용합니다. BKPT 0xab의 레지스터와 인자 메모리 계약은 Arm AArch32 semihosting ABI에 따릅니다. 실제 장치에서 디버거 없이 같은 명령을 실행하면 예외가 발생할 수 있으므로 일반 UART 출력과 구분해야 합니다.

## 6. 재현 명령

Ubuntu에서 Rust 도구와 qemu-system-arm, readelf가 필요합니다. 설치는 본인 환경에서 권한을 확인한 후 수행합니다.

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
rustup target add thumbv7m-none-eabi

cargo build --offline --release --target thumbv7m-none-eabi --features firmware
image=target/thumbv7m-none-eabi/release/firmware
readelf -h "$image"
readelf -x .vector_table "$image"
timeout 20s qemu-system-arm -M lm3s6965evb -display none -serial none -monitor none -semihosting-config enable=on,target=native -kernel "$image"

cargo build --offline --release --target thumbv7m-none-eabi --features firmware,inject_fault
timeout 20s qemu-system-arm -M lm3s6965evb -display none -serial none -monitor none -semihosting-config enable=on,target=native -kernel "$image"
echo "fault-injection exit=$?"
```

마지막 실행은 의도적으로 1을 반환해야 합니다. 정상 variant의 성공 여부뿐 아니라 부정 variant가 실패하는지를 별도 확인합니다. 종료 코드 124(timeout)나 2(exception)는 기대한 오류 검출 성공으로 처리하지 않습니다.

## 7. 실제 로그와 해석

```text
normal variant:
QEMU_RESET_ENTERED
QEMU_CRC_AND_FRAME_PASS
QEMU_FIRMWARE_PASS

fault-injected variant:
QEMU_RESET_ENTERED
QEMU_CRC_AND_FRAME_PASS
QEMU_FAULT_INJECTED
QEMU_INTEGRITY_FAIL
```

이 프로젝트는 CPU 에뮬레이션을 통한 실행 경로와 실패 검출의 증거입니다. 반도체의 전기적 결함, 실제 DMA 전송, cache/DDR 안정성, 인터럽트 타이밍과 MCU의 실제 클록·메모리 맵까지 검증한 것은 아닙니다.

## 참고 자료

- [QEMU Stellaris 보드 모델](https://www.qemu.org/docs/master/system/arm/stellaris.html)
- [Arm Semihosting ABI](https://github.com/ARM-software/abi-aa/blob/main/semihosting/semihosting.rst) — SYS_WRITE0와 SYS_EXIT_EXTENDED
- [Rust 타깃 지원](https://doc.rust-lang.org/rustc/platform-support.html)
