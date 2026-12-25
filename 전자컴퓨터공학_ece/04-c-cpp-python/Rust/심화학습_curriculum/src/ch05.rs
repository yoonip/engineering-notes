// 41-sorting: 정렬과 비교 기준
mod topic_41_sorting {
    fn ordered(mut entries: Vec<(u8,u32)>) -> Vec<(u8,u32)> {
        entries.sort_by_key(|e| e.0); entries
    }
    fn distinct_sorted(mut xs: Vec<i32>) -> Vec<i32> {
        xs.sort_unstable(); xs.dedup(); xs
    }

    // 예제 1: 동일 키의 안정성
    #[test]
    fn example_1() {
        assert_eq!(ordered(vec![(2,9),(1,3),(2,1)]),vec![(1,3),(2,9),(2,1)]);
    }

    // 예제 2: 정렬 뒤 중복 제거
    #[test]
    fn example_2() {
        assert_eq!(distinct_sorted(vec![3,1,3,-1]),vec![-1,1,3]);
        assert!(distinct_sorted(vec![]).is_empty());
    }
}

// 42-two-pointers: 투 포인터와 단조 조건
mod topic_42_two_pointers {
    fn pair(xs: &[i32], target: i64) -> Option<(usize,usize)> {
        let mut l=0; let mut r=xs.len().checked_sub(1)?;
        while l<r {
            let sum=i64::from(xs[l])+i64::from(xs[r]);
            if sum==target { return Some((l,r)); }
            if sum<target { l+=1; } else { r-=1; }
        }
        None
    }

    // 예제 1: 쌍 발견
    #[test]
    fn example_1() {
        assert_eq!(pair(&[-3,1,4,8],5),Some((0,3)));
        assert_eq!(pair(&[3,3],6),Some((0,1)));
    }

    // 예제 2: 빈 입력·실패·정수 경계
    #[test]
    fn example_2() {
        assert_eq!(pair(&[],0),None);
        assert_eq!(pair(&[1,2],7),None);
        assert_eq!(pair(&[i32::MAX,i32::MAX],4294967294),Some((0,1)));
    }
}

// 43-sliding-window: 고정 길이 슬라이딩 윈도우
mod topic_43_sliding_window {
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

    // 예제 1: 이동 합
    #[test]
    fn example_1() {
        assert_eq!(max_window(&[1,-2,5,4],2),Some(9));
        assert_eq!(max_window(&[-4,-1,-7],1),Some(-1));
    }

    // 예제 2: 창 범위와 독립 모델
    #[test]
    fn example_2() {
        assert_eq!(max_window(&[1],0),None);
        assert_eq!(max_window(&[1],2),None);
        let x=[3,-1,4,2,-6,9];
        for k in 1..=x.len() {
            let expected=x.windows(k).map(|w|w.iter().map(|&v|i128::from(v)).sum()).max();
            assert_eq!(max_window(&x,k),expected);
        }
    }
}

// 44-prefix-sum: 누적 합과 범위 조회
mod topic_44_prefix_sum {
    fn prefix(xs: &[i32]) -> Vec<i128> {
        let mut out=vec![0];
        for &x in xs {out.push(out.last().unwrap()+i128::from(x));}
        out
    }
    fn query(p:&[i128], l:usize, r:usize)->Option<i128>{
        if l>r {return None;}
        p.get(r)?.checked_sub(*p.get(l)?)
    }

    // 예제 1: 다중 범위
    #[test]
    fn example_1() {
        let p=prefix(&[2,-1,4]);
        assert_eq!(query(&p,0,3),Some(5));
        assert_eq!(query(&p,1,3),Some(3));
        assert_eq!(query(&p,2,2),Some(0));
    }

    // 예제 2: 경계 확인
    #[test]
    fn example_2() {
        let p=prefix(&[]);
        assert_eq!(query(&p,0,0),Some(0));
        assert_eq!(query(&p,0,1),None);
        assert_eq!(query(&p,2,1),None);
    }
}

// 45-bfs: BFS와 최단 홉 거리
mod topic_45_bfs {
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

    // 예제 1: 연결과 단절
    #[test]
    fn example_1() {
        let g=vec![vec![1,2],vec![3],vec![3],vec![],vec![]];
        assert_eq!(distances(&g,0),Some(vec![Some(0),Some(1),Some(1),Some(2),None]));
    }

