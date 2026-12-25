# 구조체·선형 자원·상태 변경

[전체 목차](../README.md) · [실행 소스](src/main.rt) · [검증 기록](../VALIDATION.md)

## 24. 선형 자원의 생성과 소비

Rattle의 사용자 정의 타입은 기본적으로 선형입니다. Token의 모든 필드를 패턴으로 소비하면 값이 유실되지 않습니다. Model은 계약에서 Token을 자연수 값으로 해석합니다.

```rust
use core::marker::Model;

struct Token { number: u8 }

impl Model for Token {
    ghost Value = { ℕ };
    ghost Token = { λ number. number };
}

#[total]
fn issue(number: u8) -> Token
    ensures { result ≡ number }
{
    Token { number }
}

#[total]
fn redeem(token: Token) -> u8
    ensures { result ≡ token }
{
    let Token { number } = token;
    number
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `redeem(issue(7)) == 7`
- `redeem(issue(255)) == 255`

실무 적용: 실제 DMA 소유권이나 장치 세션 핸들의 반드시 소비해야 하는 상태를 추상화하는 기초입니다. 실제 리소스 해제는 별도 구현이 필요합니다.

## 25. Drop과 구조체 모델

Drop을 도출한 타입은 사용하지 않을 때 소멸될 수 있습니다. 논리 모델은 실행 필드 value를 자연수로 해석하며 생성자와 접근자의 정확성을 연결합니다.

```rust
#[derive(Drop)]
#[total]
struct Count { value: u8 }

impl Model for Count {
    ghost Value = { ℕ };
    ghost Count = { λ value. value };
}

impl Count {
    #[total]
    fn new(value: u8) -> Count
        ensures { result ≡ value }
    {
        Count { value }
    }

    #[total]
    fn get(&self) -> u8
        ensures { result ≡ self.now }
    {
        self.value
    }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `Count::new(0).get() == 0`
- `Count::new(255).get() == 255`

실무 적용: 읽기 전용 레지스터 스냅샷이나 통계 카운터의 값 모형입니다.

## 26. old/new를 이용한 가변 메서드 계약

self.old는 갱신 전 논리적 값, self.new는 가변 차용 종료 후 값입니다. 사전 조건으로 overflow를 제외하고 증가라는 상태 변화 자체를 보장합니다.

```rust
impl Count {
    #[total]
    fn advance(&mut self)
        requires { self.old < 255 }
        ensures { self.new ≡ self.old + 1 }
    {
        self.value += 1;
    }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `advance_zero() == 1`
- `advance_edge() == 255`

실무 적용: 시험 완료 횟수, 남은 예산, 디스크립터 상태 모델의 갱신 계약을 설계합니다.

## 27. Ghost 필드와 타입 불변식

Even의 ghost 필드는 실제 메모리에 들어가지 않는 증명용 조건입니다. 생성자가 짝수 조건을 만족시켜야 하고 이후 검증 코드는 그 성질을 이용할 수 있습니다.

```rust
#[derive(Drop)]
#[total]
struct Even {
    n: u8,
    ghost even: { n % 2 ≡ 0 },
}

impl Model for Even {
    ghost Value = { ℕ };
    ghost Even = { λ n. n };
}

impl Even {
    #[total]
    fn from_half(x: u8) -> Even
        requires { x < 128 }
        ensures { result ≡ x + x }
    {
        Even { n: x + x }
    }

    #[total]
    fn read(&self) -> u8
        ensures { result ≡ self.now }
    {
        self.n
    }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `Even::from_half(0).read() == 0`
- `Even::from_half(127).read() == 254`

실무 적용: 정렬된 길이 또는 허용된 상태값의 불변식을 타입에 묶는 패턴입니다.

## 28. 열거형과 선형 패턴 매칭

선형 enum을 match하는 모든 분기는 그 분기에 들어 있는 값을 소비합니다. 두 경우의 결과를 0과 1로 제한합니다.

```rust
enum Outcome {
    Pass(Token),
    Fail(Token),
}

#[total]
fn dispose(outcome: Outcome) -> u8
    ensures { result < 2 }
{
    match outcome {
        Outcome::Pass(t) => { redeem(t); 0 }
        Outcome::Fail(t) => { redeem(t); 1 }
    }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `dispose(Outcome::Pass(issue(3))) == 0`
- `dispose(Outcome::Fail(issue(4))) == 1`

실무 적용: 장치 명령의 완료와 실패를 구분하며 상태별 자원을 빠뜨리지 않는 설계 모델입니다.

## 29. 제네릭 소유값의 교환

타입 T의 값 두 개를 소비하여 순서를 바꿔 반환합니다. T에 Drop이나 Copy를 요구하지 않아 선형 타입도 전달할 수 있습니다. 튜플 모델의 각 성분을 비교합니다.

```rust
#[total]
fn exchange<T>(a: T, b: T) -> (T, T)
    ensures { result ≡ (b, a) }
{
    (b, a)
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `exchange(1u8, 2u8).0 == 2`
- `exchange(1u8, 2u8).1 == 1`
- `exchange_tokens() == 7`

실무 적용: 임시 보관 없이 작업 토큰이나 데이터의 소유권 순서를 교환하는 인터페이스입니다.

## 테스트용 보조 함수

```rust
#[total]
fn advance_zero() -> u8 {
    let mut c = Count::new(0);
    c.advance();
    c.get()
}

#[total]
fn advance_edge() -> u8 {
    let mut c = Count::new(254);
    c.advance();
    c.get()
}

#[total]
fn exchange_tokens() -> u8 {
    let (a, b) = exchange(issue(3), issue(7));
    let first = redeem(a);
    redeem(b);
    first
}
```
