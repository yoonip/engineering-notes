// 162. Gray code 인코딩과 전이 비트 수
pub mod topic_162 {
    pub fn gray(binary: u8) -> u8 { binary ^ (binary >> 1) }
    pub fn binary(gray: u8) -> u8 {
        let mut value = gray;
        value ^= value >> 1;
        value ^= value >> 2;
        value ^= value >> 4;
        value
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 8비트 전체 왕복
        #[test]
        fn example_1() {
            for n in 0_u8..=255 { assert_eq!(binary(gray(n)), n); }
        }

        // 랩어라운드 포함 한 비트 전이
        #[test]
        fn example_2() {
            for n in 0_u8..=255 {
                assert_eq!((gray(n) ^ gray(n.wrapping_add(1))).count_ones(), 1);
            }
        }
    }
}

// 163. 짝수 패리티와 검출 범위
pub mod topic_163 {
    pub fn even_parity_bit(data: u8) -> bool { !data.count_ones().is_multiple_of(2) }
    pub fn parity_ok(data: u8, bit: bool) -> bool { even_parity_bit(data) == bit }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정상과 모든 단일 비트 오류
        #[test]
        fn example_1() {
            for x in 0_u8..=255 {
                let p = even_parity_bit(x);
                assert!(parity_ok(x, p));
                for k in 0..8 { assert!(!parity_ok(x ^ (1 << k), p)); }
                assert!(!parity_ok(x, !p));
            }
        }

        // 두 비트 오류의 한계
        #[test]
        fn example_2() {
            let x = 0xa5; let p = even_parity_bit(x);
            assert!(parity_ok(x ^ 0b11, p));
        }
    }
}

// 164. Hamming(7,4)의 syndrome과 정정
pub mod topic_164 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 16개 입력의 정상 코드워드
        #[test]
        fn example_1() {
            for x in 0..16 {
                let code = hamming_encode(x).unwrap();
                assert_eq!(syndrome(code), 0);
                assert_eq!(hamming_decode(code), Some(x));
            }
            assert_eq!(hamming_encode(16), None);
        }

        // 16×7 단일 오류 정정
        #[test]
        fn example_2() {
            for x in 0..16 {
                let code = hamming_encode(x).unwrap();
                for bit in 0..7 { assert_eq!(hamming_decode(code ^ (1 << bit)), Some(x)); }
            }
            assert_eq!(hamming_decode(128), None);
        }
    }
}

// 165. SECDED 확장 Hamming 코드
pub mod topic_165 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 16개 원본과 128개 단일 오류
        #[test]
        fn example_1() {
            for x in 0..16 {
                let c = secded_encode(x).unwrap();
                assert_eq!(secded_decode(c), Ecc::Clean(x));
                for b in 0..8 { assert_eq!(secded_decode(c ^ (1 << b)), Ecc::Corrected(x)); }
            }
        }

        // 16×28 두 비트 오류 검출
        #[test]
        fn example_2() {
            for x in 0..16 {
                let c = secded_encode(x).unwrap();
                for a in 0..8 { for b in a+1..8 {
                    assert_eq!(secded_decode(c ^ (1 << a) ^ (1 << b)), Ecc::DoubleError);
                }}
            }
        }
    }
}

// 166. 31비트 PRBS의 비트 순서와 기준 모델
pub mod topic_166 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정의한 seed의 초기 출력
        #[test]
        fn example_1() {
            let mut p = Prbs31::new(0x7fff_ffff).unwrap();
            for _ in 0..31 { assert!(p.step()); }
            assert!(!p.step()); assert!(!p.step());
        }

        // 독립 배열 상태 모델 1024번 비교
        #[test]
        fn example_2() {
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
        }
    }
}

// 167. 비트 오류 수와 데이터 길이의 검증
pub mod topic_167 {
    pub fn bit_errors(expected: &[u8], observed: &[u8]) -> Option<(u128, u128)> {
        if expected.len() != observed.len() { return None; }
        let errors = expected.iter().zip(observed)
            .map(|(&a, &b)| u128::from((a ^ b).count_ones())).sum();
        Some((errors, expected.len() as u128 * 8))
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 오류 비트와 총 비트
        #[test]
        fn example_1() {
            assert_eq!(bit_errors(&[0,255], &[3,254]), Some((3,16)));
            assert_eq!(bit_errors(&[9], &[9]), Some((0,8)));
        }

        // 빈 입력과 길이 불일치
        #[test]
        fn example_2() {
            assert_eq!(bit_errors(&[], &[]), Some((0,0)));
            assert_eq!(bit_errors(&[1], &[1,2]), None);
        }
    }
}
