use rust_linux_io_lab::{notification::{channel,Completion},shared::Region};
use std::{io,time::Duration};
fn main()->io::Result<()>{
    let region=Region::new(4096)?;
    let(mut producer,consumer)=(region.map()?,region.map()?);
    producer.write_at(64,b"DMA fixture")?;
    let mut output=[0_u8;11];consumer.read_at(64,&mut output)?;
    if &output!=b"DMA fixture"{return Err(io::Error::other("shared bytes mismatch"));}
    println!("MEMFD_SHARED_MAPPING_PASS bytes={}",output.len());

    let(tx,mut rx)=channel(4)?;
    for serial in 0..3{tx.send(Completion{generation:1,serial,bytes:64})?;}
    let batch=rx.receive(Duration::from_secs(1))?.ok_or_else(||io::Error::other("missing notification"))?;
    if batch.len()!=3||batch.iter().enumerate().any(|(i,c)|c.serial!=i as u64){
        return Err(io::Error::other("completion batch mismatch"));
    }
    if rx.receive(Duration::ZERO)?.is_some(){return Err(io::Error::other("unexpected notification"));}
    println!("EVENTFD_EPOLL_BATCH_PASS completions={}",batch.len());
    Ok(())
}
