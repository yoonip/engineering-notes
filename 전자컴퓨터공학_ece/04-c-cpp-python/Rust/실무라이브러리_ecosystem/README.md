# Rust 실무 라이브러리 연습 | 141–155

[전체 Rust 목차](../README.md) · [140개 기본·심화 주제](../심화학습_curriculum/README.md) · [검증 기록](VALIDATION.md)

15개 주제마다 2개 실행 예제를 제공합니다. 외부 크레이트는 실제 검증한 버전으로 고정하고 전이 의존성도 Cargo.lock으로 보존합니다. 이 버전은 최신 버전이나 보안 감사를 통과한 배포용 구성이라는 의미가 아닙니다. `cargo test --locked`, `cargo test --locked --release`, `cargo clippy --locked --all-targets -- -D warnings`로 재현합니다. 최초 의존성 다운로드에는 네트워크가 필요합니다. 예제는 호스트 실행과 모의 장치이며 실물 MCU 검증은 아닙니다.

## 141. Serde와 JSON 직렬화

Serde의 Serialize와 Deserialize derive는 Rust 구조체를 형식 독립적인 데이터로 변환합니다. serde_json은 JSON 인코딩 및 디코딩을 제공합니다. 바이트 문자열을 직접 이어 붙이는 방법보다 이스케이프와 타입 규칙을 라이브러리에 맡깁니다.

### 구현

```rust
use serde::{Serialize,Deserialize};
#[derive(Debug,PartialEq,Eq,Serialize,Deserialize)]
struct Report{run_id:u32,passed:bool,label:String}
fn encode(report:&Report)->serde_json::Result<String>{serde_json::to_string(report)}
fn decode(json:&str)->serde_json::Result<Report>{serde_json::from_str(json)}
```

### 예제

1. 직렬화와 왕복

```rust
let r=Report{run_id:7,passed:true,label:"DMA".into()};
let json=encode(&r).unwrap();
assert_eq!(json,r#"{"run_id":7,"passed":true,"label":"DMA"}"#);
assert_eq!(decode(&json).unwrap(),r);
```

2. 이스케이프와 형식 오류

```rust
let r=Report{run_id:0,passed:false,label:"line\n\"한\"".into()};
assert_eq!(decode(&encode(&r).unwrap()).unwrap(),r);
assert!(decode(r#"{"run_id":"7","passed":true,"label":"x"}"#).is_err());
```

### 실무 적용과 범위

검증 결과의 기계 판독 보고서를 저장하고 Python 등 다른 도구에서 읽는 데 사용합니다.

## 142. JSON 스키마의 필수값·기본값·알 수 없는 필드

deny_unknown_fields는 오타가 난 필드를 조용히 무시하지 않습니다. default는 선택적인 필드의 기본 정책입니다. Deserialize만으로 모든 업무 범위 제약이 검증되는 것은 아니므로 별도 조건을 적용합니다.

### 구현

```rust
use serde::Deserialize;
#[derive(Debug,PartialEq,Eq,Deserialize)]
#[serde(deny_unknown_fields)]
struct Config{
    iterations:u32,
    #[serde(default)] verbose:bool,
}
fn parse(s:&str)->Result<Config,String>{
    let c:Config=serde_json::from_str(s).map_err(|e|e.to_string())?;
    if c.iterations==0||c.iterations>100000{Err("invalid iteration count".into())}else{Ok(c)}
}
```

### 예제

1. 기본값과 명시적 설정

```rust
assert_eq!(parse(r#"{"iterations":3}"#).unwrap(),Config{iterations:3,verbose:false});
assert!(parse(r#"{"iterations":3,"verbose":true}"#).unwrap().verbose);
```

2. 필수값·오타·범위

```rust
assert!(parse(r#"{"verbose":true}"#).is_err());
assert!(parse(r#"{"iterations":3,"verbsoe":true}"#).is_err());
assert_eq!(parse(r#"{"iterations":0}"#).unwrap_err(),"invalid iteration count");
```

### 실무 적용과 범위

시험 설정 파일의 모호한 키와 값 범위 오류를 초기 단계에서 거절합니다.

## 143. Clap으로 CLI 인터페이스 설계

Parser derive는 옵션과 타입에 따라 CLI 도움말·검증을 생성합니다. try_parse_from은 프로세스를 종료하지 않고 오류를 돌려주므로 테스트에 적합합니다.

### 구현

