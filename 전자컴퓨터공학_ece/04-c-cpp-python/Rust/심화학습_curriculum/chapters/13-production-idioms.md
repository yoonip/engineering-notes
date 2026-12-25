# 실무 API 설계·표준 라이브러리·도구

[전체 학습 목록](../README.md) · [실행 소스](../src/ch13.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 121. 트레이트 기본 메서드와 구현

trait은 필수 메서드와 기본 구현을 함께 제공할 수 있습니다. 기본 메서드는 구현이 정의한 작은 계약을 사용합니다.

### 구현과 문법

```rust
trait Status {
    fn raw(&self) -> u32;
    fn ready(&self) -> bool { self.raw() & 1 != 0 }
    fn fault(&self) -> bool { self.raw() & 2 != 0 }
}
struct Snapshot(u32);
impl Status for Snapshot { fn raw(&self) -> u32 { self.0 } }
struct Inverted(u32);
impl Status for Inverted { fn raw(&self) -> u32 { !self.0 & 3 } }
```

### 실제 실행 예제

1. 일반 레지스터 모델

```rust
let s=Snapshot(1);assert!(s.ready());assert!(!s.fault());
let s=Snapshot(3);assert!(s.ready());assert!(s.fault());
```

2. 다른 극성의 구현

```rust
let s=Inverted(0b10);assert!(s.ready());assert!(!s.fault());
assert!(!Inverted(0b11).ready());
```

### 실무 적용과 범위

장치별 상태 읽기는 다르더라도 공통 준비 상태 판정 규칙을 재사용합니다.

## 122. const fn과 컴파일 시점 계산

const fn은 허용되는 연산으로 컴파일 시점 평가를 지원하고 런타임에도 호출할 수 있습니다. 배열 크기나 마스크를 고정된 계약에서 계산합니다.

### 구현과 문법

```rust
const fn low_mask(width:u32)->Option<u32>{
    if width==0||width>32{None}else{Some(u32::MAX>>(32-width))}
}
const MASK:Option<u32>=low_mask(8);
const FULL:Option<u32>=low_mask(32);
```

### 실제 실행 예제

1. 컴파일 시점 상수

```rust
assert_eq!(MASK,Some(255));assert_eq!(FULL,Some(u32::MAX));
```

2. 실행 시점 경계

```rust
for(width,expected)in[(0,None),(1,Some(1)),(33,None)]{
    assert_eq!(low_mask(width),expected);
}
```

### 실무 적용과 범위

레지스터 마스크와 고정 버퍼 크기를 하드코딩한 숫자 대신 검증 가능한 함수로 정의합니다.

## 123. mem::take·replace·swap

take는 Default 값으로 교체하며 이전 소유값을 반환합니다. replace는 대체값을 명시하고 swap은 두 위치를 교환합니다. 값을 불필요하게 복사하지 않습니다.

### 구현과 문법

```rust
fn drain(log:&mut Vec<String>)->Vec<String>{std::mem::take(log)}
fn swap_words(a:&mut u32,b:&mut u32){std::mem::swap(a,b)}
fn replace_label(label:&mut String,next:String)->String{std::mem::replace(label,next)}
```

### 실제 실행 예제

1. 완료된 로그 인수

```rust
let mut q=vec![String::from("PASS")];
assert_eq!(drain(&mut q),vec!["PASS"]);assert!(q.is_empty());
assert!(drain(&mut q).is_empty());
```

2. 교환과 교체

```rust
let(mut a,mut b)=(1,2);swap_words(&mut a,&mut b);assert_eq!((a,b),(2,1));
let mut s=String::from("old");assert_eq!(replace_label(&mut s,String::from("new")),"old");assert_eq!(s,"new");
```

### 실무 적용과 범위

처리 완료된 로그 큐를 비우고 다음 수집 단계로 소유권을 옮깁니다.

## 124. Deref와 안전한 읽기 전용 뷰

Deref는 스마트 포인터나 뷰가 다른 타입처럼 참조될 수 있도록 합니다. 임의 변환용 trait이 아니며 값의 접근 의미를 놀랍게 바꾸지 않아야 합니다.

### 구현과 문법

```rust
use std::ops::Deref;
struct Captured(Vec<u8>);
impl Deref for Captured {
    type Target=[u8];
    fn deref(&self)->&Self::Target{&self.0}
}
fn total(data:&[u8])->u128{data.iter().map(|&x|u128::from(x)).sum()}
```

### 실제 실행 예제

1. Deref coercion

```rust
let c=Captured(vec![1,2,3]);assert_eq!(total(&c),6);assert_eq!(c.len(),3);
```

2. 슬라이스 API 접근

```rust
let c=Captured(vec![7,8]);assert_eq!(c.get(1),Some(&8));assert_eq!(c.get(2),None);
```

### 실무 적용과 범위

불변 검증 버퍼를 읽기 전용 슬라이스로 제공하고 직접 수정 API는 노출하지 않습니다.

## 125. try_reserve와 용량 오류

Vec::try_reserve는 용량 오버플로 또는 할당 실패를 Result로 표현합니다. 모든 환경의 실제 메모리 부족을 이 검사만으로 예측할 수는 없습니다. 안전한 테스트는 거대한 할당을 하지 않고 표현 범위 오류를 확인합니다.

### 구현과 문법

```rust
use std::collections::TryReserveError;
fn reserve(data:&mut Vec<u8>,additional:usize)->Result<(),TryReserveError>{
    data.try_reserve(additional)
}
```

### 실제 실행 예제

1. 작은 예약 성공

```rust
let mut b=vec![1,2];reserve(&mut b,16).unwrap();
assert_eq!(b,vec![1,2]);assert!(b.capacity()>=18);
```

2. 실제 대용량 할당 없이 실패 검증

```rust
let mut b=vec![1];assert!(reserve(&mut b,usize::MAX).is_err());
assert_eq!(b,vec![1]);
```

### 실무 적용과 범위

호스트 시험에서 입력 길이 검증 뒤 필요한 메모리를 요청하고 실패를 판정에 포함합니다.

## 126. Box<dyn Error>와 여러 오류의 통합

서로 다른 오류 타입을 Box<dyn Error>로 전달할 수 있습니다. 호출자가 세부 오류를 반드시 구별해야 하는 공개 라이브러리에서는 구체 enum이 더 적합할 수 있습니다.

### 구현과 문법

```rust
use std::{error::Error,io};
fn load_rate(input:&str)->Result<u32,Box<dyn Error>>{
    let n:u32=input.parse()?;
    if n==0{return Err(io::Error::new(io::ErrorKind::InvalidInput,"zero rate").into());}
    Ok(n)
}
```

### 실제 실행 예제

1. 정상 계산

```rust
assert_eq!(load_rate("12").unwrap(),12);
```

2. 서로 다른 오류의 종류

```rust
let e=load_rate("bad").unwrap_err();assert!(e.downcast_ref::<std::num::ParseIntError>().is_some());
let e=load_rate("0").unwrap_err();assert_eq!(e.downcast_ref::<io::Error>().unwrap().kind(),io::ErrorKind::InvalidInput);
```

### 실무 적용과 범위

상위 CLI에서 파싱·I/O 오류를 한 오류 경로로 전달합니다. 핵심 라이브러리의 구체 오류와 역할을 구분합니다.

## 127. Display·FromStr와 명시적 텍스트 형식

Display는 사람이 읽는 형식이고 FromStr은 문자열 파싱을 제공합니다. 기계용 포맷이라면 구분자와 버전, 파싱 계약을 별도로 정의해야 합니다.

### 구현과 문법

```rust
use std::{fmt,str::FromStr};
#[derive(Debug,PartialEq,Eq)]
struct RunId{board:u8,sequence:u16}
impl fmt::Display for RunId{
    fn fmt(&self,f:&mut fmt::Formatter<'_>)->fmt::Result{write!(f,"{}:{}",self.board,self.sequence)}
}
impl FromStr for RunId{
    type Err=&'static str;
    fn from_str(s:&str)->Result<Self,Self::Err>{
        let(a,b)=s.split_once(':').ok_or("missing separator")?;
        Ok(Self{board:a.parse().map_err(|_|"board")?,sequence:b.parse().map_err(|_|"sequence")?})
    }
}
```

### 실제 실행 예제

1. 표준 표현 및 왕복

```rust
let id=RunId{board:2,sequence:99};assert_eq!(id.to_string(),"2:99");
assert_eq!(id.to_string().parse::<RunId>(),Ok(id));
```

2. 잘못된 ID

```rust
assert_eq!("7".parse::<RunId>(),Err("missing separator"));
assert_eq!("256:1".parse::<RunId>(),Err("board"));
assert_eq!("1:65536".parse::<RunId>(),Err("sequence"));
```

### 실무 적용과 범위

간단한 시험 ID를 안정적으로 문자열로 표시하고 다시 읽습니다. 복잡한 데이터는 JSON 등 구조화 포맷이 적합합니다.

## 128. Seek와 랜덤 접근 I/O

Seek는 논리 파일 위치를 바꿉니다. Cursor는 메모리 버퍼에 동일한 Read·Seek 인터페이스를 제공하여 실제 파일 없이 테스트할 수 있습니다.

### 구현과 문법

```rust
use std::io::{self,Read,Seek,SeekFrom,Cursor};
fn read_at(r:&mut(impl Read+Seek),offset:u64)->io::Result<u16>{
    r.seek(SeekFrom::Start(offset))?;
    let mut b=[0;2];r.read_exact(&mut b)?;Ok(u16::from_le_bytes(b))
}
```

### 실제 실행 예제

1. 지정 위치에서 읽기

```rust
let mut r=Cursor::new([0,0,0x34,0x12]);
assert_eq!(read_at(&mut r,2).unwrap(),0x1234);assert_eq!(r.position(),4);
```

2. 파일 끝과 중간 실패

```rust
let mut r=Cursor::new([7,8]);
assert_eq!(read_at(&mut r,2).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
assert_eq!(read_at(&mut r,1).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
```

### 실무 적용과 범위

덤프 파일의 특정 오프셋에서 고정 길이 값을 읽는 로직을 메모리에서 재현합니다.

## 129. 라이브러리와 통합 테스트

단위 테스트는 내부 구현 가까이에서, integration test는 외부 crate처럼 공개 API를 검증합니다. 공개 함수 계약을 코드와 문서에 명시합니다. 이 장의 함수와 별도 tests/public_api.rs를 모두 실행합니다.

### 구현과 문법

```rust
use crate::public_api::{compare, Verdict};
fn pass(a:&[u8],b:&[u8])->bool{compare(a,b)==Verdict::Pass}
```

### 실제 실행 예제

1. 공개 API 성공

```rust
assert!(pass(&[1,2],&[1,2]));assert!(pass(&[],&[]));
```

2. 두 오류 구분

```rust
assert_eq!(compare(&[1],&[1,2]),Verdict::LengthMismatch);
assert_eq!(compare(&[1,2],&[1,9]),Verdict::Mismatch{index:1});
```

### 실무 적용과 범위

CLI와 라이브러리를 분리하여 여러 실행 환경에서 동일한 검증 규칙을 재사용합니다.

## 130. black_box와 벤치마크의 전제

black_box는 최적화에 대한 best-effort 장벽입니다. 실행 시간 측정은 Release 빌드, 반복, 워밍업, 환경을 통제해야 합니다. 이 예는 측정 구조만 실행하고 특정 성능 수치를 주장하지 않습니다.

### 구현과 문법

```rust
use std::{hint::black_box,time::{Duration,Instant}};
fn run(xs:&[u32],iterations:u32)->(u64,Duration){
    let start=Instant::now();let mut total=0_u64;
    for _ in 0..iterations{
        let s=black_box(xs).iter().fold(0_u64,|a,&x|a.wrapping_add(u64::from(x)));
        total=total.wrapping_add(black_box(s));
    }
    (total,start.elapsed())
}
```

### 실제 실행 예제

1. 계산이 실제로 수행됨

```rust
let(result,_)=run(&[1,2,3],10);assert_eq!(result,60);
```

2. 빈 반복과 입력

```rust
assert_eq!(run(&[1],0).0,0);assert_eq!(run(&[],3).0,0);
```

### 실무 적용과 범위

고속 데이터 검사 알고리즘의 기능 검증과 성능 실험을 분리합니다.

