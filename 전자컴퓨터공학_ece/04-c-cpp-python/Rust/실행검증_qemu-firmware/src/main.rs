#![no_std]
#![no_main]
#![deny(unsafe_op_in_unsafe_fn)]

use core::{arch::asm,hint::black_box,panic::PanicInfo};
use rust_qemu_firmware::{copy_checked,crc16,integrity,parse_frame};

// Only local semihosted console output and process exit are used.
fn write0(message:&'static [u8]){
    debug_assert_eq!(message.last(),Some(&0));
    // SAFETY: all call sites pass a static NUL-terminated byte string;
    // QEMU is launched with semihosting enabled.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x04_u32=>_,inout("r1") message.as_ptr()=>_,options(nostack));}
}
fn exit(code:u32)->!{
    let block=[0x20026_u32,code];
    // SAFETY: SYS_EXIT_EXTENDED receives a readable two-word argument block.
    // The block remains live throughout this semihosting operation.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x20_u32=>_,inout("r1") block.as_ptr()=>_,options(nostack));}
    loop {core::hint::spin_loop();}
}
fn require(ok:bool, failure:&'static[u8]){
    if !ok {write0(failure);exit(1);}
}

#[no_mangle]
pub extern "C" fn Reset()->!{
    write0(b"QEMU_RESET_ENTERED\n\0");

    // black_box prevents the fixed fixtures from being reduced to constants
    // by the optimizer. The checks execute on the emulated CPU.
    let payload=black_box(&b"123456789"[..]);
    require(crc16(payload)==0x29b1,b"QEMU_CRC_FAIL\n\0");
    let frame=black_box(&b"\x09123456789\xb1\x29"[..]);
    require(parse_frame(frame)==Ok(payload),b"QEMU_FRAME_FAIL\n\0");
    require(parse_frame(&frame[..frame.len()-1]).is_err(),b"QEMU_TRUNCATION_FAIL\n\0");
    write0(b"QEMU_CRC_AND_FRAME_PASS\n\0");

    let source=black_box([0x55,0xaa,0,255]);
    let mut destination=[0_u8;4];
    require(copy_checked(&source,&mut destination),b"QEMU_COPY_FAIL\n\0");
    if cfg!(feature="inject_fault") {
        destination[black_box(2)]^=1;
        write0(b"QEMU_FAULT_INJECTED\n\0");
    }
    require(integrity(&source,&destination),b"QEMU_INTEGRITY_FAIL\n\0");
    write0(b"QEMU_FIRMWARE_PASS\n\0");
    exit(0)
}

#[no_mangle]
pub extern "C" fn DefaultHandler()->!{
    write0(b"QEMU_UNEXPECTED_EXCEPTION\n\0");exit(2)
}

#[panic_handler]
fn panic(_:&PanicInfo)->!{
    write0(b"QEMU_PANIC\n\0");exit(3)
}