```rust
use clap::Parser;
#[derive(Debug,Parser)]
#[command(name="validator")]
struct Args{
    #[arg(long,value_parser=clap::value_parser!(u16).range(1..=1024))]
    count:u16,
    #[arg(long)] verbose:bool,
}
fn parse(args:&[&str])->Result<Args,clap::Error>{Args::try_parse_from(args)}
```

### 예제

1. 정상 명령

```rust
let a=parse(&["validator","--count","8","--verbose"]).unwrap();
assert_eq!(a.count,8);assert!(a.verbose);
```

2. 범위·필수 옵션 오류

```rust
assert!(parse(&["validator","--count","0"]).is_err());
assert!(parse(&["validator"]).is_err());
assert!(parse(&["validator","--count","1025"]).is_err());
```

### 실무 적용과 범위

반복 시험 횟수, 상세 로그 등 입력 옵션을 명확하게 정의하고 잘못된 옵션은 실행 전에 차단합니다.

## 144. thiserror로 타입이 있는 오류 만들기

thiserror의 Error derive는 Display와 source 구현을 생성합니다. from은 지정된 하위 오류를 자동 변환합니다. 라이브러리 사용자가 원인별 처리를 할 수 있도록 오류 종류를 유지합니다.

### 구현

```rust
use thiserror::Error;
#[derive(Debug,Error)]
enum ConfigError{
    #[error("invalid number")]
    Parse(#[from] std::num::ParseIntError),
    #[error("value out of range")]
    Range,
}
fn value(s:&str)->Result<u16,ConfigError>{
    let v=s.parse::<u16>()?;if v>1000{Err(ConfigError::Range)}else{Ok(v)}
}
```

### 예제

1. 정상값과 범위 오류

```rust
assert_eq!(value("7").unwrap(),7);
assert!(matches!(value("1001"),Err(ConfigError::Range)));
```

2. 자동 변환과 source

```rust
let e=value("x").unwrap_err();
assert_eq!(e.to_string(),"invalid number");
assert!(std::error::Error::source(&e).is_some());
assert!(matches!(e,ConfigError::Parse(_)));
```

### 실무 적용과 범위

파서·드라이버 추상화가 잘못된 숫자와 범위 오류를 다른 enum variant로 반환하도록 설계합니다.

## 145. anyhow로 애플리케이션 오류 문맥 추가

anyhow::Context는 실패를 전파할 때 어떤 작업에서 발생했는지 문맥을 더합니다. 핵심 라이브러리의 공개 오류는 구체 타입을 유지하고 애플리케이션 경계에서 통합하는 방식이 유용합니다.

### 구현

```rust
use anyhow::{Context,Result};
fn parse_count(s:&str)->Result<u32>{
    let n=s.parse::<u32>().context("parse sample count")?;
    anyhow::ensure!(n>0,"sample count must be positive");
    Ok(n)
}
```

### 예제

1. 정상과 업무 조건 오류

```rust
assert_eq!(parse_count("5").unwrap(),5);
assert_eq!(parse_count("0").unwrap_err().to_string(),"sample count must be positive");
```

2. 하위 원인 보존

```rust
let e=parse_count("bad").unwrap_err();
assert_eq!(e.to_string(),"parse sample count");
assert!(e.downcast_ref::<std::num::ParseIntError>().is_some());
```

### 실무 적용과 범위

상위 검증 실행기에서 파일명·단계·설정명을 포함한 진단을 남깁니다.

## 146. Tokio 비동기 타이머·타임아웃

Tokio 런타임은 Future를 스케줄링하고 타이머를 제공하며 timeout은 지정 기간 동안 완료되지 않은 Future를 오류로 반환합니다. 테스트는 가상 시간을 사용하므로 실제 대기 속도를 측정하지 않습니다.

### 구현

```rust
use std::time::Duration;
async fn delayed(delay:Duration)->u8{tokio::time::sleep(delay).await;7}
async fn wait(delay:Duration,budget:Duration)->Result<u8,tokio::time::error::Elapsed>{
    tokio::time::timeout(budget,delayed(delay)).await
}
```

### 예제

1. 시간 제한 안의 응답

```rust
#[tokio::test(start_paused=true)]
async fn example_1(){
    assert_eq!(wait(Duration::from_millis(5),Duration::from_millis(10)).await.unwrap(),7);
}
```

2. 타임아웃

```rust
#[tokio::test(start_paused=true)]
async fn example_2(){
    assert!(wait(Duration::from_millis(20),Duration::from_millis(10)).await.is_err());
}
```

### 실무 적용과 범위

장치 응답 대기 시간을 제어하고 정상 응답과 시간 초과 경로를 검증합니다. 실제 장치에서 이미 시작된 I/O는 별도 취소 정책이 필요합니다.

