// 01-bindings: 바인딩, 불변성과 섀도잉
mod topic_01_bindings {
    fn parse_port(text: &str) -> Option<u16> {
        let port = text.trim(); // &str 바인딩
        let port = port.parse::<u16>().ok()?; // 이름은 같지만 새 u16 바인딩
        Some(port)
    }
    fn tick(mut count: u32) -> u32 {
        count = count.saturating_add(1);
        count
    }

    // 예제 1: 문자열에서 포트로
    #[test]
    fn example_1() {
        assert_eq!(parse_port(" 443 "), Some(443));
        assert_eq!(parse_port("65536"), None);
    }

    // 예제 2: 가변 카운터의 경계
    #[test]
    fn example_2() {
        assert_eq!(tick(7), 8);
        assert_eq!(tick(u32::MAX), u32::MAX);
    }
}

// 02-integer-width: 정수 폭과 표현 범위
mod topic_02_integer_width {
    fn signed_sample(raw: u8) -> i16 {
        i16::from(i8::from_ne_bytes([raw]))
    }
    fn combine(high: u8, low: u8) -> u16 {
        u16::from(high) << 8 | u16::from(low)
    }

    // 예제 1: 부호 있는 샘플
    #[test]
    fn example_1() {
        assert_eq!(signed_sample(0x80), -128);
        assert_eq!(signed_sample(0xff), -1);
        assert_eq!(signed_sample(127), 127);
    }

    // 예제 2: 두 바이트 결합
    #[test]
    fn example_2() {
        assert_eq!(combine(0x12, 0x34), 0x1234);
        assert_eq!(combine(255, 255), u16::MAX);
    }
}

// 03-overflow-policies: 오버플로 정책의 선택
mod topic_03_overflow_policies {
    fn address(base: u32, offset: u32) -> Option<u32> { base.checked_add(offset) }
    fn saturating_errors(n: u8) -> u8 { n.saturating_add(1) }
    fn next_sequence(n: u8) -> u8 { n.wrapping_add(1) }

    // 예제 1: 주소 계산
    #[test]
    fn example_1() {
        assert_eq!(address(4096, 4), Some(4100));
        assert_eq!(address(u32::MAX, 1), None);
    }

    // 예제 2: 오류 카운터
    #[test]
    fn example_2() {
        assert_eq!(saturating_errors(254), 255);
        assert_eq!(saturating_errors(255), 255);
    }

    // 예제 3: 순환 시퀀스
    #[test]
    fn example_3() {
        assert_eq!(next_sequence(255), 0);
        assert_eq!(next_sequence(2), 3);
    }
}

// 04-conversion: 안전한 정수 변환
mod topic_04_conversion {
    fn encode_len(n: usize) -> Option<u16> { u16::try_from(n).ok() }
    fn widen(x: i16) -> i32 { i32::from(x) }

    // 예제 1: 좁히는 변환
    #[test]
    fn example_1() {
        assert_eq!(encode_len(65535), Some(65535));
        assert_eq!(encode_len(65536), None);
    }

    // 예제 2: 부호를 유지하는 확장
    #[test]
    fn example_2() {
        assert_eq!(widen(i16::MIN), -32768);
        assert_eq!(widen(7), 7);
        assert_eq!(256_u16 as u8, 0);
    }
}

// 05-float: 부동소수점, NaN, 허용 오차
mod topic_05_float {
    fn close(a: f64, b: f64, atol: f64, rtol: f64) -> bool {
        if !a.is_finite() || !b.is_finite() || atol < 0.0 || rtol < 0.0
            || !atol.is_finite() || !rtol.is_finite() { return false; }
        if a == b { return true; }
        let scale = a.abs().max(b.abs());
        // 정규화하여 큰 유한값의 차이와 허용 오차가 동시에 무한대가 되는 것을 피합니다.
        (a / scale - b / scale).abs() <= atol / scale + rtol
    }

    // 예제 1: 근사 계산
    #[test]
    fn example_1() {
        assert!(close(0.1 + 0.2, 0.3, 1e-12, 0.0));
        assert!(!close(1.0, 1.1, 1e-3, 1e-3));
    }

    // 예제 2: 비정상 측정
    #[test]
    fn example_2() {
        assert!(!close(f64::NAN, 1.0, 1.0, 1.0));
        assert!(!close(f64::INFINITY, f64::INFINITY, 0.0, 0.0));
    }

