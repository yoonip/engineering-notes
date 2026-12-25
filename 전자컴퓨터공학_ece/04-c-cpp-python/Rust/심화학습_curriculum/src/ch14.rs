// 131-greedy: 그리디와 구간 스케줄링
mod topic_131_greedy {
    fn schedule(mut xs:Vec<(u32,u32)>)->Option<Vec<(u32,u32)>>{
        if xs.iter().any(|&(s,e)|s>=e){return None;}
        xs.sort_unstable_by_key(|&(s,e)|(e,s));
        let mut out=Vec::new();let mut last=0;
        for(s,e)in xs{if s>=last{out.push((s,e));last=e;}}
        Some(out)
    }

    // 예제 1: 겹치는 구간의 선택
    #[test]
    fn example_1() {
        assert_eq!(schedule(vec![(0,4),(1,2),(2,3),(3,5)]),Some(vec![(1,2),(2,3),(3,5)]));
    }

    // 예제 2: 잘못된 구간과 빈 입력
    #[test]
    fn example_2() {
        assert_eq!(schedule(vec![(5,5)]),None);assert_eq!(schedule(vec![]),Some(vec![]));
    }
}

// 132-backtracking: 백트래킹과 부분집합
mod topic_132_backtracking {
    fn subsets(xs:&[u8])->Option<Vec<Vec<u8>>>{
        if xs.len()>12{return None;}
        fn dfs(xs:&[u8],i:usize,current:&mut Vec<u8>,out:&mut Vec<Vec<u8>>){
            if i==xs.len(){out.push(current.clone());return;}
            dfs(xs,i+1,current,out);current.push(xs[i]);
            dfs(xs,i+1,current,out);current.pop();
        }
        let mut out=vec![];dfs(xs,0,&mut vec![],&mut out);Some(out)
    }

    // 예제 1: 부분집합 열거
    #[test]
    fn example_1() {
        let mut got=subsets(&[1,2]).unwrap();got.sort();
        assert_eq!(got,vec![vec![],vec![1],vec![1,2],vec![2]]);
    }

    // 예제 2: 빈 집합과 제한
    #[test]
    fn example_2() {
        assert_eq!(subsets(&[]),Some(vec![vec![]]));
        assert_eq!(subsets(&[0;13]),None);
    }
}

// 133-coin-dp: 최소 동전 수와 DP
mod topic_133_coin_dp {
    fn min_coins(coins:&[usize],amount:usize)->Option<usize>{
        if amount>10000||coins.contains(&0){return None;}
        let mut dp=vec![None;amount+1];dp[0]=Some(0_usize);
        for a in 1..=amount{
            dp[a]=coins.iter().filter(|&&c|c<=a).filter_map(|&c|dp[a-c].map(|n|n+1)).min();
        }
        dp[amount]
    }

    // 예제 1: 그리디가 실패하는 반례
    #[test]
    fn example_1() {
        assert_eq!(min_coins(&[1,3,4],6),Some(2));
        assert_eq!(min_coins(&[2,5],7),Some(2));
    }

    // 예제 2: 불가능과 경계
    #[test]
    fn example_2() {
        assert_eq!(min_coins(&[2],3),None);assert_eq!(min_coins(&[],0),Some(0));
        assert_eq!(min_coins(&[0,1],3),None);
    }
}

// 134-fenwick: Fenwick tree와 로그 시간 합
mod topic_134_fenwick {
    struct Fenwick(Vec<i128>);
    impl Fenwick{
        fn new(n:usize)->Option<Self>{if n>100000{None}else{Some(Self(vec![0;n+1]))}}
        fn add(&mut self,index:usize,delta:i32)->bool{
            if index==0||index>=self.0.len(){return false;}
            let mut i=index;while i<self.0.len(){self.0[i]+=i128::from(delta);i+=i&(!i+1);}true
        }
        fn sum(&self,index:usize)->Option<i128>{
            if index>=self.0.len(){return None;}
            let(mut i,mut s)=(index,0);while i!=0{s+=self.0[i];i&=i-1;}Some(s)
        }
    }

    // 예제 1: 갱신과 구간 합
    #[test]
    fn example_1() {
        let mut f=Fenwick::new(5).unwrap();assert!(f.add(1,2));assert!(f.add(3,7));assert!(f.add(3,-1));
        assert_eq!(f.sum(3),Some(8));assert_eq!(f.sum(2),Some(2));assert_eq!(f.sum(5),Some(8));
    }

    // 예제 2: 인덱스와 제한
    #[test]
    fn example_2() {
        let mut f=Fenwick::new(0).unwrap();assert_eq!(f.sum(0),Some(0));assert!(!f.add(0,1));assert_eq!(f.sum(1),None);
        assert!(Fenwick::new(100001).is_none());
    }
}

// 135-topk: Top-K와 제한 크기 힙
mod topic_135_topk {
    use std::{cmp::Reverse,collections::BinaryHeap};
    fn top(xs:&[i32],k:usize)->Vec<i32>{
        if k==0{return vec![];}
        let mut h=BinaryHeap::new();
        for &x in xs{
            if h.len()<k{h.push(Reverse(x));}
            else if h.peek().is_some_and(|v|x>v.0){h.pop();h.push(Reverse(x));}
        }
        let mut out:Vec<_>=h.into_iter().map(|v|v.0).collect();out.sort_unstable_by(|a,b|b.cmp(a));out
    }

    // 예제 1: 중복과 상위 값
    #[test]
    fn example_1() {
        assert_eq!(top(&[4,1,9,9,3],3),vec![9,9,4]);
    }