## 147. Tokio mpsc와 비동기 backpressure

제한된 비동기 채널은 버퍼가 가득 차면 송신을 대기시키거나 try_send에서 Full을 반환합니다. 송신자와 수신자의 종료 상태도 구분합니다.

### 구현

```rust
use tokio::sync::mpsc;
fn channel()->(mpsc::Sender<u8>,mpsc::Receiver<u8>){mpsc::channel(1)}
```

### 예제

1. 용량과 비동기 수신

```rust
#[tokio::test]
async fn example_1(){
    let(tx,mut rx)=channel();
    tx.send(1).await.unwrap();
    assert!(matches!(tx.try_send(2),Err(mpsc::error::TrySendError::Full(2))));
    assert_eq!(rx.recv().await,Some(1));
    tx.try_send(2).unwrap();assert_eq!(rx.recv().await,Some(2));
}
```

2. 채널 종료

```rust
#[tokio::test]
async fn example_2(){
    let(tx,mut rx)=channel();drop(tx);assert_eq!(rx.recv().await,None);
    let(tx,rx)=channel();drop(rx);assert!(tx.send(7).await.is_err());
}
```

### 실무 적용과 범위

비동기 수집기와 분석기가 서로 다른 속도로 처리할 때 입력 손실 정책을 명확히 합니다.

## 148. Rayon 데이터 병렬 처리

Rayon의 parallel iterator는 분할 가능한 데이터 처리의 작업 분배를 제공합니다. 병렬화에 적합한 연산을 선택하고, 출력 순서와 오버플로 계약을 유지합니다. 실행 시간 향상은 별도 벤치마크가 필요합니다.

### 구현

```rust
use rayon::prelude::*;
fn sum(xs:&[u32])->u128{xs.par_iter().map(|&x|u128::from(x)).sum()}
fn parity(xs:&[u8])->Vec<bool>{xs.par_iter().map(|&v|v%2==0).collect()}
```

### 예제

1. 독립 순차 오라클

```rust
let values:Vec<u32>=(0..10000).collect();
assert_eq!(sum(&values),values.iter().map(|&x|u128::from(x)).sum::<u128>());
```

2. 출력 순서와 경계

```rust
assert_eq!(parity(&[3,2,7,4]),vec![false,true,false,true]);
assert_eq!(sum(&[]),0);assert_eq!(sum(&[u32::MAX;2]),8589934590);
```

### 실무 적용과 범위

독립적인 데이터 블록의 검사 또는 통계 계산을 병렬화합니다.

## 149. Proptest 속성 기반 테스트

입력 생성기와 항상 성립해야 하는 속성을 지정해 많은 입력을 검사합니다. 실패할 경우 축소를 통해 작은 반례를 찾도록 설계되었습니다. 고정 시드의 128개 입력을 각 속성에 사용하되 수학적 증명으로 확대하지 않습니다.

### 구현

```rust
use proptest::{prelude::*,test_runner::{Config,RngAlgorithm,TestRng,TestRunner}};
fn runner()->TestRunner{
    TestRunner::new_with_rng(Config{cases:128,failure_persistence:None,..Config::default()},
        TestRng::from_seed(RngAlgorithm::ChaCha,&[42;32]))
}
fn valid(a:u32,b:u32,capacity:u32)->bool{a.checked_add(b).is_some_and(|n|n<=capacity)}
```

### 예제

1. 정수 인코딩 왕복 속성

```rust
runner().run(&any::<u32>(),|x|{prop_assert_eq!(u32::from_le_bytes(x.to_le_bytes()),x);Ok(())}).unwrap();
```

2. 버퍼 범위와 넓은 정수 모델

```rust
runner().run(&(any::<u32>(),any::<u32>(),any::<u32>()),|(a,b,c)|{
    prop_assert_eq!(valid(a,b,c),u64::from(a)+u64::from(b)<=u64::from(c));Ok(())
}).unwrap();
```

### 실무 적용과 범위

길이 연산, 직렬화 왕복, 기준 모델과의 차등 검사에서 다양한 입력을 생성합니다.

## 150. tracing의 구조화 로그

tracing의 event는 문자열뿐 아니라 필드와 수준을 기록합니다. subscriber가 출력 정책을 결정합니다. 테스트에서는 전역 설정 대신 범위가 제한된 subscriber와 메모리 출력기를 사용합니다.

### 구현

