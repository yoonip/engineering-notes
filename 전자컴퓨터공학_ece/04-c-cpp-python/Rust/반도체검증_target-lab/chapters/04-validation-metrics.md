# 검증 데이터·계측·상태 기계

[목차](../README.md) · [실행 소스](../src/ch04.rs) · [검증 기록](../VALIDATION.md)

아래 구현과 두 가지 검사 묶음을 동일한 no_std 라이브러리의 호스트 테스트에서 사용합니다. 코드는 값을 계산하는 모델이며 실물 장치를 접근하지 않습니다.

## 174. 클록 분주기와 목표 주파수의 제약

정수 분주기는 나누는 수가 0일 수 없고 일반적으로 정확한 목표 주파수를 표현하지 못합니다. 이 예는 input_hz/divisor의 유리수 주파수가 max_hz 이하가 되는 최소 양의 정수 divisor를 계산합니다.

### 구현

```rust
pub fn divider_at_most(input_hz: u32, max_hz: u32, max_divider: u32) -> Option<u32> {
    if input_hz == 0 || max_hz == 0 || max_divider == 0 { return None; }
    let divider = input_hz.div_ceil(max_hz);
    (divider <= max_divider).then_some(divider)
}
```

### 실행 예제와 기대값

1. 정확한 분주와 올림

```rust
assert_eq!(divider_at_most(100, 25, 32), Some(4));
assert_eq!(divider_at_most(100, 30, 32), Some(4));
```

2. 독립 부등식과 제한

```rust
for input in 1..100 { for limit in 1..100 {
    let d = divider_at_most(input, limit, 100).unwrap();
    assert!(u64::from(input) <= u64::from(limit)*u64::from(d));
    if d > 1 { assert!(u64::from(input) > u64::from(limit)*u64::from(d-1)); }
}}
assert_eq!(divider_at_most(100, 1, 16), None);
assert_eq!(divider_at_most(1, 0, 16), None);
```

### 실무 적용 및 범위

테스트 클록 설정을 계산할 때 내림 정수 Hz를 실제 연속값으로 오해하지 않도록 ceil 분주를 사용합니다.

## 175. 순환 타이머와 timeout 계약

u32 카운터는 wrapping_sub로 경과 tick을 계산할 수 있습니다. 단, 실제 경과가 2^32 미만이며 시작·현재 값이 같은 순환 카운터라는 전제가 필요합니다. 임의의 멀리 떨어진 timestamp로 실제 시간을 복원할 수 없습니다.

### 구현

```rust
pub fn expired(start: u32, now: u32, timeout: u32) -> bool {
    now.wrapping_sub(start) >= timeout
}
```

### 실행 예제와 기대값

1. 정상·동일 시각

```rust
assert!(!expired(100, 105, 6));
assert!(expired(100, 106, 6));
assert!(expired(100, 100, 0));
```

2. u32 경계 랩

```rust
assert!(!expired(u32::MAX-2, 1, 5));
assert!(expired(u32::MAX-2, 2, 5));
```

### 실무 적용 및 범위

MCU tick의 wrap-around를 지나도 timeout을 판정하는 순수 모델입니다.

## 176. 두 점을 이용한 선형 보정

두 원시 입력과 대응 측정값으로 선형 보간을 정의합니다. raw0 < raw1과 입력 구간 포함을 확인하고 i128 중간값으로 곱셈을 수행합니다. 정수 나눗셈은 0 방향 절삭이며 구간 밖 외삽은 거절합니다.

### 구현

```rust
pub fn interpolate(raw: i32, raw0: i32, raw1: i32, y0: i32, y1: i32) -> Option<i32> {
    if raw0 >= raw1 || raw < raw0 || raw > raw1 { return None; }
    let dx = i128::from(raw) - i128::from(raw0);
    let span = i128::from(raw1) - i128::from(raw0);
    let dy = i128::from(y1) - i128::from(y0);
    i32::try_from(i128::from(y0) + dx * dy / span).ok()
}
```

### 실행 예제와 기대값

1. 양·음 기울기

```rust
assert_eq!(interpolate(5, 0, 10, 0, 100), Some(50));
assert_eq!(interpolate(5, 0, 10, 100, 0), Some(50));
```

2. 극단점과 입력 거절

```rust
assert_eq!(interpolate(i32::MAX, i32::MIN, i32::MAX, i32::MIN, i32::MAX), Some(i32::MAX));
assert_eq!(interpolate(11,0,10,0,100), None);
assert_eq!(interpolate(0,0,0,0,100), None);
```

### 실무 적용 및 범위

온도, ADC, 전압 센서의 고정점 보정 알고리즘을 검사합니다. 실제 교정 정확도나 계측 불확도는 별도입니다.

## 177. Shmoo 결과의 중심 연결 구간

이 함수는 한 축에서 중심 index를 포함하는 연속 PASS 구간의 양쪽 경계를 찾습니다. 떨어진 PASS island는 합치지 않습니다. 2D shmoo는 행·열마다 같은 분석을 하거나 별도 연결성 분석이 필요합니다.

