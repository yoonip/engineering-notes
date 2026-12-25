// 141-serde-json: Serde와 JSON 직렬화
mod topic_141_serde_json {
    use serde::{Serialize,Deserialize};
    #[derive(Debug,PartialEq,Eq,Serialize,Deserialize)]
    struct Report{run_id:u32,passed:bool,label:String}
    fn encode(report:&Report)->serde_json::Result<String>{serde_json::to_string(report)}
    fn decode(json:&str)->serde_json::Result<Report>{serde_json::from_str(json)}

    // 예제 1: 직렬화와 왕복
    #[test]
    fn example_1(){
        let r=Report{run_id:7,passed:true,label:"DMA".into()};
        let json=encode(&r).unwrap();
        assert_eq!(json,r#"{"run_id":7,"passed":true,"label":"DMA"}"#);
        assert_eq!(decode(&json).unwrap(),r);
    }

    // 예제 2: 이스케이프와 형식 오류
    #[test]
    fn example_2(){
        let r=Report{run_id:0,passed:false,label:"line\n\"한\"".into()};
        assert_eq!(decode(&encode(&r).unwrap()).unwrap(),r);
        assert!(decode(r#"{"run_id":"7","passed":true,"label":"x"}"#).is_err());
    }
}

// 142-serde-schema: JSON 스키마의 필수값·기본값·알 수 없는 필드
mod topic_142_serde_schema {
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

    // 예제 1: 기본값과 명시적 설정
    #[test]
    fn example_1(){
        assert_eq!(parse(r#"{"iterations":3}"#).unwrap(),Config{iterations:3,verbose:false});
        assert!(parse(r#"{"iterations":3,"verbose":true}"#).unwrap().verbose);
    }

    // 예제 2: 필수값·오타·범위
    #[test]
    fn example_2(){
        assert!(parse(r#"{"verbose":true}"#).is_err());
        assert!(parse(r#"{"iterations":3,"verbsoe":true}"#).is_err());
        assert_eq!(parse(r#"{"iterations":0}"#).unwrap_err(),"invalid iteration count");
    }
}

// 143-clap: Clap으로 CLI 인터페이스 설계
mod topic_143_clap {
    use clap::Parser;
    #[derive(Debug,Parser)]
    #[command(name="validator")]
    struct Args{
        #[arg(long,value_parser=clap::value_parser!(u16).range(1..=1024))]
        count:u16,
        #[arg(long)] verbose:bool,
    }
    fn parse(args:&[&str])->Result<Args,clap::Error>{Args::try_parse_from(args)}

    // 예제 1: 정상 명령
    #[test]
    fn example_1(){
        let a=parse(&["validator","--count","8","--verbose"]).unwrap();
        assert_eq!(a.count,8);assert!(a.verbose);
    }

    // 예제 2: 범위·필수 옵션 오류
    #[test]
    fn example_2(){
        assert!(parse(&["validator","--count","0"]).is_err());
        assert!(parse(&["validator"]).is_err());
        assert!(parse(&["validator","--count","1025"]).is_err());
    }
}

// 144-thiserror: thiserror로 타입이 있는 오류 만들기
mod topic_144_thiserror {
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

    // 예제 1: 정상값과 범위 오류
    #[test]
    fn example_1(){
        assert_eq!(value("7").unwrap(),7);
        assert!(matches!(value("1001"),Err(ConfigError::Range)));
    }

    // 예제 2: 자동 변환과 source
    #[test]
    fn example_2(){
        let e=value("x").unwrap_err();
        assert_eq!(e.to_string(),"invalid number");
        assert!(std::error::Error::source(&e).is_some());
        assert!(matches!(e,ConfigError::Parse(_)));
    }
}

// 145-anyhow: anyhow로 애플리케이션 오류 문맥 추가
mod topic_145_anyhow {
    use anyhow::{Context,Result};
    fn parse_count(s:&str)->Result<u32>{
        let n=s.parse::<u32>().context("parse sample count")?;
        anyhow::ensure!(n>0,"sample count must be positive");
        Ok(n)
    }

    // 예제 1: 정상과 업무 조건 오류
    #[test]
    fn example_1(){
        assert_eq!(parse_count("5").unwrap(),5);
        assert_eq!(parse_count("0").unwrap_err().to_string(),"sample count must be positive");
    }

    // 예제 2: 하위 원인 보존
    #[test]
    fn example_2(){
        let e=parse_count("bad").unwrap_err();
        assert_eq!(e.to_string(),"parse sample count");
        assert!(e.downcast_ref::<std::num::ParseIntError>().is_some());
    }
}

// 146-tokio-time: Tokio 비동기 타이머·타임아웃
mod topic_146_tokio_time {
    use std::time::Duration;
    async fn delayed(delay:Duration)->u8{tokio::time::sleep(delay).await;7}
    async fn wait(delay:Duration,budget:Duration)->Result<u8,tokio::time::error::Elapsed>{
        tokio::time::timeout(budget,delayed(delay)).await
    }

    // 예제 1: 시간 제한 안의 응답
    #[tokio::test(start_paused=true)]
    async fn example_1(){
        assert_eq!(wait(Duration::from_millis(5),Duration::from_millis(10)).await.unwrap(),7);
    }

    // 예제 2: 타임아웃
    #[tokio::test(start_paused=true)]
    async fn example_2(){
        assert!(wait(Duration::from_millis(20),Duration::from_millis(10)).await.is_err());
    }
}

// 147-tokio-channel: Tokio mpsc와 비동기 backpressure
mod topic_147_tokio_channel {
    use tokio::sync::mpsc;
    fn channel()->(mpsc::Sender<u8>,mpsc::Receiver<u8>){mpsc::channel(1)}

    // 예제 1: 용량과 비동기 수신
    #[tokio::test]
    async fn example_1(){
        let(tx,mut rx)=channel();
        tx.send(1).await.unwrap();
        assert!(matches!(tx.try_send(2),Err(mpsc::error::TrySendError::Full(2))));
        assert_eq!(rx.recv().await,Some(1));
        tx.try_send(2).unwrap();assert_eq!(rx.recv().await,Some(2));
    }

    // 예제 2: 채널 종료
    #[tokio::test]
    async fn example_2(){
        let(tx,mut rx)=channel();drop(tx);assert_eq!(rx.recv().await,None);
        let(tx,rx)=channel();drop(rx);assert!(tx.send(7).await.is_err());
    }
}

// 148-rayon: Rayon 데이터 병렬 처리
mod topic_148_rayon {
    use rayon::prelude::*;
    fn sum(xs:&[u32])->u128{xs.par_iter().map(|&x|u128::from(x)).sum()}
    fn parity(xs:&[u8])->Vec<bool>{xs.par_iter().map(|&v|v%2==0).collect()}

    // 예제 1: 독립 순차 오라클
    #[test]
    fn example_1(){
        let values:Vec<u32>=(0..10000).collect();
        assert_eq!(sum(&values),values.iter().map(|&x|u128::from(x)).sum::<u128>());
    }

    // 예제 2: 출력 순서와 경계
    #[test]
    fn example_2(){
        assert_eq!(parity(&[3,2,7,4]),vec![false,true,false,true]);
        assert_eq!(sum(&[]),0);assert_eq!(sum(&[u32::MAX;2]),8589934590);
    }
}

// 149-proptest: Proptest 속성 기반 테스트
mod topic_149_proptest {
    use proptest::{prelude::*,test_runner::{Config,RngAlgorithm,TestRng,TestRunner}};
    fn runner()->TestRunner{
        TestRunner::new_with_rng(Config{cases:128,failure_persistence:None,..Config::default()},
            TestRng::from_seed(RngAlgorithm::ChaCha,&[42;32]))
    }
    fn valid(a:u32,b:u32,capacity:u32)->bool{a.checked_add(b).is_some_and(|n|n<=capacity)}

    // 예제 1: 정수 인코딩 왕복 속성
    #[test]
    fn example_1(){
        runner().run(&any::<u32>(),|x|{prop_assert_eq!(u32::from_le_bytes(x.to_le_bytes()),x);Ok(())}).unwrap();
    }

    // 예제 2: 버퍼 범위와 넓은 정수 모델
    #[test]
    fn example_2(){
        runner().run(&(any::<u32>(),any::<u32>(),any::<u32>()),|(a,b,c)|{
            prop_assert_eq!(valid(a,b,c),u64::from(a)+u64::from(b)<=u64::from(c));Ok(())
        }).unwrap();
    }
}

// 150-tracing: tracing의 구조화 로그
mod topic_150_tracing {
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

    // 예제 1: 구조화된 필드
    #[test]
    fn example_1(){
        let out=capture(||tracing::info!(run_id=7,passed=true,"validation"));
        assert!(out.contains("validation"));assert!(out.contains("run_id=7"));assert!(out.contains("passed=true"));
    }

    // 예제 2: 수준 필터
    #[test]
    fn example_2(){
        let out=capture(||{tracing::debug!("hidden_debug");tracing::warn!(code=42,"visible_warning");});
        assert!(!out.contains("hidden_debug"));assert!(out.contains("visible_warning"));assert!(out.contains("code=42"));
    }
}

// 151-embedded-hal: embedded-hal과 모의 GPIO
mod topic_151_embedded_hal {
    use embedded_hal::digital::{ErrorKind,ErrorType,OutputPin};
    #[derive(Default)]
    struct Mock{high:bool,fail:bool,calls:u32}
    impl ErrorType for Mock{type Error=ErrorKind;}
    impl OutputPin for Mock{
        fn set_low(&mut self)->Result<(),Self::Error>{self.calls+=1;if self.fail{return Err(ErrorKind::Other);}self.high=false;Ok(())}
        fn set_high(&mut self)->Result<(),Self::Error>{self.calls+=1;if self.fail{return Err(ErrorKind::Other);}self.high=true;Ok(())}
    }
    fn pulse<P:OutputPin>(pin:&mut P)->Result<(),P::Error>{pin.set_high()?;pin.set_low()}

    // 예제 1: 정상 토글 순서
    #[test]
    fn example_1(){
        let mut pin=Mock::default();pulse(&mut pin).unwrap();assert!(!pin.high);assert_eq!(pin.calls,2);
    }

    // 예제 2: 첫 오류에서 중단
    #[test]
    fn example_2(){
        let mut pin=Mock{fail:true,..Mock::default()};
        assert_eq!(pulse(&mut pin),Err(ErrorKind::Other));assert_eq!(pin.calls,1);assert!(!pin.high);
    }
}

// 152-tempfile: tempfile로 격리된 테스트 파일
mod topic_152_tempfile {
    use std::{fs,io::{self,Write},path::PathBuf};
    fn create_log(contents:&[u8])->io::Result<(tempfile::NamedTempFile,PathBuf)>{
        let mut f=tempfile::NamedTempFile::new()?;f.write_all(contents)?;f.flush()?;
        let path=f.path().to_path_buf();Ok((f,path))
    }

    // 예제 1: 실제 파일 기록과 정상 정리
    #[test]
    fn example_1(){
        let(f,path)=create_log(b"PASS\n").unwrap();assert_eq!(fs::read(&path).unwrap(),b"PASS\n");
        drop(f);assert!(!path.exists());
    }

    // 예제 2: 파일 이름의 격리
    #[test]
    fn example_2(){
        let(_a,p1)=create_log(b"a").unwrap();let(_b,p2)=create_log(b"b").unwrap();
        assert_ne!(p1,p2);assert_eq!(fs::read(p1).unwrap(),b"a");assert_eq!(fs::read(p2).unwrap(),b"b");
    }
}

// 153-bytes: Bytes와 BytesMut의 버퍼 처리
mod topic_153_bytes {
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

    // 예제 1: 인코딩과 공유 payload
    #[test]
    fn example_1(){
        let f=frame(b"abc").unwrap();
        assert_eq!(f.as_ref(),b"\x03\x00abc");
        let p=payload(&f).unwrap();assert_eq!(p.as_ref(),b"abc");assert_eq!(p.as_ptr(),f[2..].as_ptr());
    }

    // 예제 2: 잘못된 길이
    #[test]
    fn example_2(){
        assert!(payload(&Bytes::from_static(b"\x04\x00abc")).is_none());
        assert!(payload(&Bytes::new()).is_none());assert!(frame(&vec![0;65536]).is_none());
    }
}

// 154-bitflags: bitflags로 상태 플래그 타입 정의
mod topic_154_bitflags {
    use bitflags::bitflags;
    bitflags!{
        #[derive(Debug,Clone,Copy,PartialEq,Eq)]
        struct Status:u8{const READY=1;const ERROR=2;const IRQ=4;}
    }
    fn ready(s:Status)->bool{s.contains(Status::READY)&&!s.contains(Status::ERROR)}

    // 예제 1: 플래그 결합·조회
    #[test]
    fn example_1(){
        assert!(ready(Status::READY|Status::IRQ));
        assert!(!ready(Status::READY|Status::ERROR));
    }

    // 예제 2: 예약 비트 정책
    #[test]
    fn example_2(){
        assert!(Status::from_bits(0x80).is_none());
        assert_eq!(Status::from_bits_retain(0x81).bits(),0x81);
        assert!(Status::from_bits(0x03).unwrap().contains(Status::ERROR));
    }
}

// 155-crc32fast: CRC32 라이브러리와 독립 기준 구현
mod topic_155_crc32fast {
    fn reference(data:&[u8])->u32{
        let mut c=u32::MAX;
        for &b in data{c^=u32::from(b);for _ in 0..8{c=if c&1!=0{(c>>1)^0xedb88320}else{c>>1};}}
        !c
    }
    fn split(a:&[u8],b:&[u8])->u32{
        let mut h=crc32fast::Hasher::new();h.update(a);h.update(b);h.finalize()
    }

    // 예제 1: 알려진 벡터와 분할
    #[test]
    fn example_1(){
        assert_eq!(crc32fast::hash(b"123456789"),0xcbf43926);
        assert_eq!(split(b"1234",b"56789"),0xcbf43926);
        assert_eq!(crc32fast::hash(b""),0);
    }

    // 예제 2: 독립 모델과 비트 오류
    #[test]
    fn example_2(){
        let data:Vec<u8>=(0..=255).collect();
        assert_eq!(crc32fast::hash(&data),reference(&data));
        let mut mutated=data.clone();mutated[17]^=1;
        assert_ne!(crc32fast::hash(&data),crc32fast::hash(&mutated));
    }
}
