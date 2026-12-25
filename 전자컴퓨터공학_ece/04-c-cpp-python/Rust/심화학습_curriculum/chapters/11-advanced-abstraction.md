# 모듈·오류 타입·소유 포인터·추상화

[전체 학습 목록](../README.md) · [실행 소스](../src/ch11.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 101. 모듈과 공개 범위

mod는 이름과 공개 범위를 나눕니다. pub(crate)는 같은 crate에 공개하고 pub(super)는 부모 모듈에 공개합니다. 외부 공개 API의 범위를 의도적으로 좁힙니다.

### 구현과 문법

```rust
mod device {
    fn mask() -> u32 { 0x0f }
    pub(super) fn field(word: u32) -> u32 { word & mask() }
    pub(crate) fn valid(word: u32) -> bool { word & !mask() == 0 }
}
```

### 실제 실행 예제

1. 부모 모듈에서 공개 메서드 사용

```rust
assert_eq!(device::field(0xab),0x0b);
assert_eq!(device::field(0),0);
```

2. crate 수준 검증 API

```rust
assert!(device::valid(0x0f));assert!(!device::valid(0x10));
```

### 실무 적용과 범위

드라이버 내부 구현은 숨기고 검증 도구에 필요한 인터페이스만 제공합니다.

## 102. derive와 구조체 비교

derive는 Debug, Clone, PartialEq, Eq 등 규칙적인 trait 구현을 생성합니다. PartialEq의 결과가 프로그램의 의미상 동등성인지 검토합니다.

### 구현과 문법

```rust
#[derive(Debug,Clone,PartialEq,Eq)]
struct Sample { channel:u8, millivolts:u16 }
fn copy(s:&Sample)->Sample { s.clone() }
```

### 실제 실행 예제

1. 비교와 복제

```rust
let a=Sample{channel:1,millivolts:3300};
assert_eq!(copy(&a),a);
assert_ne!(a,Sample{channel:2,millivolts:3300});
```

2. Debug 진단

```rust
let s=Sample{channel:2,millivolts:1200};
let message=format!("{s:?}");
assert!(message.contains("channel: 2"));assert!(message.contains("millivolts: 1200"));
```

### 실무 적용과 범위

시험 결과를 기대 구조체와 비교하고, 디버그 표현으로 실패 원인을 확인합니다.

## 103. Error와 Display, 오류 원인 연결

Display는 사람에게 읽히는 오류 메시지, Debug는 개발자 표현입니다. Error::source는 하위 오류를 제공하여 원인을 잃지 않고 실패를 전파합니다.

### 구현과 문법

```rust
use std::{error::Error,fmt,num::ParseIntError};
#[derive(Debug)]
enum ConfigError { Parse(ParseIntError), Range }
impl fmt::Display for ConfigError {
    fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{
        match self { Self::Parse(e)=>write!(f,"invalid rate: {e}"),Self::Range=>write!(f,"rate outside 1..=1000") }
    }
}
impl Error for ConfigError {
    fn source(&self)->Option<&(dyn Error+'static)>{
        match self {Self::Parse(e)=>Some(e),Self::Range=>None}
    }
}
fn rate(s:&str)->Result<u16,ConfigError>{
    let n=s.parse::<u16>().map_err(ConfigError::Parse)?;
    if (1..=1000).contains(&n){Ok(n)}else{Err(ConfigError::Range)}
}
```

### 실제 실행 예제

1. 정상 설정 및 범위 오류

```rust
assert_eq!(rate("100").unwrap(),100);
let e=rate("0").unwrap_err();assert!(matches!(e,ConfigError::Range));
assert!(e.source().is_none());
```

2. 하위 오류 보존

```rust
let e=rate("abc").unwrap_err();
assert!(e.source().is_some());assert!(e.to_string().contains("invalid rate"));
```

### 실무 적용과 범위

설정 파일의 숫자 파싱 실패와 범위 실패를 구별하고 하위 라이브러리 원인도 보존합니다.

## 104. From·TryFrom을 이용한 검증 타입

TryFrom은 변환 실패의 타입을 명시합니다. 내부 필드를 숨기고 생성할 때 검증하면 이후 함수에서 같은 범위 검사를 반복할 필요를 줄입니다.

### 구현과 문법

```rust
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
struct Channel(u8);
impl TryFrom<u8> for Channel{
    type Error=&'static str;
    fn try_from(n:u8)->Result<Self,Self::Error>{
        if n<16{Ok(Self(n))}else{Err("channel >= 16")}
    }
}
impl From<Channel> for u8{
    fn from(c:Channel)->Self{c.0}
}
```

### 실제 실행 예제

1. 유효 타입으로 변환

```rust
let c=Channel::try_from(15).unwrap();assert_eq!(u8::from(c),15);
```

2. 입력 거절

```rust
assert_eq!(Channel::try_from(16),Err("channel >= 16"));
assert_eq!(Channel::try_from(255),Err("channel >= 16"));
```

### 실무 적용과 범위

레지스터 필드 폭·채널 번호처럼 제한된 범위를 타입으로 모델링합니다.

## 105. AsRef와 Into의 API 설계

AsRef는 저비용 참조 변환을 제공하며 Into는 소유값 변환을 표현합니다. 입력을 소비하는지 빌리는지 API에서 구분합니다.

### 구현과 문법

```rust
fn tag_len(s:impl AsRef<str>)->usize{s.as_ref().len()}
fn owned(s:impl Into<String>)->String{s.into()}
```

### 실제 실행 예제

1. 빌리는 변환

```rust
let s=String::from("test");assert_eq!(tag_len(&s),4);
assert_eq!(tag_len("abc"),3);assert_eq!(s,"test");
```

2. 소유값 변환

```rust
let a=owned("DMA");let b=owned(String::from("OK"));
assert_eq!((a.as_str(),b.as_str()),("DMA","OK"));
```

### 실무 적용과 범위

String과 &str로 받은 파일 이름·로그 태그를 공통 함수로 처리합니다.

## 106. Box와 재귀 타입

Box는 힙에 저장된 값의 단일 소유권을 제공합니다. 재귀 타입을 Box로 간접 참조하면 각 값의 크기가 유한해집니다. Box 사용만으로 메모리 할당 실패가 복구 가능해지는 것은 아닙니다.

### 구현과 문법

```rust
enum Expr { Number(i32), Add(Box<Expr>,Box<Expr>) }
impl Expr{
    fn eval(&self)->Option<i32>{
        match self{Self::Number(n)=>Some(*n),Self::Add(a,b)=>a.eval()?.checked_add(b.eval()?)}
    }
}
fn add(a:Expr,b:Expr)->Expr{Expr::Add(Box::new(a),Box::new(b))}
```

### 실제 실행 예제

1. 재귀 식

```rust
assert_eq!(add(Expr::Number(2),add(Expr::Number(3),Expr::Number(4))).eval(),Some(9));
```

2. 연산 실패

```rust
assert_eq!(add(Expr::Number(i32::MAX),Expr::Number(1)).eval(),None);
```

### 실무 적용과 범위

계층형 장치 설정과 트리형 표현의 기본 구조입니다.

## 107. Rc와 Weak, 참조 순환

Rc는 단일 스레드의 공유 소유권입니다. Weak는 소유권을 유지하지 않으므로 upgrade가 실패할 수 있습니다. 역참조를 Weak로 구성하면 강한 참조 순환을 피할 수 있습니다.

### 구현과 문법

```rust
use std::rc::{Rc,Weak};
fn observe(v:&Weak<u8>)->Option<u8>{v.upgrade().map(|x|*x)}
fn weak_of(v:&Rc<u8>)->Weak<u8>{Rc::downgrade(v)}
```

### 실제 실행 예제

1. 소유 객체 생존

```rust
let r=Rc::new(7);let w=weak_of(&r);
assert_eq!(observe(&w),Some(7));assert_eq!(Rc::strong_count(&r),1);
```

2. 소유 객체 소멸

```rust
let w={let r=Rc::new(42);weak_of(&r)};
assert_eq!(observe(&w),None);
```

### 실무 적용과 범위

단일 스레드에서 노드의 부모를 가리키거나 캐시 항목의 수명을 관찰합니다.

## 108. Fn·FnMut·FnOnce 클로저

Fn은 공유 참조로 호출 가능하고 FnMut는 가변 접근을, FnOnce는 소유값 소비를 포함할 수 있습니다. 필요 이상으로 강한 trait bound를 요구하지 않습니다.

### 구현과 문법

```rust
fn twice(mut f:impl FnMut()->u32)->(u32,u32){(f(),f())}
fn once(f:impl FnOnce()->String)->String{f()}
fn test(f:impl Fn(u32)->bool)->bool{f(2)&&f(4)}
```

### 실제 실행 예제

1. 가변 상태 캡처

```rust
let mut n=0;
assert_eq!(twice(||{n+=1;n}),(1,2));assert_eq!(n,2);
```

2. 값을 소비하는 클로저

```rust
let s=String::from("owned");
assert_eq!(once(move ||s),"owned");
```

3. 공유 조회 클로저

```rust
let limit=5;assert!(test(|x|x<limit));assert!(!test(|x|x<3));
```

### 실무 적용과 범위

테스트 오라클, 상태ful 샘플 수집, 1회 정리 동작의 콜백 타입을 구분합니다.

## 109. Ord·Eq·Hash와 정렬 계약

Eq와 Hash의 구현은 같은 값이 같은 해시를 갖게 해야 합니다. Ord의 비교 결과는 동등성과 일관되어야 합니다. derive된 순서는 필드 선언 순서를 따릅니다.

### 구현과 문법

```rust
use std::collections::{BTreeSet,HashSet};
#[derive(Debug,Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash)]
struct Id { channel:u8, sequence:u16 }
fn distinct(xs:&[Id])->usize{xs.iter().copied().collect::<HashSet<_>>().len()}
fn sorted(xs:&[Id])->Vec<Id>{xs.iter().copied().collect::<BTreeSet<_>>().into_iter().collect()}
```

### 실제 실행 예제

1. 동일 ID 중복 제거

```rust
let x=Id{channel:1,sequence:1};
let y=Id{channel:1,sequence:2};assert_eq!(distinct(&[x,y,x]),2);
```

2. 복합 키의 순서

```rust
let a=Id{channel:1,sequence:99};let b=Id{channel:2,sequence:0};
assert_eq!(sorted(&[b,a,b]),vec![a,b]);
```

### 실무 적용과 범위

중복 제거, 우선순위, 시험 ID의 키 설계를 검토합니다.

## 110. zip·enumerate·as_chunks의 길이 계약

zip은 짧은 반복자가 끝날 때 종료합니다. chunks_exact는 지정 폭의 전체 구간과 remainder를 구분합니다. 폭이 상수인 경우 as_chunks::<N>은 배열 단위 슬라이스와 나머지를 반환합니다. 길이가 반드시 일치해야 한다면 사전에 검증합니다.

### 구현과 문법

```rust
fn mismatch(a:&[u8],b:&[u8])->Option<Vec<usize>>{
    if a.len()!=b.len(){return None;}
    Some(a.iter().zip(b).enumerate().filter_map(|(i,(x,y))|(x!=y).then_some(i)).collect())
}
fn words(data:&[u8])->Option<Vec<u16>>{
    let (words, remainder) = data.as_chunks::<2>();
    if !remainder.is_empty(){return None;}
    Some(words.iter().copied().map(u16::from_le_bytes).collect())
}
```

### 실제 실행 예제

1. 비교 위치와 길이 불일치

```rust
assert_eq!(mismatch(&[1,2,3],&[1,0,3]),Some(vec![1]));
assert_eq!(mismatch(&[1],&[1,2]),None);
```

2. 고정 폭과 남는 바이트

```rust
assert_eq!(words(&[0x34,0x12,0,1]),Some(vec![0x1234,256]));
assert_eq!(words(&[1]),None);
```

### 실무 적용과 범위

예상값과 실제 측정값의 길이 불일치를 숨기지 않고, 고정 폭 데이터를 안전하게 변환합니다.

