use rust_ffi_lab::*;

#[test]
fn topic_181_layout_cross_language() {
    assert_eq!(c_layout(), rust_layout());
}

#[test]
fn topic_181_layout_known_linux_x64() {
    #[cfg(all(target_arch = "x86_64", target_os = "linux"))]
    assert_eq!(rust_layout(), (12, 4, 4, 8));
}

#[test]
fn topic_182_known_vectors() {
    for (value, expected) in [(0,0), (1,1), (0x8000_0000,1), (u32::MAX,32)] {
        assert_eq!(reference_bitcount(value), expected);
        assert!(compare_popcount(value));
    }
}

#[test]
fn topic_182_exhaustive_low_words_and_high_bits() {
    for value in 0..=65535 {
        assert!(compare_popcount(value));
        assert!(compare_popcount(value << 16));
        assert!(compare_popcount((value << 16) | value));
    }
}

#[test]
fn topic_183_callback_normal_and_wrap() {
    assert_eq!(double_increment(40), 42);
    assert_eq!(double_increment(u32::MAX), 1);
}

#[test]
fn topic_183_callback_involution() {
    for x in [0, 1, 0xa5a5_5a5a, u32::MAX] { assert_eq!(double_invert(x), x); }
}

#[test]
fn topic_184_valid_range_and_empty() {
    assert_eq!(rust_bound_end(4,12,16), RangeResult { status: VALID, end:16 });
    assert_eq!(rust_bound_end(0,0,0), RangeResult { status: VALID, end:0 });
}

#[test]
fn topic_184_invalid_range_and_wrap() {
    for (a,b,c) in [(9,0,8), (u32::MAX,1,u32::MAX)] {
        assert_eq!(rust_bound_end(a,b,c), RangeResult { status: INVALID, end:0 });
    }
}

#[test]
fn topic_185_valid_buffers_and_empty() {
    let a = [0_u8, 255]; let b = [3_u8, 254];
    // SAFETY: both arrays contain exactly two initialized, readable bytes.
    let result = unsafe { rust_bit_errors(a.as_ptr(), b.as_ptr(), 2) };
    assert_eq!(result, BitResult { status: VALID, reserved: 0, errors: 3 });
    // SAFETY: the API explicitly permits null pointers for length zero.
    let empty = unsafe { rust_bit_errors(core::ptr::null(), core::ptr::null(), 0) };
    assert_eq!(empty, BitResult { status: VALID, reserved: 0, errors: 0 });
}

#[test]
fn topic_185_reject_before_dereference() {
    let byte = [1_u8];
    // SAFETY: null is an explicitly rejected case; no slice is constructed.
    let invalid = unsafe { rust_bit_errors(core::ptr::null(), byte.as_ptr(), 1) };
    assert_eq!(invalid.status, INVALID);
    // SAFETY: impossible size is rejected before any pointer dereference.
    let long = unsafe { rust_bit_errors(core::ptr::null(), core::ptr::null(), usize::MAX) };
    assert_eq!(long.status, TOO_LONG);
}
