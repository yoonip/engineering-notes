use rust_practice::*;
fn main() {
    println!("count={}", count_equal(&[1, 2, 1], 1));
    println!("reverse={}", reverse_scalars("A한🙂"));
    println!("lower_bound={}", lower_bound(&[1, 3, 3, 7], 3));
    println!("balanced={}", balanced("([])"));
    println!("gcd={}", gcd(48, 18));
    println!("overflow={:?}", checked_end(u32::MAX, 1, u32::MAX));
    println!("payload={:?}", parse_frame(&[2, 0, 10, 20]));
    let mut fifo = Ring::<u8, 2>::new();
    assert_eq!(fifo.push(7), Ok(()));
    println!("fifo={:?}", fifo.pop());
    println!("mean={:?}", integer_mean(&[2, 3]));
    println!("field={:?}", set_field(0xA5, 4, 4, 3));
}
