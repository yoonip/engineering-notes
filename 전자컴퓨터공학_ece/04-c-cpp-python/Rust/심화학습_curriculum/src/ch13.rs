// 121-trait-default: 트레이트 기본 메서드와 구현
mod topic_121_trait_default {
    trait Status {
        fn raw(&self) -> u32;
        fn ready(&self) -> bool { self.raw() & 1 != 0 }
        fn fault(&self) -> bool { self.raw() & 2 != 0 }
    }
    struct Snapshot(u32);
    impl Status for Snapshot { fn raw(&self) -> u32 { self.0 } }
    struct Inverted(u32);
    impl Status for Inverted { fn raw(&self) -> u32 { !self.0 & 3 } }

    // 예제 1: 일반 레지스터 모델
    #[test]
    fn example_1() {
        let s=Snapshot(1);assert!(s.ready());assert!(!s.fault());
        let s=Snapshot(3);assert!(s.ready());assert!(s.fault());
    }

    // 예제 2: 다른 극성의 구현
    #[test]
    fn example_2() {
        let s=Inverted(0b10);assert!(s.ready());assert!(!s.fault());
        assert!(!Inverted(0b11).ready());
    }
}

// 122-const-fn: const fn과 컴파일 시점 계산
mod topic_122_const_fn {
    const fn low_mask(width:u32)->Option<u32>{
        if width==0||width>32{None}else{Some(u32::MAX>>(32-width))}
    }
    const MASK:Option<u32>=low_mask(8);
    const FULL:Option<u32>=low_mask(32);

    // 예제 1: 컴파일 시점 상수
    #[test]
    fn example_1() {
        assert_eq!(MASK,Some(255));assert_eq!(FULL,Some(u32::MAX));
    }

    // 예제 2: 실행 시점 경계
    #[test]
    fn example_2() {
        for(width,expected)in[(0,None),(1,Some(1)),(33,None)]{
            assert_eq!(low_mask(width),expected);
        }
    }
}

// 123-mem-operations: mem::take·replace·swap
mod topic_123_mem_operations {
    fn drain(log:&mut Vec<String>)->Vec<String>{std::mem::take(log)}
    fn swap_words(a:&mut u32,b:&mut u32){std::mem::swap(a,b)}
    fn replace_label(label:&mut String,next:String)->String{std::mem::replace(label,next)}

    // 예제 1: 완료된 로그 인수
    #[test]
    fn example_1() {
        let mut q=vec![String::from("PASS")];
        assert_eq!(drain(&mut q),vec!["PASS"]);assert!(q.is_empty());
        assert!(drain(&mut q).is_empty());
    }

    // 예제 2: 교환과 교체
    #[test]
    fn example_2() {
        let(mut a,mut b)=(1,2);swap_words(&mut a,&mut b);assert_eq!((a,b),(2,1));
        let mut s=String::from("old");assert_eq!(replace_label(&mut s,String::from("new")),"old");assert_eq!(s,"new");
    }
}

// 124-deref: Deref와 안전한 읽기 전용 뷰
mod topic_124_deref {
    use std::ops::Deref;
    struct Captured(Vec<u8>);
    impl Deref for Captured {
        type Target=[u8];
        fn deref(&self)->&Self::Target{&self.0}
    }
    fn total(data:&[u8])->u128{data.iter().map(|&x|u128::from(x)).sum()}

    // 예제 1: Deref coercion
    #[test]
    fn example_1() {
        let c=Captured(vec![1,2,3]);assert_eq!(total(&c),6);assert_eq!(c.len(),3);
    }

    // 예제 2: 슬라이스 API 접근
    #[test]
    fn example_2() {
        let c=Captured(vec![7,8]);assert_eq!(c.get(1),Some(&8));assert_eq!(c.get(2),None);
    }
}

// 125-try-reserve: try_reserve와 용량 오류
mod topic_125_try_reserve {
    use std::collections::TryReserveError;
    fn reserve(data:&mut Vec<u8>,additional:usize)->Result<(),TryReserveError>{
        data.try_reserve(additional)
    }

    // 예제 1: 작은 예약 성공
    #[test]
    fn example_1() {
        let mut b=vec![1,2];reserve(&mut b,16).unwrap();
        assert_eq!(b,vec![1,2]);assert!(b.capacity()>=18);
    }

