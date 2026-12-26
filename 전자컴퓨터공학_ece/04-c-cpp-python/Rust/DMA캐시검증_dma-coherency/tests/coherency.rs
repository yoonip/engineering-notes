use rust_dma_coherency_lab::*;
#[test]
fn missing_clean_has_stale_device_bytes(){
    let mut m=RawMemory::default();let mut out=[0];
    m.cpu_write(0,&[0x5a]).unwrap();m.device_read(0,&mut out).unwrap();assert_eq!(out,[0]);
    m.clean_line(0).unwrap();m.device_read(0,&mut out).unwrap();assert_eq!(out,[0x5a]);
}
#[test]
fn missing_invalidate_has_stale_cpu_bytes(){
    let mut m=RawMemory::default();let mut out=[0];
    m.cpu_read(0,&mut out).unwrap();m.device_write(0,&[0xa5]).unwrap();
    m.cpu_read(0,&mut out).unwrap();assert_eq!(out,[0]);
    m.invalidate_line(0).unwrap();m.cpu_read(0,&mut out).unwrap();assert_eq!(out,[0xa5]);
}
#[test]
fn false_sharing_writeback_overwrites_device_byte(){
    let mut m=RawMemory::default();let mut out=[0;2];
    m.cpu_write(0,&[0x11]).unwrap(); // CPU owns byte 0, cache owns full line.
    m.device_write(1,&[0x22]).unwrap();
    m.device_read(0,&mut out).unwrap();assert_eq!(out,[0,0x22]);
    m.clean_line(0).unwrap();
    m.device_read(0,&mut out).unwrap();assert_eq!(out,[0x11,0]); // device byte lost
}
#[test]
fn dirty_invalidation_rejected(){
    let mut m=RawMemory::default();let mut out=[0];
    m.cpu_write(0,&[9]).unwrap();assert_eq!(m.invalidate_line(0),Err(Error::DirtyInvalidate));
    m.cpu_read(0,&mut out).unwrap();assert_eq!(out,[9]);
    m.clean_line(0).unwrap();m.invalidate_line(0).unwrap();
}
#[test]
fn to_device_clean_and_direction(){
    let mut m=Managed::default();let mut out=[0;2];
    m.cpu_write(0,&[1,2]).unwrap();m.begin(0,LINE,Direction::ToDevice).unwrap();
    m.device_read(0,&mut out).unwrap();assert_eq!(out,[1,2]);
    assert_eq!(m.device_write(0,&[9]),Err(Error::Direction));
    assert_eq!(m.cpu_read(0,&mut out),Err(Error::CpuOwnedByDevice));
    m.finish().unwrap();m.cpu_read(0,&mut out).unwrap();assert_eq!(out,[1,2]);
}
#[test]
fn from_device_and_other_cache_line(){
    let mut m=Managed::default();let mut out=[0;2];
    m.cpu_read(0,&mut out).unwrap();m.begin(0,LINE,Direction::FromDevice).unwrap();
    assert_eq!(m.device_read(0,&mut out),Err(Error::Direction));
    assert_eq!(m.cpu_write(0,&[9]),Err(Error::CpuOwnedByDevice));
    m.cpu_write(LINE,&[7]).unwrap();m.device_write(0,&[3,4]).unwrap();
    m.finish().unwrap();m.cpu_read(0,&mut out).unwrap();assert_eq!(out,[3,4]);
    m.cpu_read(LINE,&mut out).unwrap();assert_eq!(out,[7,0]);
}
#[test]
fn bidirectional_partial_write_preserves_other_bytes(){
    let mut m=Managed::default();let mut out=[0;LINE];let original=[0x5a;LINE];
    m.cpu_write(LINE,&original).unwrap();m.begin(LINE,LINE,Direction::Bidirectional).unwrap();
    m.device_read(LINE,&mut out).unwrap();assert_eq!(out,original);
    m.device_write(LINE+4,&[1,2]).unwrap();m.finish().unwrap();
    m.cpu_read(LINE,&mut out).unwrap();let mut expected=original;expected[4..6].copy_from_slice(&[1,2]);
    assert_eq!(out,expected);
}
#[test]
fn invalid_range_and_no_active(){
    let mut m=Managed::default();let mut out=[0];
    for(start,len,error)in [(1,LINE,Error::Alignment),(0,1,Error::Alignment),(0,0,Error::Alignment),(SIZE,LINE,Error::Range),(usize::MAX,1,Error::Range)]{
        assert_eq!(m.begin(start,len,Direction::ToDevice),Err(error));
    }
    assert_eq!(m.finish(),Err(Error::NotActive));
    assert_eq!(m.device_read(0,&mut out),Err(Error::NotActive));
    m.cpu_write(0,&[9]).unwrap();
}
#[test]
fn ownership_and_range_on_two_lines(){
    let mut m=Managed::default();let mut out=[0;2];
    m.begin(LINE,2*LINE,Direction::Bidirectional).unwrap();
    assert_eq!(m.begin(0,LINE,Direction::ToDevice),Err(Error::Busy));
    assert_eq!(m.cpu_write(LINE-1,&[1,2]),Err(Error::CpuOwnedByDevice));
    assert_eq!(m.device_write(3*LINE-1,&[1,2]),Err(Error::Range));
    assert_eq!(m.device_read(LINE-1,&mut out),Err(Error::Range));
    m.cpu_write(3*LINE,&[5]).unwrap();
    m.device_write(3*LINE-2,&[1,2]).unwrap();
    m.finish().unwrap();m.cpu_read(3*LINE-2,&mut out).unwrap();assert_eq!(out,[1,2]);
    m.cpu_read(3*LINE,&mut out[..1]).unwrap();assert_eq!(out[0],5);
}
#[test]
fn exhaustive_byte_patterns_against_plain_array(){
    for x in 0_u8..=255{for index in 0..LINE{
        let mut m=Managed::default();
        let mut reference=[x;LINE];
        m.cpu_write(0,&reference).unwrap();m.begin(0,LINE,Direction::Bidirectional).unwrap();
        let mut got=[0;LINE];m.device_read(0,&mut got).unwrap();assert_eq!(got,reference);
        m.device_write(index,&[!x]).unwrap();reference[index] = !x;
        m.finish().unwrap();m.cpu_read(0,&mut got).unwrap();assert_eq!(got,reference);
    }}
}
