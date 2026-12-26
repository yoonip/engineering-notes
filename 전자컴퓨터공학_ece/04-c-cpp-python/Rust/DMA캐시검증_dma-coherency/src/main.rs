use rust_dma_coherency_lab::{RawMemory,Managed,Direction,LINE};
fn main(){
    let mut raw=RawMemory::default();let mut got=[0];
    raw.cpu_write(0,&[0x5a]).unwrap();
    raw.device_read(0,&mut got).unwrap();assert_eq!(got,[0]);
    println!("MISSING_CLEAN_STALE_DETECTED");
    raw.clean_line(0).unwrap();raw.device_read(0,&mut got).unwrap();assert_eq!(got,[0x5a]);
    raw.device_write(0,&[0xa5]).unwrap();raw.cpu_read(0,&mut got).unwrap();assert_eq!(got,[0x5a]);
    println!("MISSING_INVALIDATE_STALE_DETECTED");
    raw.invalidate_line(0).unwrap();raw.cpu_read(0,&mut got).unwrap();assert_eq!(got,[0xa5]);
    let mut managed=Managed::default();
    managed.cpu_write(0,&[0x5a;LINE]).unwrap();managed.begin(0,LINE,Direction::Bidirectional).unwrap();
    managed.device_read(0,&mut got).unwrap();assert_eq!(got,[0x5a]);
    managed.device_write(0,&[0xa5]).unwrap();managed.finish().unwrap();
    managed.cpu_read(0,&mut got).unwrap();assert_eq!(got,[0xa5]);
    println!("MANAGED_DMA_MODEL_PASS");
}
