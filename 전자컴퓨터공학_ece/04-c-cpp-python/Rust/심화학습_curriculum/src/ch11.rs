// 101-modules: 모듈과 공개 범위
mod topic_101_modules {
    mod device {
        fn mask() -> u32 { 0x0f }
        pub(super) fn field(word: u32) -> u32 { word & mask() }
        pub(crate) fn valid(word: u32) -> bool { word & !mask() == 0 }
    }

    // 예제 1: 부모 모듈에서 공개 메서드 사용
    #[test]
    fn example_1() {
        assert_eq!(device::field(0xab),0x0b);
        assert_eq!(device::field(0),0);
    }

    // 예제 2: crate 수준 검증 API
    #[test]
    fn example_2() {
        assert!(device::valid(0x0f));assert!(!device::valid(0x10));
    }
}

// 102-derive: derive와 구조체 비교
mod topic_102_derive {
    #[derive(Debug,Clone,PartialEq,Eq)]
    struct Sample { channel:u8, millivolts:u16 }
    fn copy(s:&Sample)->Sample { s.clone() }

    // 예제 1: 비교와 복제
    #[test]
    fn example_1() {
        let a=Sample{channel:1,millivolts:3300};
        assert_eq!(copy(&a),a);
        assert_ne!(a,Sample{channel:2,millivolts:3300});
    }

    // 예제 2: Debug 진단
    #[test]
    fn example_2() {
        let s=Sample{channel:2,millivolts:1200};
        let message=format!("{s:?}");
        assert!(message.contains("channel: 2"));assert!(message.contains("millivolts: 1200"));
    }
}

// 103-error-trait: Error와 Display, 오류 원인 연결
mod topic_103_error_trait {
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

    // 예제 1: 정상 설정 및 범위 오류
    #[test]
    fn example_1() {
        assert_eq!(rate("100").unwrap(),100);
        let e=rate("0").unwrap_err();assert!(matches!(e,ConfigError::Range));
        assert!(e.source().is_none());
    }

    // 예제 2: 하위 오류 보존
    #[test]
    fn example_2() {
        let e=rate("abc").unwrap_err();
        assert!(e.source().is_some());assert!(e.to_string().contains("invalid rate"));
    }
}

// 104-custom-conversion: From·TryFrom을 이용한 검증 타입
mod topic_104_custom_conversion {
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

    // 예제 1: 유효 타입으로 변환
    #[test]
    fn example_1() {
        let c=Channel::try_from(15).unwrap();assert_eq!(u8::from(c),15);
    }

    // 예제 2: 입력 거절
    #[test]
    fn example_2() {
        assert_eq!(Channel::try_from(16),Err("channel >= 16"));
        assert_eq!(Channel::try_from(255),Err("channel >= 16"));
    }
}

// 105-asref-into: AsRef와 Into의 API 설계
mod topic_105_asref_into {
    fn tag_len(s:impl AsRef<str>)->usize{s.as_ref().len()}
    fn owned(s:impl Into<String>)->String{s.into()}

    // 예제 1: 빌리는 변환
    #[test]
    fn example_1() {
        let s=String::from("test");assert_eq!(tag_len(&s),4);
        assert_eq!(tag_len("abc"),3);assert_eq!(s,"test");
    }

    // 예제 2: 소유값 변환
    #[test]
    fn example_2() {
        let a=owned("DMA");let b=owned(String::from("OK"));
        assert_eq!((a.as_str(),b.as_str()),("DMA","OK"));
    }
}

// 106-box: Box와 재귀 타입
mod topic_106_box {
    enum Expr { Number(i32), Add(Box<Expr>,Box<Expr>) }
    impl Expr{
        fn eval(&self)->Option<i32>{
            match self{Self::Number(n)=>Some(*n),Self::Add(a,b)=>a.eval()?.checked_add(b.eval()?)}
        }
    }
    fn add(a:Expr,b:Expr)->Expr{Expr::Add(Box::new(a),Box::new(b))}

    // 예제 1: 재귀 식
    #[test]
    fn example_1() {
        assert_eq!(add(Expr::Number(2),add(Expr::Number(3),Expr::Number(4))).eval(),Some(9));
    }

