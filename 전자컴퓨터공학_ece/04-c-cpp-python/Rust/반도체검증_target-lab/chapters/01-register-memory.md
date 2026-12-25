# 레지스터와 메모리 계약

[목차](../README.md) · [실행 소스](../src/ch01.rs) · [검증 기록](../VALIDATION.md)

아래 구현과 두 가지 검사 묶음을 동일한 no_std 라이브러리의 호스트 테스트에서 사용합니다. 코드는 값을 계산하는 모델이며 실물 장치를 접근하지 않습니다.

## 156. 접근 폭과 정렬된 레지스터 오프셋

물리 주소를 임의로 역참조하지 않고 접근 폭, 오프셋 정렬, 영역 경계, 주소 계산의 오버플로를 먼저 확인합니다. 이 함수의 주소는 모델 값이며 접근이 허용된 실제 매핑을 보장하지 않습니다.

### 구현

```rust
pub fn access_address(base: u64, size: u64, offset: u64, width: u64) -> Option<u64> {
    if !matches!(width, 1 | 2 | 4 | 8) { return None; }
    let address = base.checked_add(offset)?;
    let end = offset.checked_add(width)?;
    // half-open 범위 [offset, offset+width)가 영역 안에 있어야 합니다.
    if end > size || !address.is_multiple_of(width) { return None; }
    base.checked_add(size)?;
    Some(address)
}
```

### 실행 예제와 기대값

1. 정렬된 접근과 끝 경계

```rust
assert_eq!(access_address(0x1000, 16, 12, 4), Some(0x100c));
assert_eq!(access_address(0x1000, 16, 16, 1), None);
```

2. 지원하지 않는 폭과 주소 오버플로

```rust
assert_eq!(access_address(0x1000, 16, 2, 4), None);
assert_eq!(access_address(0x1000, 16, 0, 3), None);
assert_eq!(access_address(u64::MAX - 3, 8, 0, 1), None);
```

### 실무 적용 및 범위

PCIe BAR와 SoC 레지스터 블록에 접근하기 전 주소 계산의 오류를 차단하는 호스트 또는 펌웨어 검증 로직입니다.

## 157. 리셋값 비교와 무시해야 할 비트

레지스터의 리셋값을 전체 워드로 단순 비교하면 예약 또는 변동 비트가 오검출될 수 있습니다. care_mask가 1인 비트만 판정하고 불일치 마스크를 반환합니다.

### 구현

```rust
pub fn reset_mismatch(observed: u32, expected: u32, care_mask: u32) -> u32 {
    (observed ^ expected) & care_mask
}
```

### 실행 예제와 기대값

1. 비교 제외 비트

```rust
assert_eq!(reset_mismatch(0xab12, 0x0012, 0x00ff), 0);
assert_eq!(reset_mismatch(0x0013, 0x0012, 0x00ff), 1);
```

2. 불일치 위치

```rust
assert_eq!(reset_mismatch(0xffff, 0, 0x00f0), 0x00f0);
assert_eq!(reset_mismatch(u32::MAX, 0, 0), 0);
```

### 실무 적용 및 범위

POR 및 warm reset 후 문서에서 비교 가능한 비트의 기대 상태를 검증합니다. care_mask 자체는 해당 장치 문서에서 정해야 합니다.

## 158. RW·RO·예약 비트의 쓰기 정책

이 가상 레지스터 계약에서는 RW 비트만 소프트웨어가 변경할 수 있고 나머지는 원래 값을 유지합니다. 쓰려는 mask가 허용 범위를 벗어나면 실패합니다. W1C나 self-clearing 비트에는 별도 모델이 필요합니다.

### 구현

```rust
pub fn masked_update(old: u32, writable: u32, mask: u32, value: u32) -> Option<u32> {
    if mask & !writable != 0 || value & !mask != 0 { return None; }
    Some((old & !mask) | value)
}
```

### 실행 예제와 기대값

1. 선택된 RW 비트만 수정

```rust
assert_eq!(masked_update(0xa5, 0x0f, 0x03, 0x02), Some(0xa6));
assert_eq!(masked_update(0x55, 0x0f, 0, 0), Some(0x55));
```

2. 예약 비트 변경 시도와 필드 초과