    // 예제 2: 실제 대용량 할당 없이 실패 검증
    #[test]
    fn example_2() {
        let mut b=vec![1];assert!(reserve(&mut b,usize::MAX).is_err());
        assert_eq!(b,vec![1]);
    }
}

// 126-error-box: Box<dyn Error>와 여러 오류의 통합
mod topic_126_error_box {
    use std::{error::Error,io};
    fn load_rate(input:&str)->Result<u32,Box<dyn Error>>{
        let n:u32=input.parse()?;
        if n==0{return Err(io::Error::new(io::ErrorKind::InvalidInput,"zero rate").into());}
        Ok(n)
    }

    // 예제 1: 정상 계산
    #[test]
    fn example_1() {
        assert_eq!(load_rate("12").unwrap(),12);
    }

    // 예제 2: 서로 다른 오류의 종류
    #[test]
    fn example_2() {
        let e=load_rate("bad").unwrap_err();assert!(e.downcast_ref::<std::num::ParseIntError>().is_some());
        let e=load_rate("0").unwrap_err();assert_eq!(e.downcast_ref::<io::Error>().unwrap().kind(),io::ErrorKind::InvalidInput);
    }
}

// 127-formatting: Display·FromStr와 명시적 텍스트 형식
mod topic_127_formatting {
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

    // 예제 1: 표준 표현 및 왕복
    #[test]
    fn example_1() {
        let id=RunId{board:2,sequence:99};assert_eq!(id.to_string(),"2:99");
        assert_eq!(id.to_string().parse::<RunId>(),Ok(id));
    }

    // 예제 2: 잘못된 ID
    #[test]
    fn example_2() {
        assert_eq!("7".parse::<RunId>(),Err("missing separator"));
        assert_eq!("256:1".parse::<RunId>(),Err("board"));
        assert_eq!("1:65536".parse::<RunId>(),Err("sequence"));
    }
}

// 128-seek-cursor: Seek와 랜덤 접근 I/O
mod topic_128_seek_cursor {
    use std::io::{self,Read,Seek,SeekFrom,Cursor};
    fn read_at(r:&mut(impl Read+Seek),offset:u64)->io::Result<u16>{
        r.seek(SeekFrom::Start(offset))?;
        let mut b=[0;2];r.read_exact(&mut b)?;Ok(u16::from_le_bytes(b))
    }

    // 예제 1: 지정 위치에서 읽기
    #[test]
    fn example_1() {
        let mut r=Cursor::new([0,0,0x34,0x12]);
        assert_eq!(read_at(&mut r,2).unwrap(),0x1234);assert_eq!(r.position(),4);
    }

    // 예제 2: 파일 끝과 중간 실패
    #[test]
    fn example_2() {
        let mut r=Cursor::new([7,8]);
        assert_eq!(read_at(&mut r,2).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
        assert_eq!(read_at(&mut r,1).unwrap_err().kind(),io::ErrorKind::UnexpectedEof);
    }
}

// 129-integration: 라이브러리와 통합 테스트
mod topic_129_integration {
    use crate::public_api::{compare, Verdict};
    fn pass(a:&[u8],b:&[u8])->bool{compare(a,b)==Verdict::Pass}

    // 예제 1: 공개 API 성공
    #[test]
    fn example_1() {
        assert!(pass(&[1,2],&[1,2]));assert!(pass(&[],&[]));
    }

    // 예제 2: 두 오류 구분
    #[test]
    fn example_2() {
        assert_eq!(compare(&[1],&[1,2]),Verdict::LengthMismatch);
        assert_eq!(compare(&[1,2],&[1,9]),Verdict::Mismatch{index:1});
    }
}

// 130-benchmark: black_box와 벤치마크의 전제
mod topic_130_benchmark {
    use std::{hint::black_box,time::{Duration,Instant}};
    fn run(xs:&[u32],iterations:u32)->(u64,Duration){
        let start=Instant::now();let mut total=0_u64;
        for _ in 0..iterations{
            let s=black_box(xs).iter().fold(0_u64,|a,&x|a.wrapping_add(u64::from(x)));
            total=total.wrapping_add(black_box(s));
        }
        (total,start.elapsed())
    }

    // 예제 1: 계산이 실제로 수행됨
    #[test]
    fn example_1() {
        let(result,_)=run(&[1,2,3],10);assert_eq!(result,60);
    }

    // 예제 2: 빈 반복과 입력
    #[test]
    fn example_2() {
        assert_eq!(run(&[1],0).0,0);assert_eq!(run(&[],3).0,0);
    }
}
