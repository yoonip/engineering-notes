// 71-read-exact: Read와 read_exact
mod topic_71_read_exact {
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

    // 예제 1: 한 바이트씩 읽는 장치 모형
    #[test]
    fn example_1() {
        let mut r=Chunk(&[1,2,3,4,5]);
        assert_eq!(header(&mut r).unwrap(),[1,2,3,4]);
        assert_eq!(r.0,&[5]);
    }

    // 예제 2: 중간 EOF
    #[test]
    fn example_2() {
        let mut r=Chunk(&[1,2]);
        assert_eq!(header(&mut r).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
    }
}

// 72-write-all: Write와 부분 쓰기
mod topic_72_write_all {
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

    // 예제 1: 부분 쓰기 처리
    #[test]
    fn example_1() {
        let mut s=Sink::default();emit(&mut s,b"abcdef").unwrap();
        assert_eq!(s.0,b"abcdef");
    }

    // 예제 2: 빈 전송
    #[test]
    fn example_2() {
        let mut s=Sink::default();emit(&mut s,b"").unwrap();assert!(s.0.is_empty());
    }
}

// 73-bufread: BufRead와 줄 단위 파싱
mod topic_73_bufread {
    use std::io::{self,BufRead};
    fn values(r:impl BufRead)->io::Result<Vec<u32>>{
        r.lines().map(|line|{
            line?.trim().parse().map_err(|_|io::Error::new(io::ErrorKind::InvalidData,"not a number"))
        }).collect()
    }

    // 예제 1: CRLF와 LF
    #[test]
    fn example_1() {
        assert_eq!(values(&b"10\r\n20\n"[..]).unwrap(),vec![10,20]);
        assert!(values(&b""[..]).unwrap().is_empty());
    }

    // 예제 2: 형식·UTF-8 실패
    #[test]
    fn example_2() {
        assert_eq!(values(&b"1\nabc"[..]).unwrap_err().kind(),io::ErrorKind::InvalidData);
        assert_eq!(values(&[0xff][..]).unwrap_err().kind(),io::ErrorKind::InvalidData);
    }
}

// 74-filesystem: 파일 생성과 닫기
mod topic_74_filesystem {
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

    // 예제 1: 기록 후 읽기
    #[test]
    fn example_1() {
        with_temp(|p|{create_log(p,b"PASS\n").unwrap();assert_eq!(fs::read(p).unwrap(),b"PASS\n");});
    }

    // 예제 2: 기존 증거 보호
    #[test]
    fn example_2() {
        with_temp(|p|{create_log(p,b"first").unwrap();
        assert_eq!(create_log(p,b"second").unwrap_err().kind(),io::ErrorKind::AlreadyExists);
        assert_eq!(fs::read(p).unwrap(),b"first");});
    }
}

// 75-path: Path와 경로 구성
mod topic_75_path {
    use std::path::{Component,Path,PathBuf};
    fn safe_name(base:&Path,name:&Path)->Option<PathBuf>{
        let mut c=name.components();
        match(c.next(),c.next()){
            (Some(Component::Normal(n)),None)=>Some(base.join(n)),
            _=>None,
        }
    }

    // 예제 1: 단일 파일 이름
    #[test]
    fn example_1() {
        assert_eq!(safe_name(Path::new("logs"),Path::new("run.txt")),Some(PathBuf::from("logs/run.txt")));
    }

    // 예제 2: 상위 이동과 다중 경로
    #[test]
    fn example_2() {
        assert_eq!(safe_name(Path::new("logs"),Path::new("../run")),None);
        assert_eq!(safe_name(Path::new("logs"),Path::new("a/b")),None);
        assert_eq!(safe_name(Path::new("logs"),Path::new("")),None);
    }
}

// 76-tcp: TCP 스트림과 프레이밍
mod topic_76_tcp {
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