### 구현

```rust
pub fn connected_pass(samples: &[bool], center: usize) -> Option<(usize, usize)> {
    if !*samples.get(center)? { return None; }
    let mut low = center;
    let mut high = center;
    while low > 0 && samples[low - 1] { low -= 1; }
    while high < samples.len() - 1 && samples[high + 1] { high += 1; }
    Some((low, high))
}
```

### 실행 예제와 기대값

1. 분리된 PASS island

```rust
assert_eq!(connected_pass(&[true,false,true,true,true,false,true],3), Some((2,4)));
assert_eq!(connected_pass(&[true,true],0), Some((0,1)));
```

2. 기준점 실패·빈 배열

```rust
assert_eq!(connected_pass(&[true,false,true],1), None);
assert_eq!(connected_pass(&[],0), None);
```

### 실무 적용 및 범위

전압 또는 타이밍 sweep에서 기준점 주변 연속 마진을 읽습니다. 실제 물리 sweep 측정은 수행하지 않습니다.

## 178. 온도 soak의 안정 창

최근 창의 최솟값과 최댓값을 비교하여 지정 spread 이내인지 확인합니다. 정수 m°C 단위이며 빈 창은 거절합니다. 안정은 정의한 spread에 한정되며 열평형이나 안전성을 보장하지 않습니다.

### 구현

```rust
pub fn stable_window(temperatures_mc: &[i32], max_spread_mc: u32) -> bool {
    let Some(low) = temperatures_mc.iter().min() else { return false; };
    let high = temperatures_mc.iter().max().unwrap();
    high.abs_diff(*low) <= max_spread_mc
}
```

### 실행 예제와 기대값

1. 한정된 변동

```rust
assert!(stable_window(&[55000,55100,54950],150));
assert!(!stable_window(&[55000,55100,54950],149));
```

2. 빈 창 및 전체 정수 범위

```rust
assert!(!stable_window(&[],100));
assert!(stable_window(&[0],0));
assert!(stable_window(&[i32::MIN,i32::MAX],u32::MAX));
```

### 실무 적용 및 범위

Soak 측정에서 시험 시작 조건을 재현 가능한 값으로 정의합니다.

## 179. 부트 단계 순서의 최초 불일치

기대 단계와 실제 단계를 같은 index에서 비교하고 최초 불일치 위치를 반환합니다. 관측이 너무 짧거나 너무 길어도 불일치입니다. 임의 부팅 로그의 자동 인식은 포함하지 않습니다.

### 구현

```rust
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum BootStage { Rom, Loader, Dram, Kernel, Userspace }
pub fn first_difference(expected: &[BootStage], observed: &[BootStage]) -> Option<usize> {
    expected.iter().zip(observed).position(|(a,b)| a != b)
        .or_else(|| (expected.len() != observed.len()).then_some(expected.len().min(observed.len())))
}
```

### 실행 예제와 기대값

1. 완료·정상 순서

```rust
use BootStage::*;
let e = [Rom, Loader, Dram, Kernel, Userspace];
assert_eq!(first_difference(&e,&e),None);
```

2. 누락·순서 오류·추가 단계

```rust
use BootStage::*;
let e=[Rom, Loader, Dram, Kernel];
assert_eq!(first_difference(&e,&[Rom,Loader]),Some(2));
assert_eq!(first_difference(&e,&[Rom,Dram,Loader,Kernel]),Some(1));
assert_eq!(first_difference(&[Rom],&[Rom,Loader]),Some(1));
```

### 실무 적용 및 범위

BootROM, 초기 로더, DRAM, 커널 진입 등의 정규화된 시험 단계 순서를 검사하는 모델입니다.

## 180. PASS/FAIL/SKIP/ERROR와 완결성

시험별 상태에는 실행 실패 ERROR와 미실행 SKIP이 있습니다. 전체 합격 정책은 필요한 시험 개수가 정확히 일치하고 모두 PASS일 때만 true입니다. 빈 필수 시험은 성공으로 처리하지 않습니다.

### 구현

```rust
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Verdict { Pass, Fail, Skip, Error }
pub fn all_required_pass(expected_count: usize, observed: &[Verdict]) -> bool {
    expected_count > 0 && observed.len() == expected_count
        && observed.iter().all(|v| *v == Verdict::Pass)
}
```

### 실행 예제와 기대값

1. 정확히 완료

```rust
use Verdict::*;
assert!(all_required_pass(2,&[Pass,Pass]));
```

2. 누락·실패·오류·미실행

```rust
use Verdict::*;
for v in [Fail,Skip,Error] { assert!(!all_required_pass(2,&[Pass,v])); }
assert!(!all_required_pass(2,&[Pass]));
assert!(!all_required_pass(1,&[Pass,Pass]));
assert!(!all_required_pass(0,&[]));
```

### 실무 적용 및 범위

실험 자동화의 종료 코드와 실제 검사 완결성을 구분하는 기준입니다.
