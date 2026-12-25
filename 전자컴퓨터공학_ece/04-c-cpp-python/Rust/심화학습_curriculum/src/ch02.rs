// 11-move: 소유권 이동과 반환
mod topic_11_move {
    fn append_owned(mut s: String, suffix: &str) -> String {
        s.push_str(suffix);
        s
    }
    fn take_buffer(data: Vec<u8>) -> usize { data.len() }

    // 예제 1: 소유권을 돌려받기
    #[test]
    fn example_1() {
        let data = String::from("DMA");
        let data = append_owned(data, "-OK");
        assert_eq!(data, "DMA-OK");
    }

    // 예제 2: 소비하는 함수
    #[test]
    fn example_2() {
        let data = vec![1,2,3];
        assert_eq!(take_buffer(data), 3);
    }
}

// 12-copy-clone: Copy와 Clone의 차이
mod topic_12_copy_clone {
    fn change_word(mut x: u32) -> u32 { x |= 1; x }
    fn cloned_buffer(data: &[u8]) -> Vec<u8> { data.to_vec() }

    // 예제 1: 정수는 Copy
    #[test]
    fn example_1() {
        let x = 8_u32;
        assert_eq!(change_word(x), 9);
        assert_eq!(x, 8);
    }

    // 예제 2: 독립된 복사
    #[test]
    fn example_2() {
        let original = vec![1,2];
        let mut copied = cloned_buffer(&original);
        copied[0] = 9;
        assert_eq!(original, vec![1,2]);
        assert_eq!(copied, vec![9,2]);
    }
}

// 13-shared-borrow: 공유 차용과 슬라이스
mod topic_13_shared_borrow {
    fn checksum(data: &[u8]) -> u128 { data.iter().map(|&x| u128::from(x)).sum() }
    fn header(data: &[u8]) -> Option<&[u8]> { data.get(..2) }

    // 예제 1: 동일 버퍼 재사용
    #[test]
    fn example_1() {
        let frame = vec![10,20,30];
        assert_eq!(checksum(&frame), 60);
        assert_eq!(frame.len(), 3);
    }

    // 예제 2: 경계가 있는 헤더
    #[test]
    fn example_2() {
        assert_eq!(header(&[1,2,3]), Some(&[1,2][..]));
        assert_eq!(header(&[1]), None);
    }
}

// 14-exclusive-borrow: 배타적 가변 차용
mod topic_14_exclusive_borrow {
    fn clear(bytes: &mut [u8]) { bytes.fill(0); }
    fn set_if_nonempty(bytes: &mut [u8], value: u8) -> bool {
        if let Some(first) = bytes.first_mut() { *first = value; true } else { false }
    }

    // 예제 1: 제자리 초기화
    #[test]
    fn example_1() {
        let mut b = [3,4,5];
        clear(&mut b);
        assert_eq!(b, [0,0,0]);
    }

    // 예제 2: 빈 버퍼 처리
    #[test]
    fn example_2() {
        assert!(!set_if_nonempty(&mut [], 9));
        let mut b = [1,2];
        assert!(set_if_nonempty(&mut b, 9));
        assert_eq!(b, [9,2]);
    }
}

// 15-split-borrow: 서로 겹치지 않는 슬라이스
mod topic_15_split_borrow {
    fn mark(frame: &mut [u8], split: usize) -> bool {
        if split > frame.len() { return false; }
        let (header, payload) = frame.split_at_mut(split);
        header.fill(0xaa);
        payload.fill(0x55);
        true
    }

    // 예제 1: 헤더와 payload 분리
    #[test]
    fn example_1() {
        let mut frame = [0;5];
        assert!(mark(&mut frame, 2));
        assert_eq!(frame, [0xaa,0xaa,0x55,0x55,0x55]);
    }

    // 예제 2: 경계와 실패
    #[test]
    fn example_2() {
        let mut b = [0;2];
        assert!(!mark(&mut b, 3));
        assert_eq!(b, [0,0]);
        assert!(mark(&mut b, 0));
        assert_eq!(b, [0x55,0x55]);
    }
}

