// 91-table-tests: 테이블 기반 경계 검사
mod topic_91_table_tests {
    fn percent(n:u16)->Option<u8>{if n<=100{Some(n as u8)}else{None}}

    // 예제 1: 경계 테이블
    #[test]
    fn example_1() {
        for(input,expected)in[(0,Some(0)),(1,Some(1)),(99,Some(99)),(100,Some(100)),(101,None),(u16::MAX,None)]{
            assert_eq!(percent(input),expected,"input={input}");
        }
    }

    // 예제 2: 독립 명세와 작은 전수 검사
    #[test]
    fn example_2() {
        for n in 0..=200{assert_eq!(percent(n).is_some(),n<=100);}
    }
}

// 92-reference-model: 독립 기준 모델과 차등 검사
mod topic_92_reference_model {
    fn popcount(mut x:u32)->u32{
        let mut n=0;while x!=0{x&=x-1;n+=1;}n
    }
    fn reference(x:u32)->u32{(0..32).filter(|i|x&(1_u32<<i)!=0).count() as u32}

    // 예제 1: 알려진 벡터
    #[test]
    fn example_1() {
        assert_eq!(popcount(0),0);assert_eq!(popcount(u32::MAX),32);
        assert_eq!(popcount(0x80000001),2);
    }

    // 예제 2: 16비트 전수 비교
    #[test]
    fn example_2() {
        for x in 0..=65535{assert_eq!(popcount(x),reference(x));}
    }
}

// 93-roundtrip: 왕복 속성 검사
mod topic_93_roundtrip {
    fn encode(x:i32)->[u8;4]{x.to_le_bytes()}
    fn decode(b:[u8;4])->i32{i32::from_le_bytes(b)}

    // 예제 1: 왕복과 범위
    #[test]
    fn example_1() {
        for x in [i32::MIN,-1,0,1,i32::MAX]{assert_eq!(decode(encode(x)),x);}
    }

    // 예제 2: 외부 기준으로 정한 벡터
    #[test]
    fn example_2() {
        assert_eq!(encode(0x12345678),[0x78,0x56,0x34,0x12]);
        assert_eq!(decode([0,0,0,0x80]),i32::MIN);
    }
}

// 94-mutation: 의도적 오류 주입과 회귀 테스트
mod topic_94_mutation {
    fn good(a:u8,b:u8,limit:u8)->bool{a.checked_add(b).is_some_and(|n|n<=limit)}
    fn mutant(a:u8,b:u8,limit:u8)->bool{a.wrapping_add(b)<=limit}

    // 예제 1: 정상 데이터에서는 동일
    #[test]
    fn example_1() {
        assert!(good(1,2,3));assert!(mutant(1,2,3));
        assert!(!good(1,3,3));assert!(!mutant(1,3,3));
    }

    // 예제 2: 결함을 검출하는 반례
    #[test]
    fn example_2() {
        assert!(!good(255,1,0));assert!(mutant(255,1,0));
    }
}

// 95-determinism: 재현 가능한 의사난수와 시드
mod topic_95_determinism {
    fn next(state:&mut u32)->u32{
        *state=state.wrapping_mul(1664525).wrapping_add(1013904223);*state
    }
    fn sequence(seed:u32,n:usize)->Vec<u32>{
        let mut state=seed;(0..n).map(|_|next(&mut state)).collect()
    }

    // 예제 1: 고정 벡터
    #[test]
    fn example_1() {
        assert_eq!(sequence(0,2),vec![1013904223,1196435762]);
    }

    // 예제 2: 시드 재현
    #[test]
    fn example_2() {
        assert_eq!(sequence(123,1000),sequence(123,1000));
        assert_ne!(sequence(123,10),sequence(124,10));
        assert!(sequence(0,0).is_empty());
    }
}

// 96-statistics: 평균·분산과 Welford 누산
mod topic_96_statistics {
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

    // 예제 1: 알려진 분산
    #[test]
    fn example_1() {
        let(m,v)=stats(&[1.0,2.0,3.0]).unwrap();
        assert!((m-2.0).abs()<1e-12);assert!((v-2.0/3.0).abs()<1e-12);
    }

