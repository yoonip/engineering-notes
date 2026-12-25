// 81-layout: 메모리 배치와 repr(C)
mod topic_81_layout {
    use std::mem::{size_of,align_of,offset_of};
    #[repr(C)]
    struct Record { tag:u8, value:u32 }
    #[repr(C)]
    struct Bytes { first:u8, second:u8 }

    // 예제 1: x86-64 Linux C 배치
    #[test]
    fn example_1() {
        assert_eq!(offset_of!(Record,tag),0);
        assert_eq!(offset_of!(Record,value),align_of::<u32>());
        assert_eq!(size_of::<Record>()%align_of::<Record>(),0);
        #[cfg(all(target_arch="x86_64",target_os="linux"))]
        assert_eq!((size_of::<Record>(),align_of::<Record>()),(8,4));
    }

    // 예제 2: 바이트 필드의 배치
    #[test]
    fn example_2() {
        assert_eq!(size_of::<Bytes>(),2);
        assert_eq!(offset_of!(Bytes,second),1);
    }
}

// 82-slices-bytes: 배열·슬라이스·주소와 길이
mod topic_82_slices_bytes {
    fn sizes<T>(data:&[T])->(usize,usize){(data.len(),std::mem::size_of_val(data))}
    fn start<T>(data:&[T])->*const T{data.as_ptr()}

    // 예제 1: u32와 u8의 byte 수
    #[test]
    fn example_1() {
        assert_eq!(sizes(&[1_u32,2]),(2,8));
        assert_eq!(sizes(&[1_u8,2]),(2,2));
    }

    // 예제 2: 부분 슬라이스의 시작 위치
    #[test]
    fn example_2() {
        let x=[1_u32,2,3];
        assert_eq!(start(&x[1..]),&x[1] as *const u32);
        assert_eq!(sizes(&x[3..]),(0,0));
    }
}

// 83-raw-pointer: 원시 포인터와 unsafe의 전제조건
mod topic_83_raw_pointer {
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

    // 예제 1: 유효한 포인터 읽기
    #[test]
    fn example_1() {
        assert_eq!(copy_value(&0),0);
        assert_eq!(copy_value(&u32::MAX),u32::MAX);
    }

    // 예제 2: 교체와 이전 값
    #[test]
    fn example_2() {
        let mut x=7;
        assert_eq!(replace_value(&mut x,9),7);
        assert_eq!(x,9);
    }
}

// 84-volatile: volatile 접근과 한계
mod topic_84_volatile {
    fn read_model(reg:&u32)->u32{
        // SAFETY: 살아 있는 정렬된 u32의 공유 참조입니다.
        unsafe { std::ptr::read_volatile(reg) }
    }
    fn write_model(reg:&mut u32,value:u32){
        // SAFETY: 살아 있는 정렬된 u32의 배타적 참조입니다.
        unsafe { std::ptr::write_volatile(reg,value); }
    }

    // 예제 1: RAM에서 읽기
    #[test]
    fn example_1() {
        assert_eq!(read_model(&0xa5a5),0xa5a5);
    }

    // 예제 2: RAM에 쓰기
    #[test]
    fn example_2() {
        let mut reg=0_u32;write_model(&mut reg,7);
        assert_eq!(read_model(&reg),7);
        write_model(&mut reg,u32::MAX);assert_eq!(reg,u32::MAX);
    }
}

// 85-maybeuninit: MaybeUninit과 초기화 경계
mod topic_85_maybeuninit {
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

    // 예제 1: 스칼라 초기화
    #[test]
    fn example_1() {
        assert_eq!(init_word(42),42);
        assert_eq!(init_word(u32::MAX),u32::MAX);
    }

    // 예제 2: 배열 초기화
    #[test]
    fn example_2() {
        assert_eq!(init_array::<4>(0xaa),[0xaa;4]);
        assert_eq!(init_array::<0>(0),[]);
    }
}