    // 예제 2: 연산 실패
    #[test]
    fn example_2() {
        assert_eq!(add(Expr::Number(i32::MAX),Expr::Number(1)).eval(),None);
    }
}

// 107-rc-weak: Rc와 Weak, 참조 순환
mod topic_107_rc_weak {
    use std::rc::{Rc,Weak};
    fn observe(v:&Weak<u8>)->Option<u8>{v.upgrade().map(|x|*x)}
    fn weak_of(v:&Rc<u8>)->Weak<u8>{Rc::downgrade(v)}

    // 예제 1: 소유 객체 생존
    #[test]
    fn example_1() {
        let r=Rc::new(7);let w=weak_of(&r);
        assert_eq!(observe(&w),Some(7));assert_eq!(Rc::strong_count(&r),1);
    }

    // 예제 2: 소유 객체 소멸
    #[test]
    fn example_2() {
        let w={let r=Rc::new(42);weak_of(&r)};
        assert_eq!(observe(&w),None);
    }
}

// 108-closure-traits: Fn·FnMut·FnOnce 클로저
mod topic_108_closure_traits {
    fn twice(mut f:impl FnMut()->u32)->(u32,u32){(f(),f())}
    fn once(f:impl FnOnce()->String)->String{f()}
    fn test(f:impl Fn(u32)->bool)->bool{f(2)&&f(4)}

    // 예제 1: 가변 상태 캡처
    #[test]
    fn example_1() {
        let mut n=0;
        assert_eq!(twice(||{n+=1;n}),(1,2));assert_eq!(n,2);
    }

    // 예제 2: 값을 소비하는 클로저
    #[test]
    fn example_2() {
        let s=String::from("owned");
        assert_eq!(once(move ||s),"owned");
    }

    // 예제 3: 공유 조회 클로저
    #[test]
    fn example_3() {
        let limit=5;assert!(test(|x|x<limit));assert!(!test(|x|x<3));
    }
}

// 109-ord-hash: Ord·Eq·Hash와 정렬 계약
mod topic_109_ord_hash {
    use std::collections::{BTreeSet,HashSet};
    #[derive(Debug,Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Hash)]
    struct Id { channel:u8, sequence:u16 }
    fn distinct(xs:&[Id])->usize{xs.iter().copied().collect::<HashSet<_>>().len()}
    fn sorted(xs:&[Id])->Vec<Id>{xs.iter().copied().collect::<BTreeSet<_>>().into_iter().collect()}

    // 예제 1: 동일 ID 중복 제거
    #[test]
    fn example_1() {
        let x=Id{channel:1,sequence:1};
        let y=Id{channel:1,sequence:2};assert_eq!(distinct(&[x,y,x]),2);
    }

    // 예제 2: 복합 키의 순서
    #[test]
    fn example_2() {
        let a=Id{channel:1,sequence:99};let b=Id{channel:2,sequence:0};
        assert_eq!(sorted(&[b,a,b]),vec![a,b]);
    }
}

// 110-iterator-adaptors: zip·enumerate·as_chunks의 길이 계약
mod topic_110_iterator_adaptors {
    fn mismatch(a:&[u8],b:&[u8])->Option<Vec<usize>>{
        if a.len()!=b.len(){return None;}
        Some(a.iter().zip(b).enumerate().filter_map(|(i,(x,y))|(x!=y).then_some(i)).collect())
    }
    fn words(data:&[u8])->Option<Vec<u16>>{
        let (words, remainder) = data.as_chunks::<2>();
        if !remainder.is_empty(){return None;}
        Some(words.iter().copied().map(u16::from_le_bytes).collect())
    }

    // 예제 1: 비교 위치와 길이 불일치
    #[test]
    fn example_1() {
        assert_eq!(mismatch(&[1,2,3],&[1,0,3]),Some(vec![1]));
        assert_eq!(mismatch(&[1],&[1,2]),None);
    }

    // 예제 2: 고정 폭과 남는 바이트
    #[test]
    fn example_2() {
        assert_eq!(words(&[0x34,0x12,0,1]),Some(vec![0x1234,256]));
        assert_eq!(words(&[1]),None);
    }
}
