# Rust | 소유권, 알고리즘, 시스템 프로그래밍

[상위 언어 학습](../README.md) · [전체 전자·컴퓨터공학](../../README.md)

Rust는 컴파일 시점의 소유권 및 차용 검사로 안전한 Rust 코드의 메모리 안전성을 확보하는 시스템 프로그래밍 언어입니다. 알고리즘 정답 여부와 안전성은 서로 다른 문제이므로, 구현의 계약을 정하고 실행으로 확인합니다. 이 자료는 직접 구성한 연습 문제이며 프로그래머스의 제출이나 100/100 채점 기록이 아닙니다. 코드와 설명은 AI 지원으로 작성되었고, 실제 컴파일러에서 검사했습니다.

## 전체 학습 과정

[기초에서 실무까지: Rust 심화 학습과 실행 검증](심화학습_curriculum/README.md)에서 기본 문법, 소유권, 추상화, 자료구조·알고리즘, 시스템 데이터, 동시성·네트워크, 저수준 메모리, FFI·no_std, 비동기와 검증 설계를 학습합니다. 각 주제의 복수 예제와 실제 컴파일러의 Debug·Release·feature·Clippy 결과를 제공합니다. 아래 초기 10개 실습은 별도로 보존합니다.

[실무 라이브러리: 141–155](실무라이브러리_ecosystem/README.md) — Serde, Clap, thiserror, anyhow, Tokio, Rayon, Proptest, tracing, embedded-hal, tempfile, Bytes, bitflags, CRC32를 고정된 의존성과 실제 실행 기록으로 학습합니다.

[반도체·임베디드 검증 모델: 156–180](반도체검증_target-lab/README.md) — 레지스터, ECC, PRBS, AXI, UART/I2C/SPI, 계측 판정과 no_std 크로스 컴파일을 연결합니다.

[C/Rust ABI 연동: 181–185](C연동_ffi-lab/README.md) — C 기준 함수, 구조체 배치, 콜백, 공개 심벌과 포인터·길이 계약을 실제 양방향 링크 및 실행으로 검사합니다.

[실무 프로젝트: Cortex-M QEMU 펌웨어 부팅 및 오류 주입](실행검증_qemu-firmware/README.md) — 실제 ARM ELF 링크, Reset 벡터와 CPU 에뮬레이션 실행, 정상/오류 종료를 확인합니다.

[실무 프로젝트: Loom 동시성 모델과 결함 재현](동시성검증_loom/README.md) — Release/Acquire 공개 순서, CAS 소유권, Reset/Completion 경합 및 두 결함 모델의 반례를 검사합니다.

[실무 프로젝트: Boot·DMA·AXI-Lite·Scoreboard 통합 검증](시스템검증_system-lab/README.md) — 바이너리 형식, 큐 소유권과 reset, 5채널 트레이스, 데이터 기대값 및 독립 Python fixture를 실제 CLI와 통합 테스트로 검증합니다.

[실무 프로젝트: ELF·PCIe 바이너리 분석](바이너리분석_binary-inspection/README.md) — 실제 ELF 프로그램 헤더의 readelf 대조, 저장된 PCIe BAR·Capability·Link·AER 해석과 전후 회귀 판정을 구현합니다.

[실무 프로젝트: 검증 증거 무결성·완결성 검사기](증거검증_evidence-verifier/README.md) — 시험 계획, 실행 ID, 증거 파일의 크기와 SHA-256을 검사하며 PASS·FAIL·INCOMPLETE·INVALID를 구분합니다.

[실무 프로젝트: Cortex-M Assembly 시작 코드·RAM 초기화 검증](시작코드검증_startup-memory/README.md) — .data Flash→RAM 복사, .bss zeroing, ELF VMA/LMA, 패턴 검사와 세 독립 결함 빌드를 실제 QEMU에서 검증합니다.

[실무 프로젝트: Linux 공유 메모리·완료 이벤트 검증](리눅스IO_linux-io-lab/README.md) — 실제 memfd/mmap, eventfd/epoll, FD·매핑 수명, 스레드 안전성 제한, 완료 큐·timeout을 검증합니다.

[실무 프로젝트: Non-coherent DMA 캐시 소유권](DMA캐시검증_dma-coherency/README.md) — clean/invalidate 누락, cache-line 공유와 write-back 손실을 재현하고 방향·범위·소유권 관리 모형을 검증합니다.

[실무 프로젝트: Cortex-M SysTick 예외 및 벡터 검증](인터럽트검증_systick/README.md) — 실제 ARM ELF의 exception vector, atomic ISR counter, TICKINT 누락과 잘못된 vector 연결을 QEMU에서 검증합니다.

[실무 프로젝트: Scatter-Gather와 대용량 데이터 비교](산재전송검증_sg-integrity/README.md) — DMA 주소·boundary·정렬 제약의 디스크립터 계획, 독립 coverage 검사와 4 MiB 파일 오류 위치 분석을 실행합니다.

