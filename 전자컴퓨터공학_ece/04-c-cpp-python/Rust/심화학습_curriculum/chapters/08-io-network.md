# 입출력·파일·네트워크·CLI

[전체 학습 목록](../README.md) · [실행 소스](../src/ch08.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 71. Read와 read_exact

Read::read는 요청한 바이트보다 적게 반환할 수 있습니다. read_exact는 지정 길이를 채우거나 오류를 반환합니다. EOF와 성공을 구분합니다.

### 구현과 문법

```rust
use std::io::{self,Read};
fn header(r:&mut impl Read)->io::Result<[u8;4]>{
    let mut b=[0;4];r.read_exact(&mut b)?;Ok(b)
}
struct Chunk<'a>(&'a[u8]);
impl Read for Chunk<'_>{
    fn read(&mut self,out:&mut[u8])->io::Result<usize>{
        let n=self.0.len().min(out.len()).min(1);
        out[..n].copy_from_slice(&self.0[..n]);self.0=&self.0[n..];Ok(n)
    }
}
```

### 실제 실행 예제

1. 한 바이트씩 읽는 장치 모형

```rust
let mut r=Chunk(&[1,2,3,4,5]);
assert_eq!(header(&mut r).unwrap(),[1,2,3,4]);
assert_eq!(r.0,&[5]);
```

2. 중간 EOF

```rust
let mut r=Chunk(&[1,2]);
assert_eq!(header(&mut r).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
```

### 실무 적용과 범위

UART·TCP·파일에서 고정 길이 헤더를 수신할 때 필요한 계약입니다.

## 72. Write와 부분 쓰기

write는 일부 바이트만 쓸 수 있습니다. write_all은 반복해서 전체를 쓰거나 오류를 반환합니다. 실패 전 이미 쓴 데이터가 남을 수 있습니다.

### 구현과 문법

```rust
use std::io::{self,Write};
#[derive(Default)]
struct Sink(Vec<u8>);
impl Write for Sink{
    fn write(&mut self,b:&[u8])->io::Result<usize>{
        let n=b.len().min(2);self.0.extend_from_slice(&b[..n]);Ok(n)
    }
    fn flush(&mut self)->io::Result<()>{Ok(())}
}
fn emit(w:&mut impl Write,b:&[u8])->io::Result<()> {w.write_all(b)?;w.flush()}
```

### 실제 실행 예제

1. 부분 쓰기 처리

```rust
let mut s=Sink::default();emit(&mut s,b"abcdef").unwrap();
assert_eq!(s.0,b"abcdef");
```

2. 빈 전송

```rust
let mut s=Sink::default();emit(&mut s,b"").unwrap();assert!(s.0.is_empty());
```

### 실무 적용과 범위

장치 로그·파일·소켓의 전송 완료와 부분 전송을 구분합니다.

## 73. BufRead와 줄 단위 파싱

BufRead::lines는 줄 끝 개행을 제거하고 UTF-8 오류를 전달합니다. 행 전체를 메모리에 올리므로 신뢰할 수 없는 큰 입력에는 별도의 크기 상한이 필요합니다.

### 구현과 문법

```rust
use std::io::{self,BufRead};
fn values(r:impl BufRead)->io::Result<Vec<u32>>{
    r.lines().map(|line|{
        line?.trim().parse().map_err(|_|io::Error::new(io::ErrorKind::InvalidData,"not a number"))
    }).collect()
}
```

### 실제 실행 예제

1. CRLF와 LF

```rust
assert_eq!(values(&b"10\r\n20\n"[..]).unwrap(),vec![10,20]);
assert!(values(&b""[..]).unwrap().is_empty());
```

2. 형식·UTF-8 실패

```rust
assert_eq!(values(&b"1\nabc"[..]).unwrap_err().kind(),io::ErrorKind::InvalidData);
assert_eq!(values(&[0xff][..]).unwrap_err().kind(),io::ErrorKind::InvalidData);
```

### 실무 적용과 범위

로컬 로그의 숫자 필드를 행 단위로 집계합니다.

## 74. 파일 생성과 닫기

OpenOptions::create_new는 기존 파일을 덮어쓰지 않고 새 파일을 원자적으로 생성하려고 합니다. 파일 sync_all은 파일 데이터와 메타데이터의 지속성을 요청하지만 디렉터리 엔트리까지 자동 보장하지 않습니다.

### 구현과 문법

```rust
use std::{fs::{self,OpenOptions},io::{self,Write},path::Path};
fn create_log(p:&Path,text:&[u8])->io::Result<()>{
    let mut f=OpenOptions::new().write(true).create_new(true).open(p)?;
    f.write_all(text)?;f.sync_all()
}
fn with_temp(f:impl FnOnce(&Path)){
    use std::sync::atomic::{AtomicU64,Ordering};
    static NEXT:AtomicU64=AtomicU64::new(0);
    let base=std::env::temp_dir().join(format!("rust-curriculum-{}-{}",std::process::id(),NEXT.fetch_add(1,Ordering::Relaxed)));
    fs::create_dir(&base).unwrap();
    struct Clean(std::path::PathBuf);
    impl Drop for Clean{fn drop(&mut self){let _=fs::remove_dir_all(&self.0);}}
    let _clean=Clean(base.clone());f(&base.join("log.txt"));
}
```

### 실제 실행 예제

1. 기록 후 읽기

```rust
with_temp(|p|{create_log(p,b"PASS\n").unwrap();assert_eq!(fs::read(p).unwrap(),b"PASS\n");});
```

2. 기존 증거 보호

```rust
with_temp(|p|{create_log(p,b"first").unwrap();
assert_eq!(create_log(p,b"second").unwrap_err().kind(),io::ErrorKind::AlreadyExists);
assert_eq!(fs::read(p).unwrap(),b"first");});
```

### 실무 적용과 범위

실험별 로그를 새 경로에 기록하고 기존 증거를 실수로 덮어쓰지 않습니다.

## 75. Path와 경로 구성

PathBuf는 운영체제 경로를 표현합니다. 외부 입력을 join하기 전에 절대 경로·상위 이동·다중 컴포넌트를 제한할 수 있습니다. 문자열 필터만으로 심볼릭 링크 경계를 보장할 수는 없습니다.

### 구현과 문법

```rust
use std::path::{Component,Path,PathBuf};
fn safe_name(base:&Path,name:&Path)->Option<PathBuf>{
    let mut c=name.components();
    match(c.next(),c.next()){
        (Some(Component::Normal(n)),None)=>Some(base.join(n)),
        _=>None,
    }
}
```

### 실제 실행 예제

1. 단일 파일 이름

```rust
assert_eq!(safe_name(Path::new("logs"),Path::new("run.txt")),Some(PathBuf::from("logs/run.txt")));
```

2. 상위 이동과 다중 경로

```rust
assert_eq!(safe_name(Path::new("logs"),Path::new("../run")),None);
assert_eq!(safe_name(Path::new("logs"),Path::new("a/b")),None);
assert_eq!(safe_name(Path::new("logs"),Path::new("")),None);
```

### 실무 적용과 범위

시험 결과 파일의 이름을 제한하는 순수 경로 검사 모형입니다.

## 76. TCP 스트림과 프레이밍

TCP는 메시지 경계를 제공하지 않는 바이트 스트림입니다. 길이 헤더와 read_exact를 이용해 한 프레임을 읽으며 길이 상한을 둡니다. 타임아웃과 EOF를 별개로 처리합니다.

### 구현과 문법

```rust
use std::{io::{self,Read,Write},net::{TcpListener,TcpStream},time::Duration};
fn read_frame(r:&mut impl Read,max:usize)->io::Result<Vec<u8>>{
    let mut h=[0;2];r.read_exact(&mut h)?;let n=usize::from(u16::from_be_bytes(h));
    if n>max{return Err(io::Error::new(io::ErrorKind::InvalidData,"frame too large"));}
    let mut p=vec![0;n];r.read_exact(&mut p)?;Ok(p)
}
fn loopback()->Vec<u8>{
    let listener=TcpListener::bind(("127.0.0.1",0)).unwrap();
    let addr=listener.local_addr().unwrap();
    let h=std::thread::spawn(move ||{
        let(mut peer,_)=listener.accept().unwrap();
        peer.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
        read_frame(&mut peer,16).unwrap()
    });
    let mut c=TcpStream::connect_timeout(&addr,Duration::from_secs(3)).unwrap();
    c.set_write_timeout(Some(Duration::from_secs(3))).unwrap();
    c.write_all(&[0,3]).unwrap();c.write_all(b"abc").unwrap();
    h.join().unwrap()
}
```

### 실제 실행 예제

1. 실제 로컬 소켓 프레임

```rust
assert_eq!(loopback(),b"abc");
```

2. 잘린 프레임·길이 초과

```rust
assert_eq!(read_frame(&mut &b"\x00\x03ab"[..],8).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
assert_eq!(read_frame(&mut &b"\x00\x09"[..],8).unwrap_err().kind(),io::ErrorKind::InvalidData);
```

### 실무 적용과 범위

호스트 검증 도구가 장치 서버와 통신할 때 필요한 수신 모델입니다. 여기서는 로컬 루프백만 사용합니다.

## 77. UDP 데이터그램과 길이

UDP는 메시지 경계를 보존하지만 전송·순서·중복 제거를 보장하지 않습니다. 수신 버퍼보다 큰 데이터그램은 잘릴 수 있으므로 프로토콜이 길이 정책을 정해야 합니다.

### 구현과 문법

```rust
use std::{net::UdpSocket,time::Duration};
fn two()->Vec<Vec<u8>>{
    let rx=UdpSocket::bind(("127.0.0.1",0)).unwrap();
    let tx=UdpSocket::bind(("127.0.0.1",0)).unwrap();
    rx.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
    let addr=rx.local_addr().unwrap();
    tx.send_to(b"abc",addr).unwrap();tx.send_to(b"x",addr).unwrap();
    let mut out=vec![];let mut buf=[0;32];
    for _ in 0..2{let(n,source)=rx.recv_from(&mut buf).unwrap();assert_eq!(source,tx.local_addr().unwrap());out.push(buf[..n].to_vec());}
    out.sort();out
}
fn valid(p:&[u8])->bool{p.first().is_some_and(|&n|usize::from(n)==p.len()-1)}
```

### 실제 실행 예제

1. 루프백 데이터그램 구분

```rust
assert_eq!(two(),vec![b"abc".to_vec(),b"x".to_vec()]);
```

2. 응용 길이 검사

```rust
assert!(valid(&[2,9,8]));
assert!(valid(&[0]));
assert!(!valid(&[3,9,8]));
assert!(!valid(&[]));
```

### 실무 적용과 범위

제어된 로컬 실험으로 데이터그램을 두 개 전송하고 각 데이터그램을 구별합니다. 외부 네트워크에 연결하지 않습니다.

## 78. CLI 인자 파싱과 종료 코드

인자 검증을 순수 함수로 분리하면 다양한 경우를 프로세스 실행 없이 검사할 수 있습니다. 실제 main에서는 오류를 stderr와 종료 코드로 매핑합니다.

### 구현과 문법

```rust
fn parse(args:&[&str])->Result<u32,&'static str>{
    match args {
        ["--count",n]=>{let n:u32=n.parse().map_err(|_|"invalid number")?;
            if (1..=100000).contains(&n){Ok(n)}else{Err("out of range")}},
        _=>Err("usage: --count N"),
    }
}
```

### 실제 실행 예제

1. 정상 설정

```rust
assert_eq!(parse(&["--count","10"]),Ok(10));
assert_eq!(parse(&["--count","100000"]),Ok(100000));
```

2. 잘못된 옵션과 범위

```rust
assert_eq!(parse(&[]),Err("usage: --count N"));
assert_eq!(parse(&["--count","x"]),Err("invalid number"));
assert_eq!(parse(&["--count","0"]),Err("out of range"));
```

### 실무 적용과 범위

시험 도구의 필수 실행 인자, 범위와 잘못된 옵션을 일관되게 검증합니다.

## 79. Duration과 Instant

Duration은 시간 간격, Instant는 단조 시계의 순간입니다. SystemTime은 벽시계여서 조정될 수 있습니다. 테스트에서 실제 시간 경과보다 명시적으로 주입한 시간값을 검사하면 결정적입니다.

### 구현과 문법

```rust
use std::time::{Duration,Instant};
fn remaining(budget:Duration,elapsed:Duration)->Duration{budget.saturating_sub(elapsed)}
fn expired(budget:Duration,elapsed:Duration)->bool{elapsed>=budget}
fn elapsed_since(start:Instant)->Duration{start.elapsed()}
```

### 실제 실행 예제

1. 시간 예산

```rust
let budget=Duration::from_millis(10);
assert_eq!(remaining(budget,Duration::from_millis(3)),Duration::from_millis(7));
assert_eq!(remaining(budget,Duration::from_millis(11)),Duration::ZERO);
```

2. 경계와 단조 시계

```rust
let b=Duration::from_millis(2);
assert!(expired(b,b));assert!(!expired(b,Duration::ZERO));
let s=Instant::now();let a=elapsed_since(s);let b=elapsed_since(s);assert!(b>=a);
```

### 실무 적용과 범위

대기 예산·레이턴시 판정에서 벽시계와 경과 시간을 구분합니다.

## 80. 자식 프로세스와 종료 상태

Command는 shell을 거치지 않고 프로그램과 인자를 전달합니다. spawn 성공과 실행 결과 성공은 다릅니다. 신뢰되지 않은 프로그램 자체를 실행하지 않습니다.

### 구현과 문법

```rust
#[cfg(target_os="linux")]
fn run(path:&str,args:&[&str])->std::io::Result<(bool,Vec<u8>)>{
    let out=std::process::Command::new(path).args(args).output()?;
    Ok((out.status.success(),out.stdout))
}
```

### 실제 실행 예제

1. 프로세스 실제 출력

```rust
#[cfg(target_os="linux")]
{
    let(ok,out)=run("/usr/bin/printf",&["%s","PASS"]).unwrap();
    assert!(ok);assert_eq!(out,b"PASS");
}
```

2. 종료 실패 구분

```rust
#[cfg(target_os="linux")]
{
    assert!(!run("/usr/bin/false",&[]).unwrap().0);
    assert!(run("/nonexistent/rust-curriculum", &[]).is_err());
}
```

### 실무 적용과 범위

Linux에서 검증 도구의 종료 코드와 출력 결과를 함께 검사합니다.

