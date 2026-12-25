// 21-struct: 구조체와 메서드
mod topic_21_struct {
    struct Trial { passed: u32, failed: u32 }
    impl Trial {
        fn record(&mut self, ok: bool) {
            if ok { self.passed = self.passed.saturating_add(1); }
            else { self.failed = self.failed.saturating_add(1); }
        }
        fn total(&self) -> u64 { u64::from(self.passed) + u64::from(self.failed) }
    }

    // 예제 1: 결과 누적
    #[test]
    fn example_1() {
        let mut t = Trial { passed: 0, failed: 0 };
        t.record(true); t.record(false); t.record(true);
        assert_eq!((t.passed,t.failed,t.total()), (2,1,3));
    }

    // 예제 2: 카운터 범위
    #[test]
    fn example_2() {
        let mut t = Trial { passed: u32::MAX, failed: 1 };
        t.record(true);
        assert_eq!(t.total(), 4294967296);
    }
}

// 22-enum: 열거형과 상태별 데이터
mod topic_22_enum {
    #[derive(Debug, PartialEq, Eq)]
    enum Response { Data(Vec<u8>), Timeout, Fault(u8) }
    fn disposition(r: &Response) -> &'static str {
        match r { Response::Data(_) => "accept", Response::Timeout => "retry", Response::Fault(_) => "stop" }
    }

    // 예제 1: 데이터와 타임아웃
    #[test]
    fn example_1() {
        assert_eq!(disposition(&Response::Data(vec![7])), "accept");
        assert_eq!(disposition(&Response::Timeout), "retry");
    }

    // 예제 2: 오류의 상세 코드
    #[test]
    fn example_2() {
        let r = Response::Fault(42);
        assert_eq!(disposition(&r), "stop");
        assert!(matches!(r, Response::Fault(42)));
    }
}

// 23-patterns: 패턴 매칭·가드·구조 분해
mod topic_23_patterns {
    fn classify(event: (u8, i32)) -> &'static str {
        match event { (0, _) => "idle", (1, x) if x >= 0 => "ok",
            (1, _) => "invalid", _ => "unknown" }
    }
    fn payload(value: Option<(u8, u8)>) -> Option<u16> {
        if let Some((a,b)) = value { Some(u16::from(a)+u16::from(b)) } else { None }
    }

    // 예제 1: 가드 적용
    #[test]
    fn example_1() {
        assert_eq!(classify((1, 0)), "ok");
        assert_eq!(classify((1,-1)), "invalid");
        assert_eq!(classify((9,0)), "unknown");
        assert_eq!(classify((0,-1)), "idle");
    }

    // 예제 2: 튜플 해체
    #[test]
    fn example_2() {
        assert_eq!(payload(Some((255,255))), Some(510));
        assert_eq!(payload(None), None);
    }
}

// 24-newtype: Newtype과 단위 안전성
mod topic_24_newtype {
    #[derive(Debug, PartialEq, Eq)]
    struct Millis(u32);
    #[derive(Debug, PartialEq, Eq)]
    struct Micros(u32);
    impl Millis {
        fn micros(&self) -> Option<Micros> { self.0.checked_mul(1000).map(Micros) }
    }

    // 예제 1: 정상 단위 변환
    #[test]
    fn example_1() {
        assert_eq!(Millis(3).micros(), Some(Micros(3000)));
        assert_eq!(Millis(0).micros(), Some(Micros(0)));
    }

    // 예제 2: 단위 변환 오버플로
    #[test]
    fn example_2() {
        assert_eq!(Millis(u32::MAX).micros(), None);
        assert_eq!(Millis(u32::MAX/1000).micros(), Some(Micros((u32::MAX/1000)*1000)));
    }
}

// 25-generics: 제네릭 함수와 타입 제약
mod topic_25_generics {
    fn maximum<T: Ord>(values: &[T]) -> Option<&T> { values.iter().max() }
    fn replace<T>(slot: &mut T, new: T) -> T { std::mem::replace(slot, new) }

    // 예제 1: 다른 타입의 최대값
    #[test]
    fn example_1() {
        assert_eq!(maximum(&[1,7,-2]), Some(&7));
        assert_eq!(maximum(&["a","z"]), Some(&"z"));
        assert_eq!(maximum::<i32>(&[]), None);
    }

    // 예제 2: 복사 없이 값 교체
    #[test]
    fn example_2() {
        let mut s = String::from("old");
        let old = replace(&mut s, String::from("new"));
        assert_eq!((old.as_str(), s.as_str()), ("old","new"));
    }
}