[실무 프로젝트: SerDes BER 신뢰상한·Shmoo 마진 분석](링크마진검증_ber-shmoo/README.md) — 이항분포의 단측 신뢰상한, Python Decimal 독립 비교, 미측정점과 PASS island를 구별하는 2차원 격자 분석을 검증합니다.

## 문법과 핵심 개념

| 개념 | 설명 |
|---|---|
| `let`, `mut` | 기본 불변 바인딩, 필요한 경우 명시적 가변 바인딩 |
| `u32`, `i32`, `usize` | 부호 없는/있는 고정폭 정수, 주소 크기 정수 |
| `&[T]`, `&mut T` | 소유권을 이동시키지 않는 공유/배타적 차용 |
| `Option<T>`, `Result<T,E>` | 값의 부재 및 오류를 타입으로 표현 |
| `?` | 실패 값을 호출자로 전달하는 연산자 |
| `match`, `if`, `while` | 패턴과 제어 흐름 |
| `Vec<T>`, `const N: usize` | 가변 길이 컬렉션과 상수 제네릭 |
| Lifetime(수명) | 반환 참조가 원래 입력보다 오래 살아남지 않도록 제한 |

## 연습 문제 | Practice problems

| 번호 | 문제와 풀이 |
|---|---|
| 01 | [배열에서 값의 개수](연습문제_problems/01-배열의값개수_count-equal.md) |
| 02 | [유니코드 문자열의 역순](연습문제_problems/02-유니코드역순_reverse-scalars.md) |
| 03 | [이진 탐색으로 첫 번째 경계 찾기](연습문제_problems/03-이진탐색경계_lower-bound.md) |
| 04 | [스택으로 괄호 중첩 검사](연습문제_problems/04-괄호중첩_balanced.md) |
| 05 | [유클리드 호제법](연습문제_problems/05-유클리드호제법_gcd.md) |
| 06 | [정수 오버플로 없는 버퍼 범위 검사](연습문제_problems/06-버퍼범위검사_checked-end.md) |
| 07 | [길이 접두사 바이너리 프레임](연습문제_problems/07-바이너리프레임_parse-frame.md) |
| 08 | [소유권을 유지하는 고정 용량 FIFO](연습문제_problems/08-고정용량FIFO_fixed-ring.md) |
| 09 | [오버플로 없는 정수 평균](연습문제_problems/09-정수평균_integer-mean.md) |
| 10 | [레지스터 비트 필드 수정 모델](연습문제_problems/10-레지스터비트필드_set-field.md) |

[검증된 전체 소스](src/lib.rs) · [실행 예제](src/main.rs) · [Cargo 설정](Cargo.toml)

## 실행 및 실제 검증 | Reproduction and observed results

이 디렉터리에서 실행합니다. Rust 2021 edition, 외부 crate 없음.

```bash
rustc --version
cargo --version
cargo test --offline -- --nocapture
cargo test --offline --release
cargo run --offline --quiet
```

2026-12-25 GitHub-hosted Ubuntu 24.04 x86-64에서 rustc 1.100.1로 Debug 11/11 단위 검사, Release 11/11 단위 검사, 두 모드에서 각각 2/2 compile-fail doctest, 프로그램 실행을 확인했습니다. 두 doctest에서 이동 후 사용(E0382)과 공유 차용 중 가변 차용(E0502)을 거절했습니다. [검증 기록](VALIDATION.md)과 [기계 판독 결과](VALIDATION.json)에 조건 및 해시를 남겼습니다. 같은 테스트를 두 프로파일에서 실행한 것이므로 서로 다른 문제 26개를 푼 의미는 아닙니다.

## 시스템 검증과의 연결

버퍼 범위, 프레임 길이와 큐, 레지스터 값은 장치 검증에서 흔히 발생하는 소프트웨어 경계 문제입니다. 이 자료의 PASS는 호스트에서 실행한 순수 Rust 모델과 테스트에 한정됩니다. 실제 하드웨어, 커널 드라이버, DMA 캐시 일관성, MMIO, 멀티스레드 안전성, 형식 증명을 수행했다고 해석해서는 안 됩니다.

## 참고 자료

- [The Rust Programming Language: Ownership](https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html)
- [Rust std::primitive::u32](https://doc.rust-lang.org/std/primitive.u32.html)
- [Rust std::option::Option](https://doc.rust-lang.org/std/option/enum.Option.html)
- [Rust std::collections::VecDeque](https://doc.rust-lang.org/std/collections/struct.VecDeque.html)
- [Rust doctests](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html)

## English

Ten original Rust exercises connect basic syntax, ownership, borrowing, algorithmic correctness and pure system-validation models. See the linked problem notes for the contracts, implementations, complexity and test scope. These are not external judge submissions. Both debug and optimized builds passed the documented checks on 2026-12-25. The examples use safe Rust, no external crates and no physical hardware.