    // 예제 2: 크기 경계와 독립 모델
    #[test]
    fn example_2() {
        assert_eq!(top(&[],3),vec![]);assert_eq!(top(&[1],0),vec![]);
        let x=[5,-2,7,7,0];
        for k in 0..=7{let mut expected=x.to_vec();expected.sort_unstable_by(|a,b|b.cmp(a));expected.truncate(k);assert_eq!(top(&x,k),expected);}
    }
}

// 136-bitset: 비트셋과 커버리지
mod topic_136_bitset {
    #[derive(Default)]
    struct Bits(u64);
    impl Bits{
        fn mark(&mut self,i:u32)->bool{if i>=64{return false;}self.0|=1_u64<<i;true}
        fn has(&self,i:u32)->bool{i<64&&self.0&(1_u64<<i)!=0}
        fn count(&self)->u32{self.0.count_ones()}
    }

    // 예제 1: 경계 비트와 중복
    #[test]
    fn example_1() {
        let mut b=Bits::default();assert!(b.mark(0));assert!(b.mark(63));assert!(b.mark(0));
        assert!(b.has(63));assert_eq!(b.count(),2);
    }

    // 예제 2: 범위 밖
    #[test]
    fn example_2() {
        let mut b=Bits::default();assert!(!b.mark(64));assert!(!b.has(u32::MAX));assert_eq!(b.count(),0);
    }
}

// 137-binary-answer: 정답 공간 이진 탐색
mod topic_137_binary_answer {
    fn first_true(mut lo:u64,mut hi:u64,p:impl Fn(u64)->bool)->Option<u64>{
        if lo>hi||!p(hi){return None;}
        while lo<hi{let mid=lo+(hi-lo)/2;if p(mid){hi=mid;}else{lo=mid+1;}}
        Some(lo)
    }

    // 예제 1: 단조 경계
    #[test]
    fn example_1() {
        assert_eq!(first_true(0,100,|x|x>=37),Some(37));
        assert_eq!(first_true(0,u64::MAX,|x|x==u64::MAX),Some(u64::MAX));
    }

    // 예제 2: 해 없음과 이미 만족
    #[test]
    fn example_2() {
        assert_eq!(first_true(0,5,|x|x>5),None);assert_eq!(first_true(7,9,|_|true),Some(7));
        assert_eq!(first_true(9,7,|_|true),None);
    }
}

// 138-trie: Trie와 접두 검색
mod topic_138_trie {
    use std::collections::BTreeMap;
    #[derive(Default)]
    struct Trie{end:bool,next:BTreeMap<u8,Trie>}
    impl Trie{
        fn insert(&mut self,s:&str){let mut n=self;for b in s.bytes(){n=n.next.entry(b).or_default();}n.end=true;}
        fn node(&self,s:&str)->Option<&Self>{let mut n=self;for b in s.bytes(){n=n.next.get(&b)?;}Some(n)}
        fn contains(&self,s:&str)->bool{self.node(s).is_some_and(|n|n.end)}
        fn prefix(&self,s:&str)->bool{self.node(s).is_some()}
    }

    // 예제 1: 완전 일치와 접두 구분
    #[test]
    fn example_1() {
        let mut t=Trie::default();t.insert("read");t.insert("ready");
        assert!(t.contains("read"));assert!(t.prefix("rea"));assert!(!t.contains("rea"));
    }

    // 예제 2: 비ASCII 및 빈 문자열
    #[test]
    fn example_2() {
        let mut t=Trie::default();t.insert("한글");assert!(t.prefix("한"));assert!(!t.contains("한"));
        assert!(!t.contains(""));t.insert("");assert!(t.contains(""));
    }
}

// 139-monotonic-stack: 단조 스택과 다음 큰 값
mod topic_139_monotonic_stack {
    fn next_greater(xs:&[i32])->Vec<Option<usize>>{
        let mut out=vec![None;xs.len()];let mut stack:Vec<usize>=vec![];
        for(i,&x)in xs.iter().enumerate(){
            while stack.last().is_some_and(|&j|xs[j]<x){let j=stack.pop().unwrap();out[j]=Some(i);}
            stack.push(i);
        }
        out
    }

    // 예제 1: 증가 값과 동일 값
    #[test]
    fn example_1() {
        assert_eq!(next_greater(&[3,3,5,2,4]),vec![Some(2),Some(2),None,Some(4),None]);
    }

    // 예제 2: 독립 검색 비교
    #[test]
    fn example_2() {
        let x=[5,-1,0,7,7,2];
        let expected=(0..x.len()).map(|i|(i+1..x.len()).find(|&j|x[j]>x[i])).collect::<Vec<_>>();
        assert_eq!(next_greater(&x),expected);assert!(next_greater(&[]).is_empty());
    }
}

// 140-edit-distance: 편집 거리와 2행 DP
mod topic_140_edit_distance {
    fn distance(a:&[u8],b:&[u8])->usize{
        let mut prev:Vec<_>=(0..=b.len()).collect();let mut cur=vec![0;b.len()+1];
        for(i,&x)in a.iter().enumerate(){
            cur[0]=i+1;
            for(j,&y)in b.iter().enumerate(){cur[j+1]=(prev[j+1]+1).min(cur[j]+1).min(prev[j]+usize::from(x!=y));}
            std::mem::swap(&mut prev,&mut cur);
        }
        prev[b.len()]
    }

    // 예제 1: 알려진 편집 거리
    #[test]
    fn example_1() {
        assert_eq!(distance(b"kitten",b"sitting"),3);assert_eq!(distance(b"abc",b"abc"),0);
    }

    // 예제 2: 빈 문자열과 대칭성
    #[test]
    fn example_2() {
        assert_eq!(distance(b"",b"abc"),3);assert_eq!(distance(b"abc",b""),3);
        assert_eq!(distance(b"ab",b"ba"),distance(b"ba",b"ab"));
    }
}
