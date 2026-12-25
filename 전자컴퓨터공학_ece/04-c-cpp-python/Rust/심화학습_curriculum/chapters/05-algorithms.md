# 알고리즘·자료구조·정당성

[전체 학습 목록](../README.md) · [실행 소스](../src/ch05.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 41. 정렬과 비교 기준

sort_by_key는 키 기준 안정 정렬이며 sort_unstable은 안정성을 보장하지 않습니다. 복합 키의 우선순위가 곧 정렬 계약입니다.

### 구현과 문법

```rust
fn ordered(mut entries: Vec<(u8,u32)>) -> Vec<(u8,u32)> {
    entries.sort_by_key(|e| e.0); entries
}
fn distinct_sorted(mut xs: Vec<i32>) -> Vec<i32> {
    xs.sort_unstable(); xs.dedup(); xs
}
```

### 실제 실행 예제

1. 동일 키의 안정성

```rust
assert_eq!(ordered(vec![(2,9),(1,3),(2,1)]),vec![(1,3),(2,9),(2,1)]);
```

2. 정렬 뒤 중복 제거

```rust
assert_eq!(distinct_sorted(vec![3,1,3,-1]),vec![-1,1,3]);
assert!(distinct_sorted(vec![]).is_empty());
```

### 실무 적용과 범위

시험 로그를 오류 코드와 시각 기준으로 정렬하고 동일 키의 입력 순서를 보존할지 결정합니다.

## 42. 투 포인터와 단조 조건

오름차순 배열의 두 원소 합에서 합이 작으면 왼쪽, 크면 오른쪽 경계를 이동합니다. 배열의 정렬 조건이 정당성의 핵심입니다.

### 구현과 문법

```rust
fn pair(xs: &[i32], target: i64) -> Option<(usize,usize)> {
    let mut l=0; let mut r=xs.len().checked_sub(1)?;
    while l<r {
        let sum=i64::from(xs[l])+i64::from(xs[r]);
        if sum==target { return Some((l,r)); }
        if sum<target { l+=1; } else { r-=1; }
    }
    None
}
```

### 실제 실행 예제

1. 쌍 발견

```rust
assert_eq!(pair(&[-3,1,4,8],5),Some((0,3)));
assert_eq!(pair(&[3,3],6),Some((0,1)));
```

2. 빈 입력·실패·정수 경계

```rust
assert_eq!(pair(&[],0),None);
assert_eq!(pair(&[1,2],7),None);
assert_eq!(pair(&[i32::MAX,i32::MAX],4294967294),Some((0,1)));
```

### 실무 적용과 범위

정렬된 측정 이벤트에서 목표 합을 만드는 쌍을 탐색하는 모형입니다.

## 43. 고정 길이 슬라이딩 윈도우

이전 창에서 빠진 값을 빼고 들어온 값을 더하면 매 창을 다시 합산하지 않아도 됩니다. 창 크기의 유효성과 누산 범위를 정합니다.

### 구현과 문법

```rust
fn max_window(xs: &[i32], k: usize) -> Option<i128> {
    if k==0 || k>xs.len() {return None;}
    let mut sum:i128=xs[..k].iter().map(|&x|i128::from(x)).sum();
    let mut best=sum;
    for i in k..xs.len() {
        sum+=i128::from(xs[i])-i128::from(xs[i-k]);
        best=best.max(sum);
    }
    Some(best)
}
```

### 실제 실행 예제

1. 이동 합

```rust
assert_eq!(max_window(&[1,-2,5,4],2),Some(9));
assert_eq!(max_window(&[-4,-1,-7],1),Some(-1));
```

2. 창 범위와 독립 모델

```rust
assert_eq!(max_window(&[1],0),None);
assert_eq!(max_window(&[1],2),None);
let x=[3,-1,4,2,-6,9];
for k in 1..=x.len() {
    let expected=x.windows(k).map(|w|w.iter().map(|&v|i128::from(v)).sum()).max();
    assert_eq!(max_window(&x,k),expected);
}
```

### 실무 적용과 범위

최근 N개 센서값의 최대 이동 합을 구하는 기준 모델에 활용합니다.

## 44. 누적 합과 범위 조회

prefix[i]는 앞의 i개 합입니다. 반열린 구간 [l,r)의 합은 prefix[r]-prefix[l]로 계산합니다. 생성 O(n), 각 조회 O(1)입니다.

### 구현과 문법

```rust
fn prefix(xs: &[i32]) -> Vec<i128> {
    let mut out=vec![0];
    for &x in xs {out.push(out.last().unwrap()+i128::from(x));}
    out
}
fn query(p:&[i128], l:usize, r:usize)->Option<i128>{
    if l>r {return None;}
    p.get(r)?.checked_sub(*p.get(l)?)
}
```

### 실제 실행 예제

1. 다중 범위

```rust
let p=prefix(&[2,-1,4]);
assert_eq!(query(&p,0,3),Some(5));
assert_eq!(query(&p,1,3),Some(3));
assert_eq!(query(&p,2,2),Some(0));
```

2. 경계 확인

```rust
let p=prefix(&[]);
assert_eq!(query(&p,0,0),Some(0));
assert_eq!(query(&p,0,1),None);
assert_eq!(query(&p,2,1),None);
```

### 실무 적용과 범위

많은 구간의 오류 수나 에너지 합을 반복 조회하는 모델입니다.

## 45. BFS와 최단 홉 거리

가중치 없는 그래프에서 BFS는 큐로 거리 순서대로 정점을 방문합니다. 처음 방문한 거리가 최소 간선 수입니다. 입력 그래프의 정점 인덱스도 검증합니다.

### 구현과 문법

```rust
use std::collections::VecDeque;
fn distances(g:&[Vec<usize>], start:usize)->Option<Vec<Option<usize>>>{
    if start>=g.len() || g.iter().flatten().any(|&v|v>=g.len()){return None;}
    let mut dist=vec![None;g.len()];
    let mut q=VecDeque::from([start]);
    dist[start]=Some(0);
    while let Some(u)=q.pop_front(){
        let d=dist[u].unwrap();
        for &v in &g[u] {if dist[v].is_none(){dist[v]=Some(d+1);q.push_back(v);}}
    }
    Some(dist)
}
```

### 실제 실행 예제

1. 연결과 단절

```rust
let g=vec![vec![1,2],vec![3],vec![3],vec![],vec![]];
assert_eq!(distances(&g,0),Some(vec![Some(0),Some(1),Some(1),Some(2),None]));
```

2. 잘못된 인덱스

```rust
assert_eq!(distances(&[vec![2]],0),None);
assert_eq!(distances(&[],0),None);
```

### 실무 적용과 범위

연결 구조에서 최소 링크 수와 단절을 분석하는 모형입니다.

## 46. DFS와 연결성

깊이 우선 탐색은 스택을 사용합니다. 방문 표시를 통해 순환을 끊고 중복 방문을 막습니다. 재귀 대신 명시적 스택을 사용하면 호출 스택 의존을 줄일 수 있습니다.

### 구현과 문법

```rust
fn reachable(g:&[Vec<usize>], start:usize)->Option<Vec<bool>>{
    if start>=g.len() || g.iter().flatten().any(|&v|v>=g.len()){return None;}
    let mut seen=vec![false;g.len()];
    let mut stack=vec![start]; seen[start]=true;
    while let Some(u)=stack.pop(){
        for &v in &g[u]{if !seen[v]{seen[v]=true;stack.push(v);}}
    }
    Some(seen)
}
```

### 실제 실행 예제

1. 사이클과 단절

```rust
let g=vec![vec![1],vec![0,2],vec![],vec![2]];
assert_eq!(reachable(&g,0),Some(vec![true,true,true,false]));
assert_eq!(reachable(&g,3),Some(vec![false,false,true,true]));
```

2. 빈 그래프와 잘못된 간선

```rust
assert_eq!(reachable(&[],0),None);
assert_eq!(reachable(&[vec![1]],0),None);
```

### 실무 적용과 범위

토폴로지에서 접근 가능한 장치나 의존성을 확인합니다.

## 47. 다익스트라와 비용 오버플로

비음수 가중치 그래프에서 가장 작은 잠정 거리를 꺼내 완화합니다. 힙의 오래된 항목을 건너뛰고, 비용이 u64 범위를 넘는 경로는 표현할 수 없다고 처리합니다.

### 구현과 문법

```rust
use std::{cmp::Reverse,collections::BinaryHeap};
fn shortest(g:&[Vec<(usize,u64)>],s:usize)->Option<Vec<Option<u64>>>{
    if s>=g.len() || g.iter().flatten().any(|&(v,_)|v>=g.len()){return None;}
    let mut d=vec![None;g.len()]; d[s]=Some(0);
    let mut h=BinaryHeap::from([Reverse((0_u64,s))]);
    while let Some(Reverse((cost,u)))=h.pop(){
        if d[u]!=Some(cost){continue;}
        for &(v,w) in &g[u]{
            if let Some(n)=cost.checked_add(w){
                if d[v].is_none_or(|old|n<old){d[v]=Some(n);h.push(Reverse((n,v)));}
            }
        }
    }
    Some(d)
}
```

### 실제 실행 예제

1. 중간 경로가 더 저렴

```rust
let g=vec![vec![(1,9),(2,2)],vec![],vec![(1,3)],vec![]];
assert_eq!(shortest(&g,0),Some(vec![Some(0),Some(5),Some(2),None]));
```

2. 표현 가능한 최대 비용과 넘침

```rust
let g=vec![vec![(1,u64::MAX)],vec![(2,1)],vec![]];
assert_eq!(shortest(&g,0),Some(vec![Some(0),Some(u64::MAX),None]));
assert_eq!(shortest(&[vec![(1,1)]],0),None);
```

### 실무 적용과 범위

비음수 링크 지연이나 비용의 최단 경로 모형이며 실제 네트워크 측정은 아닙니다.

## 48. 동적 계획법과 상태 정의

각 상태를 작은 상태의 해로 계산합니다. 피보나치 수는 직전 두 값만 필요하며 checked_add로 표현 범위를 확인합니다.

### 구현과 문법

```rust
fn fib(n:u32)->Option<u64>{
    if n==0{return Some(0);}
    let (mut a,mut b)=(0_u64,1_u64);
    for _ in 1..n {let next=a.checked_add(b)?;a=b;b=next;}
    Some(b)
}
```

### 실제 실행 예제

1. 초기 상태

```rust
assert_eq!(fib(0),Some(0));
assert_eq!(fib(1),Some(1));
assert_eq!(fib(10),Some(55));
```

2. 오버플로 경계

```rust
assert_eq!(fib(93),Some(12200160415121876738));
assert_eq!(fib(94),None);
assert_eq!(fib(u32::MAX),None);
```

### 실무 적용과 범위

작은 독립 기준식으로 반복 계산의 경계와 초기값을 검증하는 예제입니다.

## 49. Union-Find와 경로 압축

대표 정점을 찾아 집합을 합치며, 경로 압축과 크기 기준 합치기로 탐색 비용을 줄입니다. 같은 집합을 합치면 중복 작업을 하지 않습니다.

### 구현과 문법

```rust
struct Dsu { p:Vec<usize>, size:Vec<usize> }
impl Dsu{
    fn new(n:usize)->Self{Self{p:(0..n).collect(),size:vec![1;n]}}
    fn root(&mut self,mut i:usize)->Option<usize>{
        if i>=self.p.len(){return None;}
        while self.p[i]!=i{self.p[i]=self.p[self.p[i]];i=self.p[i];}
        Some(i)
    }
    fn union(&mut self,a:usize,b:usize)->Option<bool>{
        let(mut x,mut y)=(self.root(a)?,self.root(b)?);
        if x==y{return Some(false);}
        if self.size[x]<self.size[y]{std::mem::swap(&mut x,&mut y);}
        self.p[y]=x; self.size[x]+=self.size[y]; Some(true)
    }
}
```

### 실제 실행 예제

1. 연결 합치기

```rust
let mut d=Dsu::new(4);
assert_eq!(d.union(0,1),Some(true));
assert_eq!(d.union(1,2),Some(true));
assert_eq!(d.root(0),d.root(2));
assert_ne!(d.root(0),d.root(3));
```

2. 중복과 범위 밖

```rust
let mut d=Dsu::new(2);
assert_eq!(d.union(0,0),Some(false));
assert_eq!(d.union(0,3),None);
assert_eq!(d.root(2),None);
```

### 실무 적용과 범위

배선 연결 그룹이나 동등 관계를 추적하는 모델입니다.

## 50. 위상 정렬과 순환 검출

진입 차수가 0인 정점을 큐에서 꺼내는 Kahn 알고리즘입니다. 모든 정점을 처리하지 못하면 순환이 있습니다. 출력은 가능한 순서 중 하나입니다.

### 구현과 문법

```rust
use std::collections::VecDeque;
fn topo(g:&[Vec<usize>])->Option<Vec<usize>>{
    let n=g.len();let mut degree=vec![0_usize;n];
    for &v in g.iter().flatten(){let x=degree.get_mut(v)?;*x=x.checked_add(1)?;}
    let mut q:VecDeque<_>=(0..n).filter(|&i|degree[i]==0).collect();
    let mut out=vec![];
    while let Some(u)=q.pop_front(){
        out.push(u);for &v in &g[u]{degree[v]-=1;if degree[v]==0{q.push_back(v);}}
    }
    (out.len()==n).then_some(out)
}
```

### 실제 실행 예제

1. 의존 순서 검증

```rust
let g=vec![vec![2],vec![2],vec![3],vec![]];
let order=topo(&g).unwrap();
for (u,vs) in g.iter().enumerate(){for v in vs{
    assert!(order.iter().position(|x|*x==u)<order.iter().position(|x|x==v));
}}
```

2. 사이클과 빈 그래프

```rust
assert_eq!(topo(&[vec![1],vec![0]]),None);
assert_eq!(topo(&[vec![1]]),None);
assert_eq!(topo(&[]),Some(vec![]));
```

### 실무 적용과 범위

빌드 의존성과 실험 전제조건의 순서를 결정합니다.

