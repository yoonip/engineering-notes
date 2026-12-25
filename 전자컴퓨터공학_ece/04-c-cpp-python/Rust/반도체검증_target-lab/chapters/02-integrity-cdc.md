# 비트 무결성·ECC·패턴·CDC 모델

[목차](../README.md) · [실행 소스](../src/ch02.rs) · [검증 기록](../VALIDATION.md)

아래 구현과 두 가지 검사 묶음을 동일한 no_std 라이브러리의 호스트 테스트에서 사용합니다. 코드는 값을 계산하는 모델이며 실물 장치를 접근하지 않습니다.

## 162. Gray code 인코딩과 전이 비트 수

Gray code는 binary 값을 x XOR (x>>1)로 인코딩합니다. 같은 폭의 순환 카운터에서 인접 값의 Gray code는 한 비트가 바뀝니다. 실제 CDC에서는 동기화기, 지연 제약, 메타안정성이 별도입니다.

### 구현

```rust
pub fn gray(binary: u8) -> u8 { binary ^ (binary >> 1) }
pub fn binary(gray: u8) -> u8 {
    let mut value = gray;
    value ^= value >> 1;
    value ^= value >> 2;
    value ^= value >> 4;
    value
}
```

### 실행 예제와 기대값

1. 8비트 전체 왕복

```rust
for n in 0_u8..=255 { assert_eq!(binary(gray(n)), n); }
```

2. 랩어라운드 포함 한 비트 전이

```rust
for n in 0_u8..=255 {
    assert_eq!((gray(n) ^ gray(n.wrapping_add(1))).count_ones(), 1);
}
```

### 실무 적용 및 범위

비동기 FIFO 포인터 인코딩의 수학적 성질을 독립적인 전수 검사로 확인합니다.

## 163. 짝수 패리티와 검출 범위

even_parity_bit는 데이터의 1 비트 개수가 홀수일 때 1을 반환하여 합친 개수를 짝수로 만듭니다. 한 비트 오류는 검출하지만 짝수 개 비트가 뒤집히면 검출하지 못할 수 있습니다.

### 구현

```rust
pub fn even_parity_bit(data: u8) -> bool { !data.count_ones().is_multiple_of(2) }
pub fn parity_ok(data: u8, bit: bool) -> bool { even_parity_bit(data) == bit }
```

### 실행 예제와 기대값

1. 정상과 모든 단일 비트 오류

```rust
for x in 0_u8..=255 {
    let p = even_parity_bit(x);
    assert!(parity_ok(x, p));
    for k in 0..8 { assert!(!parity_ok(x ^ (1 << k), p)); }
    assert!(!parity_ok(x, !p));
}
```

2. 두 비트 오류의 한계

```rust
let x = 0xa5; let p = even_parity_bit(x);
assert!(parity_ok(x ^ 0b11, p));
```

### 실무 적용 및 범위

버스 데이터 및 작은 통신 프레임의 오류 검출 원리를 실험합니다.

## 164. Hamming(7,4)의 syndrome과 정정

1 기반 위치 1·2·4는 패리티이고 3·5·6·7은 데이터입니다. syndrome은 오류 위치를 나타냅니다. 7비트 코드에 단일 오류만 있다는 조건에서 정정합니다. 2비트 오류까지 정정한다는 의미는 아닙니다.

### 구현

```rust
pub fn hamming_encode(data: u8) -> Option<u8> {
    if data > 15 { return None; }
    let mut code = 0_u8;
    for (i, position) in [3, 5, 6, 7].into_iter().enumerate() {
        code |= ((data >> i) & 1) << (position - 1);
    }
    for p in [1_u8, 2, 4] {
        let mut parity = 0;
        for pos in 1..=7 { if pos & p != 0 { parity ^= (code >> (pos - 1)) & 1; } }
        code |= parity << (p - 1);
    }
    Some(code)
}
pub fn syndrome(code: u8) -> u8 {
    let mut s = 0;
    for pos in 1..=7 { if (code >> (pos - 1)) & 1 != 0 { s ^= pos; } }
    s
}
pub fn hamming_data(code: u8) -> u8 {
    let mut data = 0;
    for (i, pos) in [3, 5, 6, 7].into_iter().enumerate() {
        data |= ((code >> (pos - 1)) & 1) << i;
    }
    data
}
pub fn hamming_decode(code: u8) -> Option<u8> {
    if code > 127 { return None; }
    let s = syndrome(code);
    let corrected = if s == 0 { code } else { code ^ (1 << (s - 1)) };
    Some(hamming_data(corrected))
}
```

### 실행 예제와 기대값

1. 16개 입력의 정상 코드워드

```rust
for x in 0..16 {
    let code = hamming_encode(x).unwrap();
    assert_eq!(syndrome(code), 0);
    assert_eq!(hamming_decode(code), Some(x));
}
assert_eq!(hamming_encode(16), None);
```

2. 16×7 단일 오류 정정

```rust
for x in 0..16 {
    let code = hamming_encode(x).unwrap();
    for bit in 0..7 { assert_eq!(hamming_decode(code ^ (1 << bit)), Some(x)); }
}
assert_eq!(hamming_decode(128), None);
```

### 실무 적용 및 범위

ECC의 단일 비트 정정 성질과 다중 비트 오류 한계를 이해하는 기준 모델입니다.

