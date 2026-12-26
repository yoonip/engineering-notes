#![no_std]
#![no_main]
#![deny(unsafe_op_in_unsafe_fn)]

use core::{arch::{asm,global_asm},panic::PanicInfo,ptr,sync::atomic::{AtomicU32,Ordering}};
use rust_systick_lab::{reload,control};

static COUNT:AtomicU32=AtomicU32::new(0);
const CSR:*mut u32=0xe000_e010 as *mut u32;
const RVR:*mut u32=0xe000_e014 as *mut u32;
const CVR:*mut u32=0xe000_e018 as *mut u32;
const GOAL:u32=3;

// Interrupts remain masked until RAM initialization and SysTick setup finish.
global_asm!(r#"
.syntax unified
.thumb
.section .text.Reset,"ax",%progbits
.global Reset
.type Reset,%function
.thumb_func
Reset:
    cpsid i
    ldr r0, =__bss_start
    ldr r1, =__bss_end
    movs r2, #0
1:
    cmp r0, r1
    bhs 2f
    str r2, [r0], #4
    b 1b
2:
    bl rust_entry
3:
    b 3b
.size Reset, .-Reset
"#);

fn print(message:&'static[u8]){
    // SAFETY: NUL-terminated static strings; QEMU semihosting is enabled.
    unsafe{asm!("bkpt 0xab",inout("r0") 0x04_u32=>_,inout("r1") message.as_ptr()=>_,options(nostack));}
}
fn exit(code:u32)->!{
    let args=[0x20026_u32,code];
    // SAFETY: readable two-word argument block for SYS_EXIT_EXTENDED.
    unsafe{asm!("bkpt 0xab",inout("r0") 0x20_u32=>_,inout("r1") args.as_ptr()=>_,options(nostack));}
    loop{core::hint::spin_loop();}
}
fn disable_timer(){
    // SAFETY: architected Cortex-M SysTick CSR, emulated privileged code.
    unsafe{ptr::write_volatile(CSR,0);}
}

// The final vector-table word is an actual relocated Thumb function pointer.
// The negative build routes exception 15 to a different handler.
#[cfg(not(feature="wrong_vector"))]
#[used]
#[link_section=".systick_vector"]
static TIMER_VECTOR:extern "C" fn()=SysTick;
#[cfg(feature="wrong_vector")]
#[used]
#[link_section=".systick_vector"]
static TIMER_VECTOR:extern "C" fn()=WrongTimerHandler;

#[cfg(feature="wrong_vector")]
#[no_mangle]
pub extern "C" fn WrongTimerHandler(){
    disable_timer();
    print(b"SYSTICK_UNEXPECTED_HANDLER\n\0");
    exit(2);
}

#[no_mangle]
pub extern "C" fn SysTick(){
    let previous=COUNT.fetch_add(1,Ordering::Relaxed);
    if previous+1==GOAL {disable_timer();}
}

#[no_mangle]
pub extern "C" fn rust_entry()->!{
    print(b"SYSTICK_TEST_ENTERED\n\0");
    COUNT.store(0,Ordering::Relaxed);
    // SAFETY: these are the architected SysTick registers. The reset code
    // masked interrupts. Disable, set reload, clear current, then enable.
    unsafe{
        ptr::write_volatile(CSR,0);
        ptr::write_volatile(RVR,reload(1024).unwrap());
        ptr::write_volatile(CVR,0);
        ptr::write_volatile(CSR,control(!cfg!(feature="no_tickint")));
        asm!("dsb","isb","cpsie i","isb",options(nostack));
    }
    // Bounded instruction loop, not a claim about wall-clock latency.
    // QEMU icount controls virtual time; the external watchdog is separate.
    for _ in 0..2_000_000_u32{
        if COUNT.load(Ordering::Relaxed)>=GOAL {break;}
        core::hint::spin_loop();
    }
    // SAFETY: mask local interrupts before taking the final counter snapshot.
    unsafe{asm!("cpsid i","isb",options(nostack));}
    disable_timer();
    let count=COUNT.load(Ordering::Relaxed);
    if count==0 {print(b"SYSTICK_IRQ_TIMEOUT\n\0");exit(1);}
    if count!=GOAL {print(b"SYSTICK_COUNT_MISMATCH\n\0");exit(1);}
    print(b"SYSTICK_IRQ_COUNT_3_PASS\n\0");
    exit(0)
}
#[no_mangle]
pub extern "C" fn DefaultHandler()->!{
    print(b"UNEXPECTED_EXCEPTION\n\0");exit(2)
}
#[panic_handler]
fn panic(_:&PanicInfo)->!{print(b"PANIC\n\0");exit(3)}