// 16-lifetime: 명시적 수명과 반환 참조
mod topic_16_lifetime {
    fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
        if a.len() >= b.len() { a } else { b }
    }
    fn prefix(data: &[u8], n: usize) -> Option<&[u8]> { data.get(..n) }

    // 예제 1: 공통 수명의 두 입력
    #[test]
    fn example_1() {
        let a = String::from("abc");
        let b = String::from("x");
        assert_eq!(longer(&a, &b), "abc");
    }

    // 예제 2: 반환 슬라이스
    #[test]
    fn example_2() {
        let data = [1,2,3];
        assert_eq!(prefix(&data, 2), Some(&data[..2]));
        assert_eq!(prefix(&data, 4), None);
    }
}

// 17-string-utf8: String, str과 UTF-8 경계
mod topic_17_string_utf8 {
    fn lengths(s: &str) -> (usize, usize) { (s.len(), s.chars().count()) }
    fn safe_prefix(s: &str, n: usize) -> Option<&str> { s.get(..n) }

    // 예제 1: UTF-8 길이
    #[test]
    fn example_1() {
        assert_eq!(lengths("한A🙂"), (8,3));
        assert_eq!(lengths(""), (0,0));
    }

    // 예제 2: 문자 경계
    #[test]
    fn example_2() {
        assert_eq!(safe_prefix("한A", 1), None);
        assert_eq!(safe_prefix("한A", 3), Some("한"));
    }
}

// 18-option-borrow: Option의 참조 변환
mod topic_18_option_borrow {
    fn len_of(x: &Option<String>) -> Option<usize> { x.as_ref().map(String::len) }
    fn consume(x: &mut Option<Vec<u8>>) -> Option<Vec<u8>> { x.take() }

    // 예제 1: 선택 값 조회
    #[test]
    fn example_1() {
        let name = Some(String::from("link"));
        assert_eq!(len_of(&name), Some(4));
        assert_eq!(name.as_deref(), Some("link"));
        assert_eq!(len_of(&None), None);
    }

    // 예제 2: 소유권 소비
    #[test]
    fn example_2() {
        let mut packet = Some(vec![1,2]);
        assert_eq!(consume(&mut packet), Some(vec![1,2]));
        assert_eq!(consume(&mut packet), None);
    }
}

// 19-cow: Cow와 지연 복사
mod topic_19_cow {
    use std::borrow::Cow;
    fn normalize(s: &str) -> Cow<'_, str> {
        if s.contains('\r') { Cow::Owned(s.replace('\r', "")) }
        else { Cow::Borrowed(s) }
    }

    // 예제 1: 정상 입력은 빌리기
    #[test]
    fn example_1() {
        let text = String::from("ok\n");
        let out = normalize(&text);
        assert!(matches!(out, Cow::Borrowed(_)));
        assert_eq!(out, "ok\n");
    }

    // 예제 2: 변경 시에만 소유
    #[test]
    fn example_2() {
        let out = normalize("ok\r\n");
        assert!(matches!(out, Cow::Owned(_)));
        assert_eq!(out, "ok\n");
    }
}

// 20-raii: RAII와 Drop
mod topic_20_raii {
    use std::cell::Cell;
    struct Guard<'a>(&'a Cell<u32>);
    impl Drop for Guard<'_> {
        fn drop(&mut self) { self.0.set(self.0.get() + 1); }
    }
    fn guarded(counter: &Cell<u32>, ok: bool) -> Result<(), ()> {
        let _guard = Guard(counter);
        if !ok { return Err(()); }
        Ok(())
    }

    // 예제 1: 정상 스코프 종료
    #[test]
    fn example_1() {
        let n = Cell::new(0);
        { let _g = Guard(&n); assert_eq!(n.get(), 0); }
        assert_eq!(n.get(), 1);
    }

    // 예제 2: 오류 반환 경로
    #[test]
    fn example_2() {
        let n = Cell::new(0);
        assert_eq!(guarded(&n, false), Err(()));
        assert_eq!(n.get(), 1);
        assert_eq!(guarded(&n, true), Ok(()));
        assert_eq!(n.get(), 2);
    }
}
