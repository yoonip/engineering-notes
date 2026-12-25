# 테스트 설계·수치·성능·안전한 추상화

[전체 학습 목록](../README.md) · [실행 소스](../src/ch10.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 91. 테이블 기반 경계 검사

입력, 예상값, 판정 조건을 데이터 표로 관리하면 경계 조건과 오류를 추가하기 쉽습니다. assertion 메시지로 실패한 입력을 찾을 수 있습니다.

### 구현과 문법

```rust
fn percent(n:u16)->Option<u8>{if n<=100{Some(n as u8)}else{None}}
```

### 실제 실행 예제

1. 경계 테이블

```rust
for(input,expected)in[(0,Some(0)),(1,Some(1)),(99,Some(99)),(100,Some(100)),(101,None),(u16::MAX,None)]{
    assert_eq!(percent(input),expected,"input={input}");
}
```

2. 독립 명세와 작은 전수 검사

```rust
for n in 0..=200{assert_eq!(percent(n).is_some(),n<=100);}
```

### 실무 적용과 범위

레지스터 제약·버퍼 크기·코드 변환의 반복 회귀 검사에 사용합니다.

## 92. 독립 기준 모델과 차등 검사

같은 구현을 복사한 기준 함수는 같은 버그를 공유할 수 있습니다. 빠른 구현과 단순하지만 별도의 수학적 방법을 비교합니다.

### 구현과 문법

```rust
fn popcount(mut x:u32)->u32{
    let mut n=0;while x!=0{x&=x-1;n+=1;}n
}
fn reference(x:u32)->u32{(0..32).filter(|i|x&(1_u32<<i)!=0).count() as u32}
```

### 실제 실행 예제

1. 알려진 벡터

```rust
assert_eq!(popcount(0),0);assert_eq!(popcount(u32::MAX),32);
assert_eq!(popcount(0x80000001),2);
```

2. 16비트 전수 비교

```rust
for x in 0..=65535{assert_eq!(popcount(x),reference(x));}
```

### 실무 적용과 범위

데이터 패턴 생성·CRC·정렬·주소 계산의 참조 모델로 설계 및 실제 결과를 비교합니다.

## 93. 왕복 속성 검사

인코더와 디코더의 왕복 관계는 유용한 속성이지만, 두 구현이 같은 오류를 공유할 수 있습니다. 독립적으로 알려진 바이트 벡터도 검사해야 합니다.

### 구현과 문법

```rust
fn encode(x:i32)->[u8;4]{x.to_le_bytes()}
fn decode(b:[u8;4])->i32{i32::from_le_bytes(b)}
```

### 실제 실행 예제

1. 왕복과 범위

```rust
for x in [i32::MIN,-1,0,1,i32::MAX]{assert_eq!(decode(encode(x)),x);}
```

2. 외부 기준으로 정한 벡터

```rust
assert_eq!(encode(0x12345678),[0x78,0x56,0x34,0x12]);
assert_eq!(decode([0,0,0,0x80]),i32::MIN);
```

### 실무 적용과 범위

데이터 전송 및 로그 형식의 엔디언, 크기, 부호를 검증합니다.

## 94. 의도적 오류 주입과 회귀 테스트

오류 주입은 테스트가 오류를 실제로 검출하는지 확인합니다. 수정 전 결함과 수정 후 결과를 독립 오라클로 비교합니다. 모든 가능한 변이를 검출했다는 뜻은 아닙니다.

### 구현과 문법

```rust
fn good(a:u8,b:u8,limit:u8)->bool{a.checked_add(b).is_some_and(|n|n<=limit)}
fn mutant(a:u8,b:u8,limit:u8)->bool{a.wrapping_add(b)<=limit}
```

### 실제 실행 예제

1. 정상 데이터에서는 동일

```rust
assert!(good(1,2,3));assert!(mutant(1,2,3));
assert!(!good(1,3,3));assert!(!mutant(1,3,3));
```

2. 결함을 검출하는 반례

```rust
assert!(!good(255,1,0));assert!(mutant(255,1,0));
```

### 실무 적용과 범위

길이·오버플로·프로토콜 오류에 대한 검증의 민감도를 측정합니다.

## 95. 재현 가능한 의사난수와 시드

고정 시드의 단순 LCG는 테스트 입력을 재생할 수 있습니다. wrapping은 이 알고리즘의 의도적인 모듈러 연산입니다. 암호학적 난수에는 적합하지 않습니다.

### 구현과 문법

```rust
fn next(state:&mut u32)->u32{
    *state=state.wrapping_mul(1664525).wrapping_add(1013904223);*state
}
fn sequence(seed:u32,n:usize)->Vec<u32>{
    let mut state=seed;(0..n).map(|_|next(&mut state)).collect()
}
```

### 실제 실행 예제

1. 고정 벡터

```rust
assert_eq!(sequence(0,2),vec![1013904223,1196435762]);
```

2. 시드 재현

```rust
assert_eq!(sequence(123,1000),sequence(123,1000));
assert_ne!(sequence(123,10),sequence(124,10));
assert!(sequence(0,0).is_empty());
```

### 실무 적용과 범위

실패 입력과 시드를 기록하여 대량 검증의 특정 오류를 재현합니다.

## 96. 평균·분산과 Welford 누산

Welford 알고리즘은 합과 제곱합의 직접 뺄셈 대신 평균의 변화량으로 분산을 갱신합니다. 이 함수는 유한 입력과 유한 중간 결과만 허용하고 모집단 분산을 반환합니다.

### 구현과 문법

```rust
fn stats(xs:&[f64])->Option<(f64,f64)>{
    if xs.is_empty(){return None;}
    let(mut mean,mut m2)=(0.0,0.0);
    for(i,&x)in xs.iter().enumerate(){
        if !x.is_finite(){return None;}
        let d=x-mean;mean+=d/(i+1) as f64;m2+=d*(x-mean);
        if !mean.is_finite()||!m2.is_finite(){return None;}
    }
    Some((mean,m2/xs.len() as f64))
}
```

### 실제 실행 예제

1. 알려진 분산

```rust
let(m,v)=stats(&[1.0,2.0,3.0]).unwrap();
assert!((m-2.0).abs()<1e-12);assert!((v-2.0/3.0).abs()<1e-12);
```

2. 빈 입력과 비정상값

```rust
assert_eq!(stats(&[]),None);
assert_eq!(stats(&[f64::NAN]),None);
assert_eq!(stats(&[5.0]),Some((5.0,0.0)));
```

### 실무 적용과 범위

온도·레이턴시의 수집값 통계를 계산합니다. 통계는 측정 조건과 샘플 독립성을 자동 보장하지 않습니다.

## 97. 백분위수 정의와 정렬

분위수 계산에는 여러 정의가 있습니다. 이 함수는 nearest-rank 정의를 사용하며 p를 1..=100의 정수 백분율로 받습니다. p*n의 곱셈은 u128에서 계산합니다.

### 구현과 문법

```rust
fn percentile(xs:&[u64],p:u8)->Option<u64>{
    if xs.is_empty()||p==0||p>100{return None;}
    let mut values=xs.to_vec();values.sort_unstable();
    let rank=(u128::from(p)*(values.len() as u128)).div_ceil(100);
    values.get(usize::try_from(rank-1).ok()?).copied()
}
```

### 실제 실행 예제

1. 정렬되지 않은 샘플

```rust
assert_eq!(percentile(&[8,2,4,1],50),Some(2));
assert_eq!(percentile(&[8,2,4,1],95),Some(8));
```

2. 정의의 경계

```rust
assert_eq!(percentile(&[7],100),Some(7));
assert_eq!(percentile(&[],50),None);
assert_eq!(percentile(&[7],0),None);
```

### 실무 적용과 범위

p50/p95/p99 레이턴시 보고서의 정의를 고정하고 원본 표본수와 함께 보관합니다.

## 98. 재사용 버퍼와 할당 비용

clear는 Vec의 길이를 0으로 만들지만 용량을 유지합니다. 매 반복 새 버퍼를 만드는 대신 필요한 크기만 채워 재사용할 수 있습니다. 이것만으로 속도가 항상 개선된다고 단정하지 않습니다.

### 구현과 문법

```rust
fn refill(dst:&mut Vec<u8>,src:&[u8]){
    dst.clear();dst.extend_from_slice(src);
}
```

### 실제 실행 예제

1. 용량 재사용

```rust
let mut dst=Vec::with_capacity(16);let cap=dst.capacity();let ptr=dst.as_ptr();
refill(&mut dst,&[1,2,3]);refill(&mut dst,&[7,8]);
assert_eq!(dst,vec![7,8]);assert_eq!(dst.capacity(),cap);assert_eq!(dst.as_ptr(),ptr);
```

2. 큰 입력과 빈 입력

```rust
let mut dst=Vec::new();
refill(&mut dst,&[9;128]);assert_eq!(dst.len(),128);
let cap=dst.capacity();refill(&mut dst,&[]);assert!(dst.is_empty());assert_eq!(dst.capacity(),cap);
```

### 실무 적용과 범위

대량 DMA 비교·패킷 직렬화에서 테스트 반복의 불필요한 할당을 줄이는 구조입니다.

## 99. Cell과 RefCell의 내부 가변성

Cell은 값을 복사·교체하고 RefCell은 실행 시점에 차용 규칙을 검사합니다. RefCell의 try_borrow_mut는 충돌을 Result로 알려 줍니다. 이 타입들은 스레드 간 공유 동기화 용도가 아닙니다.

### 구현과 문법

```rust
use std::cell::{Cell,RefCell};
struct Counter(Cell<u32>);
impl Counter{
    fn record(&self){self.0.set(self.0.get().saturating_add(1));}
}
fn append(log:&RefCell<Vec<u8>>,value:u8)->bool{
    if let Ok(mut x)=log.try_borrow_mut(){x.push(value);true}else{false}
}
```

### 실제 실행 예제

1. 공유 참조에서 카운터 기록

```rust
let c=Counter(Cell::new(0));c.record();c.record();assert_eq!(c.0.get(),2);
```

2. 동적 차용 충돌

```rust
let log=RefCell::new(vec![1]);let r=log.borrow();
assert!(!append(&log,2));drop(r);
assert!(append(&log,2));assert_eq!(*log.borrow(),vec![1,2]);
```

### 실무 적용과 범위

단일 스레드의 fake 드라이버에서 호출 횟수와 내부 기록을 추적합니다.

## 100. 선언적 매크로와 검증 진단

macro_rules!는 토큰 패턴을 매칭해 코드로 확장합니다. expr 조각을 사용하면 표현식을 인자로 받을 수 있습니다. 평가가 여러 번 일어나지 않도록 단일 지역 바인딩을 사용합니다.

### 구현과 문법

```rust
macro_rules! check_eq {
    ($actual:expr,$expected:expr) => {{
        let actual=$actual;
        let expected=$expected;
        assert_eq!(actual,expected,"validation mismatch");
    }};
}
```

### 실제 실행 예제

1. 다양한 표현식과 타입

```rust
check_eq!(1+2,3);check_eq!(String::from("ok"),String::from("ok"));
```

2. 인자를 한 번만 평가

```rust
let mut calls=0;
check_eq!({calls+=1;calls},1);
assert_eq!(calls,1);
```

### 실무 적용과 범위

반복적인 레지스터 검사나 실험 판정의 메시지와 비교 로직을 통일합니다.

