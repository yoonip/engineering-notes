// 31-option: Option과 값 부재
mod topic_31_option {
    fn positive_first(data: &[i32]) -> Option<u32> {
        data.first().copied().and_then(|v| u32::try_from(v).ok())
    }
    fn default_timeout(config: Option<u64>) -> u64 { config.unwrap_or(100) }

    // 예제 1: 입력 부재와 부호
    #[test]
    fn example_1() {
        assert_eq!(positive_first(&[]),None);
        assert_eq!(positive_first(&[-1]),None);
        assert_eq!(positive_first(&[8]),Some(8));
    }

    // 예제 2: 기본값 정책
    #[test]
    fn example_2() {
        assert_eq!(default_timeout(None),100);
        assert_eq!(default_timeout(Some(0)),0);
    }
}

// 32-result: Result와 구조화한 오류
mod topic_32_result {
    #[derive(Debug, PartialEq, Eq)]
    enum Error { Syntax, Range }
    fn level(text: &str) -> Result<u8,Error> {
        let n: i32 = text.parse().map_err(|_| Error::Syntax)?;
        if (0..=100).contains(&n) { Ok(n as u8) } else { Err(Error::Range) }
    }

    // 예제 1: 정상 파싱
    #[test]
    fn example_1() {
        assert_eq!(level("0"),Ok(0));
        assert_eq!(level("100"),Ok(100));
    }

    // 예제 2: 실패 분류
    #[test]
    fn example_2() {
        assert_eq!(level("abc"),Err(Error::Syntax));
        assert_eq!(level("-1"),Err(Error::Range));
        assert_eq!(level("101"),Err(Error::Range));
    }
}

// 33-question-mark: ? 연산자와 실패 전파
mod topic_33_question_mark {
    fn parse_pair(text: &str) -> Option<(u16,u16)> {
        let (a,b) = text.split_once(':')?;
        Some((a.parse().ok()?, b.parse().ok()?))
    }

    // 예제 1: 정상 데이터
    #[test]
    fn example_1() {
        assert_eq!(parse_pair("1:65535"),Some((1,65535)));
    }

    // 예제 2: 중간 실패
    #[test]
    fn example_2() {
        assert_eq!(parse_pair("1:bad"),None);
        assert_eq!(parse_pair("1"),None);
        assert_eq!(parse_pair("65536:1"),None);
    }
}

// 34-panic: panic과 실패의 경계
mod topic_34_panic {
    fn checked_index(data: &[u8], index: usize) -> Option<u8> { data.get(index).copied() }
    fn must_index(data: &[u8], index: usize) -> u8 { data[index] }

    // 예제 1: 일반 입력 실패는 값으로
    #[test]
    fn example_1() {
        assert_eq!(checked_index(&[9],0),Some(9));
        assert_eq!(checked_index(&[9],1),None);
    }

    // 예제 2: 의도적인 panic 관찰
    #[test]
    fn example_2() {
        assert!(std::panic::catch_unwind(|| must_index(&[9],1)).is_err());
        assert_eq!(must_index(&[9],0),9);
    }
}

// 35-iterators: 지연 반복자, map/filter/collect
mod topic_35_iterators {
    fn even_scaled(xs: &[i32]) -> Vec<i64> {
        xs.iter().copied().filter(|x| x % 2 == 0).map(|x| i64::from(x)*10).collect()
    }
    fn find_first(xs: &[i32]) -> Option<i32> { xs.iter().copied().find(|&x| x < 0) }

    // 예제 1: 필터와 변환
    #[test]
    fn example_1() {
        assert_eq!(even_scaled(&[1,2,-4,5]),vec![20,-40]);
        assert!(even_scaled(&[1,3]).is_empty());
    }

    // 예제 2: 첫 실패 검색
    #[test]
    fn example_2() {
        assert_eq!(find_first(&[0,-2,-4]),Some(-2));
        assert_eq!(find_first(&[0,1]),None);
    }
}

// 36-fold-tryfold: fold와 try_fold
mod topic_36_fold_tryfold {
    fn max_abs(xs: &[i32]) -> u32 { xs.iter().fold(0, |m,&x| m.max(x.unsigned_abs())) }
    fn sum_checked(xs: &[u32]) -> Option<u32> {
        xs.iter().try_fold(0_u32, |acc,&x| acc.checked_add(x))
    }

