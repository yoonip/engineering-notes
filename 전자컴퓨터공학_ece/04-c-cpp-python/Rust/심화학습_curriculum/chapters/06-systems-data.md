# 시스템 데이터·바이트·프로토콜·검증

[전체 학습 목록](../README.md) · [실행 소스](../src/ch06.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 51. 엔디언과 바이트 표현

정수의 숫자값과 메모리에 배치된 바이트 순서를 구분합니다. from_le_bytes와 from_be_bytes는 호스트 엔디언과 무관하게 해석합니다.

### 구현과 문법

```rust
fn decode_le(b:[u8;4])->u32{u32::from_le_bytes(b)}
fn encode_be(x:u32)->[u8;4]{x.to_be_bytes()}
```

### 실제 실행 예제

1. Little endian

```rust
assert_eq!(decode_le([0x78,0x56,0x34,0x12]),0x12345678);
assert_eq!(decode_le([0;4]),0);
```

2. Big endian 왕복

```rust
for x in [0,1,0x12345678,u32::MAX]{
    assert_eq!(u32::from_be_bytes(encode_be(x)),x);
}
assert_eq!(encode_be(0x12345678),[0x12,0x34,0x56,0x78]);
```

### 실무 적용과 범위

PCIe·통신 헤더·파일 포맷의 바이트 순서를 명시합니다.

## 52. 정렬과 align-up

정렬 경계를 올림할 때 나눗셈 나머지로 필요한 증가량을 계산하고 덧셈 오버플로를 검사합니다. 여기서는 0이 아닌 2의 거듭제곱 정렬만 허용합니다.

### 구현과 문법

```rust
fn align_up(x:u64,a:u64)->Option<u64>{
    if !a.is_power_of_two(){return None;}
    let rem=x%a;
    if rem==0{Some(x)}else{x.checked_add(a-rem)}
}
```

### 실제 실행 예제

1. 이미 정렬된 값과 올림

```rust
assert_eq!(align_up(4096,4096),Some(4096));
assert_eq!(align_up(4097,4096),Some(8192));
assert_eq!(align_up(0,1),Some(0));
```

2. 오류와 최대값

```rust
assert_eq!(align_up(3,0),None);
assert_eq!(align_up(3,3),None);
assert_eq!(align_up(u64::MAX,4096),None);
```

### 실무 적용과 범위

DMA 버퍼 오프셋·페이지 경계·구조체 배치의 산술 모형입니다.

## 53. 비트 마스크와 상태 플래그

AND는 특정 비트 검사, OR는 설정, AND NOT은 삭제입니다. 값의 비트 위치와 마스크를 구분합니다.

### 구현과 문법

```rust
fn contains(word:u32,mask:u32)->bool{word&mask==mask}
fn modify(word:u32,set:u32,clear:u32)->Option<u32>{
    if set&clear!=0{return None;}
    Some((word|set)&!clear)
}
```

### 실제 실행 예제

1. 다중 비트 포함 여부

```rust
assert!(contains(0b1101,0b1001));
assert!(!contains(0b0101,0b1001));
```

2. 보존과 충돌

```rust
assert_eq!(modify(0b1010,1,8),Some(0b0011));
assert_eq!(modify(0,2,2),None);
```

### 실무 적용과 범위

레지스터 스냅샷·에러 상태를 검사합니다. 실제 W1C 레지스터에 RMW를 그대로 적용하지 않습니다.

## 54. CRC32와 오류 검출

CRC-32/ISO-HDLC의 반사 다항식 0xEDB88320과 초기/최종 XOR을 사용합니다. CRC는 우발적 오류 검출용이며 암호학적 인증이 아닙니다.

### 구현과 문법

```rust
fn crc32(bytes:&[u8])->u32{
    let mut c=u32::MAX;
    for &b in bytes{
        c^=u32::from(b);
        for _ in 0..8{c=if c&1!=0{(c>>1)^0xedb88320}else{c>>1};}
    }
    !c
}
```

### 실제 실행 예제

1. 표준 확인 벡터

```rust
assert_eq!(crc32(b"123456789"),0xcbf43926);
assert_eq!(crc32(b""),0);
```

2. 단일 비트 오류 주입

```rust
let original=*b"DMA";
for i in 0..24{
    let mut mutated=original;mutated[i/8]^=1<<(i%8);
    assert_ne!(crc32(&mutated),crc32(&original));
}
```

### 실무 적용과 범위

송수신 데이터 무결성 회귀 검사에 알려진 벡터와 비트 오류 주입을 사용합니다.

## 55. 바이너리 커서와 부분 읽기

커서는 읽은 위치를 유지합니다. get과 checked_add를 이용해 길이·오버플로를 확인하고 성공 시에만 위치를 갱신합니다.

### 구현과 문법

```rust
struct Cursor<'a>{data:&'a[u8],pos:usize}
impl<'a> Cursor<'a>{
    fn take(&mut self,n:usize)->Option<&'a[u8]>{
        let end=self.pos.checked_add(n)?;
        let part=self.data.get(self.pos..end)?;
        self.pos=end;Some(part)
    }
    fn u16le(&mut self)->Option<u16>{
        let b:[u8;2]=self.take(2)?.try_into().ok()?;
        Some(u16::from_le_bytes(b))
    }
}
```

### 실제 실행 예제

1. 정상 필드 순차 파싱

```rust
let mut c=Cursor{data:&[0x34,0x12,7],pos:0};
assert_eq!(c.u16le(),Some(0x1234));
assert_eq!(c.take(1),Some(&[7][..]));
assert_eq!(c.pos,3);
```

2. 실패 시 위치 유지

```rust
let mut c=Cursor{data:&[1],pos:0};
assert_eq!(c.u16le(),None);
assert_eq!(c.pos,0);
assert_eq!(c.take(1),Some(&[1][..]));
assert_eq!(c.take(usize::MAX),None);
assert_eq!(c.pos,1);
```

### 실무 적용과 범위

가변 길이 바이너리 프로토콜의 헤더와 필드를 읽을 때 불완전 입력을 구분합니다.

## 56. TLV 파싱과 가변 길이

Type-Length-Value에서 각 레코드는 타입 1바이트, 길이 1바이트, 지정 길이 데이터로 정의합니다. 경계를 확인한 뒤 슬라이스를 빌립니다.

### 구현과 문법

```rust
fn parse(mut data:&[u8])->Option<Vec<(u8,&[u8])>>{
    let mut out=vec![];
    while !data.is_empty(){
        let h=data.get(..2)?;let end=2+usize::from(h[1]);
        out.push((h[0],data.get(2..end)?));
        data=data.get(end..)?;
    }
    Some(out)
}
```

### 실제 실행 예제

1. 여러 필드와 0 길이

```rust
assert_eq!(parse(&[1,2,9,8,2,0]),Some(vec![(1,&[9,8][..]),(2,&[][..])]));
assert_eq!(parse(&[]),Some(vec![]));
```

2. 잘린 헤더와 데이터

```rust
assert_eq!(parse(&[1]),None);
assert_eq!(parse(&[1,3,9]),None);
```

### 실무 적용과 범위

장치 진단 패킷의 가변 필드를 처리하는 축소 포맷입니다. 특정 표준 TLV와 동일하지 않습니다.

## 57. 순환 시퀀스와 모듈러 차이

u16 시퀀스 번호의 wrapping_sub는 2^16을 법으로 한 차이입니다. 반 범위보다 작은 양의 차이만 미래로 간주하는 계약을 사용하며, 정확히 반 범위는 모호합니다.

### 구현과 문법

```rust
fn newer(a:u16,b:u16)->Option<bool>{
    let d=a.wrapping_sub(b);
    if d==32768{None}else{Some(d!=0 && d<32768)}
}
```

### 실제 실행 예제

1. 일반 순서

```rust
assert_eq!(newer(10,9),Some(true));
assert_eq!(newer(9,10),Some(false));
assert_eq!(newer(9,9),Some(false));
```

2. 랩과 모호한 경계

```rust
assert_eq!(newer(0,65535),Some(true));
assert_eq!(newer(65535,0),Some(false));
assert_eq!(newer(32768,0),None);
```

### 실무 적용과 범위

패킷 순서 판정의 모델입니다. 실제 프로토콜의 윈도우·재전송 규약을 별도로 확인해야 합니다.

## 58. 타임아웃과 재시도 예산

재시도 횟수와 시간 제한을 별도 계약으로 두고 무한 반복을 막습니다. 이 예는 실제 시계가 아니라 시도 횟수로 제한하는 결정적 모형입니다.

### 구현과 문법

```rust
#[derive(Debug,PartialEq,Eq)]
enum Status{Ready,Busy,Fatal}
fn poll(xs:&[Status],budget:usize)->Result<usize,&'static str>{
    for (i,s) in xs.iter().take(budget).enumerate(){
        match s{Status::Ready=>return Ok(i+1),Status::Fatal=>return Err("fatal"),Status::Busy=>{}}
    }
    Err("timeout")
}
```

### 실제 실행 예제

1. 일시 상태 뒤 성공

```rust
assert_eq!(poll(&[Status::Busy,Status::Ready],2),Ok(2));
```

2. 예산 소진과 영구 오류

```rust
assert_eq!(poll(&[Status::Busy,Status::Ready],1),Err("timeout"));
assert_eq!(poll(&[Status::Fatal,Status::Ready],3),Err("fatal"));
assert_eq!(poll(&[Status::Ready],0),Err("timeout"));
```

### 실무 적용과 범위

검증 루프에서 일시 오류와 영구 오류를 분리하고 반복 실패를 기록합니다.

## 59. Read-modify-write와 W1C 모델

일반 설정 비트는 읽고 수정 후 쓸 수 있지만 W1C는 1을 쓰면 상태 비트가 지워집니다. 같은 쓰기값이라도 레지스터 계약에 따라 결과가 다릅니다.

### 구현과 문법

```rust
fn normal_write(_old:u8,value:u8)->u8{value}
fn w1c(old:u8,value:u8)->u8{old&!value}
fn clear_one(old:u8,mask:u8)->u8{w1c(old,mask)}
```

### 실제 실행 예제

1. 일반 쓰기와 W1C 비교

```rust
assert_eq!(normal_write(0b11,0b01),0b01);
assert_eq!(w1c(0b11,0b01),0b10);
```

2. RMW가 잘못된 반례

```rust
let old=0b11;let desired=0b01;
assert_eq!(clear_one(old,desired),0b10);
assert_eq!(w1c(old,old|desired),0); // 읽은 다른 상태 비트도 지움
```

### 실무 적용과 범위

장치 매뉴얼을 읽고 예약 비트 및 쓰기 부작용을 모델화합니다. 실제 주소에 접근하지 않습니다.

## 60. DMA 디스크립터의 주소·길이 모델

주소, 길이, 버퍼 끝 경계를 확인합니다. 길이가 0인 요청은 이 모형에서 거절하고, 주소의 정렬·덧셈 오버플로를 검사합니다.

### 구현과 문법

```rust
fn valid(addr:u64,len:u64,base:u64,capacity:u64,alignment:u64)->bool{
    if len==0||addr<base||!alignment.is_power_of_two()||!addr.is_multiple_of(alignment){return false;}
    match (addr.checked_add(len),base.checked_add(capacity)){
        (Some(end),Some(limit))=>end<=limit,
        _=>false,
    }
}
```

### 실제 실행 예제

1. 정상 및 끝 경계

```rust
assert!(valid(0x1000,0x100,0x1000,0x1000,64));
assert!(valid(0x1fc0,64,0x1000,0x1000,64));
assert!(!valid(0x1fc0,65,0x1000,0x1000,64));
```

2. 잘못된 디스크립터

```rust
assert!(!valid(0x1001,64,0x1000,4096,64));
assert!(!valid(0x1000,0,0x1000,4096,64));
assert!(!valid(u64::MAX-3,8,u64::MAX-3,3,1));
```

### 실무 적용과 범위

호스트 검증 프로그램에서 실제 DMA 제출 전 입력 계약을 점검합니다. 매핑·IOMMU·캐시 일관성은 별도 검증입니다.

