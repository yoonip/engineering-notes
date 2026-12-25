# 소유권·차용·수명·문자열

[전체 학습 목록](../README.md) · [실행 소스](../src/ch02.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 11. 소유권 이동과 반환

String과 Vec처럼 소유 자원이 있는 값은 기본적으로 이동합니다. 소유권을 받는 함수는 자원을 변경하고 반환할 수 있습니다.

### 구현과 문법

```rust
fn append_owned(mut s: String, suffix: &str) -> String {
    s.push_str(suffix);
    s
}
fn take_buffer(data: Vec<u8>) -> usize { data.len() }
```

### 실제 실행 예제

1. 소유권을 돌려받기

```rust
let data = String::from("DMA");
let data = append_owned(data, "-OK");
assert_eq!(data, "DMA-OK");
```

2. 소비하는 함수

```rust
let data = vec![1,2,3];
assert_eq!(take_buffer(data), 3);
```

### 실무 적용과 범위

버퍼 소유권을 처리 단계 사이에서 이전하면 실수로 이전 버퍼를 사용하는 위험을 줄입니다.

## 12. Copy와 Clone의 차이

Copy 타입은 대입 뒤 원래 값을 계속 쓸 수 있습니다. Clone은 명시적인 복제이며 Vec의 clone은 별도 원소 저장소를 만듭니다. Clone 구현이 언제나 깊은 복사인 것은 아닙니다.

### 구현과 문법

```rust
fn change_word(mut x: u32) -> u32 { x |= 1; x }
fn cloned_buffer(data: &[u8]) -> Vec<u8> { data.to_vec() }
```

### 실제 실행 예제

1. 정수는 Copy

```rust
let x = 8_u32;
assert_eq!(change_word(x), 9);
assert_eq!(x, 8);
```

2. 독립된 복사

```rust
let original = vec![1,2];
let mut copied = cloned_buffer(&original);
copied[0] = 9;
assert_eq!(original, vec![1,2]);
assert_eq!(copied, vec![9,2]);
```

### 실무 적용과 범위

원시 레지스터 스냅샷과 소유 버퍼 복사 비용을 구분합니다.

## 13. 공유 차용과 슬라이스

&T는 공유 참조이고 &[T]에는 원소 구간과 길이가 있습니다. 소유권을 넘기지 않고 읽을 수 있습니다.

### 구현과 문법

```rust
fn checksum(data: &[u8]) -> u128 { data.iter().map(|&x| u128::from(x)).sum() }
fn header(data: &[u8]) -> Option<&[u8]> { data.get(..2) }
```

### 실제 실행 예제

1. 동일 버퍼 재사용

```rust
let frame = vec![10,20,30];
assert_eq!(checksum(&frame), 60);
assert_eq!(frame.len(), 3);
```

2. 경계가 있는 헤더

```rust
assert_eq!(header(&[1,2,3]), Some(&[1,2][..]));
assert_eq!(header(&[1]), None);
```

### 실무 적용과 범위

수신 프레임을 읽는 파서 여러 개가 동일한 버퍼를 복사 없이 사용합니다.

## 14. 배타적 가변 차용

&mut T는 배타적 접근을 표현합니다. 한 참조가 살아 있는 동안 같은 위치에 충돌하는 참조를 만들 수 없습니다. 내부 가변성은 별도의 타입 규칙으로 관리됩니다.

### 구현과 문법

```rust
fn clear(bytes: &mut [u8]) { bytes.fill(0); }
fn set_if_nonempty(bytes: &mut [u8], value: u8) -> bool {
    if let Some(first) = bytes.first_mut() { *first = value; true } else { false }
}
```

### 실제 실행 예제

1. 제자리 초기화

```rust
let mut b = [3,4,5];
clear(&mut b);
assert_eq!(b, [0,0,0]);
```

2. 빈 버퍼 처리

```rust
assert!(!set_if_nonempty(&mut [], 9));
let mut b = [1,2];
assert!(set_if_nonempty(&mut b, 9));
assert_eq!(b, [9,2]);
```

### 실무 적용과 범위

설정 구조체나 버퍼의 갱신 권한을 함수 시그니처에서 나타냅니다.

## 15. 서로 겹치지 않는 슬라이스

split_at_mut는 하나의 가변 슬라이스를 겹치지 않는 두 구간으로 나눕니다. 임의 인덱스 두 개를 각각 가변 참조로 만드는 것과 다릅니다.

### 구현과 문법

```rust
fn mark(frame: &mut [u8], split: usize) -> bool {
    if split > frame.len() { return false; }
    let (header, payload) = frame.split_at_mut(split);
    header.fill(0xaa);
    payload.fill(0x55);
    true
}
```

### 실제 실행 예제

1. 헤더와 payload 분리

```rust
let mut frame = [0;5];
assert!(mark(&mut frame, 2));
assert_eq!(frame, [0xaa,0xaa,0x55,0x55,0x55]);
```

2. 경계와 실패

```rust
let mut b = [0;2];
assert!(!mark(&mut b, 3));
assert_eq!(b, [0,0]);
assert!(mark(&mut b, 0));
assert_eq!(b, [0x55,0x55]);
```

### 실무 적용과 범위

헤더와 데이터 구간을 독립적으로 수정하거나 두 작업 영역을 분리합니다.

## 16. 명시적 수명과 반환 참조

수명 파라미터는 참조가 유효한 관계를 표현합니다. 수명을 적는다고 데이터의 실제 수명이 연장되지 않습니다. 두 입력 중 하나를 반환하면 공통 수명으로 제약할 수 있습니다.

### 구현과 문법

```rust
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
fn prefix(data: &[u8], n: usize) -> Option<&[u8]> { data.get(..n) }
```

### 실제 실행 예제

1. 공통 수명의 두 입력

```rust
let a = String::from("abc");
let b = String::from("x");
assert_eq!(longer(&a, &b), "abc");
```

2. 반환 슬라이스

```rust
let data = [1,2,3];
assert_eq!(prefix(&data, 2), Some(&data[..2]));
assert_eq!(prefix(&data, 4), None);
```

### 실무 적용과 범위

빌린 설정 문자열이나 버퍼 필드를 함수 경계를 넘어 안전하게 반환합니다.

## 17. String, str과 UTF-8 경계

String은 UTF-8 소유 문자열이고 &str은 빌린 UTF-8 구간입니다. len은 바이트 수이며 chars는 유니코드 스칼라 값입니다. get을 사용하면 문자 경계를 벗어난 슬라이스를 거절할 수 있습니다.

### 구현과 문법

```rust
fn lengths(s: &str) -> (usize, usize) { (s.len(), s.chars().count()) }
fn safe_prefix(s: &str, n: usize) -> Option<&str> { s.get(..n) }
```

### 실제 실행 예제

1. UTF-8 길이

```rust
assert_eq!(lengths("한A🙂"), (8,3));
assert_eq!(lengths(""), (0,0));
```

2. 문자 경계

```rust
assert_eq!(safe_prefix("한A", 1), None);
assert_eq!(safe_prefix("한A", 3), Some("한"));
```

### 실무 적용과 범위

로그 파일·국제화 문자열의 바이트 길이와 사용자 표시 길이를 혼동하지 않습니다.

## 18. Option의 참조 변환

Option::as_ref와 as_mut는 내부 값을 이동시키지 않고 참조로 바꿉니다. take는 원래 Option을 None으로 바꾸면서 소유권을 반환합니다.

### 구현과 문법

```rust
fn len_of(x: &Option<String>) -> Option<usize> { x.as_ref().map(String::len) }
fn consume(x: &mut Option<Vec<u8>>) -> Option<Vec<u8>> { x.take() }
```

### 실제 실행 예제

1. 선택 값 조회

```rust
let name = Some(String::from("link"));
assert_eq!(len_of(&name), Some(4));
assert_eq!(name.as_deref(), Some("link"));
assert_eq!(len_of(&None), None);
```

2. 소유권 소비

```rust
let mut packet = Some(vec![1,2]);
assert_eq!(consume(&mut packet), Some(vec![1,2]));
assert_eq!(consume(&mut packet), None);
```

### 실무 적용과 범위

설정의 선택적 필드 조회와 완료된 요청의 단일 소비를 나눕니다.

## 19. Cow와 지연 복사

Cow는 빌린 값 또는 소유 값을 담습니다. 수정하지 않아도 되는 입력은 그대로 빌리고 필요한 경우에만 소유 문자열을 만듭니다.

### 구현과 문법

```rust
use std::borrow::Cow;
fn normalize(s: &str) -> Cow<'_, str> {
    if s.contains('\r') { Cow::Owned(s.replace('\r', "")) }
    else { Cow::Borrowed(s) }
}
```

### 실제 실행 예제

1. 정상 입력은 빌리기

```rust
let text = String::from("ok\n");
let out = normalize(&text);
assert!(matches!(out, Cow::Borrowed(_)));
assert_eq!(out, "ok\n");
```

2. 변경 시에만 소유

```rust
let out = normalize("ok\r\n");
assert!(matches!(out, Cow::Owned(_)));
assert_eq!(out, "ok\n");
```

### 실무 적용과 범위

로그 정규화나 텍스트 필터에서 대부분의 정상 입력에 불필요한 할당을 피합니다.

## 20. RAII와 Drop

소유 객체가 정상적으로 범위를 벗어날 때 Drop 구현이 호출됩니다. 프로세스 강제 종료·abort·전원 상실에서는 정리를 보장하지 않습니다.

### 구현과 문법

```rust
use std::cell::Cell;
struct Guard<'a>(&'a Cell<u32>);
impl Drop for Guard<'_> {
    fn drop(&mut self) { self.0.set(self.0.get() + 1); }
}
fn guarded(counter: &Cell<u32>, ok: bool) -> Result<(), ()> {
    let _guard = Guard(counter);
    if !ok { return Err(()); }
    Ok(())
}
```

### 실제 실행 예제

1. 정상 스코프 종료

```rust
let n = Cell::new(0);
{ let _g = Guard(&n); assert_eq!(n.get(), 0); }
assert_eq!(n.get(), 1);
```

2. 오류 반환 경로

```rust
let n = Cell::new(0);
assert_eq!(guarded(&n, false), Err(()));
assert_eq!(n.get(), 1);
assert_eq!(guarded(&n, true), Ok(()));
assert_eq!(n.get(), 2);
```

### 실무 적용과 범위

장치 핸들·파일·락 등의 자원 수명을 타입에 묶되 실패 복구를 별도로 설계합니다.

