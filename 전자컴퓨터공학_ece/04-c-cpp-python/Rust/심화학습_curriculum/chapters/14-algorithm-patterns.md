# 알고리즘 심화·탐색·최적화 패턴

[전체 학습 목록](../README.md) · [실행 소스](../src/ch14.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 131. 그리디와 구간 스케줄링

겹치지 않는 반열린 구간을 최대한 선택하는 문제에서 종료 시각이 빠른 구간을 먼저 고르는 교환 논증이 성립합니다. 시작이 끝보다 작아야 합니다.

### 구현과 문법

```rust
fn schedule(mut xs:Vec<(u32,u32)>)->Option<Vec<(u32,u32)>>{
    if xs.iter().any(|&(s,e)|s>=e){return None;}
    xs.sort_unstable_by_key(|&(s,e)|(e,s));
    let mut out=Vec::new();let mut last=0;
    for(s,e)in xs{if s>=last{out.push((s,e));last=e;}}
    Some(out)
}
```

### 실제 실행 예제

1. 겹치는 구간의 선택

```rust
assert_eq!(schedule(vec![(0,4),(1,2),(2,3),(3,5)]),Some(vec![(1,2),(2,3),(3,5)]));
```

2. 잘못된 구간과 빈 입력

```rust
assert_eq!(schedule(vec![(5,5)]),None);assert_eq!(schedule(vec![]),Some(vec![]));
```

### 실무 적용과 범위

한 장비의 시험 시간 창을 배치하는 교육용 모형입니다. 실제 비용·우선순위가 있으면 별도 알고리즘이 필요합니다.

## 132. 백트래킹과 부분집합

선택·미선택 분기에서 현재 부분집합을 만들고 재귀 호출 뒤 상태를 복구합니다. 원소 n개에 대해 2^n개가 생성되므로 입력 크기를 제한합니다.

### 구현과 문법

```rust
fn subsets(xs:&[u8])->Option<Vec<Vec<u8>>>{
    if xs.len()>12{return None;}
    fn dfs(xs:&[u8],i:usize,current:&mut Vec<u8>,out:&mut Vec<Vec<u8>>){
        if i==xs.len(){out.push(current.clone());return;}
        dfs(xs,i+1,current,out);current.push(xs[i]);
        dfs(xs,i+1,current,out);current.pop();
    }
    let mut out=vec![];dfs(xs,0,&mut vec![],&mut out);Some(out)
}
```

### 실제 실행 예제

1. 부분집합 열거

```rust
let mut got=subsets(&[1,2]).unwrap();got.sort();
assert_eq!(got,vec![vec![],vec![1],vec![1,2],vec![2]]);
```

2. 빈 집합과 제한

```rust
assert_eq!(subsets(&[]),Some(vec![vec![]]));
assert_eq!(subsets(&[0;13]),None);
```

### 실무 적용과 범위

작은 기능 플래그 조합의 완전 탐색 및 조합 테스트의 기준 모델입니다.

## 133. 최소 동전 수와 DP

금액 a에 대한 최소 동전 수는 유효한 동전 c만큼 이전 상태에서 하나를 더해 구합니다. 0 가치 동전은 거절하고 계산 범위에 상한을 둡니다.

### 구현과 문법

```rust
fn min_coins(coins:&[usize],amount:usize)->Option<usize>{
    if amount>10000||coins.contains(&0){return None;}
    let mut dp=vec![None;amount+1];dp[0]=Some(0_usize);
    for a in 1..=amount{
        dp[a]=coins.iter().filter(|&&c|c<=a).filter_map(|&c|dp[a-c].map(|n|n+1)).min();
    }
    dp[amount]
}
```

### 실제 실행 예제

1. 그리디가 실패하는 반례

```rust
assert_eq!(min_coins(&[1,3,4],6),Some(2));
assert_eq!(min_coins(&[2,5],7),Some(2));
```

2. 불가능과 경계

```rust
assert_eq!(min_coins(&[2],3),None);assert_eq!(min_coins(&[],0),Some(0));
assert_eq!(min_coins(&[0,1],3),None);
```

### 실무 적용과 범위

제한된 단위 크기로 목표 용량을 구성하는 조합 최적화의 축소 예제입니다.

## 134. Fenwick tree와 로그 시간 합

Fenwick tree는 1 기반 인덱스의 하위 비트 크기만큼 구간을 보관합니다. 점 갱신과 접두 합을 O(log n)으로 처리합니다. 이 구현은 작은 교육용 정수 누산을 사용합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 갱신과 구간 합

```rust
let mut f=Fenwick::new(5).unwrap();assert!(f.add(1,2));assert!(f.add(3,7));assert!(f.add(3,-1));
assert_eq!(f.sum(3),Some(8));assert_eq!(f.sum(2),Some(2));assert_eq!(f.sum(5),Some(8));
```

2. 인덱스와 제한

```rust
let mut f=Fenwick::new(0).unwrap();assert_eq!(f.sum(0),Some(0));assert!(!f.add(0,1));assert_eq!(f.sum(1),None);
assert!(Fenwick::new(100001).is_none());
```

### 실무 적용과 범위

시험 ID별 횟수를 갱신하고 일정 구간 누적 횟수를 조회하는 모델입니다.

## 135. Top-K와 제한 크기 힙

가장 큰 k개를 유지하는 최소 힙은 후보가 현재 최소값보다 클 때 교체합니다. 전체 정렬보다 저장 공간이 k에 비례합니다. 반환 순서는 명시적으로 내림차순으로 정렬합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 중복과 상위 값

```rust
assert_eq!(top(&[4,1,9,9,3],3),vec![9,9,4]);
```

2. 크기 경계와 독립 모델

```rust
assert_eq!(top(&[],3),vec![]);assert_eq!(top(&[1],0),vec![]);
let x=[5,-2,7,7,0];
for k in 0..=7{let mut expected=x.to_vec();expected.sort_unstable_by(|a,b|b.cmp(a));expected.truncate(k);assert_eq!(top(&x,k),expected);}
```

### 실무 적용과 범위

수백만 건의 지연 샘플 중 가장 큰 몇 개를 찾는 모델입니다.

## 136. 비트셋과 커버리지

고정 u64 비트셋은 0..63의 유한한 시험 ID를 한 워드로 나타냅니다. 범위 검사 후 시프트하고 set·contains·count를 분리합니다.

### 구현과 문법

```rust
#[derive(Default)]
struct Bits(u64);
impl Bits{
    fn mark(&mut self,i:u32)->bool{if i>=64{return false;}self.0|=1_u64<<i;true}
    fn has(&self,i:u32)->bool{i<64&&self.0&(1_u64<<i)!=0}
    fn count(&self)->u32{self.0.count_ones()}
}
```

### 실제 실행 예제

1. 경계 비트와 중복

```rust
let mut b=Bits::default();assert!(b.mark(0));assert!(b.mark(63));assert!(b.mark(0));
assert!(b.has(63));assert_eq!(b.count(),2);
```

2. 범위 밖

```rust
let mut b=Bits::default();assert!(!b.mark(64));assert!(!b.has(u32::MAX));assert_eq!(b.count(),0);
```

### 실무 적용과 범위

작은 요구사항 또는 기능 플래그 집합의 커버리지 모델입니다. 전체 커버리지의 의미는 검증 계획에 따릅니다.

## 137. 정답 공간 이진 탐색

단조 술어가 false에서 true로 바뀌는 첫 위치를 찾습니다. 범위를 닫힌 상한으로 두고 checked 없이도 안전한 중간값 계산을 사용합니다.

### 구현과 문법

```rust
fn first_true(mut lo:u64,mut hi:u64,p:impl Fn(u64)->bool)->Option<u64>{
    if lo>hi||!p(hi){return None;}
    while lo<hi{let mid=lo+(hi-lo)/2;if p(mid){hi=mid;}else{lo=mid+1;}}
    Some(lo)
}
```

### 실제 실행 예제

1. 단조 경계

```rust
assert_eq!(first_true(0,100,|x|x>=37),Some(37));
assert_eq!(first_true(0,u64::MAX,|x|x==u64::MAX),Some(u64::MAX));
```

2. 해 없음과 이미 만족

```rust
assert_eq!(first_true(0,5,|x|x>5),None);assert_eq!(first_true(7,9,|_|true),Some(7));
assert_eq!(first_true(9,7,|_|true),None);
```

### 실무 적용과 범위

처리량 목표를 만족하는 최소 예산을 찾는 모형입니다. 실제 장치의 비단조 측정에는 그대로 적용할 수 없습니다.

## 138. Trie와 접두 검색

각 바이트 간선을 트리로 표현하고 단어 끝을 별도 표시합니다. 여기서는 UTF-8의 바이트 접두사를 다루며 사용자 인식 문자 단위 검색을 보장하지 않습니다.

### 구현과 문법

```rust
use std::collections::BTreeMap;
#[derive(Default)]
struct Trie{end:bool,next:BTreeMap<u8,Trie>}
impl Trie{
    fn insert(&mut self,s:&str){let mut n=self;for b in s.bytes(){n=n.next.entry(b).or_default();}n.end=true;}
    fn node(&self,s:&str)->Option<&Self>{let mut n=self;for b in s.bytes(){n=n.next.get(&b)?;}Some(n)}
    fn contains(&self,s:&str)->bool{self.node(s).is_some_and(|n|n.end)}
    fn prefix(&self,s:&str)->bool{self.node(s).is_some()}
}
```

### 실제 실행 예제

1. 완전 일치와 접두 구분

```rust
let mut t=Trie::default();t.insert("read");t.insert("ready");
assert!(t.contains("read"));assert!(t.prefix("rea"));assert!(!t.contains("rea"));
```

2. 비ASCII 및 빈 문자열

```rust
let mut t=Trie::default();t.insert("한글");assert!(t.prefix("한"));assert!(!t.contains("한"));
assert!(!t.contains(""));t.insert("");assert!(t.contains(""));
```

### 실무 적용과 범위

명령어 또는 로그 태그의 접두 조회를 빠르게 수행하는 모델입니다.

## 139. 단조 스택과 다음 큰 값

아직 더 큰 값을 만나지 못한 인덱스를 스택에 보관합니다. 새 값이 스택 꼭대기보다 클 때 결과를 기록합니다. 각 인덱스가 최대 한 번 push/pop되므로 O(n)입니다.

### 구현과 문법

```rust
fn next_greater(xs:&[i32])->Vec<Option<usize>>{
    let mut out=vec![None;xs.len()];let mut stack:Vec<usize>=vec![];
    for(i,&x)in xs.iter().enumerate(){
        while stack.last().is_some_and(|&j|xs[j]<x){let j=stack.pop().unwrap();out[j]=Some(i);}
        stack.push(i);
    }
    out
}
```

### 실제 실행 예제

1. 증가 값과 동일 값

```rust
assert_eq!(next_greater(&[3,3,5,2,4]),vec![Some(2),Some(2),None,Some(4),None]);
```

2. 독립 검색 비교

```rust
let x=[5,-1,0,7,7,2];
let expected=(0..x.len()).map(|i|(i+1..x.len()).find(|&j|x[j]>x[i])).collect::<Vec<_>>();
assert_eq!(next_greater(&x),expected);assert!(next_greater(&[]).is_empty());
```

### 실무 적용과 범위

측정값이 처음으로 이전 수준을 초과하는 위치를 분석하는 순수 데이터 모델입니다.

## 140. 편집 거리와 2행 DP

삽입·삭제·치환 비용을 각각 1로 하는 Levenshtein 거리를 계산합니다. 이전 행과 현재 행만 저장합니다. 여기서는 바이트 기준이며 Unicode 문자나 grapheme 기준과 다릅니다.

### 구현과 문법

```rust
fn distance(a:&[u8],b:&[u8])->usize{
    let mut prev:Vec<_>=(0..=b.len()).collect();let mut cur=vec![0;b.len()+1];
    for(i,&x)in a.iter().enumerate(){
        cur[0]=i+1;
        for(j,&y)in b.iter().enumerate(){cur[j+1]=(prev[j+1]+1).min(cur[j]+1).min(prev[j]+usize::from(x!=y));}
        std::mem::swap(&mut prev,&mut cur);
    }
    prev[b.len()]
}
```

### 실제 실행 예제

1. 알려진 편집 거리

```rust
assert_eq!(distance(b"kitten",b"sitting"),3);assert_eq!(distance(b"abc",b"abc"),0);
```

2. 빈 문자열과 대칭성

```rust
assert_eq!(distance(b"",b"abc"),3);assert_eq!(distance(b"abc",b""),3);
assert_eq!(distance(b"ab",b"ba"),distance(b"ba",b"ab"));
```

### 실무 적용과 범위

짧은 프로토콜 문자열이나 ASCII 로그 태그의 유사성 분석 모형입니다.

