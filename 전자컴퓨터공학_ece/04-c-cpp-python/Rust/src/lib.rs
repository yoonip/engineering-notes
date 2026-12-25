//! Rust 알고리즘 및 시스템 검증 연습: 외부 crate를 사용하지 않습니다.
//!
//! 소유권 이동 뒤에는 원래 변수를 사용할 수 없습니다.
//! ```compile_fail
//! let data = vec![1_u8, 2];
//! let moved = data;
//! println!("{data:?}");
//! ```
//! 공유 참조가 이후에도 사용될 때 가변 참조를 함께 만들 수 없습니다.
//! ```compile_fail
//! let mut data = vec![1_u8];
//! let shared = &data;
//! let exclusive = &mut data;
//! exclusive.push(2);
//! println!("{shared:?}");
//! ```

/// 01. 배열에서 target의 등장 횟수. 슬라이스를 빌리므로 복사하지 않습니다.
pub fn count_equal(values: &[i32], target: i32) -> usize {
    values.iter().filter(|&&value| value == target).count()
}

/// 02. 유니코드 스칼라 값 단위 역순. 사용자 인식 문자(grapheme) 단위는 아닙니다.
pub fn reverse_scalars(text: &str) -> String {
    text.chars().rev().collect()
}

/// 03. 오름차순 배열에서 target 이상인 첫 위치. 정렬되어 있어야 합니다.
pub fn lower_bound(values: &[i32], target: i32) -> usize {
    let (mut lo, mut hi) = (0, values.len());
    while lo < hi {
        let mid = lo + (hi - lo) / 2;
        if values[mid] < target {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    lo
}

/// 04. 세 종류 괄호의 올바른 중첩. 괄호 외 문자는 거절합니다.
pub fn balanced(text: &str) -> bool {
    let mut stack = Vec::new();
    for byte in text.bytes() {
        match byte {
            b'(' => stack.push(b')'),
            b'[' => stack.push(b']'),
            b'{' => stack.push(b'}'),
            b')' | b']' | b'}' => {
                if stack.pop() != Some(byte) {
                    return false;
                }
            }
            _ => return false,
        }
    }
    stack.is_empty()
}

/// 05. 유클리드 호제법. gcd(0, 0)은 이 연습에서 0으로 정의합니다.
pub fn gcd(mut a: u32, mut b: u32) -> u32 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// 06. 버퍼의 끝 위치. 오버플로 및 용량 초과 시 None을 반환합니다.
pub fn checked_end(offset: u32, size: u32, capacity: u32) -> Option<u32> {
    let end = offset.checked_add(size)?;
    (end <= capacity).then_some(end)
}

#[derive(Debug, PartialEq, Eq)]
pub enum FrameError {
    MissingHeader,
    LengthMismatch,
}

/// 07. 2바이트 little-endian 길이 + payload. 빌린 슬라이스를 반환합니다.
pub fn parse_frame(frame: &[u8]) -> Result<&[u8], FrameError> {
    if frame.len() < 2 {
        return Err(FrameError::MissingHeader);
    }
    let declared = usize::from(u16::from_le_bytes([frame[0], frame[1]]));
    let payload = &frame[2..];
    if payload.len() != declared {
        return Err(FrameError::LengthMismatch);
    }
    Ok(payload)
}

/// 08. 고정 용량 FIFO. 가득 찬 경우 기존 항목을 덮어쓰지 않습니다.
pub struct Ring<T, const N: usize> {
    slots: [Option<T>; N],
    head: usize,
    len: usize,
}

impl<T, const N: usize> Default for Ring<T, N> {
    fn default() -> Self {
        Self::new()
    }
}

impl<T, const N: usize> Ring<T, N> {
    pub fn new() -> Self {
        Self { slots: std::array::from_fn(|_| None), head: 0, len: 0 }
    }

    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    pub fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == N {
            return Err(value);
        }
        // (head + len) % N을 중간 덧셈 오버플로 없이 계산합니다.
        let room = N - self.head;
        let tail = if self.len < room { self.head + self.len } else { self.len - room };
        self.slots[tail] = Some(value);
        self.len += 1;
        Ok(())
    }

    pub fn pop(&mut self) -> Option<T> {
        if self.is_empty() {
            return None;
        }
        let value = self.slots[self.head].take();
        self.head = if self.head + 1 == N { 0 } else { self.head + 1 };
        self.len -= 1;
        value
    }
}

/// 09. 빈 배열/누산 오버플로를 구분합니다. 부호 없는 정수 평균의 몫입니다.
pub fn integer_mean(values: &[u64]) -> Option<u64> {
    if values.is_empty() {
        return None;
    }
    // u128로 합산합니다. 지원되는 64비트 이하 usize에서 가능한 합의 범위를 담습니다.
    let sum: u128 = values.iter().map(|&x| u128::from(x)).sum();
    u64::try_from(sum / values.len() as u128).ok()
}

/// 10. 레지스터의 지정 비트 필드만 바꿉니다. 연속 필드, width 1..=32.
pub fn set_field(word: u32, shift: u32, width: u32, value: u32) -> Option<u32> {
    if width == 0 || shift >= 32 || width > 32 - shift {
        return None;
    }
    let low_mask = u32::MAX >> (32 - width);
    if value > low_mask {
        return None;
    }
    let mask = low_mask << shift;
    Some((word & !mask) | (value << shift))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::VecDeque;

    #[test]
    fn count_examples() {
        assert_eq!(count_equal(&[1, 2, 1, -1], 1), 2);
        assert_eq!(count_equal(&[], 1), 0);
        assert_eq!(count_equal(&[0, 0], 3), 0);
    }

    #[test]
    fn unicode_examples() {
        assert_eq!(reverse_scalars("A한🙂"), "🙂한A");
        assert_eq!(reverse_scalars(""), "");
        assert_eq!(reverse_scalars("a\u{301}"), "\u{301}a");
    }

    #[test]
    fn binary_search_against_linear() {
        // 모든 10비트 마스크를 정렬 배열로 변환하고 중복도 포함합니다.
        for mask in 0_u32..1024 {
            let sorted: Vec<i32> = (0..10).filter(|i| mask & (1 << i) != 0)
                .map(|i| i / 2 - 2).collect();
            for target in -4..=5 {
                let expected = sorted.iter().position(|&x| x >= target).unwrap_or(sorted.len());
                assert_eq!(lower_bound(&sorted, target), expected);
            }
        }
        assert_eq!(lower_bound(&[i32::MIN, i32::MAX], i32::MAX), 1);
    }

    #[test]
    fn brackets_examples() {
        for good in ["", "()", "([{}])", "()[]{}"] {
            assert!(balanced(good));
        }
        for bad in ["(", "]", "([)]", "(()", "a", "🙂"] {
            assert!(!balanced(bad));
        }
    }

    #[test]
    fn gcd_against_divisor_search() {
        for a in 0_u32..=80 {
            for b in 0_u32..=80 {
                let expected = (1..=a.max(b)).rev()
                    .find(|d| a % d == 0 && b % d == 0).unwrap_or(0);
                assert_eq!(gcd(a, b), expected);
            }
        }
        assert_eq!(gcd(u32::MAX, 1), 1);
    }

    #[test]
    fn bounds_exhaustive_and_edges() {
        fn reference(a: u32, b: u32, c: u32) -> Option<u32> {
            let sum = u64::from(a) + u64::from(b);
            if sum <= u64::from(c) { Some(sum as u32) } else { None }
        }
        for a in 0..64 {
            for b in 0..64 {
                for c in 0..64 {
                    assert_eq!(checked_end(a, b, c), reference(a, b, c));
                }
            }
        }
        let edges = [0, 1, 2, u32::MAX / 2, u32::MAX / 2 + 1, u32::MAX - 1, u32::MAX];
        for a in edges {
            for b in edges {
                for c in edges {
                    assert_eq!(checked_end(a, b, c), reference(a, b, c));
                }
            }
        }
        assert_eq!(checked_end(u32::MAX, 1, u32::MAX), None);
        // 회귀 검사: 기존 wrapping_add 구현이라면 이 입력을 잘못 승인합니다.
        assert_eq!(u32::MAX.wrapping_add(1), 0);
    }

    #[test]
    fn frames_examples() {
        assert_eq!(parse_frame(&[0, 0]), Ok(&[][..]));
        assert_eq!(parse_frame(&[3, 0, 4, 5, 6]), Ok(&[4, 5, 6][..]));
        assert_eq!(parse_frame(&[1]), Err(FrameError::MissingHeader));
        assert_eq!(parse_frame(&[2, 0, 4]), Err(FrameError::LengthMismatch));
        assert_eq!(parse_frame(&[0, 0, 4]), Err(FrameError::LengthMismatch));
        let mut frame = vec![0_u8; 258];
        frame[1] = 1;
        assert_eq!(parse_frame(&frame).unwrap().len(), 256);
        assert_eq!(parse_frame(&frame).unwrap().as_ptr(), frame[2..].as_ptr());
    }

    #[test]
    fn fifo_against_vecdeque() {
        fn compare<const N: usize>() {
            // 모든 10회 push/pop 조합을 독립 VecDeque 모델과 비교합니다.
            for sequence in 0_u32..1024 {
                let mut ring = Ring::<u32, N>::new();
                let mut reference = VecDeque::new();
                for step in 0_u32..10 {
                    if sequence & (1 << step) != 0 {
                        let expected = if reference.len() == N { Err(step) }
                            else { reference.push_back(step); Ok(()) };
                        assert_eq!(ring.push(step), expected);
                    } else {
                        assert_eq!(ring.pop(), reference.pop_front());
                    }
                    assert_eq!(ring.len(), reference.len());
                }
                while let Some(value) = reference.pop_front() {
                    assert_eq!(ring.pop(), Some(value));
                }
                assert_eq!(ring.pop(), None);
            }
        }
        compare::<0>();
        compare::<1>();
        compare::<3>();
        compare::<8>();
    }

    #[test]
    fn fifo_non_copy_ownership() {
        let mut ring = Ring::<String, 1>::new();
        assert_eq!(ring.push(String::from("a")), Ok(()));
        assert_eq!(ring.push(String::from("b")), Err(String::from("b")));
        assert_eq!(ring.pop(), Some(String::from("a")));
        assert!(ring.is_empty());
    }

    #[test]
    fn mean_examples() {
        assert_eq!(integer_mean(&[]), None);
        assert_eq!(integer_mean(&[2, 3]), Some(2));
        assert_eq!(integer_mean(&[u64::MAX, u64::MAX]), Some(u64::MAX));
        assert_eq!(integer_mean(&[0, u64::MAX]), Some(u64::MAX / 2));
    }

    #[test]
    fn field_against_bit_model() {
        let words = [0, u32::MAX, 0xAA55_AA55, 0x1234_5678];
        for word in words {
            for shift in 0_u32..=32 {
                for width in 0_u32..=33 {
                    for value in [0, 1, 3, 15, 255, u32::MAX] {
                        let expected = if width == 0 || shift >= 32 || width > 32 - shift
                            || u64::from(value) >= (1_u64 << width) {
                            None
                        } else {
                            let mut out = word;
                            for i in 0..width {
                                let bit = 1_u32 << (shift + i);
                                if value & (1_u32 << i) != 0 { out |= bit; } else { out &= !bit; }
                            }
                            Some(out)
                        };
                        assert_eq!(set_field(word, shift, width, value), expected);
                    }
                }
            }
        }
    }
}