    // 예제 1: 실제 로컬 소켓 프레임
    #[test]
    fn example_1() {
        assert_eq!(loopback(),b"abc");
    }

    // 예제 2: 잘린 프레임·길이 초과
    #[test]
    fn example_2() {
        assert_eq!(read_frame(&mut &b"\x00\x03ab"[..],8).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
        assert_eq!(read_frame(&mut &b"\x00\x09"[..],8).unwrap_err().kind(),io::ErrorKind::InvalidData);
    }
}

// 77-udp: UDP 데이터그램과 길이
mod topic_77_udp {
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

    // 예제 1: 루프백 데이터그램 구분
    #[test]
    fn example_1() {
        assert_eq!(two(),vec![b"abc".to_vec(),b"x".to_vec()]);
    }

    // 예제 2: 응용 길이 검사
    #[test]
    fn example_2() {
        assert!(valid(&[2,9,8]));
        assert!(valid(&[0]));
        assert!(!valid(&[3,9,8]));
        assert!(!valid(&[]));
    }
}

// 78-cli: CLI 인자 파싱과 종료 코드
mod topic_78_cli {
    fn parse(args:&[&str])->Result<u32,&'static str>{
        match args {
            ["--count",n]=>{let n:u32=n.parse().map_err(|_|"invalid number")?;
                if (1..=100000).contains(&n){Ok(n)}else{Err("out of range")}},
            _=>Err("usage: --count N"),
        }
    }

    // 예제 1: 정상 설정
    #[test]
    fn example_1() {
        assert_eq!(parse(&["--count","10"]),Ok(10));
        assert_eq!(parse(&["--count","100000"]),Ok(100000));
    }

    // 예제 2: 잘못된 옵션과 범위
    #[test]
    fn example_2() {
        assert_eq!(parse(&[]),Err("usage: --count N"));
        assert_eq!(parse(&["--count","x"]),Err("invalid number"));
        assert_eq!(parse(&["--count","0"]),Err("out of range"));
    }
}

// 79-time: Duration과 Instant
mod topic_79_time {
    use std::time::{Duration,Instant};
    fn remaining(budget:Duration,elapsed:Duration)->Duration{budget.saturating_sub(elapsed)}
    fn expired(budget:Duration,elapsed:Duration)->bool{elapsed>=budget}
    fn elapsed_since(start:Instant)->Duration{start.elapsed()}

    // 예제 1: 시간 예산
    #[test]
    fn example_1() {
        let budget=Duration::from_millis(10);
        assert_eq!(remaining(budget,Duration::from_millis(3)),Duration::from_millis(7));
        assert_eq!(remaining(budget,Duration::from_millis(11)),Duration::ZERO);
    }

    // 예제 2: 경계와 단조 시계
    #[test]
    fn example_2() {
        let b=Duration::from_millis(2);
        assert!(expired(b,b));assert!(!expired(b,Duration::ZERO));
        let s=Instant::now();let a=elapsed_since(s);let b=elapsed_since(s);assert!(b>=a);
    }
}

// 80-process: 자식 프로세스와 종료 상태
mod topic_80_process {
    #[cfg(target_os="linux")]
    fn run(path:&str,args:&[&str])->std::io::Result<(bool,Vec<u8>)>{
        let out=std::process::Command::new(path).args(args).output()?;
        Ok((out.status.success(),out.stdout))
    }

    // 예제 1: 프로세스 실제 출력
    #[test]
    fn example_1() {
        #[cfg(target_os="linux")]
        {
            let(ok,out)=run("/usr/bin/printf",&["%s","PASS"]).unwrap();
            assert!(ok);assert_eq!(out,b"PASS");
        }
    }

    // 예제 2: 종료 실패 구분
    #[test]
    fn example_2() {
        #[cfg(target_os="linux")]
        {
            assert!(!run("/usr/bin/false",&[]).unwrap().0);
            assert!(run("/nonexistent/rust-curriculum", &[]).is_err());
        }
    }
}