```rust
assert_eq!(masked_update(0, 0x0f, 0x10, 0x10), None);
assert_eq!(masked_update(0, 0x0f, 0x03, 0x04), None);
```

### 실무 적용 및 범위

드라이버가 레지스터의 정의되지 않은 비트를 잘못 변경하지 않는지 검사합니다.

## 159. 부호 있는 비트 필드의 sign extension

폭 w의 2의 보수 비트 필드는 가장 높은 비트가 부호입니다. 64비트의 중간 표현으로 부호를 복원하면 w=32를 포함해 시프트가 정의됩니다.

### 구현

```rust
pub fn signed_field(word: u32, shift: u32, width: u32) -> Option<i32> {
    if width == 0 || shift >= 32 || width > 32 - shift { return None; }
    let raw = (u64::from(word) >> shift) & ((1_u64 << width) - 1);
    let signed = if raw & (1_u64 << (width - 1)) != 0 {
        raw as i64 - (1_i64 << width)
    } else {
        raw as i64
    };
    i32::try_from(signed).ok()
}
```

### 실행 예제와 기대값

1. 8비트 필드의 부호

```rust
assert_eq!(signed_field(0x0000_8000, 8, 8), Some(-128));
assert_eq!(signed_field(0x0000_7f00, 8, 8), Some(127));
```

2. 전체 워드와 잘못된 범위

```rust
assert_eq!(signed_field(0x8000_0000, 0, 32), Some(i32::MIN));
assert_eq!(signed_field(0, 31, 2), None);
assert_eq!(signed_field(0, 0, 0), None);
```

### 실무 적용 및 범위

ADC·온도 보정·장치 상태 필드의 signed 해석과 raw 레지스터 값을 구분합니다.

## 160. 상태 필드와 예약 인코딩

숫자 상태를 enum으로 해석할 때 예약값을 정상 상태로 임의 변환하지 않습니다. 가능한 raw 값과 인코딩 규칙을 정확히 정의합니다.

### 구현

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LinkMode { Down, Training, Ready }
pub fn decode_mode(raw: u8) -> Option<LinkMode> {
    match raw {
        0 => Some(LinkMode::Down),
        1 => Some(LinkMode::Training),
        2 => Some(LinkMode::Ready),
        _ => None,
    }
}
pub fn encode_mode(mode: LinkMode) -> u8 {
    match mode { LinkMode::Down => 0, LinkMode::Training => 1, LinkMode::Ready => 2 }
}
```

### 실행 예제와 기대값

1. 정의된 인코딩 왕복

```rust
for n in 0..3 { assert_eq!(encode_mode(decode_mode(n).unwrap()), n); }
```

2. 모든 예약 raw 값 거절

```rust
for n in 3..=255 { assert_eq!(decode_mode(n), None); }
```

### 실무 적용 및 범위

링크 상태, 클록 모드, 부트 상태의 정의된 값과 오류값을 구별합니다.

## 161. BAR aperture와 오프셋 변환

BAR의 모델 범위는 base 이상이며 끝 주소는 포함하지 않습니다. 실제 PCIe BAR 값은 메모리 속성 비트와 64비트 BAR 조합을 별도로 해석해야 합니다.

### 구현

```rust
pub fn bar_offset(base: u64, length: u64, address: u64) -> Option<u64> {
    if length == 0 { return None; }
    let end = base.checked_add(length)?;
    if address < base || address >= end { return None; }
    Some(address - base)
}
```

### 실행 예제와 기대값

1. 정확한 범위 안

```rust
assert_eq!(bar_offset(0x8000, 0x1000, 0x8000), Some(0));
assert_eq!(bar_offset(0x8000, 0x1000, 0x8fff), Some(0xfff));
```

2. 끝·아래 주소·오버플로

```rust
assert_eq!(bar_offset(0x8000, 0x1000, 0x9000), None);
assert_eq!(bar_offset(0x8000, 0x1000, 0x7fff), None);
assert_eq!(bar_offset(u64::MAX, 1, u64::MAX), None);
```

### 실무 적용 및 범위

호스트 주소와 장치 내부 offset을 계산하는 순수 함수입니다. PCIe enumeration이나 실제 BAR 매핑은 수행하지 않습니다.