    // 예제 3: 큰 값의 상대 오차
    #[test]
    fn example_3() {
        assert!(close(1e6, 1e6 + 1.0, 0.0, 1e-5));
        assert!(!close(f64::MAX, -f64::MAX, 0.0, 1.5));
        assert!(close(f64::MAX, -f64::MAX, 0.0, 2.0));
    }
}

// 06-bool-short-circuit: 논리식과 단락 평가
mod topic_06_bool_short_circuit {
    fn has_magic(data: &[u8]) -> bool {
        !data.is_empty() && data[0] == 0xa5
    }
    fn should_retry(busy: bool, transient: bool, fatal: bool) -> bool {
        !fatal && (busy || transient)
    }

    // 예제 1: 빈 입력도 안전
    #[test]
    fn example_1() {
        assert!(!has_magic(&[]));
        assert!(has_magic(&[0xa5, 0]));
    }

    // 예제 2: 재시도 정책
    #[test]
    fn example_2() {
        assert!(should_retry(true, false, false));
        assert!(!should_retry(true, true, true));
    }
}

// 07-if-match: 조건식과 패턴 분기
mod topic_07_if_match {
    fn grade(ok: bool) -> &'static str {
        if ok { "PASS" } else { "FAIL" }
    }
    fn decode(code: u8) -> &'static str {
        match code { 0 => "idle", 1..=3 => "busy", 255 => "fault", _ => "unknown" }
    }

    // 예제 1: 판정 문자열
    #[test]
    fn example_1() {
        assert_eq!(grade(true), "PASS");
        assert_eq!(grade(false), "FAIL");
    }

    // 예제 2: 상태 코드
    #[test]
    fn example_2() {
        assert_eq!(decode(2), "busy");
        assert_eq!(decode(255), "fault");
        assert_eq!(decode(17), "unknown");
    }
}

// 08-loops: for, while, loop의 종료 조건
mod topic_08_loops {
    fn sum_to(n: u16) -> u64 {
        let mut sum = 0_u64;
        for x in 1..=n { sum += u64::from(x); }
        sum
    }
    fn first_set(mut bits: u32) -> Option<u32> {
        if bits == 0 { return None; }
        let mut index = 0;
        loop {
            if bits & 1 != 0 { break Some(index); }
            bits >>= 1;
            index += 1;
        }
    }

    // 예제 1: 포함 범위
    #[test]
    fn example_1() {
        assert_eq!(sum_to(0), 0);
        assert_eq!(sum_to(100), 5050);
    }

    // 예제 2: 종료가 보장되는 비트 탐색
    #[test]
    fn example_2() {
        assert_eq!(first_set(0), None);
        assert_eq!(first_set(0x8000_0000), Some(31));
        assert_eq!(first_set(12), Some(2));
    }
}

// 09-tuples-arrays: 튜플, 배열, 슬라이스
mod topic_09_tuples_arrays {
    fn minmax(a: i32, b: i32) -> (i32, i32) { (a.min(b), a.max(b)) }
    fn channels(raw: [u16; 4]) -> u32 { raw.iter().map(|&x| u32::from(x)).sum() }

    // 예제 1: 두 결과의 구조 분해
    #[test]
    fn example_1() {
        let (lo, hi) = minmax(7, -3);
        assert_eq!((lo, hi), (-3, 7));
    }

    // 예제 2: 고정 채널 배열
    #[test]
    fn example_2() {
        assert_eq!(channels([1,2,3,4]), 10);
        assert_eq!(channels([u16::MAX;4]), 262140);
    }
}

// 10-functions-closures: 함수 포인터와 클로저
mod topic_10_functions_closures {
    fn map_twice(x: i32, f: fn(i32) -> i32) -> i32 { f(f(x)) }
    fn select(values: &[i32], threshold: i32) -> Vec<i32> {
        values.iter().copied().filter(|&x| x >= threshold).collect()
    }

    // 예제 1: 함수 포인터
    #[test]
    fn example_1() {
        fn add1(x: i32) -> i32 { x + 1 }
        assert_eq!(map_twice(5, add1), 7);
    }

    // 예제 2: 캡처된 임계값
    #[test]
    fn example_2() {
        assert_eq!(select(&[1,3,4], 3), vec![3,4]);
        assert!(select(&[1,2], 9).is_empty());
    }
}