    // 예제 2: 빈 입력과 비정상값
    #[test]
    fn example_2() {
        assert_eq!(stats(&[]),None);
        assert_eq!(stats(&[f64::NAN]),None);
        assert_eq!(stats(&[5.0]),Some((5.0,0.0)));
    }
}

// 97-percentiles: 백분위수 정의와 정렬
mod topic_97_percentiles {
    fn percentile(xs:&[u64],p:u8)->Option<u64>{
        if xs.is_empty()||p==0||p>100{return None;}
        let mut values=xs.to_vec();values.sort_unstable();
        let rank=(u128::from(p)*(values.len() as u128)).div_ceil(100);
        values.get(usize::try_from(rank-1).ok()?).copied()
    }

    // 예제 1: 정렬되지 않은 샘플
    #[test]
    fn example_1() {
        assert_eq!(percentile(&[8,2,4,1],50),Some(2));
        assert_eq!(percentile(&[8,2,4,1],95),Some(8));
    }

    // 예제 2: 정의의 경계
    #[test]
    fn example_2() {
        assert_eq!(percentile(&[7],100),Some(7));
        assert_eq!(percentile(&[],50),None);
        assert_eq!(percentile(&[7],0),None);
    }
}

// 98-allocation: 재사용 버퍼와 할당 비용
mod topic_98_allocation {
    fn refill(dst:&mut Vec<u8>,src:&[u8]){
        dst.clear();dst.extend_from_slice(src);
    }

    // 예제 1: 용량 재사용
    #[test]
    fn example_1() {
        let mut dst=Vec::with_capacity(16);let cap=dst.capacity();let ptr=dst.as_ptr();
        refill(&mut dst,&[1,2,3]);refill(&mut dst,&[7,8]);
        assert_eq!(dst,vec![7,8]);assert_eq!(dst.capacity(),cap);assert_eq!(dst.as_ptr(),ptr);
    }

    // 예제 2: 큰 입력과 빈 입력
    #[test]
    fn example_2() {
        let mut dst=Vec::new();
        refill(&mut dst,&[9;128]);assert_eq!(dst.len(),128);
        let cap=dst.capacity();refill(&mut dst,&[]);assert!(dst.is_empty());assert_eq!(dst.capacity(),cap);
    }
}

// 99-interior-mutability: Cell과 RefCell의 내부 가변성
mod topic_99_interior_mutability {
    use std::cell::{Cell,RefCell};
    struct Counter(Cell<u32>);
    impl Counter{
        fn record(&self){self.0.set(self.0.get().saturating_add(1));}
    }
    fn append(log:&RefCell<Vec<u8>>,value:u8)->bool{
        if let Ok(mut x)=log.try_borrow_mut(){x.push(value);true}else{false}
    }

    // 예제 1: 공유 참조에서 카운터 기록
    #[test]
    fn example_1() {
        let c=Counter(Cell::new(0));c.record();c.record();assert_eq!(c.0.get(),2);
    }

    // 예제 2: 동적 차용 충돌
    #[test]
    fn example_2() {
        let log=RefCell::new(vec![1]);let r=log.borrow();
        assert!(!append(&log,2));drop(r);
        assert!(append(&log,2));assert_eq!(*log.borrow(),vec![1,2]);
    }
}

// 100-macro: 선언적 매크로와 검증 진단
mod topic_100_macro {
    macro_rules! check_eq {
        ($actual:expr,$expected:expr) => {{
            let actual=$actual;
            let expected=$expected;
            assert_eq!(actual,expected,"validation mismatch");
        }};
    }

    // 예제 1: 다양한 표현식과 타입
    #[test]
    fn example_1() {
        check_eq!(1+2,3);check_eq!(String::from("ok"),String::from("ok"));
    }

    // 예제 2: 인자를 한 번만 평가
    #[test]
    fn example_2() {
        let mut calls=0;
        check_eq!({calls+=1;calls},1);
        assert_eq!(calls,1);
    }
}
