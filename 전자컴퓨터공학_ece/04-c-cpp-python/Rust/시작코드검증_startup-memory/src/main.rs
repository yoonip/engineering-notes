#![no_std]
#![no_main]
#![deny(unsafe_op_in_unsafe_fn)]

use core::{arch::{asm,global_asm},hint::black_box,panic::PanicInfo,ptr};
use rust_startup_memory_lab::pattern;

#[used]
#[no_mangle]
static mut INITIALIZED:u32=0x1234_5678;
#[used]
#[no_mangle]
static mut ZEROED:u32=0;
#[used]
#[no_mangle]
static mut SCRATCH:[u32;32]=[0;32];

// No Rust call occurs before startup. Deliberately poison the linked RAM
// sections first to model dirty memory and make missing initialization visible.
// Only the emulator fixture's data/bss ranges are modified, not arbitrary memory.
global_asm!(r#"
.syntax unified
.thumb
.section .text.Reset,"ax",%progbits
.global Reset
.type Reset,%function
.thumb_func
Reset:
    ldr r0, =__data_start
    ldr r1, =__data_end
    ldr r2, =0xdeadbeef
1:
    cmp r0, r1
    bhs 2f
    str r2, [r0], #4
    b 1b
2:
    ldr r0, =__bss_start
    ldr r1, =__bss_end
3:
    cmp r0, r1
    bhs 4f
    str r2, [r0], #4
    b 3b
4:
    .if {skip_data} == 0
    ldr r0, =__data_load
    ldr r1, =__data_start
    ldr r2, =__data_end
5:
    cmp r1, r2
    bhs 6f
    ldr r3, [r0], #4
    str r3, [r1], #4
    b 5b
6:
    .endif
    .if {skip_bss} == 0
    ldr r0, =__bss_start
    ldr r1, =__bss_end
    movs r2, #0
7:
    cmp r0, r1
    bhs 8f
    str r2, [r0], #4
    b 7b
8:
    .endif
    bl rust_entry
9:
    b 9b
.size Reset, .-Reset
"#,skip_data=const (cfg!(feature="skip_data") as u32),skip_bss=const (cfg!(feature="skip_bss") as u32));

fn print(message:&'static[u8]){
    // SAFETY: each call site passes a NUL-terminated static byte string.
    // QEMU semihosting is explicitly enabled. This is not device UART I/O.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x04_u32=>_,inout("r1") message.as_ptr()=>_,options(nostack));}
}
fn exit(code:u32)->!{
    let args=[0x20026_u32,code];
    // SAFETY: SYS_EXIT_EXTENDED takes a readable live two-word argument block.
    unsafe {asm!("bkpt 0xab",inout("r0") 0x20_u32=>_,inout("r1") args.as_ptr()=>_,options(nostack));}
    loop {core::hint::spin_loop();}
}
fn require(ok:bool,error:&'static[u8]){
    if !ok{print(error);exit(1);}
}

#[no_mangle]
pub extern "C" fn rust_entry()->!{
    print(b"STARTUP_RUST_ENTERED\n\0");
    // SAFETY: only this single-threaded firmware accesses these aligned statics.
    // Startup assembly completed the declared linker ranges before entry.
    let (data,bss)=unsafe{(ptr::read_volatile(ptr::addr_of!(INITIALIZED)),ptr::read_volatile(ptr::addr_of!(ZEROED)))};
    require(data==0x1234_5678,b"DATA_INIT_FAIL\n\0");
    print(b"DATA_COPY_PASS\n\0");
    require(bss==0,b"BSS_INIT_FAIL\n\0");
    print(b"BSS_ZERO_PASS\n\0");
    let scratch=ptr::addr_of_mut!(SCRATCH).cast::<u32>();
    // SAFETY: the 32 elements of SCRATCH are writable and exclusively accessed
    // by this execution; there is no concurrent interrupt/DMA writer.
    unsafe{
        for i in 0..32{require(ptr::read_volatile(scratch.add(i))==0,b"BSS_SCRATCH_FAIL\n\0");}
        for inverse in [false,true]{
            for i in 0..32{ptr::write_volatile(scratch.add(i),pattern(i,inverse));}
            if cfg!(feature="inject_ram") && !inverse{
                let index=black_box(7_usize);
                let word=ptr::read_volatile(scratch.add(index));
                ptr::write_volatile(scratch.add(index),word^1);
                print(b"RAM_FAULT_INJECTED\n\0");
            }
            for i in 0..32{
                require(ptr::read_volatile(scratch.add(i))==pattern(i,inverse),b"RAM_VERIFY_FAIL\n\0");
            }
        }
    }
    print(b"RAM_PATTERN_PASS\n\0");
    print(b"STARTUP_MEMORY_PASS\n\0");
    exit(0)
}

#[no_mangle]
pub extern "C" fn DefaultHandler()->!{
    print(b"UNEXPECTED_EXCEPTION\n\0");exit(2)
}
#[panic_handler]
fn panic(_:&PanicInfo)->!{print(b"PANIC\n\0");exit(3)}
