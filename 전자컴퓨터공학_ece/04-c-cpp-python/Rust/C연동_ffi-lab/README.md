# C와 Rust의 실제 ABI 연동 | 181–185

이 프로젝트는 실제 C 컴파일러에서 만든 정적 라이브러리를 Rust가 호출하고, C 실행 파일이 Rust 정적 라이브러리를 호출하는 양방향 검증입니다. 대상은 x86-64 Linux 호스트입니다. 실제 MCU의 C ABI 및 링크 환경은 별도로 검증해야 합니다.

## 구조

```text
c/validation.h   공통 C 자료형 및 함수 선언
c/reference.c    C 기준 구현
build.rs         cc/ar 실행 및 Cargo 링크 설정
src/lib.rs       Rust 구현, C 호출, C ABI 공개 함수
tests/abi.rs     Rust 통합 검사 10개
c/caller.c       실제 C 실행 파일의 Rust 함수 호출
```

## 181. repr(C)와 sizeof·alignof·offsetof

C와 Rust의 자료형 이름이 같아 보이더라도 구조체의 패딩, 정렬, ABI가 맞아야 합니다. repr(C)는 현재 타깃의 C 규칙에 맞는 배치를 요구합니다. Rust의 size_of/align_of/offset_of와 실제 C의 sizeof/_Alignof/offsetof를 비교합니다. 예제 1은 실제 두 언어 결과 비교이며 예제 2는 Linux x86-64의 Header 예상 배치 (12,4,4,8)를 확인합니다. 메모리 전체를 파일로 직렬화하는 문제와는 다릅니다.

## 182. 독립 C 기준 모델을 Rust에서 호출

C의 c_bitcount는 32번 시프트하여 1 비트 수를 셉니다. Rust의 count_ones와 별개 구현이므로 공통 오류를 줄이는 비교 방법입니다. 예제 1은 0, 1, 최상위 비트, 최댓값을 확인합니다. 예제 2는 65,536개 입력에 대해 낮은 16비트, 높은 16비트, 반복된 16비트 패턴의 총 196,608개 비교를 수행합니다. 두 함수는 동일한 C ABI의 u32/uint32_t를 사용합니다.

## 183. C 함수 포인터와 Rust 콜백

Rust의 extern "C" 함수 포인터를 C에 전달하고 C에서 두 번 호출합니다. 함수의 호출 규약과 인자·결과 표현이 일치해야 하며 콜백은 panic으로 C 경계를 unwind하지 않도록 설계합니다. 예제 1은 명시적 wrapping 증가를 두 번 수행하며 일반 값과 최댓값 랩을 확인합니다. 예제 2는 두 번 비트 반전하면 원래 값과 같다는 성질을 확인합니다.

## 184. C에서 Rust를 호출하는 주소 범위 검사

rust_bound_end는 repr(C) 결과 구조체로 상태 코드와 끝 주소를 반환합니다. 포인터가 없으므로 호출자의 메모리 수명과 무관합니다. 예제 1은 끝 경계와 빈 구간, 예제 2는 용량 초과와 덧셈 오버플로를 확인합니다. C 실행 파일도 이 Rust 함수를 직접 호출합니다.

## 185. C 포인터·길이와 안전한 Rust 슬라이스 경계

rust_bit_errors는 포인터 2개와 길이를 받아 오류 비트 수를 계산합니다. 길이 0은 포인터를 읽지 않고 성공하며, 표현 불가능한 길이와 null은 거절합니다. 예제 1은 유효한 C 호환 배열과 빈 요청, 예제 2는 null과 표현 불가능한 크기를 역참조 전에 거절하는지 검사합니다. non-null은 유효성·수명·초기화를 증명하지 않습니다. 양쪽 포인터의 유효한 메모리는 호출자가 보장해야 합니다. 다른 스레드나 DMA가 동시에 같은 메모리를 수정하는 상황은 이 API의 계약 밖입니다. 안전 계약을 만족하지 않는 임의 주소를 역참조하는 실험은 하지 않습니다.

## 실제 실행 결과

2026-12-25 Ubuntu 24.04 x86-64, Rust 1.100.1에서 C 기준 함수를 실제 링크하여 Debug와 Release의 Rust 통합 검사 각각 10/10을 통과했습니다. Clippy 경고 금지 검사도 통과했습니다. Rust 정적 라이브러리에서 두 공개 심벌을 확인한 뒤 C17 컴파일러로 별도의 C 호출 프로그램을 링크하고 실제 실행하여 `C_CALLER_RUST_RANGE_AND_BUFFER_PASS`를 얻었습니다. 실물 장치에서 C/Rust ABI나 DMA 버퍼를 검증한 결과는 아닙니다.

## 재현 명령

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
cargo build --offline --release
cc -std=c17 -Wall -Wextra -Wpedantic -Werror c/caller.c target/release/librust_ffi_lab.a -ldl -lpthread -lm -o /tmp/rust-ffi-caller
/tmp/rust-ffi-caller
```

[실행 코드](src/lib.rs) · [C 구현](c/reference.c) · [공통 헤더](c/validation.h) · [Rust 검사](tests/abi.rs) · [C 실행 예제](c/caller.c) · [검증 기록](VALIDATION.md)
