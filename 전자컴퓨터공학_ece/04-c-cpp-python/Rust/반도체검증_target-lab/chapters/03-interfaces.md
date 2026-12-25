# 인터페이스 프로토콜과 상태 검증

[목차](../README.md) · [실행 소스](../src/ch03.rs) · [검증 기록](../VALIDATION.md)

아래 구현과 두 가지 검사 묶음을 동일한 no_std 라이브러리의 호스트 테스트에서 사용합니다. 코드는 값을 계산하는 모델이며 실물 장치를 접근하지 않습니다.

## 168. AXI4 INCR의 4KiB 경계 모델

AXI4 INCR에서 4KiB 경계를 가로지르지 않아야 합니다. 여기서는 시작 주소가 beat 폭에 정렬된 경우, beat 수 1~256, 폭 1~128바이트인 산술 부분집합만 모델링합니다. 실제 AXI의 unaligned·WSTRB·버스 폭 제약은 추가 검토 대상입니다.

### 구현

```rust
pub fn incr_burst_ok(address: u64, beats: u16, beat_bytes: u16) -> bool {
    if !(1..=256).contains(&beats) || !beat_bytes.is_power_of_two()
        || beat_bytes > 128 || !address.is_multiple_of(u64::from(beat_bytes)) {
        return false;
    }
    let length = u64::from(beats) * u64::from(beat_bytes);
    address.checked_add(length - 1).is_some_and(|last| address / 4096 == last / 4096)
}
```

### 실행 예제와 기대값

1. 한 페이지의 마지막 beat

```rust
assert!(incr_burst_ok(0x0ff0, 4, 4));
assert!(!incr_burst_ok(0x0ff0, 5, 4));
```

2. 길이·정렬·폭 조건

```rust
assert!(incr_burst_ok(0x1000, 256, 16));
assert!(!incr_burst_ok(0x1000, 257, 16));
assert!(!incr_burst_ok(0x1001, 1, 4));
assert!(!incr_burst_ok(0x1000, 1, 0));
```

### 실무 적용 및 범위

버스트 요청의 잘못된 경계를 제출 전에 찾습니다. Arm AMBA AXI IHI 0022H A3.4.1을 참고합니다.

## 169. READY/VALID의 stalled payload 모니터

한 사이클의 valid=1 ready=0은 아직 전송되지 않은 상태입니다. 다음 사이클에서도 valid와 payload를 유지해야 한다는 조건을 모니터링합니다. 전송 카운트는 두 신호가 모두 1인 순간만 증가합니다.

