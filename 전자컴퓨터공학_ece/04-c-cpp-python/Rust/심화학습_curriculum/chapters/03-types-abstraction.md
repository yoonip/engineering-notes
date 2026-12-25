# 구조체·열거형·패턴·트레이트·제네릭

[전체 학습 목록](../README.md) · [실행 소스](../src/ch03.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 21. 구조체와 메서드

struct는 함께 의미를 갖는 필드를 묶고 impl에서 메서드를 정의합니다. &self는 조회, &mut self는 변경을 표현합니다.

### 구현과 문법

```rust
struct Trial { passed: u32, failed: u32 }
impl Trial {
    fn record(&mut self, ok: bool) {
        if ok { self.passed = self.passed.saturating_add(1); }
        else { self.failed = self.failed.saturating_add(1); }
    }
    fn total(&self) -> u64 { u64::from(self.passed) + u64::from(self.failed) }
}
```

### 실제 실행 예제

1. 결과 누적

```rust
let mut t = Trial { passed: 0, failed: 0 };
t.record(true); t.record(false); t.record(true);
assert_eq!((t.passed,t.failed,t.total()), (2,1,3));
```

2. 카운터 범위

```rust
let mut t = Trial { passed: u32::MAX, failed: 1 };
t.record(true);
assert_eq!(t.total(), 4294967296);
```

### 실무 적용과 범위

시험 결과의 상태와 횟수를 하나의 타입에 묶어 일관된 갱신 경로를 제공합니다.

## 22. 열거형과 상태별 데이터

enum의 각 variant는 자체 데이터를 가질 수 있습니다. 상태별로 유효한 필드를 다르게 두면 불가능한 조합을 줄일 수 있습니다.

### 구현과 문법

```rust
#[derive(Debug, PartialEq, Eq)]
enum Response { Data(Vec<u8>), Timeout, Fault(u8) }
fn disposition(r: &Response) -> &'static str {
    match r { Response::Data(_) => "accept", Response::Timeout => "retry", Response::Fault(_) => "stop" }
}
```

### 실제 실행 예제

1. 데이터와 타임아웃

```rust
assert_eq!(disposition(&Response::Data(vec![7])), "accept");
assert_eq!(disposition(&Response::Timeout), "retry");
```

2. 오류의 상세 코드

```rust
let r = Response::Fault(42);
assert_eq!(disposition(&r), "stop");
assert!(matches!(r, Response::Fault(42)));
```

### 실무 적용과 범위

장치 응답의 성공 데이터·타임아웃·프로토콜 오류를 별도 상태로 모델링합니다.

## 23. 패턴 매칭·가드·구조 분해

match의 패턴은 값의 구조를 분해합니다. 가드는 패턴이 일치한 뒤 추가 조건을 검사합니다. if let은 한 종류의 패턴에 집중합니다.

### 구현과 문법

```rust
fn classify(event: (u8, i32)) -> &'static str {
    match event { (0, _) => "idle", (1, x) if x >= 0 => "ok",
        (1, _) => "invalid", _ => "unknown" }
}
fn payload(value: Option<(u8, u8)>) -> Option<u16> {
    if let Some((a,b)) = value { Some(u16::from(a)+u16::from(b)) } else { None }
}
```

### 실제 실행 예제

1. 가드 적용

```rust
assert_eq!(classify((1, 0)), "ok");
assert_eq!(classify((1,-1)), "invalid");
assert_eq!(classify((9,0)), "unknown");
assert_eq!(classify((0,-1)), "idle");
```

2. 튜플 해체

```rust
assert_eq!(payload(Some((255,255))), Some(510));
assert_eq!(payload(None), None);
```

### 실무 적용과 범위

로그에서 상태 코드와 수치의 관계를 보고 유효한 결과만 분류합니다.

## 24. Newtype과 단위 안전성

같은 정수 표현이라도 새 구조체 타입을 사용하면 서로 다른 의미의 값을 실수로 섞기 어렵습니다. 생성자에서 범위를 확인하고 명시적 변환을 제공합니다.

### 구현과 문법

```rust
#[derive(Debug, PartialEq, Eq)]
struct Millis(u32);
#[derive(Debug, PartialEq, Eq)]
struct Micros(u32);
impl Millis {
    fn micros(&self) -> Option<Micros> { self.0.checked_mul(1000).map(Micros) }
}
```

### 실제 실행 예제

1. 정상 단위 변환

```rust
assert_eq!(Millis(3).micros(), Some(Micros(3000)));
assert_eq!(Millis(0).micros(), Some(Micros(0)));
```

2. 단위 변환 오버플로

```rust
assert_eq!(Millis(u32::MAX).micros(), None);
assert_eq!(Millis(u32::MAX/1000).micros(), Some(Micros((u32::MAX/1000)*1000)));
```

### 실무 적용과 범위

마이크로초·밀리초·바이트·레지스터 오프셋을 일반 정수와 구별합니다.

## 25. 제네릭 함수와 타입 제약

T는 타입 파라미터이고 trait bound는 알고리즘이 요구하는 연산을 선언합니다. Ord를 요구하면 완전 순서로 최댓값을 선택할 수 있습니다.

### 구현과 문법

```rust
fn maximum<T: Ord>(values: &[T]) -> Option<&T> { values.iter().max() }
fn replace<T>(slot: &mut T, new: T) -> T { std::mem::replace(slot, new) }
```

### 실제 실행 예제

1. 다른 타입의 최대값

```rust
assert_eq!(maximum(&[1,7,-2]), Some(&7));
assert_eq!(maximum(&["a","z"]), Some(&"z"));
assert_eq!(maximum::<i32>(&[]), None);
```

2. 복사 없이 값 교체

```rust
let mut s = String::from("old");
let old = replace(&mut s, String::from("new"));
assert_eq!((old.as_str(), s.as_str()), ("old","new"));
```

### 실무 적용과 범위

정수와 문자열 등 여러 자료형에 공통 알고리즘을 재사용합니다.

## 26. 트레이트로 하드웨어 인터페이스 모델링

trait은 타입이 제공해야 하는 동작의 계약을 표현합니다. 제네릭 bound를 사용하면 호출 코드는 구체 구현에 의존하지 않습니다.

### 구현과 문법

```rust
trait ReadReg { fn read(&self, index: usize) -> Option<u32>; }
struct Fake([u32; 2]);
impl ReadReg for Fake { fn read(&self, index: usize) -> Option<u32> { self.0.get(index).copied() } }
fn ready<D: ReadReg>(device: &D, reg: usize) -> Option<bool> {
    device.read(reg).map(|word| word & 1 != 0)
}
```

### 실제 실행 예제

1. 정상 및 준비되지 않음

```rust
let fake = Fake([3,2]);
assert_eq!(ready(&fake,0), Some(true));
assert_eq!(ready(&fake,1), Some(false));
```

2. 주소 없음

```rust
assert_eq!(ready(&Fake([0,0]),2), None);
```

### 실무 적용과 범위

실제 드라이버의 read 인터페이스와 테스트용 fake를 분리합니다. 아래 코드는 실물 MMIO가 아닌 모형입니다.

## 27. 트레이트 객체와 동적 디스패치

dyn Trait 참조는 서로 다른 구체 타입의 구현을 동일한 인터페이스로 다룹니다. 호출은 동적 디스패치이며 제네릭의 정적 디스패치와 선택 기준이 다릅니다.

### 구현과 문법

```rust
trait Check { fn accepts(&self, value: i32) -> bool; }
struct Nonnegative;
impl Check for Nonnegative { fn accepts(&self, v: i32) -> bool { v >= 0 } }
struct AtMost(i32);
impl Check for AtMost { fn accepts(&self, v: i32) -> bool { v <= self.0 } }
fn all(checks: &[&dyn Check], value: i32) -> bool {
    checks.iter().all(|c| c.accepts(value))
}
```

### 실제 실행 예제

1. 서로 다른 검사기의 조합

```rust
let lower = Nonnegative;
let upper = AtMost(10);
let checks: [&dyn Check;2] = [&lower, &upper];
assert!(all(&checks,5));
assert!(!all(&checks,11));
assert!(!all(&checks,-1));
```

2. 빈 검사 목록의 정책

```rust
assert!(all(&[],123)); // all의 빈 집합 정책
```

### 실무 적용과 범위

여러 종류의 검사기를 런타임에 구성할 때 사용합니다.

## 28. 연관 타입과 Iterator 계약

연관 타입은 구현과 결합된 타입입니다. Iterator의 Item은 하나의 구현이 내놓는 원소 타입입니다. next가 None이면 이 구현은 종료됩니다.

### 구현과 문법

```rust
struct Countdown(u8);
impl Iterator for Countdown {
    type Item = u8;
    fn next(&mut self) -> Option<Self::Item> {
        if self.0 == 0 { None } else { self.0 -= 1; Some(self.0 + 1) }
    }
}
```

### 실제 실행 예제

1. 값의 순서

```rust
assert_eq!(Countdown(3).collect::<Vec<_>>(), vec![3,2,1]);
```

2. 빈 스트림과 반복 종료

```rust
let mut c = Countdown(0);
assert_eq!(c.next(),None);
assert_eq!(c.next(),None);
```

### 실무 적용과 범위

수집 샘플 스트림을 공통 반복자 API에 연결합니다.

## 29. 상수 제네릭과 고정 배열

const N: usize는 타입에 상수 길이를 포함합니다. 배열의 길이가 컴파일 시점의 계약이 되며 동적 슬라이스와 구별됩니다.

### 구현과 문법

```rust
fn xor<const N: usize>(a: [u8;N], b: [u8;N]) -> [u8;N] {
    std::array::from_fn(|i| a[i] ^ b[i])
}
```

### 실제 실행 예제

1. 2바이트 벡터

```rust
assert_eq!(xor([0xff,0x55],[0x0f,0xff]),[0xf0,0xaa]);
```

2. 다른 길이와 0 길이

```rust
assert_eq!(xor([1,2,3],[1,2,3]),[0,0,0]);
assert_eq!(xor::<0>([],[]),[]);
```

### 실무 적용과 범위

고정 크기 레지스터 블록·패킷·샘플 창에서 배열 길이와 구현을 연결합니다.

## 30. Typestate와 상태 전이

서로 다른 타입으로 상태를 표현하면 특정 상태에서만 메서드를 제공할 수 있습니다. 상태 변환 메서드가 self를 소비하므로 이전 상태를 재사용하지 않습니다.

### 구현과 문법

```rust
struct Unconfigured;
struct Configured { rate: u32 }
impl Unconfigured {
    fn configure(self, rate: u32) -> Result<Configured, Self> {
        if rate == 0 { Err(self) } else { Ok(Configured { rate }) }
    }
}
impl Configured { fn start(self) -> u32 { self.rate } }
```

### 실제 실행 예제

1. 정상 전이

```rust
let ready = Unconfigured.configure(100).ok().unwrap();
assert_eq!(ready.start(),100);
```

2. 유효하지 않은 설정에서 복구

```rust
let old = Unconfigured.configure(0).err().unwrap();
assert_eq!(old.configure(10).ok().unwrap().start(),10);
```

### 실무 적용과 범위

초기화된 장치에만 명령을 전송하도록 인터페이스를 설계할 수 있습니다. 예제는 상태 기계 모델입니다.