// 26-trait: 트레이트로 하드웨어 인터페이스 모델링
mod topic_26_trait {
    trait ReadReg { fn read(&self, index: usize) -> Option<u32>; }
    struct Fake([u32; 2]);
    impl ReadReg for Fake { fn read(&self, index: usize) -> Option<u32> { self.0.get(index).copied() } }
    fn ready<D: ReadReg>(device: &D, reg: usize) -> Option<bool> {
        device.read(reg).map(|word| word & 1 != 0)
    }

    // 예제 1: 정상 및 준비되지 않음
    #[test]
    fn example_1() {
        let fake = Fake([3,2]);
        assert_eq!(ready(&fake,0), Some(true));
        assert_eq!(ready(&fake,1), Some(false));
    }

    // 예제 2: 주소 없음
    #[test]
    fn example_2() {
        assert_eq!(ready(&Fake([0,0]),2), None);
    }
}

// 27-trait-objects: 트레이트 객체와 동적 디스패치
mod topic_27_trait_objects {
    trait Check { fn accepts(&self, value: i32) -> bool; }
    struct Nonnegative;
    impl Check for Nonnegative { fn accepts(&self, v: i32) -> bool { v >= 0 } }
    struct AtMost(i32);
    impl Check for AtMost { fn accepts(&self, v: i32) -> bool { v <= self.0 } }
    fn all(checks: &[&dyn Check], value: i32) -> bool {
        checks.iter().all(|c| c.accepts(value))
    }

    // 예제 1: 서로 다른 검사기의 조합
    #[test]
    fn example_1() {
        let lower = Nonnegative;
        let upper = AtMost(10);
        let checks: [&dyn Check;2] = [&lower, &upper];
        assert!(all(&checks,5));
        assert!(!all(&checks,11));
        assert!(!all(&checks,-1));
    }

    // 예제 2: 빈 검사 목록의 정책
    #[test]
    fn example_2() {
        assert!(all(&[],123)); // all의 빈 집합 정책
    }
}

// 28-associated-types: 연관 타입과 Iterator 계약
mod topic_28_associated_types {
    struct Countdown(u8);
    impl Iterator for Countdown {
        type Item = u8;
        fn next(&mut self) -> Option<Self::Item> {
            if self.0 == 0 { None } else { self.0 -= 1; Some(self.0 + 1) }
        }
    }

    // 예제 1: 값의 순서
    #[test]
    fn example_1() {
        assert_eq!(Countdown(3).collect::<Vec<_>>(), vec![3,2,1]);
    }

    // 예제 2: 빈 스트림과 반복 종료
    #[test]
    fn example_2() {
        let mut c = Countdown(0);
        assert_eq!(c.next(),None);
        assert_eq!(c.next(),None);
    }
}

// 29-const-generics: 상수 제네릭과 고정 배열
mod topic_29_const_generics {
    fn xor<const N: usize>(a: [u8;N], b: [u8;N]) -> [u8;N] {
        std::array::from_fn(|i| a[i] ^ b[i])
    }

    // 예제 1: 2바이트 벡터
    #[test]
    fn example_1() {
        assert_eq!(xor([0xff,0x55],[0x0f,0xff]),[0xf0,0xaa]);
    }

    // 예제 2: 다른 길이와 0 길이
    #[test]
    fn example_2() {
        assert_eq!(xor([1,2,3],[1,2,3]),[0,0,0]);
        assert_eq!(xor::<0>([],[]),[]);
    }
}

// 30-typestate: Typestate와 상태 전이
mod topic_30_typestate {
    struct Unconfigured;
    struct Configured { rate: u32 }
    impl Unconfigured {
        fn configure(self, rate: u32) -> Result<Configured, Self> {
            if rate == 0 { Err(self) } else { Ok(Configured { rate }) }
        }
    }
    impl Configured { fn start(self) -> u32 { self.rate } }

    // 예제 1: 정상 전이
    #[test]
    fn example_1() {
        let ready = Unconfigured.configure(100).ok().unwrap();
        assert_eq!(ready.start(),100);
    }

    // 예제 2: 유효하지 않은 설정에서 복구
    #[test]
    fn example_2() {
        let old = Unconfigured.configure(0).err().unwrap();
        assert_eq!(old.configure(10).ok().unwrap().start(),10);
    }
}
