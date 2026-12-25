# 저수준 메모리·임베디드·FFI

[전체 학습 목록](../README.md) · [실행 소스](../src/ch09.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 81. 메모리 배치와 repr(C)

Rust 기본 구조체의 필드 배치 순서를 ABI 계약으로 사용하면 안 됩니다. repr(C)는 대상 플랫폼의 C 배치 규칙을 따르며 패딩이 존재할 수 있습니다. 파일 포맷에는 명시적인 바이트 인코딩이 필요합니다.

### 구현과 문법

```rust
use std::mem::{size_of,align_of,offset_of};
#[repr(C)]
struct Record { tag:u8, value:u32 }
#[repr(C)]
struct Bytes { first:u8, second:u8 }
```

### 실제 실행 예제

1. x86-64 Linux C 배치

```rust
assert_eq!(offset_of!(Record,tag),0);
assert_eq!(offset_of!(Record,value),align_of::<u32>());
assert_eq!(size_of::<Record>()%align_of::<Record>(),0);
#[cfg(all(target_arch="x86_64",target_os="linux"))]
assert_eq!((size_of::<Record>(),align_of::<Record>()),(8,4));
```

2. 바이트 필드의 배치

```rust
assert_eq!(size_of::<Bytes>(),2);
assert_eq!(offset_of!(Bytes,second),1);
```

### 실무 적용과 범위

C 드라이버와 교환하는 데이터 구조의 ABI, 정렬, 크기, 오프셋을 검사합니다.

## 82. 배열·슬라이스·주소와 길이

슬라이스의 길이는 원소 수입니다. 바이트 크기는 size_of_val로 계산하며 원소의 타입에 따라 달라집니다. as_ptr은 원시 포인터를 얻지만 유효성이나 소유권을 자동으로 연장하지 않습니다.

### 구현과 문법

```rust
fn sizes<T>(data:&[T])->(usize,usize){(data.len(),std::mem::size_of_val(data))}
fn start<T>(data:&[T])->*const T{data.as_ptr()}
```

### 실제 실행 예제

1. u32와 u8의 byte 수

```rust
assert_eq!(sizes(&[1_u32,2]),(2,8));
assert_eq!(sizes(&[1_u8,2]),(2,2));
```

2. 부분 슬라이스의 시작 위치

```rust
let x=[1_u32,2,3];
assert_eq!(start(&x[1..]),&x[1] as *const u32);
assert_eq!(sizes(&x[3..]),(0,0));
```

### 실무 적용과 범위

DMA 및 C API 경계에서 원소 수와 바이트 수를 혼동하지 않습니다.

## 83. 원시 포인터와 unsafe의 전제조건

원시 포인터 역참조는 unsafe입니다. 아래 안전 래퍼는 유효하고 초기화된 공유 참조로부터 생성한 포인터만 즉시 읽으므로 정렬·수명·읽기 권한을 만족합니다. 임의 주소를 참조로 만드는 예제가 아닙니다.

### 구현과 문법

```rust
fn copy_value(x:&u32)->u32{
    let p:*const u32=x;
    // SAFETY: x에서 유도한 유효하고 정렬된 포인터이며 u32는 Copy입니다.
    unsafe { p.read() }
}
fn replace_value(x:&mut u32,new:u32)->u32{
    let p:*mut u32=x;
    // SAFETY: 배타적 참조에서 유도했으며 동일한 유효 위치만 갱신합니다.
    unsafe { p.replace(new) }
}
```

### 실제 실행 예제

1. 유효한 포인터 읽기

```rust
assert_eq!(copy_value(&0),0);
assert_eq!(copy_value(&u32::MAX),u32::MAX);
```

2. 교체와 이전 값

```rust
let mut x=7;
assert_eq!(replace_value(&mut x,9),7);
assert_eq!(x,9);
```

### 실무 적용과 범위

C API와 장치 메모리 경계에서 unsafe의 전제조건을 명시하는 습관을 익힙니다.

## 84. volatile 접근과 한계

read_volatile과 write_volatile은 컴파일러가 해당 volatile 접근을 없애지 못하도록 합니다. 원자성, CPU 메모리 순서, 캐시 일관성, 장치 프로토콜을 자동 보장하지 않습니다. 아래는 RAM에 대한 학습 모델입니다.

### 구현과 문법

```rust
fn read_model(reg:&u32)->u32{
    // SAFETY: 살아 있는 정렬된 u32의 공유 참조입니다.
    unsafe { std::ptr::read_volatile(reg) }
}
fn write_model(reg:&mut u32,value:u32){
    // SAFETY: 살아 있는 정렬된 u32의 배타적 참조입니다.
    unsafe { std::ptr::write_volatile(reg,value); }
}
```

### 실제 실행 예제

1. RAM에서 읽기

```rust
assert_eq!(read_model(&0xa5a5),0xa5a5);
```

2. RAM에 쓰기

```rust
let mut reg=0_u32;write_model(&mut reg,7);
assert_eq!(read_model(&reg),7);
write_model(&mut reg,u32::MAX);assert_eq!(reg,u32::MAX);
```

### 실무 적용과 범위

실제 MMIO에는 매핑, 접근 폭, 장치 문서와 플랫폼 배리어가 필요합니다. 임의 물리 주소를 접근하지 않습니다.

## 85. MaybeUninit과 초기화 경계

MaybeUninit<T>는 초기화되지 않은 저장소를 표현합니다. assume_init은 완전히 초기화되었다는 증거가 있어야 합니다. write 후에만 값을 읽습니다.

### 구현과 문법

```rust
use std::mem::MaybeUninit;
fn init_word(value:u32)->u32{
    let mut out=MaybeUninit::<u32>::uninit();out.write(value);
    // SAFETY: 바로 위에서 전체 u32를 초기화했습니다.
    unsafe {out.assume_init()}
}
fn init_array<const N:usize>(value:u8)->[u8;N]{
    let mut out=MaybeUninit::<[u8;N]>::uninit();
    out.write([value;N]);
    // SAFETY: 모든 N개 원소를 포함한 배열 전체를 write했습니다.
    unsafe {out.assume_init()}
}
```

### 실제 실행 예제

1. 스칼라 초기화

```rust
assert_eq!(init_word(42),42);
assert_eq!(init_word(u32::MAX),u32::MAX);
```

2. 배열 초기화

```rust
assert_eq!(init_array::<4>(0xaa),[0xaa;4]);
assert_eq!(init_array::<0>(0),[]);
```

### 실무 적용과 범위

C의 출력 파라미터나 드라이버에서 읽어오는 구조체를 안전한 경계로 감쌀 때 중요합니다.

## 86. C ABI와 실제 C 함수 호출

extern C는 C 호출 규약을 지정합니다. ABI 경계에서는 고정폭 정수와 C 호환 타입을 사용하고 소유권·포인터 수명을 별도로 정합니다. 이 예에서는 Linux libc의 abs를 호출하며 i32::MIN은 C abs의 표현 범위를 넘으므로 호출하지 않습니다.

### 구현과 문법

```rust
#[cfg(target_os="linux")]
extern "C" { fn abs(value:std::os::raw::c_int)->std::os::raw::c_int; }
#[cfg(target_os="linux")]
fn c_abs(x:i32)->Option<i32>{
    if x==i32::MIN{return None;}
    // SAFETY: Linux의 c_int와 i32는 호환되며 abs 결과가 표현 가능합니다.
    Some(unsafe {abs(x)})
}
```

### 실제 실행 예제

1. libc 실제 호출

```rust
#[cfg(target_os="linux")]
{ assert_eq!(c_abs(-7),Some(7));assert_eq!(c_abs(0),Some(0)); }
```

2. 경계값 호출 제한

```rust
#[cfg(target_os="linux")]
{assert_eq!(c_abs(i32::MIN),None);assert_eq!(c_abs(i32::MAX),Some(i32::MAX));}
```

### 실무 적용과 범위

C 기반 검증 라이브러리를 Rust에서 호출할 때 입력 계약과 FFI의 안전성을 검토합니다.

## 87. C 문자열과 NUL

CString은 끝의 NUL을 보장하고 내부 NUL을 거절합니다. CStr은 빌린 NUL 종료 문자열입니다. UTF-8 유효성은 별도의 변환 결과로 검사합니다.

### 구현과 문법

```rust
use std::ffi::{CString,CStr};
fn encode(s:&str)->Option<CString>{CString::new(s).ok()}
fn decode(bytes:&[u8])->Option<&str>{CStr::from_bytes_with_nul(bytes).ok()?.to_str().ok()}
```

### 실제 실행 예제

1. NUL 종료와 거절

```rust
assert_eq!(encode("abc").unwrap().as_bytes_with_nul(),b"abc\0");
assert!(encode("a\0b").is_none());
```

2. UTF-8 및 종료 조건

```rust
assert_eq!(decode(b"ok\0"),Some("ok"));
assert_eq!(decode(b"ok"),None);
assert_eq!(decode(&[0xff,0]),None);
```

### 실무 적용과 범위

C 라이브러리의 파일 이름·옵션 문자열 경계에서 버퍼 종료와 인코딩을 확인합니다.

## 88. core 기반 고정 크기 알고리즘

core는 운영체제 없이 제공되는 Rust의 핵심 라이브러리입니다. 이 함수는 힙과 std 없이 작성했습니다. 별도의 no_std 컴파일 단계를 통해 호스트 테스트와 구분합니다.

### 구현과 문법

```rust
fn xor_checksum(data:&[u8])->u8{data.iter().fold(0,|a,&b|a^b)}
fn adc_to_mv(raw:u16)->Option<u32>{
    if raw>4095{return None;}
    Some(u32::from(raw)*3300/4095)
}
```

### 실제 실행 예제

1. XOR 체크섬

```rust
assert_eq!(xor_checksum(&[1,2,3]),0);
assert_eq!(xor_checksum(&[]),0);
```

2. 12비트 ADC 모형

```rust
assert_eq!(adc_to_mv(0),Some(0));
assert_eq!(adc_to_mv(4095),Some(3300));
assert_eq!(adc_to_mv(4096),None);
```

### 실무 적용과 범위

MCU 펌웨어의 작은 연산을 호스트에서 검증하고 실제 타깃 빌드에 연결하는 방법입니다.

## 89. 고정소수점과 정수 반올림

Q8.8은 정수값을 256으로 나눈 실수를 표현합니다. 곱셈은 더 넓은 타입에서 계산하고 정해진 정책으로 스케일을 복원합니다. 아래는 0 이상 u16 값, 가까운 정수로 반올림(동점은 위)하는 모델입니다.

### 구현과 문법

```rust
fn mul_q8(a:u16,b:u16)->Option<u16>{
    let product=u64::from(a)*u64::from(b);
    u16::try_from((product+128)/256).ok()
}
```

### 실제 실행 예제

1. 스케일 복원

```rust
assert_eq!(mul_q8(384,512),Some(768)); // 1.5 * 2 = 3
assert_eq!(mul_q8(0,65535),Some(0));
```

2. 반올림 및 범위 초과

```rust
assert_eq!(mul_q8(1,128),Some(1));
assert_eq!(mul_q8(u16::MAX,u16::MAX),None);
```

### 실무 적용과 범위

고정소수점 DSP·센서 보정에서 비트 폭과 포화 또는 오류 정책을 정합니다.

## 90. 상태 기계와 허용 전이

enum 상태와 사건의 전이를 명시하면 허용되지 않는 상태 변경을 실패로 처리할 수 있습니다. 이 모델에서는 reset이 어느 상태에서나 Idle로 복귀합니다.

### 구현과 문법

```rust
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
enum State{Idle,Training,Ready,Fault}
enum Event{Start,LinkUp,Error,Reset}
fn step(s:State,e:Event)->Option<State>{
    match(s,e){
        (_,Event::Reset)=>Some(State::Idle),
        (State::Idle,Event::Start)=>Some(State::Training),
        (State::Training,Event::LinkUp)=>Some(State::Ready),
        (State::Training|State::Ready,Event::Error)=>Some(State::Fault),
        _=>None,
    }
}
```

### 실제 실행 예제

1. 정상 훈련과 리셋

```rust
let s=step(State::Idle,Event::Start).unwrap();
let s=step(s,Event::LinkUp).unwrap();
assert_eq!(s,State::Ready);assert_eq!(step(s,Event::Reset),Some(State::Idle));
```

2. 잘못된 전이 및 오류

```rust
assert_eq!(step(State::Idle,Event::LinkUp),None);
assert_eq!(step(State::Ready,Event::Error),Some(State::Fault));
assert_eq!(step(State::Fault,Event::Start),None);
```

### 실무 적용과 범위

부트·링크 훈련·장치 초기화 절차의 상태 모델과 기대 전이를 정의합니다.

