# Rust 실무 학습과 실행 검증 | Rust curriculum and executable validation

[앞선 10개 실습](../README.md) · [전자·컴퓨터공학](../../../README.md) · [검증 결과](VALIDATION.md)

기초 문법에서 시작해 메모리 소유권, 자료형과 추상화, 알고리즘, 동시성과 I/O, 저수준 메모리와 FFI, 비동기 및 실무 검증 설계로 연결합니다. 모든 주제는 왜 필요한지, 코드가 의미하는 것, 정상·경계·오류 입력을 포함한 2~3개의 실행 예제, 실무 적용 및 적용 한계를 함께 읽을 수 있습니다. 자체 작성 연습 문제와 AI 지원 설명이며 외부 온라인 채점 사이트의 정식 제출 기록은 아닙니다.

## 학습 장과 검증 범위

| 장 | 주제 | 주제 수 | 실행 예제 수 |
|---|---|---:|---:|
| 01 | [기본 문법·수치·제어 흐름](chapters/01-language-basics.md) | 10 | 22 |
| 02 | [소유권·차용·수명·문자열](chapters/02-ownership-borrowing.md) | 10 | 20 |
| 03 | [구조체·열거형·패턴·트레이트·제네릭](chapters/03-types-abstraction.md) | 10 | 20 |
| 04 | [오류 처리·반복자·자료구조](chapters/04-errors-collections.md) | 10 | 20 |
| 05 | [알고리즘·자료구조·정당성](chapters/05-algorithms.md) | 10 | 20 |
| 06 | [시스템 데이터·바이트·프로토콜·검증](chapters/06-systems-data.md) | 10 | 20 |
| 07 | [동시성·스레드·공유 상태](chapters/07-concurrency.md) | 10 | 20 |
| 08 | [입출력·파일·네트워크·CLI](chapters/08-io-network.md) | 10 | 20 |
| 09 | [저수준 메모리·임베디드·FFI](chapters/09-low-level.md) | 10 | 20 |
| 10 | [테스트 설계·수치·성능·안전한 추상화](chapters/10-testing-design.md) | 10 | 20 |
| 11 | [모듈·오류 타입·소유 포인터·추상화](chapters/11-advanced-abstraction.md) | 10 | 21 |
| 12 | [비동기·원자적 상태·동시성 심화](chapters/12-async-concurrency.md) | 10 | 20 |
| 13 | [실무 API 설계·표준 라이브러리·도구](chapters/13-production-idioms.md) | 10 | 20 |
| 14 | [알고리즘 심화·탐색·최적화 패턴](chapters/14-algorithm-patterns.md) | 10 | 20 |
| | 합계 | 140 | 283 |

별도로 no_std 라이브러리 연동 단위 검사 1개, 공개 API 통합 테스트 2개, rustdoc 검사 7개(정상 예제 1개 및 컴파일 실패 6개)를 실행합니다. Debug, Release, diagnostics feature 구성에서 각각 284개 단위 검사, 2개 통합 검사, 7개 문서 검사가 모두 통과했습니다. no_std 라이브러리의 독립 빌드와 경고를 오류로 취급한 Clippy 검사도 통과했습니다.

## 프로젝트와 실행 도구

