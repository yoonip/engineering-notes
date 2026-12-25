# 오류 처리·반복자·자료구조

[전체 학습 목록](../README.md) · [실행 소스](../src/ch04.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 31. Option과 값 부재

Option은 Some 또는 None입니다. map은 값이 있을 때 변환하고, and_then은 실패 가능한 다음 단계를 연결합니다.

### 구현과 문법

```rust
fn positive_first(data: &[i32]) -> Option<u32> {
    data.first().copied().and_then(|v| u32::try_from(v).ok())
}
fn default_timeout(config: Option<u64>) -> u64 { config.unwrap_or(100) }
```

### 실제 실행 예제

1. 입력 부재와 부호

```rust
assert_eq!(positive_first(&[]),None);
assert_eq!(positive_first(&[-1]),None);
assert_eq!(positive_first(&[8]),Some(8));
```

2. 기본값 정책

```rust
assert_eq!(default_timeout(None),100);
assert_eq!(default_timeout(Some(0)),0);
```

### 실무 적용과 범위

선택적 설정과 범위가 검증된 변환을 연결합니다.

## 32. Result와 구조화한 오류

Result는 성공값 Ok와 실패값 Err를 구별합니다. 문자열 하나로 모든 오류를 표현하지 않고 enum을 사용하면 호출자가 원인별로 대응할 수 있습니다.

### 구현과 문법

```rust
#[derive(Debug, PartialEq, Eq)]
enum Error { Syntax, Range }
fn level(text: &str) -> Result<u8,Error> {
    let n: i32 = text.parse().map_err(|_| Error::Syntax)?;
    if (0..=100).contains(&n) { Ok(n as u8) } else { Err(Error::Range) }
}
```

### 실제 실행 예제

1. 정상 파싱

```rust
assert_eq!(level("0"),Ok(0));
assert_eq!(level("100"),Ok(100));
```

2. 실패 분류

```rust
assert_eq!(level("abc"),Err(Error::Syntax));
assert_eq!(level("-1"),Err(Error::Range));
assert_eq!(level("101"),Err(Error::Range));
```

### 실무 적용과 범위

잘못된 입력과 장치 설정 범위 위반을 나누어 로그와 복구 정책에 전달합니다.

## 33. ? 연산자와 실패 전파

?는 Result의 Err 또는 Option의 None을 현재 함수에서 일찍 반환합니다. 실패가 무시되지 않고 다음 단계가 실행되지 않도록 합니다.

### 구현과 문법

```rust
fn parse_pair(text: &str) -> Option<(u16,u16)> {
    let (a,b) = text.split_once(':')?;
    Some((a.parse().ok()?, b.parse().ok()?))
}
```

### 실제 실행 예제

1. 정상 데이터

```rust
assert_eq!(parse_pair("1:65535"),Some((1,65535)));
```

2. 중간 실패

```rust
assert_eq!(parse_pair("1:bad"),None);
assert_eq!(parse_pair("1"),None);
assert_eq!(parse_pair("65536:1"),None);
```

### 실무 적용과 범위

여러 단계의 파싱·검증 함수에서 성공 경로를 읽기 쉽게 유지합니다.

## 34. panic과 실패의 경계

panic은 정상적인 오류 반환과 다릅니다. unwind 설정의 catch_unwind는 일부 panic을 포착하지만 abort를 포착하지 못합니다. 외부 입력 검증에는 Result/Option이 적합합니다.

### 구현과 문법

```rust
fn checked_index(data: &[u8], index: usize) -> Option<u8> { data.get(index).copied() }
fn must_index(data: &[u8], index: usize) -> u8 { data[index] }
```

### 실제 실행 예제

1. 일반 입력 실패는 값으로

```rust
assert_eq!(checked_index(&[9],0),Some(9));
assert_eq!(checked_index(&[9],1),None);
```

2. 의도적인 panic 관찰

```rust
assert!(std::panic::catch_unwind(|| must_index(&[9],1)).is_err());
assert_eq!(must_index(&[9],0),9);
```

### 실무 적용과 범위

시험 프로세스의 예상 오류와 프로그램 내부 불변식 위반을 구분합니다.

## 35. 지연 반복자, map/filter/collect

map과 filter는 반복자를 구성하고 collect 등 소비 연산이 실제 순회를 수행합니다. copied는 Copy 원소를 참조에서 값으로 가져옵니다.

### 구현과 문법

```rust
fn even_scaled(xs: &[i32]) -> Vec<i64> {
    xs.iter().copied().filter(|x| x % 2 == 0).map(|x| i64::from(x)*10).collect()
}
fn find_first(xs: &[i32]) -> Option<i32> { xs.iter().copied().find(|&x| x < 0) }
```

### 실제 실행 예제

1. 필터와 변환

```rust
assert_eq!(even_scaled(&[1,2,-4,5]),vec![20,-40]);
assert!(even_scaled(&[1,3]).is_empty());
```

2. 첫 실패 검색

```rust
assert_eq!(find_first(&[0,-2,-4]),Some(-2));
assert_eq!(find_first(&[0,1]),None);
```

### 실무 적용과 범위

수집 로그를 필터링하고 단위를 변환하며 불필요한 중간 배열을 피합니다.

## 36. fold와 try_fold

fold는 누산기를 다음 반복에 전달합니다. try_fold는 실패 가능한 누적 중간에 중단할 수 있습니다.

### 구현과 문법

```rust
fn max_abs(xs: &[i32]) -> u32 { xs.iter().fold(0, |m,&x| m.max(x.unsigned_abs())) }
fn sum_checked(xs: &[u32]) -> Option<u32> {
    xs.iter().try_fold(0_u32, |acc,&x| acc.checked_add(x))
}
```

### 실제 실행 예제

1. 절댓값 극단값

```rust
assert_eq!(max_abs(&[i32::MIN,1]),2147483648);
assert_eq!(max_abs(&[]),0);
```

2. 누적 성공과 실패

```rust
assert_eq!(sum_checked(&[1,2,3]),Some(6));
assert_eq!(sum_checked(&[u32::MAX,1]),None);
```

### 실무 적용과 범위

합계·통계·검증 결과를 집계할 때 오버플로 정책을 명확히 표현합니다.

## 37. Vec, 용량, 인덱스

Vec은 길이와 할당 용량을 구분합니다. reserve는 추가 공간을 요청하고 push로 원소를 추가합니다. get은 인덱스 실패를 Option으로 표현합니다.

### 구현과 문법

```rust
fn collect_nonzero(xs: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(xs.len());
    for &x in xs { if x != 0 { out.push(x); } }
    out
}
fn last(xs: &[u8]) -> Option<u8> { xs.last().copied() }
```

### 실제 실행 예제

1. 용량과 실제 길이

```rust
let out = collect_nonzero(&[0,7,0,8]);
assert_eq!(out,vec![7,8]);
assert!(out.capacity() >= 4);
```

2. 빈 컨테이너

```rust
assert_eq!(last(&collect_nonzero(&[0,0])),None);
assert_eq!(last(&[1,2]),Some(2));
```

### 실무 적용과 범위

샘플 수집에서 예상 원소 수를 미리 예약하고 실제 수집 개수를 따로 기록합니다.

## 38. HashMap과 BTreeMap

HashMap은 평균적인 빠른 키 조회, BTreeMap은 정렬된 키 순서와 범위 조회를 제공합니다. HashMap 반복 순서는 출력 계약으로 사용하지 않습니다.

### 구현과 문법

```rust
use std::collections::{HashMap,BTreeMap};
fn counts(xs: &[u8]) -> HashMap<u8,usize> {
    let mut m = HashMap::new();
    for &x in xs { *m.entry(x).or_insert(0) += 1; }
    m
}
fn range(m: &BTreeMap<u8,u32>) -> Vec<u32> {
    m.range(2..=4).map(|(_,v)| *v).collect()
}
```

### 실제 실행 예제

1. 등장 횟수

```rust
let m = counts(&[3,1,3]);
assert_eq!(m.get(&3),Some(&2));
assert_eq!(m.get(&2),None);
assert!(counts(&[]).is_empty());
```

2. 순서와 범위

```rust
let m = BTreeMap::from([(4,40),(1,10),(2,20),(5,50)]);
assert_eq!(range(&m),vec![20,40]);
```

### 실무 적용과 범위

오류 코드별 발생 횟수와 시간순·키순 리포트를 구분합니다.

## 39. HashSet과 집합 연산

HashSet은 유일한 원소를 보관하고 membership, 합집합, 교집합, 차집합을 지원합니다. 결정적인 출력 순서가 필요하면 정렬합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 누락 ID

```rust
assert_eq!(missing(&[4,2,1,2],&[1,9]),vec![2,4]);
assert!(missing(&[1],&[1]).is_empty());
```

2. 중복 ID

```rust
assert!(duplicate(&[1,2,1]));
assert!(!duplicate(&[1,2]));
```

### 실무 적용과 범위

검증 대상 ID와 실제 수행 ID를 비교해 누락·중복을 찾습니다.

## 40. BinaryHeap과 VecDeque

BinaryHeap은 기본 최대 힙입니다. Reverse를 감싸면 작은 값 우선순위를 얻습니다. VecDeque는 양 끝 큐 연산을 제공합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 우선순위 정렬

```rust
assert_eq!(earliest(&[3,1,2,1]),vec![1,1,2,3]);
assert!(earliest(&[]).is_empty());
```

2. 양 끝 삽입

```rust
assert_eq!(deque_example(&[1,2]),vec![9,1,2,8]);
assert_eq!(deque_example(&[]),vec![9,8]);
```

### 실무 적용과 범위

우선순위 시험 선택과 FIFO 작업 순서를 서로 다른 자료구조로 표현합니다.