    // 예제 2: 잘못된 인덱스
    #[test]
    fn example_2() {
        assert_eq!(distances(&[vec![2]],0),None);
        assert_eq!(distances(&[],0),None);
    }
}

// 46-dfs: DFS와 연결성
mod topic_46_dfs {
    fn reachable(g:&[Vec<usize>], start:usize)->Option<Vec<bool>>{
        if start>=g.len() || g.iter().flatten().any(|&v|v>=g.len()){return None;}
        let mut seen=vec![false;g.len()];
        let mut stack=vec![start]; seen[start]=true;
        while let Some(u)=stack.pop(){
            for &v in &g[u]{if !seen[v]{seen[v]=true;stack.push(v);}}
        }
        Some(seen)
    }

    // 예제 1: 사이클과 단절
    #[test]
    fn example_1() {
        let g=vec![vec![1],vec![0,2],vec![],vec![2]];
        assert_eq!(reachable(&g,0),Some(vec![true,true,true,false]));
        assert_eq!(reachable(&g,3),Some(vec![false,false,true,true]));
    }

    // 예제 2: 빈 그래프와 잘못된 간선
    #[test]
    fn example_2() {
        assert_eq!(reachable(&[],0),None);
        assert_eq!(reachable(&[vec![1]],0),None);
    }
}

// 47-dijkstra: 다익스트라와 비용 오버플로
mod topic_47_dijkstra {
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

    // 예제 1: 중간 경로가 더 저렴
    #[test]
    fn example_1() {
        let g=vec![vec![(1,9),(2,2)],vec![],vec![(1,3)],vec![]];
        assert_eq!(shortest(&g,0),Some(vec![Some(0),Some(5),Some(2),None]));
    }

    // 예제 2: 표현 가능한 최대 비용과 넘침
    #[test]
    fn example_2() {
        let g=vec![vec![(1,u64::MAX)],vec![(2,1)],vec![]];
        assert_eq!(shortest(&g,0),Some(vec![Some(0),Some(u64::MAX),None]));
        assert_eq!(shortest(&[vec![(1,1)]],0),None);
    }
}

// 48-dynamic-programming: 동적 계획법과 상태 정의
mod topic_48_dynamic_programming {
    fn fib(n:u32)->Option<u64>{
        if n==0{return Some(0);}
        let (mut a,mut b)=(0_u64,1_u64);
        for _ in 1..n {let next=a.checked_add(b)?;a=b;b=next;}
        Some(b)
    }

    // 예제 1: 초기 상태
    #[test]
    fn example_1() {
        assert_eq!(fib(0),Some(0));
        assert_eq!(fib(1),Some(1));
        assert_eq!(fib(10),Some(55));
    }

    // 예제 2: 오버플로 경계
    #[test]
    fn example_2() {
        assert_eq!(fib(93),Some(12200160415121876738));
        assert_eq!(fib(94),None);
        assert_eq!(fib(u32::MAX),None);
    }
}

// 49-union-find: Union-Find와 경로 압축
mod topic_49_union_find {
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

    // 예제 1: 연결 합치기
    #[test]
    fn example_1() {
        let mut d=Dsu::new(4);
        assert_eq!(d.union(0,1),Some(true));
        assert_eq!(d.union(1,2),Some(true));
        assert_eq!(d.root(0),d.root(2));
        assert_ne!(d.root(0),d.root(3));
    }

    // 예제 2: 중복과 범위 밖
    #[test]
    fn example_2() {
        let mut d=Dsu::new(2);
        assert_eq!(d.union(0,0),Some(false));
        assert_eq!(d.union(0,3),None);
        assert_eq!(d.root(2),None);
    }
}

// 50-topological: 위상 정렬과 순환 검출
mod topic_50_topological {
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

    // 예제 1: 의존 순서 검증
    #[test]
    fn example_1() {
        let g=vec![vec![2],vec![2],vec![3],vec![]];
        let order=topo(&g).unwrap();
        for (u,vs) in g.iter().enumerate(){for v in vs{
            assert!(order.iter().position(|x|*x==u)<order.iter().position(|x|x==v));
        }}
    }

    // 예제 2: 사이클과 빈 그래프
    #[test]
    fn example_2() {
        assert_eq!(topo(&[vec![1],vec![0]]),None);
        assert_eq!(topo(&[vec![1]]),None);
        assert_eq!(topo(&[]),Some(vec![]));
    }
}
