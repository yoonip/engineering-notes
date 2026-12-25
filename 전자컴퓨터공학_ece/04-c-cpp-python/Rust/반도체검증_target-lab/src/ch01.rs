// 156. 접근 폭과 정렬된 레지스터 오프셋
pub mod topic_156 {
    pub fn access_address(base: u64, size: u64, offset: u64, width: u64) -> Option<u64> {
        if !matches!(width, 1 | 2 | 4 | 8) { return None; }
        let address = base.checked_add(offset)?;
        let end = offset.checked_add(width)?;
        // half-open 범위 [offset, offset+width)가 영역 안에 있어야 합니다.
        if end > size || !address.is_multiple_of(width) { return None; }
        base.checked_add(size)?;
        Some(address)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정렬된 접근과 끝 경계
        #[test]
        fn example_1() {
            assert_eq!(access_address(0x1000, 16, 12, 4), Some(0x100c));
            assert_eq!(access_address(0x1000, 16, 16, 1), None);
        }

        // 지원하지 않는 폭과 주소 오버플로
        #[test]
        fn example_2() {
            assert_eq!(access_address(0x1000, 16, 2, 4), None);
            assert_eq!(access_address(0x1000, 16, 0, 3), None);
            assert_eq!(access_address(u64::MAX - 3, 8, 0, 1), None);
        }
    }
}

// 157. 리셋값 비교와 무시해야 할 비트
pub mod topic_157 {
    pub fn reset_mismatch(observed: u32, expected: u32, care_mask: u32) -> u32 {
        (observed ^ expected) & care_mask
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 비교 제외 비트
        #[test]
        fn example_1() {
            assert_eq!(reset_mismatch(0xab12, 0x0012, 0x00ff), 0);
            assert_eq!(reset_mismatch(0x0013, 0x0012, 0x00ff), 1);
        }

        // 불일치 위치
        #[test]
        fn example_2() {
            assert_eq!(reset_mismatch(0xffff, 0, 0x00f0), 0x00f0);
            assert_eq!(reset_mismatch(u32::MAX, 0, 0), 0);
        }
    }
}

// 158. RW·RO·예약 비트의 쓰기 정책
pub mod topic_158 {
    pub fn masked_update(old: u32, writable: u32, mask: u32, value: u32) -> Option<u32> {
        if mask & !writable != 0 || value & !mask != 0 { return None; }
        Some((old & !mask) | value)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 선택된 RW 비트만 수정
        #[test]
        fn example_1() {
            assert_eq!(masked_update(0xa5, 0x0f, 0x03, 0x02), Some(0xa6));
            assert_eq!(masked_update(0x55, 0x0f, 0, 0), Some(0x55));
        }

        // 예약 비트 변경 시도와 필드 초과
        #[test]
        fn example_2() {
            assert_eq!(masked_update(0, 0x0f, 0x10, 0x10), None);
            assert_eq!(masked_update(0, 0x0f, 0x03, 0x04), None);
        }
    }
}

// 159. 부호 있는 비트 필드의 sign extension
pub mod topic_159 {
    pub fn signed_field(word: u32, shift: u32, width: u32) -> Option<i32> {
        if width == 0 || shift >= 32 || width > 32 - shift { return None; }
        let raw = (u64::from(word) >> shift) & ((1_u64 << width) - 1);
        let signed = if raw & (1_u64 << (width - 1)) != 0 {
            raw as i64 - (1_i64 << width)
        } else {
            raw as i64
        };
        i32::try_from(signed).ok()
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 8비트 필드의 부호
        #[test]
        fn example_1() {
            assert_eq!(signed_field(0x0000_8000, 8, 8), Some(-128));
            assert_eq!(signed_field(0x0000_7f00, 8, 8), Some(127));
        }

        // 전체 워드와 잘못된 범위
        #[test]
        fn example_2() {
            assert_eq!(signed_field(0x8000_0000, 0, 32), Some(i32::MIN));
            assert_eq!(signed_field(0, 31, 2), None);
            assert_eq!(signed_field(0, 0, 0), None);
        }
    }
}

// 160. 상태 필드와 예약 인코딩
pub mod topic_160 {
    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    pub enum LinkMode { Down, Training, Ready }
    pub fn decode_mode(raw: u8) -> Option<LinkMode> {
        match raw {
            0 => Some(LinkMode::Down),
            1 => Some(LinkMode::Training),
            2 => Some(LinkMode::Ready),
            _ => None,
        }
    }
    pub fn encode_mode(mode: LinkMode) -> u8 {
        match mode { LinkMode::Down => 0, LinkMode::Training => 1, LinkMode::Ready => 2 }
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정의된 인코딩 왕복
        #[test]
        fn example_1() {
            for n in 0..3 { assert_eq!(encode_mode(decode_mode(n).unwrap()), n); }
        }

        // 모든 예약 raw 값 거절
        #[test]
        fn example_2() {
            for n in 3..=255 { assert_eq!(decode_mode(n), None); }
        }
    }
}

// 161. BAR aperture와 오프셋 변환
pub mod topic_161 {
    pub fn bar_offset(base: u64, length: u64, address: u64) -> Option<u64> {
        if length == 0 { return None; }
        let end = base.checked_add(length)?;
        if address < base || address >= end { return None; }
        Some(address - base)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정확한 범위 안
        #[test]
        fn example_1() {
            assert_eq!(bar_offset(0x8000, 0x1000, 0x8000), Some(0));
            assert_eq!(bar_offset(0x8000, 0x1000, 0x8fff), Some(0xfff));
        }

        // 끝·아래 주소·오버플로
        #[test]
        fn example_2() {
            assert_eq!(bar_offset(0x8000, 0x1000, 0x9000), None);
            assert_eq!(bar_offset(0x8000, 0x1000, 0x7fff), None);
            assert_eq!(bar_offset(u64::MAX, 1, u64::MAX), None);
        }
    }
}