```rust
use std::{io::{self,Write},sync::{Arc,Mutex}};
#[derive(Clone)]
struct Capture(Arc<Mutex<Vec<u8>>>);
impl Write for Capture{
    fn write(&mut self,b:&[u8])->io::Result<usize>{self.0.lock().unwrap().extend_from_slice(b);Ok(b.len())}
    fn flush(&mut self)->io::Result<()>{Ok(())}
}
fn capture(f:impl FnOnce())->String{
    let data=Arc::new(Mutex::new(vec![]));let sink=Capture(data.clone());
    let subscriber=tracing_subscriber::fmt().without_time().with_ansi(false)
        .with_max_level(tracing::Level::INFO).with_writer(move||sink.clone()).finish();
    tracing::subscriber::with_default(subscriber,f);
    let bytes=data.lock().unwrap().clone();String::from_utf8(bytes).unwrap()
}
```

### 예제

1. 구조화된 필드

```rust
let out=capture(||tracing::info!(run_id=7,passed=true,"validation"));
assert!(out.contains("validation"));assert!(out.contains("run_id=7"));assert!(out.contains("passed=true"));
```

2. 수준 필터

```rust
let out=capture(||{tracing::debug!("hidden_debug");tracing::warn!(code=42,"visible_warning");});
assert!(!out.contains("hidden_debug"));assert!(out.contains("visible_warning"));assert!(out.contains("code=42"));
```

### 실무 적용과 범위

시험 ID, 결과, 오류 코드 같은 필드를 수집하여 분석과 실패 재현에 활용합니다.

## 151. embedded-hal과 모의 GPIO

embedded-hal의 디지털 trait은 장치별 GPIO 구현과 상위 로직을 분리합니다. 실제 핀 없이도 출력 전이와 오류 전파를 검사할 수 있습니다. 아래 Mock은 메모리 모델입니다.

### 구현

```rust
use embedded_hal::digital::{ErrorKind,ErrorType,OutputPin};
#[derive(Default)]
struct Mock{high:bool,fail:bool,calls:u32}
impl ErrorType for Mock{type Error=ErrorKind;}
impl OutputPin for Mock{
    fn set_low(&mut self)->Result<(),Self::Error>{self.calls+=1;if self.fail{return Err(ErrorKind::Other);}self.high=false;Ok(())}
    fn set_high(&mut self)->Result<(),Self::Error>{self.calls+=1;if self.fail{return Err(ErrorKind::Other);}self.high=true;Ok(())}
}
fn pulse<P:OutputPin>(pin:&mut P)->Result<(),P::Error>{pin.set_high()?;pin.set_low()}
```

### 예제

1. 정상 토글 순서

```rust
let mut pin=Mock::default();pulse(&mut pin).unwrap();assert!(!pin.high);assert_eq!(pin.calls,2);
```

2. 첫 오류에서 중단

```rust
let mut pin=Mock{fail:true,..Mock::default()};
assert_eq!(pulse(&mut pin),Err(ErrorKind::Other));assert_eq!(pin.calls,1);assert!(!pin.high);
```

### 실무 적용과 범위

MCU의 핀을 직접 쓰기 전에 드라이버 독립적인 제어 로직을 검증합니다. 물리 전압·타이밍·핀mux는 검증하지 않습니다.

## 152. tempfile로 격리된 테스트 파일

임시 파일 이름을 직접 추측하지 않고 tempfile로 고유 파일과 디렉터리를 생성합니다. 객체의 Drop은 정상 경로에서 정리를 시도합니다. 강제 종료나 OS 오류까지 정리를 보장하지는 않습니다.

### 구현

```rust
use std::{fs,io::{self,Write},path::PathBuf};
fn create_log(contents:&[u8])->io::Result<(tempfile::NamedTempFile,PathBuf)>{
    let mut f=tempfile::NamedTempFile::new()?;f.write_all(contents)?;f.flush()?;
    let path=f.path().to_path_buf();Ok((f,path))
}
```

### 예제

1. 실제 파일 기록과 정상 정리

```rust
let(f,path)=create_log(b"PASS\n").unwrap();assert_eq!(fs::read(&path).unwrap(),b"PASS\n");
drop(f);assert!(!path.exists());
```

2. 파일 이름의 격리

```rust
let(_a,p1)=create_log(b"a").unwrap();let(_b,p2)=create_log(b"b").unwrap();
assert_ne!(p1,p2);assert_eq!(fs::read(p1).unwrap(),b"a");assert_eq!(fs::read(p2).unwrap(),b"b");
```

### 실무 적용과 범위

