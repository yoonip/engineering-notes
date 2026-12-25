# 기본 문법·수치·제어 흐름

[전체 학습 목록](../README.md) · [실행 소스](../src/ch01.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 01. 바인딩, 불변성과 섀도잉

let은 기본적으로 불변 바인딩을 만들고 mut는 같은 바인딩을 변경할 수 있게 합니다. 같은 이름의 let은 새 바인딩으로 이전 이름을 가리며 자료형도 바꿀 수 있습니다.

### 구현과 문법

```rust
fn parse_port(text: &str) -> Option<u16> {
    let port = text.trim(); // &str 바인딩
    let port = port.parse::<u16>().ok()?; // 이름은 같지만 새 u16 바인딩
    Some(port)
}
fn tick(mut count: u32) -> u32 {
    count = count.saturating_add(1);
    count
}
```

### 실제 실행 예제

1. 문자열에서 포트로

```rust
assert_eq!(parse_port(" 443 "), Some(443));
assert_eq!(parse_port("65536"), None);
```

2. 가변 카운터의 경계

```rust
assert_eq!(tick(7), 8);
assert_eq!(tick(u32::MAX), u32::MAX);
```

### 실무 적용과 범위

입력 문자열을 파싱해 수치로 바꾸는 단계와 갱신되는 상태 카운터를 구분합니다.

## 02. 정수 폭과 표현 범위

u8, i16, u32는 폭과 부호가 다릅니다. signed 값의 비트 표현과 값의 해석을 구분하며, 주소용 usize의 폭은 플랫폼에 따라 다릅니다.

### 구현과 문법

```rust
fn signed_sample(raw: u8) -> i16 {
    i16::from(i8::from_ne_bytes([raw]))
}
fn combine(high: u8, low: u8) -> u16 {
    u16::from(high) << 8 | u16::from(low)
}
```

### 실제 실행 예제

1. 부호 있는 샘플

```rust
assert_eq!(signed_sample(0x80), -128);
assert_eq!(signed_sample(0xff), -1);
assert_eq!(signed_sample(127), 127);
```

2. 두 바이트 결합

```rust
assert_eq!(combine(0x12, 0x34), 0x1234);
assert_eq!(combine(255, 255), u16::MAX);
```

### 실무 적용과 범위

레지스터, ADC 샘플, 바이너리 파일의 고정폭을 데이터 계약으로 표현합니다.

## 03. 오버플로 정책의 선택

checked는 실패를 Option으로, saturating은 범위 끝으로, wrapping은 모듈러 연산으로 표현합니다. 일반 + 연산의 오버플로 검사는 빌드 설정에 따라 달라질 수 있으므로 의도에 맞는 메서드를 사용합니다.

### 구현과 문법

```rust
fn address(base: u32, offset: u32) -> Option<u32> { base.checked_add(offset) }
fn saturating_errors(n: u8) -> u8 { n.saturating_add(1) }
fn next_sequence(n: u8) -> u8 { n.wrapping_add(1) }
```

### 실제 실행 예제

1. 주소 계산

```rust
assert_eq!(address(4096, 4), Some(4100));
assert_eq!(address(u32::MAX, 1), None);
```

2. 오류 카운터

```rust
assert_eq!(saturating_errors(254), 255);
assert_eq!(saturating_errors(255), 255);
```

3. 순환 시퀀스

```rust
assert_eq!(next_sequence(255), 0);
assert_eq!(next_sequence(2), 3);
```

### 실무 적용과 범위

실패해야 하는 주소 계산, 포화 카운터, 순환 시퀀스 번호를 분리합니다.

## 04. 안전한 정수 변환

From은 손실 없는 변환에, TryFrom은 실패할 수 있는 좁히기 변환에 사용합니다. as는 정수 변환에서 잘림 또는 부호 변환을 일으킬 수 있습니다.

### 구현과 문법

```rust
fn encode_len(n: usize) -> Option<u16> { u16::try_from(n).ok() }
fn widen(x: i16) -> i32 { i32::from(x) }
```

### 실제 실행 예제

1. 좁히는 변환

```rust
assert_eq!(encode_len(65535), Some(65535));
assert_eq!(encode_len(65536), None);
```

2. 부호를 유지하는 확장

```rust
assert_eq!(widen(i16::MIN), -32768);
assert_eq!(widen(7), 7);
assert_eq!(256_u16 as u8, 0);
```

### 실무 적용과 범위

길이 필드나 하드웨어 제어값을 좁힐 때 값의 범위를 먼저 검증합니다.

## 05. 부동소수점, NaN, 허용 오차

이진 부동소수점은 모든 십진수를 정확히 표현하지 못합니다. 절대 오차와 상대 오차를 함께 쓰고 NaN/무한대 정책을 정합니다.

### 구현과 문법

```rust
fn close(a: f64, b: f64, atol: f64, rtol: f64) -> bool {
    if !a.is_finite() || !b.is_finite() || atol < 0.0 || rtol < 0.0
        || !atol.is_finite() || !rtol.is_finite() { return false; }
    if a == b { return true; }
    let scale = a.abs().max(b.abs());
    // 정규화하여 큰 유한값의 차이와 허용 오차가 동시에 무한대가 되는 것을 피합니다.
    (a / scale - b / scale).abs() <= atol / scale + rtol
}
```

### 실제 실행 예제

1. 근사 계산

```rust
assert!(close(0.1 + 0.2, 0.3, 1e-12, 0.0));
assert!(!close(1.0, 1.1, 1e-3, 1e-3));
```

2. 비정상 측정

```rust
assert!(!close(f64::NAN, 1.0, 1.0, 1.0));
assert!(!close(f64::INFINITY, f64::INFINITY, 0.0, 0.0));
```

3. 큰 값의 상대 오차

```rust
assert!(close(1e6, 1e6 + 1.0, 0.0, 1e-5));
assert!(!close(f64::MAX, -f64::MAX, 0.0, 1.5));
assert!(close(f64::MAX, -f64::MAX, 0.0, 2.0));
```

### 실무 적용과 범위

측정값의 허용 오차 판정에서 단위와 유한성 검사를 분리합니다.

## 06. 논리식과 단락 평가

&&는 왼쪽이 거짓이면, ||는 왼쪽이 참이면 오른쪽을 평가하지 않습니다. 이 순서는 안전한 검사 순서를 구성하는 데 유용합니다.

### 구현과 문법

```rust
fn has_magic(data: &[u8]) -> bool {
    !data.is_empty() && data[0] == 0xa5
}
fn should_retry(busy: bool, transient: bool, fatal: bool) -> bool {
    !fatal && (busy || transient)
}
```

### 실제 실행 예제

1. 빈 입력도 안전

```rust
assert!(!has_magic(&[]));
assert!(has_magic(&[0xa5, 0]));
```

2. 재시도 정책

```rust
assert!(should_retry(true, false, false));
assert!(!should_retry(true, true, true));
```

### 실무 적용과 범위

길이 검사 후 배열을 읽거나, 준비 상태와 오류 상태를 분리합니다.

## 07. 조건식과 패턴 분기

if와 match는 값도 반환할 수 있습니다. match는 가능한 패턴을 빠짐없이 처리해야 하며 _는 그 외의 경우를 처리합니다.

### 구현과 문법

```rust
fn grade(ok: bool) -> &'static str {
    if ok { "PASS" } else { "FAIL" }
}
fn decode(code: u8) -> &'static str {
    match code { 0 => "idle", 1..=3 => "busy", 255 => "fault", _ => "unknown" }
}
```

### 실제 실행 예제

1. 판정 문자열

```rust
assert_eq!(grade(true), "PASS");
assert_eq!(grade(false), "FAIL");
```

2. 상태 코드

```rust
assert_eq!(decode(2), "busy");
assert_eq!(decode(255), "fault");
assert_eq!(decode(17), "unknown");
```

### 실무 적용과 범위

시험 결과의 범주 및 장치 상태 코드를 명시적으로 디코딩합니다.

## 08. for, while, loop의 종료 조건

for는 IntoIterator를 사용하고 while은 조건을 매 반복 확인합니다. loop는 break 값으로 결과를 만들 수 있습니다. 종료 조건과 반복 범위를 드러내는 것이 중요합니다.

### 구현과 문법

```rust
fn sum_to(n: u16) -> u64 {
    let mut sum = 0_u64;
    for x in 1..=n { sum += u64::from(x); }
    sum
}
fn first_set(mut bits: u32) -> Option<u32> {
    if bits == 0 { return None; }
    let mut index = 0;
    loop {
        if bits & 1 != 0 { break Some(index); }
        bits >>= 1;
        index += 1;
    }
}
```

### 실제 실행 예제

1. 포함 범위

```rust
assert_eq!(sum_to(0), 0);
assert_eq!(sum_to(100), 5050);
```

2. 종료가 보장되는 비트 탐색

```rust
assert_eq!(first_set(0), None);
assert_eq!(first_set(0x8000_0000), Some(31));
assert_eq!(first_set(12), Some(2));
```

### 실무 적용과 범위

제한된 탐색, 계수 및 재시도 예산을 명확히 구현합니다.

## 09. 튜플, 배열, 슬라이스

튜플은 서로 다른 자료형을 묶고 배열은 같은 타입의 고정 길이 원소를 보관합니다. 슬라이스는 가변 길이의 연속 구간을 빌립니다.

### 구현과 문법

```rust
fn minmax(a: i32, b: i32) -> (i32, i32) { (a.min(b), a.max(b)) }
fn channels(raw: [u16; 4]) -> u32 { raw.iter().map(|&x| u32::from(x)).sum() }
```

### 실제 실행 예제

1. 두 결과의 구조 분해

```rust
let (lo, hi) = minmax(7, -3);
assert_eq!((lo, hi), (-3, 7));
```

2. 고정 채널 배열

```rust
assert_eq!(channels([1,2,3,4]), 10);
assert_eq!(channels([u16::MAX;4]), 262140);
```

### 실무 적용과 범위

센서의 고정 채널 수와 동적 수집 데이터 범위를 구분합니다.

## 10. 함수 포인터와 클로저

fn 타입은 함수 포인터이고 클로저는 주변 값을 캡처할 수 있습니다. Fn/FnMut/FnOnce의 차이는 캡처 값 사용 방식에 있습니다.

### 구현과 문법

```rust
fn map_twice(x: i32, f: fn(i32) -> i32) -> i32 { f(f(x)) }
fn select(values: &[i32], threshold: i32) -> Vec<i32> {
    values.iter().copied().filter(|&x| x >= threshold).collect()
}
```

### 실제 실행 예제

1. 함수 포인터

```rust
fn add1(x: i32) -> i32 { x + 1 }
assert_eq!(map_twice(5, add1), 7);
```

2. 캡처된 임계값

```rust
assert_eq!(select(&[1,3,4], 3), vec![3,4]);
assert!(select(&[1,2], 9).is_empty());
```

### 실무 적용과 범위

테스트 오라클과 변환 함수를 인자로 주입해 데이터 처리와 정책을 분리합니다.