## 165. SECDED 확장 Hamming 코드

Hamming 7비트에 전체 짝수 패리티를 한 비트 추가합니다. syndrome과 전체 패리티를 결합해 오류 없음·단일 오류 정정·두 비트 오류 검출을 구분합니다. 3비트 이상 오류는 잘못 정정될 수 있습니다.

### 구현

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Ecc { Clean(u8), Corrected(u8), DoubleError }
pub fn secded_encode(data: u8) -> Option<u8> {
    let code = super::topic_164::hamming_encode(data)?;
    Some(code | ((code.count_ones() as u8 & 1) << 7))
}
pub fn secded_decode(code: u8) -> Ecc {
    let low = code & 0x7f;
    let s = super::topic_164::syndrome(low);
    let odd = !code.count_ones().is_multiple_of(2);
    match (s, odd) {
        (0, false) => Ecc::Clean(super::topic_164::hamming_data(low)),
        (0, true) => Ecc::Corrected(super::topic_164::hamming_data(low)),
        (_, false) => Ecc::DoubleError,
        (_, true) => Ecc::Corrected(super::topic_164::hamming_decode(low).unwrap()),
    }
}
```

### 실행 예제와 기대값

1. 16개 원본과 128개 단일 오류

```rust
for x in 0..16 {
    let c = secded_encode(x).unwrap();
    assert_eq!(secded_decode(c), Ecc::Clean(x));
    for b in 0..8 { assert_eq!(secded_decode(c ^ (1 << b)), Ecc::Corrected(x)); }
}
```

2. 16×28 두 비트 오류 검출

```rust
for x in 0..16 {
    let c = secded_encode(x).unwrap();
    for a in 0..8 { for b in a+1..8 {
        assert_eq!(secded_decode(c ^ (1 << a) ^ (1 << b)), Ecc::DoubleError);
    }}
}
```

### 실무 적용 및 범위

메모리 ECC의 single-error correction, double-error detection을 작은 코드워드로 확인합니다. 실제 DDR ECC 구성은 별도입니다.

## 166. 31비트 PRBS의 비트 순서와 기준 모델

31비트 상태에서 가장 높은 비트를 출력하고 새 비트는 위치 30과 27의 XOR로 계산한 후 왼쪽으로 이동합니다. 이 예의 수열은 이 비트 순서와 seed로 정의하며 다른 장비의 polarity·bit order와 맞는지는 별도 검증해야 합니다. 0 상태는 제외합니다.

### 구현

```rust
pub struct Prbs31(u32);
impl Prbs31 {
    pub fn new(seed: u32) -> Option<Self> {
        if seed == 0 || seed > 0x7fff_ffff { None } else { Some(Self(seed)) }
    }
    pub fn step(&mut self) -> bool {
        let out = self.0 >> 30 & 1;
        let new = out ^ ((self.0 >> 27) & 1);
        self.0 = ((self.0 << 1) & 0x7fff_ffff) | new;
        out != 0
    }
}
```

### 실행 예제와 기대값

1. 정의한 seed의 초기 출력

```rust
let mut p = Prbs31::new(0x7fff_ffff).unwrap();
for _ in 0..31 { assert!(p.step()); }
assert!(!p.step()); assert!(!p.step());
```

2. 독립 배열 상태 모델 1024번 비교

```rust
let seed = 0x12345678;
let mut p = Prbs31::new(seed).unwrap();
let mut bits = [false; 31];
for (i, b) in bits.iter_mut().enumerate() { *b = seed & (1 << (30-i)) != 0; }
for _ in 0..1024 {
    assert_eq!(p.step(), bits[0]);
    let feedback = bits[0] ^ bits[3];
    bits.rotate_left(1); bits[30] = feedback;
}
assert!(Prbs31::new(0).is_none());
```

### 실무 적용 및 범위

SerDes BERT 패턴과 호스트 기준 패턴을 비교할 때 다항식뿐 아니라 상태 방향과 출력 비트 순서를 기록합니다.

## 167. 비트 오류 수와 데이터 길이의 검증

기대 바이트와 관측 바이트를 XOR한 후 1 비트를 세면 오류 비트 수를 계산합니다. 길이가 다르면 BER 분모를 신뢰할 수 없어 별도 오류로 처리합니다.

### 구현

```rust
pub fn bit_errors(expected: &[u8], observed: &[u8]) -> Option<(u128, u128)> {
    if expected.len() != observed.len() { return None; }
    let errors = expected.iter().zip(observed)
        .map(|(&a, &b)| u128::from((a ^ b).count_ones())).sum();
    Some((errors, expected.len() as u128 * 8))
}
```

### 실행 예제와 기대값

1. 오류 비트와 총 비트

```rust
assert_eq!(bit_errors(&[0,255], &[3,254]), Some((3,16)));
assert_eq!(bit_errors(&[9], &[9]), Some((0,8)));
```

2. 빈 입력과 길이 불일치

```rust
assert_eq!(bit_errors(&[], &[]), Some((0,0)));
assert_eq!(bit_errors(&[1], &[1,2]), None);
```

### 실무 적용 및 범위

DMA/SerDes 테스트의 오류 비트 수를 집계하는 호스트 기준입니다. 실제 BER은 링크의 전송 비트 수와 장비 오류 검출 조건이 필요합니다.