// 86-ffi-c: C ABI와 실제 C 함수 호출
mod topic_86_ffi_c {
    #[cfg(target_os="linux")]
    extern "C" { fn abs(value:std::os::raw::c_int)->std::os::raw::c_int; }
    #[cfg(target_os="linux")]
    fn c_abs(x:i32)->Option<i32>{
        if x==i32::MIN{return None;}
        // SAFETY: Linux의 c_int와 i32는 호환되며 abs 결과가 표현 가능합니다.
        Some(unsafe {abs(x)})
    }

    // 예제 1: libc 실제 호출
    #[test]
    fn example_1() {
        #[cfg(target_os="linux")]
        { assert_eq!(c_abs(-7),Some(7));assert_eq!(c_abs(0),Some(0)); }
    }

    // 예제 2: 경계값 호출 제한
    #[test]
    fn example_2() {
        #[cfg(target_os="linux")]
        {assert_eq!(c_abs(i32::MIN),None);assert_eq!(c_abs(i32::MAX),Some(i32::MAX));}
    }
}

// 87-c-string: C 문자열과 NUL
mod topic_87_c_string {
    use std::ffi::{CString,CStr};
    fn encode(s:&str)->Option<CString>{CString::new(s).ok()}
    fn decode(bytes:&[u8])->Option<&str>{CStr::from_bytes_with_nul(bytes).ok()?.to_str().ok()}

    // 예제 1: NUL 종료와 거절
    #[test]
    fn example_1() {
        assert_eq!(encode("abc").unwrap().as_bytes_with_nul(),b"abc\0");
        assert!(encode("a\0b").is_none());
    }

    // 예제 2: UTF-8 및 종료 조건
    #[test]
    fn example_2() {
        assert_eq!(decode(b"ok\0"),Some("ok"));
        assert_eq!(decode(b"ok"),None);
        assert_eq!(decode(&[0xff,0]),None);
    }
}

// 88-core: core 기반 고정 크기 알고리즘
mod topic_88_core {
    fn xor_checksum(data:&[u8])->u8{data.iter().fold(0,|a,&b|a^b)}
    fn adc_to_mv(raw:u16)->Option<u32>{
        if raw>4095{return None;}
        Some(u32::from(raw)*3300/4095)
    }

    // 예제 1: XOR 체크섬
    #[test]
    fn example_1() {
        assert_eq!(xor_checksum(&[1,2,3]),0);
        assert_eq!(xor_checksum(&[]),0);
    }

    // 예제 2: 12비트 ADC 모형
    #[test]
    fn example_2() {
        assert_eq!(adc_to_mv(0),Some(0));
        assert_eq!(adc_to_mv(4095),Some(3300));
        assert_eq!(adc_to_mv(4096),None);
    }
}

// 89-fixed-point: 고정소수점과 정수 반올림
mod topic_89_fixed_point {
    fn mul_q8(a:u16,b:u16)->Option<u16>{
        let product=u64::from(a)*u64::from(b);
        u16::try_from((product+128)/256).ok()
    }

    // 예제 1: 스케일 복원
    #[test]
    fn example_1() {
        assert_eq!(mul_q8(384,512),Some(768)); // 1.5 * 2 = 3
        assert_eq!(mul_q8(0,65535),Some(0));
    }

    // 예제 2: 반올림 및 범위 초과
    #[test]
    fn example_2() {
        assert_eq!(mul_q8(1,128),Some(1));
        assert_eq!(mul_q8(u16::MAX,u16::MAX),None);
    }
}

// 90-fsm: 상태 기계와 허용 전이
mod topic_90_fsm {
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

    // 예제 1: 정상 훈련과 리셋
    #[test]
    fn example_1() {
        let s=step(State::Idle,Event::Start).unwrap();
        let s=step(s,Event::LinkUp).unwrap();
        assert_eq!(s,State::Ready);assert_eq!(step(s,Event::Reset),Some(State::Idle));
    }

    // 예제 2: 잘못된 전이 및 오류
    #[test]
    fn example_2() {
        assert_eq!(step(State::Idle,Event::LinkUp),None);
        assert_eq!(step(State::Ready,Event::Error),Some(State::Fault));
        assert_eq!(step(State::Fault,Event::Start),None);
    }
}