여러 시험이 동시에 돌아도 임시 파일의 이름이 충돌하지 않게 합니다.

## 153. Bytes와 BytesMut의 버퍼 처리

BytesMut은 가변 버퍼를 구성하고 freeze는 불변 Bytes로 바꿉니다. Bytes의 슬라이스는 공유 저장소를 참조할 수 있습니다. 범위를 검증한 뒤 slice를 호출합니다.

### 구현

```rust
use bytes::{BufMut,Bytes,BytesMut};
fn frame(payload:&[u8])->Option<Bytes>{
    let length=u16::try_from(payload.len()).ok()?;
    let mut b=BytesMut::with_capacity(2+payload.len());b.put_u16_le(length);b.extend_from_slice(payload);Some(b.freeze())
}
fn payload(frame:&Bytes)->Option<Bytes>{
    let h:[u8;2]=frame.get(..2)?.try_into().ok()?;
    if frame.len()!=2+usize::from(u16::from_le_bytes(h)){return None;}
    Some(frame.slice(2..))
}
```

### 예제

1. 인코딩과 공유 payload

```rust
let f=frame(b"abc").unwrap();
assert_eq!(f.as_ref(),b"\x03\x00abc");
let p=payload(&f).unwrap();assert_eq!(p.as_ref(),b"abc");assert_eq!(p.as_ptr(),f[2..].as_ptr());
```

2. 잘못된 길이

```rust
assert!(payload(&Bytes::from_static(b"\x04\x00abc")).is_none());
assert!(payload(&Bytes::new()).is_none());assert!(frame(&vec![0;65536]).is_none());
```

### 실무 적용과 범위

네트워크 프레임과 검증 로그의 불필요한 복사를 줄이는 도구입니다. 실제 zero-copy I/O는 별도 플랫폼 계약입니다.

## 154. bitflags로 상태 플래그 타입 정의

bitflags는 이름이 있는 비트 플래그와 집합 연산을 생성합니다. from_bits는 모르는 비트를 거절하고 from_bits_retain은 비트 값을 보존합니다. 예약 비트 정책을 명확히 선택합니다.

### 구현

```rust
use bitflags::bitflags;
bitflags!{
    #[derive(Debug,Clone,Copy,PartialEq,Eq)]
    struct Status:u8{const READY=1;const ERROR=2;const IRQ=4;}
}
fn ready(s:Status)->bool{s.contains(Status::READY)&&!s.contains(Status::ERROR)}
```

### 예제

1. 플래그 결합·조회

```rust
assert!(ready(Status::READY|Status::IRQ));
assert!(!ready(Status::READY|Status::ERROR));
```

2. 예약 비트 정책

```rust
assert!(Status::from_bits(0x80).is_none());
assert_eq!(Status::from_bits_retain(0x81).bits(),0x81);
assert!(Status::from_bits(0x03).unwrap().contains(Status::ERROR));
```

### 실무 적용과 범위

레지스터 스냅샷과 프로토콜 플래그를 해석하는 값 모델입니다. 실제 MMIO 쓰기는 하지 않습니다.

## 155. CRC32 라이브러리와 독립 기준 구현

crc32fast는 CRC-32 계산 라이브러리입니다. 동일 알고리즘의 알려진 체크 벡터와 독립적인 비트 단위 구현을 대조합니다. CRC는 우발적 오류 검출용이며 암호학적 인증이 아닙니다.

### 구현

```rust
fn reference(data:&[u8])->u32{
    let mut c=u32::MAX;
    for &b in data{c^=u32::from(b);for _ in 0..8{c=if c&1!=0{(c>>1)^0xedb88320}else{c>>1};}}
    !c
}
fn split(a:&[u8],b:&[u8])->u32{
    let mut h=crc32fast::Hasher::new();h.update(a);h.update(b);h.finalize()
}
```

### 예제

1. 알려진 벡터와 분할

```rust
assert_eq!(crc32fast::hash(b"123456789"),0xcbf43926);
assert_eq!(split(b"1234",b"56789"),0xcbf43926);
assert_eq!(crc32fast::hash(b""),0);
```

2. 독립 모델과 비트 오류

```rust
let data:Vec<u8>=(0..=255).collect();
assert_eq!(crc32fast::hash(&data),reference(&data));
let mut mutated=data.clone();mutated[17]^=1;
assert_ne!(crc32fast::hash(&data),crc32fast::hash(&mutated));
```

### 실무 적용과 범위

대량 데이터의 검사 합을 빠르게 계산하고 별도의 기준 구현으로 교차 검증합니다.