### 구현

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Violation { ValidDropped, PayloadChanged, CounterOverflow }
#[derive(Default)]
pub struct Monitor { stalled: Option<u32>, transfers: u64 }
impl Monitor {
    pub fn observe(&mut self, valid: bool, ready: bool, payload: u32) -> Result<(), Violation> {
        if let Some(last) = self.stalled {
            if !valid { return Err(Violation::ValidDropped); }
            if last != payload { return Err(Violation::PayloadChanged); }
        }
        if valid && ready {
            self.transfers = self.transfers.checked_add(1).ok_or(Violation::CounterOverflow)?;
        }
        self.stalled = (valid && !ready).then_some(payload);
        Ok(())
    }
    pub fn transfers(&self) -> u64 { self.transfers }
}
```

### 실행 예제와 기대값

1. 스톨 뒤 전송

```rust
let mut m = Monitor::default();
m.observe(true, false, 7).unwrap();
m.observe(true, false, 7).unwrap();
assert_eq!(m.transfers(), 0);
m.observe(true, true, 7).unwrap();
m.observe(true, true, 8).unwrap();
assert_eq!(m.transfers(), 2);
```

2. stalled payload와 valid 오류

```rust
let mut m = Monitor::default();
m.observe(true, false, 7).unwrap();
assert_eq!(m.observe(true, true, 8), Err(Violation::PayloadChanged));
assert_eq!(m.observe(false, true, 7), Err(Violation::ValidDropped));
```

### 실무 적용 및 범위

ILA에서 추출한 AXI 또는 일반 ready/valid 트레이스의 프로토콜 오류를 분석하는 기준 모델입니다. 실제 캡처나 CDC는 수행하지 않습니다.

## 170. AXI-Lite AW/W 독립 핸드셰이크 조립

주소와 쓰기 데이터는 별도 채널입니다. 이 모델은 최대 한 개의 outstanding 주소와 데이터만 저장하고 둘 다 받은 때 트랜잭션을 조립합니다. 이미 보관한 채널의 추가 핸드셰이크는 프로토콜 모델의 용량 오류입니다.

### 구현

```rust
#[derive(Default)]
pub struct WriteAssembler { aw: Option<u32>, w: Option<u32> }
impl WriteAssembler {
    pub fn accept(&mut self, aw: Option<u32>, w: Option<u32>) -> Result<Option<(u32,u32)>, &'static str> {
        if (aw.is_some() && self.aw.is_some()) || (w.is_some() && self.w.is_some()) {
            return Err("occupied channel");
        }
        if aw.is_some() { self.aw = aw; }
        if w.is_some() { self.w = w; }
        if let (Some(a), Some(d)) = (self.aw, self.w) {
            self.aw = None; self.w = None;
            Ok(Some((a,d)))
        } else { Ok(None) }
    }
}
```

### 실행 예제와 기대값

1. 주소 먼저·데이터 먼저·동시

```rust
let mut a = WriteAssembler::default();
assert_eq!(a.accept(Some(4), None), Ok(None));
assert_eq!(a.accept(None, Some(9)), Ok(Some((4,9))));
assert_eq!(a.accept(None, Some(7)), Ok(None));
assert_eq!(a.accept(Some(8), None), Ok(Some((8,7))));
assert_eq!(a.accept(Some(0), Some(1)), Ok(Some((0,1))));
```

2. 보관 중 동일 채널 중복

```rust
let mut a = WriteAssembler::default();
a.accept(Some(4), None).unwrap();
assert_eq!(a.accept(Some(5), None), Err("occupied channel"));
assert_eq!(a.accept(None, Some(9)), Ok(Some((4,9))));
```

### 실무 적용 및 범위

주소가 먼저, 데이터가 먼저, 동시에 오는 순서를 각각 검사합니다. 실제 AXI-Lite slave의 B 응답, WSTRB 및 여러 outstanding 구현은 포함하지 않습니다.

## 171. UART 8N1의 비트 프레임

8N1의 단순 논리 모델은 시작 0, 데이터 LSB-first 8비트, 정지 1로 구성됩니다. 수신기는 시작 및 정지 비트를 검사합니다. 실제 baud rate, oversampling, 잡음, timing은 별도입니다.

### 구현

```rust
pub fn uart_frame(byte: u8) -> [bool; 10] {
    let mut bits = [false; 10];
    for i in 0..8 { bits[i+1] = byte & (1 << i) != 0; }
    bits[9] = true;
    bits
}
pub fn uart_decode(bits: [bool; 10]) -> Option<u8> {
    if bits[0] || !bits[9] { return None; }
    let mut byte = 0;
    for (i, b) in bits[1..9].iter().enumerate() { if *b { byte |= 1 << i; } }
    Some(byte)
}
```

### 실행 예제와 기대값

1. 전체 256개 값 왕복

```rust
for x in 0_u8..=255 { assert_eq!(uart_decode(uart_frame(x)), Some(x)); }
assert_eq!(uart_frame(1), [false,true,false,false,false,false,false,false,false,true]);
```

2. 시작·정지 비트 오류

```rust
let mut b = uart_frame(0x55); b[0] = true;
assert_eq!(uart_decode(b), None);
let mut b = uart_frame(0x55); b[9] = false;
assert_eq!(uart_decode(b), None);
```

### 실무 적용 및 범위

MCU UART의 수신 데이터와 논리 분석기 비트열을 비교하는 작은 기준 모델입니다.

## 172. I2C 7비트 주소와 R/W 비트

일반 7비트 주소의 첫 바이트 형식은 주소를 한 비트 왼쪽으로 이동하고 R/W 비트를 결합합니다. 이 예제는 형식만 다루며 예약 주소·10비트 주소·ACK는 검증하지 않습니다.

### 구현

```rust
pub fn address_byte(address: u8, read: bool) -> Option<u8> {
    if address >= 128 { None } else { Some((address << 1) | u8::from(read)) }
}
pub fn decode_address(raw: u8) -> (u8, bool) { (raw >> 1, raw & 1 != 0) }
```

### 실행 예제와 기대값

1. known vector

```rust
assert_eq!(address_byte(0x50, false), Some(0xa0));
assert_eq!(address_byte(0x50, true), Some(0xa1));
```

2. 전체 인코딩과 폭 초과

```rust
for a in 0..128 { for r in [false, true] {
    assert_eq!(decode_address(address_byte(a,r).unwrap()), (a,r));
}}
assert_eq!(address_byte(128, false), None);
```

### 실무 적용 및 범위

주소 0x50과 버스에 보이는 0xa0/0xa1을 혼동하지 않도록 인코딩을 확인합니다.

## 173. SPI CPOL/CPHA와 샘플링 에지

CPOL은 클록 idle 수준이고 CPHA는 leading edge에서 샘플링할지 trailing edge에서 샘플링할지 정합니다. 이 함수는 4개 모드의 샘플링 에지만 모델링합니다.

### 구현

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Edge { Rising, Falling }
pub fn spi_sample_edge(mode: u8) -> Option<Edge> {
    if mode > 3 { return None; }
    let cpol = mode & 2 != 0;
    let cpha = mode & 1 != 0;
    Some(if cpol == cpha { Edge::Rising } else { Edge::Falling })
}
```

### 실행 예제와 기대값

1. CPOL=0의 두 모드

```rust
assert_eq!(spi_sample_edge(0), Some(Edge::Rising));
assert_eq!(spi_sample_edge(1), Some(Edge::Falling));
```

2. CPOL=1과 잘못된 값

```rust
assert_eq!(spi_sample_edge(2), Some(Edge::Falling));
assert_eq!(spi_sample_edge(3), Some(Edge::Rising));
assert_eq!(spi_sample_edge(4), None);
```

### 실무 적용 및 범위

SPI 모드 설정 오류로 수신 비트가 밀리는 문제의 논리적 설정을 점검합니다.
