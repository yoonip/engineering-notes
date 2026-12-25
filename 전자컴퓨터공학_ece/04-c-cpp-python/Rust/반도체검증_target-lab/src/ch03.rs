// 168. AXI4 INCR의 4KiB 경계 모델
pub mod topic_168 {
    pub fn incr_burst_ok(address: u64, beats: u16, beat_bytes: u16) -> bool {
        if !(1..=256).contains(&beats) || !beat_bytes.is_power_of_two()
            || beat_bytes > 128 || !address.is_multiple_of(u64::from(beat_bytes)) {
            return false;
        }
        let length = u64::from(beats) * u64::from(beat_bytes);
        address.checked_add(length - 1).is_some_and(|last| address / 4096 == last / 4096)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 한 페이지의 마지막 beat
        #[test]
        fn example_1() {
            assert!(incr_burst_ok(0x0ff0, 4, 4));
            assert!(!incr_burst_ok(0x0ff0, 5, 4));
        }

        // 길이·정렬·폭 조건
        #[test]
        fn example_2() {
            assert!(incr_burst_ok(0x1000, 256, 16));
            assert!(!incr_burst_ok(0x1000, 257, 16));
            assert!(!incr_burst_ok(0x1001, 1, 4));
            assert!(!incr_burst_ok(0x1000, 1, 0));
        }
    }
}

// 169. READY/VALID의 stalled payload 모니터
pub mod topic_169 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 스톨 뒤 전송
        #[test]
        fn example_1() {
            let mut m = Monitor::default();
            m.observe(true, false, 7).unwrap();
            m.observe(true, false, 7).unwrap();
            assert_eq!(m.transfers(), 0);
            m.observe(true, true, 7).unwrap();
            m.observe(true, true, 8).unwrap();
            assert_eq!(m.transfers(), 2);
        }

        // stalled payload와 valid 오류
        #[test]
        fn example_2() {
            let mut m = Monitor::default();
            m.observe(true, false, 7).unwrap();
            assert_eq!(m.observe(true, true, 8), Err(Violation::PayloadChanged));
            assert_eq!(m.observe(false, true, 7), Err(Violation::ValidDropped));
        }
    }
}

// 170. AXI-Lite AW/W 독립 핸드셰이크 조립
pub mod topic_170 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 주소 먼저·데이터 먼저·동시
        #[test]
        fn example_1() {
            let mut a = WriteAssembler::default();
            assert_eq!(a.accept(Some(4), None), Ok(None));
            assert_eq!(a.accept(None, Some(9)), Ok(Some((4,9))));
            assert_eq!(a.accept(None, Some(7)), Ok(None));
            assert_eq!(a.accept(Some(8), None), Ok(Some((8,7))));
            assert_eq!(a.accept(Some(0), Some(1)), Ok(Some((0,1))));
        }

        // 보관 중 동일 채널 중복
        #[test]
        fn example_2() {
            let mut a = WriteAssembler::default();
            a.accept(Some(4), None).unwrap();
            assert_eq!(a.accept(Some(5), None), Err("occupied channel"));
            assert_eq!(a.accept(None, Some(9)), Ok(Some((4,9))));
        }
    }
}

// 171. UART 8N1의 비트 프레임
pub mod topic_171 {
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

    #[cfg(test)]
    mod tests {
        use super::*;
        // 전체 256개 값 왕복
        #[test]
        fn example_1() {
            for x in 0_u8..=255 { assert_eq!(uart_decode(uart_frame(x)), Some(x)); }
            assert_eq!(uart_frame(1), [false,true,false,false,false,false,false,false,false,true]);
        }

        // 시작·정지 비트 오류
        #[test]
        fn example_2() {
            let mut b = uart_frame(0x55); b[0] = true;
            assert_eq!(uart_decode(b), None);
            let mut b = uart_frame(0x55); b[9] = false;
            assert_eq!(uart_decode(b), None);
        }
    }
}

// 172. I2C 7비트 주소와 R/W 비트
pub mod topic_172 {
    pub fn address_byte(address: u8, read: bool) -> Option<u8> {
        if address >= 128 { None } else { Some((address << 1) | u8::from(read)) }
    }
    pub fn decode_address(raw: u8) -> (u8, bool) { (raw >> 1, raw & 1 != 0) }

    #[cfg(test)]
    mod tests {
        use super::*;
        // known vector
        #[test]
        fn example_1() {
            assert_eq!(address_byte(0x50, false), Some(0xa0));
            assert_eq!(address_byte(0x50, true), Some(0xa1));
        }

        // 전체 인코딩과 폭 초과
        #[test]
        fn example_2() {
            for a in 0..128 { for r in [false, true] {
                assert_eq!(decode_address(address_byte(a,r).unwrap()), (a,r));
            }}
            assert_eq!(address_byte(128, false), None);
        }
    }
}

// 173. SPI CPOL/CPHA와 샘플링 에지
pub mod topic_173 {
    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    pub enum Edge { Rising, Falling }
    pub fn spi_sample_edge(mode: u8) -> Option<Edge> {
        if mode > 3 { return None; }
        let cpol = mode & 2 != 0;
        let cpha = mode & 1 != 0;
        Some(if cpol == cpha { Edge::Rising } else { Edge::Falling })
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // CPOL=0의 두 모드
        #[test]
        fn example_1() {
            assert_eq!(spi_sample_edge(0), Some(Edge::Rising));
            assert_eq!(spi_sample_edge(1), Some(Edge::Falling));
        }

        // CPOL=1과 잘못된 값
        #[test]
        fn example_2() {
            assert_eq!(spi_sample_edge(2), Some(Edge::Falling));
            assert_eq!(spi_sample_edge(3), Some(Edge::Rising));
            assert_eq!(spi_sample_edge(4), None);
        }
    }
}
