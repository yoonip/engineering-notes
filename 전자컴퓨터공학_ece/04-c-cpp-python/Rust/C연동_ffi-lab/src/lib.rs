#![deny(unsafe_op_in_unsafe_fn)]

//! Native Linux C/Rust interoperability lab.
//! These exported types use the C ABI; they are not a serialized file format.

#[repr(C)]
pub struct Header {
    pub opcode: u8,
    pub address: u32,
    pub length: u16,
}

unsafe extern "C" {
    fn c_header_size() -> usize;
    fn c_header_alignment() -> usize;
    fn c_address_offset() -> usize;
    fn c_length_offset() -> usize;
    fn c_bitcount(value: u32) -> u32;
    fn c_apply_twice(operation: extern "C" fn(u32) -> u32, value: u32) -> u32;
}

/// Actual C layout, compared against Rust's repr(C) layout.
pub fn c_layout() -> (usize, usize, usize, usize) {
    // SAFETY: these C functions return sizeof/alignof/offsetof only.
    unsafe { (c_header_size(), c_header_alignment(), c_address_offset(), c_length_offset()) }
}

pub fn rust_layout() -> (usize, usize, usize, usize) {
    (core::mem::size_of::<Header>(), core::mem::align_of::<Header>(),
     core::mem::offset_of!(Header, address), core::mem::offset_of!(Header, length))
}

pub fn reference_bitcount(value: u32) -> u32 {
    // SAFETY: uint32_t/u32 agree for this native C ABI; no pointers are passed.
    unsafe { c_bitcount(value) }
}

pub fn compare_popcount(value: u32) -> bool {
    value.count_ones() == reference_bitcount(value)
}

extern "C" fn add_one(value: u32) -> u32 { value.wrapping_add(1) }
extern "C" fn invert(value: u32) -> u32 { !value }

pub fn double_increment(value: u32) -> u32 {
    // SAFETY: C invokes this valid non-unwinding C-ABI function twice.
    unsafe { c_apply_twice(add_one, value) }
}

pub fn double_invert(value: u32) -> u32 {
    // SAFETY: the same callback contract as above.
    unsafe { c_apply_twice(invert, value) }
}

pub const VALID: u32 = 0;
pub const INVALID: u32 = 1;
pub const TOO_LONG: u32 = 2;

#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RangeResult {
    pub status: u32,
    pub end: u32,
}

#[no_mangle]
pub extern "C" fn rust_bound_end(offset: u32, size: u32, capacity: u32) -> RangeResult {
    // Check addition before comparing; invalid ranges never produce an end value.
    match offset.checked_add(size) {
        Some(end) if end <= capacity => RangeResult { status: VALID, end },
        _ => RangeResult { status: INVALID, end: 0 },
    }
}

#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BitResult {
    pub status: u32,
    pub reserved: u32,
    pub errors: u64,
}

/// Count differing bits in two caller-owned byte ranges.
///
/// A zero-length request succeeds without inspecting pointers.
/// Null pointers and impossible lengths are rejected before constructing slices.
///
/// # Safety
/// If len > 0, both non-null pointers must identify initialized bytes readable
/// for len bytes in a single allocation each, remain valid for the call, and
/// not be concurrently mutated. The caller must uphold Rust's slice rules.
/// A non-null address alone does not establish any of these conditions.
#[no_mangle]
pub unsafe extern "C" fn rust_bit_errors(a: *const u8, b: *const u8, len: usize) -> BitResult {
    if len == 0 { return BitResult { status: VALID, reserved: 0, errors: 0 }; }
    if len > isize::MAX as usize || len as u128 > u128::from(u64::MAX / 8) {
        return BitResult { status: TOO_LONG, reserved: 0, errors: 0 };
    }
    if a.is_null() || b.is_null() {
        return BitResult { status: INVALID, reserved: 0, errors: 0 };
    }
    // SAFETY: caller's documented allocation, initialization, and lifetime
    // obligations apply after the length and null checks. The slices do not escape.
    let (a, b) = unsafe {
        (core::slice::from_raw_parts(a, len), core::slice::from_raw_parts(b, len))
    };
    let errors = a.iter().zip(b).map(|(&x, &y)| u64::from((x ^ y).count_ones())).sum();
    BitResult { status: VALID, reserved: 0, errors }
}
