// 174. 클록 분주기와 목표 주파수의 제약
pub mod topic_174 {
    pub fn divider_at_most(input_hz: u32, max_hz: u32, max_divider: u32) -> Option<u32> {
        if input_hz == 0 || max_hz == 0 || max_divider == 0 { return None; }
        let divider = input_hz.div_ceil(max_hz);
        (divider <= max_divider).then_some(divider)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정확한 분주와 올림
        #[test]
        fn example_1() {
            assert_eq!(divider_at_most(100, 25, 32), Some(4));
            assert_eq!(divider_at_most(100, 30, 32), Some(4));
        }

        // 독립 부등식과 제한
        #[test]
        fn example_2() {
            for input in 1..100 { for limit in 1..100 {
                let d = divider_at_most(input, limit, 100).unwrap();
                assert!(u64::from(input) <= u64::from(limit)*u64::from(d));
                if d > 1 { assert!(u64::from(input) > u64::from(limit)*u64::from(d-1)); }
            }}
            assert_eq!(divider_at_most(100, 1, 16), None);
            assert_eq!(divider_at_most(1, 0, 16), None);
        }
    }
}

// 175. 순환 타이머와 timeout 계약
pub mod topic_175 {
    pub fn expired(start: u32, now: u32, timeout: u32) -> bool {
        now.wrapping_sub(start) >= timeout
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정상·동일 시각
        #[test]
        fn example_1() {
            assert!(!expired(100, 105, 6));
            assert!(expired(100, 106, 6));
            assert!(expired(100, 100, 0));
        }

        // u32 경계 랩
        #[test]
        fn example_2() {
            assert!(!expired(u32::MAX-2, 1, 5));
            assert!(expired(u32::MAX-2, 2, 5));
        }
    }
}

// 176. 두 점을 이용한 선형 보정
pub mod topic_176 {
    pub fn interpolate(raw: i32, raw0: i32, raw1: i32, y0: i32, y1: i32) -> Option<i32> {
        if raw0 >= raw1 || raw < raw0 || raw > raw1 { return None; }
        let dx = i128::from(raw) - i128::from(raw0);
        let span = i128::from(raw1) - i128::from(raw0);
        let dy = i128::from(y1) - i128::from(y0);
        i32::try_from(i128::from(y0) + dx * dy / span).ok()
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 양·음 기울기
        #[test]
        fn example_1() {
            assert_eq!(interpolate(5, 0, 10, 0, 100), Some(50));
            assert_eq!(interpolate(5, 0, 10, 100, 0), Some(50));
        }

        // 극단점과 입력 거절
        #[test]
        fn example_2() {
            assert_eq!(interpolate(i32::MAX, i32::MIN, i32::MAX, i32::MIN, i32::MAX), Some(i32::MAX));
            assert_eq!(interpolate(11,0,10,0,100), None);
            assert_eq!(interpolate(0,0,0,0,100), None);
        }
    }
}

// 177. Shmoo 결과의 중심 연결 구간
pub mod topic_177 {
    pub fn connected_pass(samples: &[bool], center: usize) -> Option<(usize, usize)> {
        if !*samples.get(center)? { return None; }
        let mut low = center;
        let mut high = center;
        while low > 0 && samples[low - 1] { low -= 1; }
        while high < samples.len() - 1 && samples[high + 1] { high += 1; }
        Some((low, high))
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 분리된 PASS island
        #[test]
        fn example_1() {
            assert_eq!(connected_pass(&[true,false,true,true,true,false,true],3), Some((2,4)));
            assert_eq!(connected_pass(&[true,true],0), Some((0,1)));
        }

        // 기준점 실패·빈 배열
        #[test]
        fn example_2() {
            assert_eq!(connected_pass(&[true,false,true],1), None);
            assert_eq!(connected_pass(&[],0), None);
        }
    }
}

// 178. 온도 soak의 안정 창
pub mod topic_178 {
    pub fn stable_window(temperatures_mc: &[i32], max_spread_mc: u32) -> bool {
        let Some(low) = temperatures_mc.iter().min() else { return false; };
        let high = temperatures_mc.iter().max().unwrap();
        high.abs_diff(*low) <= max_spread_mc
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 한정된 변동
        #[test]
        fn example_1() {
            assert!(stable_window(&[55000,55100,54950],150));
            assert!(!stable_window(&[55000,55100,54950],149));
        }

        // 빈 창 및 전체 정수 범위
        #[test]
        fn example_2() {
            assert!(!stable_window(&[],100));
            assert!(stable_window(&[0],0));
            assert!(stable_window(&[i32::MIN,i32::MAX],u32::MAX));
        }
    }
}

// 179. 부트 단계 순서의 최초 불일치
pub mod topic_179 {
    #[derive(Debug,Clone,Copy,PartialEq,Eq)]
    pub enum BootStage { Rom, Loader, Dram, Kernel, Userspace }
    pub fn first_difference(expected: &[BootStage], observed: &[BootStage]) -> Option<usize> {
        expected.iter().zip(observed).position(|(a,b)| a != b)
            .or_else(|| (expected.len() != observed.len()).then_some(expected.len().min(observed.len())))
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 완료·정상 순서
        #[test]
        fn example_1() {
            use BootStage::*;
            let e = [Rom, Loader, Dram, Kernel, Userspace];
            assert_eq!(first_difference(&e,&e),None);
        }

        // 누락·순서 오류·추가 단계
        #[test]
        fn example_2() {
            use BootStage::*;
            let e=[Rom, Loader, Dram, Kernel];
            assert_eq!(first_difference(&e,&[Rom,Loader]),Some(2));
            assert_eq!(first_difference(&e,&[Rom,Dram,Loader,Kernel]),Some(1));
            assert_eq!(first_difference(&[Rom],&[Rom,Loader]),Some(1));
        }
    }
}

// 180. PASS/FAIL/SKIP/ERROR와 완결성
pub mod topic_180 {
    #[derive(Debug,Clone,Copy,PartialEq,Eq)]
    pub enum Verdict { Pass, Fail, Skip, Error }
    pub fn all_required_pass(expected_count: usize, observed: &[Verdict]) -> bool {
        expected_count > 0 && observed.len() == expected_count
            && observed.iter().all(|v| *v == Verdict::Pass)
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        // 정확히 완료
        #[test]
        fn example_1() {
            use Verdict::*;
            assert!(all_required_pass(2,&[Pass,Pass]));
        }

        // 누락·실패·오류·미실행
        #[test]
        fn example_2() {
            use Verdict::*;
            for v in [Fail,Skip,Error] { assert!(!all_required_pass(2,&[Pass,v])); }
            assert!(!all_required_pass(2,&[Pass]));
            assert!(!all_required_pass(1,&[Pass,Pass]));
            assert!(!all_required_pass(0,&[]));
        }
    }
}