    // 예제 1: 절댓값 극단값
    #[test]
    fn example_1() {
        assert_eq!(max_abs(&[i32::MIN,1]),2147483648);
        assert_eq!(max_abs(&[]),0);
    }

    // 예제 2: 누적 성공과 실패
    #[test]
    fn example_2() {
        assert_eq!(sum_checked(&[1,2,3]),Some(6));
        assert_eq!(sum_checked(&[u32::MAX,1]),None);
    }
}

// 37-vec: Vec, 용량, 인덱스
mod topic_37_vec {
    fn collect_nonzero(xs: &[u8]) -> Vec<u8> {
        let mut out = Vec::with_capacity(xs.len());
        for &x in xs { if x != 0 { out.push(x); } }
        out
    }
    fn last(xs: &[u8]) -> Option<u8> { xs.last().copied() }

    // 예제 1: 용량과 실제 길이
    #[test]
    fn example_1() {
        let out = collect_nonzero(&[0,7,0,8]);
        assert_eq!(out,vec![7,8]);
        assert!(out.capacity() >= 4);
    }

    // 예제 2: 빈 컨테이너
    #[test]
    fn example_2() {
        assert_eq!(last(&collect_nonzero(&[0,0])),None);
        assert_eq!(last(&[1,2]),Some(2));
    }
}

// 38-maps: HashMap과 BTreeMap
mod topic_38_maps {
    use std::collections::{HashMap,BTreeMap};
    fn counts(xs: &[u8]) -> HashMap<u8,usize> {
        let mut m = HashMap::new();
        for &x in xs { *m.entry(x).or_insert(0) += 1; }
        m
    }
    fn range(m: &BTreeMap<u8,u32>) -> Vec<u32> {
        m.range(2..=4).map(|(_,v)| *v).collect()
    }

    // 예제 1: 등장 횟수
    #[test]
    fn example_1() {
        let m = counts(&[3,1,3]);
        assert_eq!(m.get(&3),Some(&2));
        assert_eq!(m.get(&2),None);
        assert!(counts(&[]).is_empty());
    }

    // 예제 2: 순서와 범위
    #[test]
    fn example_2() {
        let m = BTreeMap::from([(4,40),(1,10),(2,20),(5,50)]);
        assert_eq!(range(&m),vec![20,40]);
    }
}

// 39-sets: HashSet과 집합 연산
mod topic_39_sets {
    use std::collections::HashSet;
    fn missing(required: &[u32], done: &[u32]) -> Vec<u32> {
        let r: HashSet<_> = required.iter().copied().collect();
        let d: HashSet<_> = done.iter().copied().collect();
        let mut out: Vec<_> = r.difference(&d).copied().collect();
        out.sort_unstable(); out
    }
    fn duplicate(xs: &[u32]) -> bool {
        let mut seen = HashSet::new();
        xs.iter().any(|x| !seen.insert(*x))
    }

    // 예제 1: 누락 ID
    #[test]
    fn example_1() {
        assert_eq!(missing(&[4,2,1,2],&[1,9]),vec![2,4]);
        assert!(missing(&[1],&[1]).is_empty());
    }

    // 예제 2: 중복 ID
    #[test]
    fn example_2() {
        assert!(duplicate(&[1,2,1]));
        assert!(!duplicate(&[1,2]));
    }
}

// 40-heap-deque: BinaryHeap과 VecDeque
mod topic_40_heap_deque {
    use std::{cmp::Reverse, collections::{BinaryHeap,VecDeque}};
    fn earliest(xs: &[u32]) -> Vec<u32> {
        let mut h: BinaryHeap<_> = xs.iter().copied().map(Reverse).collect();
        std::iter::from_fn(|| h.pop().map(|v| v.0)).collect()
    }
    fn deque_example(xs: &[u8]) -> Vec<u8> {
        let mut q: VecDeque<_> = xs.iter().copied().collect();
        q.push_front(9); q.push_back(8);
        q.into_iter().collect()
    }

    // 예제 1: 우선순위 정렬
    #[test]
    fn example_1() {
        assert_eq!(earliest(&[3,1,2,1]),vec![1,1,2,3]);
        assert!(earliest(&[]).is_empty());
    }

    // 예제 2: 양 끝 삽입
    #[test]
    fn example_2() {
        assert_eq!(deque_example(&[1,2]),vec![9,1,2,8]);
        assert_eq!(deque_example(&[]),vec![9,8]);
    }
}