Rust 설치 방법은 [공식 rustup 안내](https://www.rust-lang.org/tools/install)를 참고합니다. 검증한 도구는 rustc/Cargo 1.100.1, Linux x86-64입니다. 이 과정에는 외부 crate를 내려받을 필요가 없습니다. 별도 core-model은 경로 의존성입니다.

```text
Cargo.toml             패키지, 경로 의존성과 feature
src/lib.rs             테스트 모듈, 컴파일 실패 문서 검사
src/ch01.rs ~ ch14.rs   실제 주제별 구현과 assert 예제
src/public_api.rs      공개 데이터 비교 모델
tests/public_api.rs    외부 사용자 관점 통합 테스트
core-model/            #![no_std] 별도 라이브러리
chapters/              코드와 동일한 예제, 개념과 적용 한계
VALIDATION.md / .json  도구, 실행 결과, SHA-256 및 범위
```

이 디렉터리에서 실행합니다.

```bash
rustc --version --verbose
cargo --version
cargo test --offline
cargo test --offline --release
cargo test --offline --features diagnostics
cargo build --offline --manifest-path core-model/Cargo.toml --release
cargo clippy --offline --all-targets --all-features -- -D warnings
```

특정 주제만 확인하려면 `cargo test --offline topic_60_dma_descriptor -- --nocapture`처럼 테스트 이름을 필터링합니다. 컴파일 실패 예제는 `cargo test --offline --doc -- --nocapture`로 확인합니다. `cargo test --offline --test public_api`는 별도의 통합 테스트입니다. 기본 설정과 diagnostics feature를 모두 실행합니다.

## C·C++·Python에서 넘어오는 학습 경로

| 익숙한 개념 | Rust에서 살필 개념 |
|---|---|
| C의 포인터와 배열 길이 | 슬라이스, 참조, 범위, unsafe 계약 |
| C++의 RAII와 소유 포인터 | move, Drop, Box, Rc, Arc, Weak |
| C/C++ 구조체와 ABI | repr(C), 정렬, 패딩, extern C |
| Python 예외 및 동적 자료형 | Option, Result, Error, trait bound |
| Python 반복문과 리스트 | Iterator, collect, Vec, 소유권 |
| pthread/C11 atomics | Mutex, Condvar, mpsc, Atomic, Ordering |
| 펌웨어의 주소·레지스터 | core, no_std, volatile, 장치별 접근 계약 |

호스트에서 실제 파일·로컬 루프백 TCP/UDP·libc 호출·스레드 실행을 포함합니다. volatile은 유효한 RAM에서만 확인합니다. DMA·MMIO·인터럽트·캐시 일관성 및 상태 기계 예제는 소프트웨어 모델이며 물리 장치 시험은 아닙니다. no_std는 호스트 타깃에서 별도 라이브러리 빌드를 확인한 것이며 Cortex-M 등 보드용 링크·플래시·실물 실행과는 구분합니다. 비동기 장은 표준 Future/Pin을 직접 확인하며 범용 런타임의 운용·성능을 보장하지 않습니다. 유한한 테스트 성공은 모든 입력에 대한 수학적 증명이나 제품 안전 인증과 같지 않습니다.

## 공식 참고 자료

- [The Rust Programming Language](https://doc.rust-lang.org/book/) — 기본 개념, 소유권, 오류, 동시성
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/) — 작은 문법 예제
- [Rust Reference](https://doc.rust-lang.org/reference/) — 언어 규칙
- [Standard Library](https://doc.rust-lang.org/std/) · [core](https://doc.rust-lang.org/core/) — API와 안전 계약
- [Cargo Book](https://doc.rust-lang.org/cargo/) — 패키지, feature, 테스트와 빌드
- [Rustdoc Book](https://doc.rust-lang.org/rustdoc/) · [Clippy](https://doc.rust-lang.org/clippy/) — 문서 검사 및 정적 검사
- [Rustonomicon](https://doc.rust-lang.org/nomicon/) — unsafe 및 저수준 규칙
- [Embedded Rust Book](https://docs.rust-embedded.org/book/) — 임베디드 타깃과 보드 환경

## English

This curriculum contains 140 original study topics and 283 executable learning examples, organized from language fundamentals to memory ownership, algorithms, protocols, concurrent and asynchronous systems, low-level interfaces, and validation design. Every chapter pairs the exact implementation and assertions with Korean explanations and practical context. The compiler and CI tests were executed on Linux. The observed tests do not constitute external judge submissions, hardware qualification, comprehensive formal proof, or a claim of exhaustive coverage of the Rust ecosystem.
