//! A small non-coherent DMA teaching model, not real cache maintenance.
//! CPU cache has 4 write-back lines; device reads/writes backing memory.
//! All actions are deterministic and sequential. No cache eviction,
//! speculative fills, CPU memory ordering, MMIO, or physical addresses.
pub const LINE:usize=16;
pub const LINES:usize=4;
pub const SIZE:usize=LINE*LINES;

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error{Range,Alignment,Busy,NotActive,CpuOwnedByDevice,Direction,DirtyInvalidate}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Direction{ToDevice,FromDevice,Bidirectional}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
struct Span{start:usize,end:usize}
impl Span{
    fn new(start:usize,len:usize)->Result<Self,Error>{
        let end=start.checked_add(len).ok_or(Error::Range)?;
        if end>SIZE{return Err(Error::Range);}
        Ok(Self{start,end})
    }
    fn overlaps(self,other:Self)->bool{self.start<self.end&&other.start<other.end&&self.start<other.end&&other.start<self.end}
    fn contains(self,other:Self)->bool{self.start<=other.start&&other.end<=self.end}
    fn lines(self)->core::ops::Range<usize>{self.start/LINE..self.end/LINE}
}
#[derive(Debug,Clone,Copy,Default)]
struct Line{bytes:[u8;LINE],valid:bool,dirty:bool}

#[derive(Debug)]
pub struct RawMemory{backing:[u8;SIZE],cache:[Line;LINES]}
impl Default for RawMemory{
    fn default()->Self{Self{backing:[0;SIZE],cache:[Line::default();LINES]}}
}

impl RawMemory{
    fn fill(&mut self,index:usize){
        let line=&mut self.cache[index];
        if !line.valid{
            line.bytes.copy_from_slice(&self.backing[index*LINE..(index+1)*LINE]);
            line.valid=true;line.dirty=false;
        }
    }
    pub fn cpu_read(&mut self,start:usize,out:&mut[u8])->Result<(),Error>{
        Span::new(start,out.len())?;
        for(i,dst)in out.iter_mut().enumerate(){
            let address=start+i;let index=address/LINE;
            self.fill(index);
            *dst=self.cache[index].bytes[address%LINE];
        }
        Ok(())
    }
    pub fn cpu_write(&mut self,start:usize,data:&[u8])->Result<(),Error>{
        Span::new(start,data.len())?;
        for(i,&byte)in data.iter().enumerate(){
            let address=start+i;let index=address/LINE;
            self.fill(index);
            let line=&mut self.cache[index];line.bytes[address%LINE]=byte;line.dirty=true;
        }
        Ok(())
    }
    pub fn device_read(&self,start:usize,out:&mut[u8])->Result<(),Error>{
        let s=Span::new(start,out.len())?;
        out.copy_from_slice(&self.backing[s.start..s.end]);Ok(())
    }
    pub fn device_write(&mut self,start:usize,data:&[u8])->Result<(),Error>{
        let s=Span::new(start,data.len())?;
        self.backing[s.start..s.end].copy_from_slice(data);Ok(())
    }
    /// A clean writes the entire dirty cache line to backing memory.
    /// It can overwrite device-updated neighboring bytes in a misused model.
    pub fn clean_line(&mut self,index:usize)->Result<(),Error>{
        let line=self.cache.get_mut(index).ok_or(Error::Range)?;
        if line.valid&&line.dirty{
            self.backing[index*LINE..(index+1)*LINE].copy_from_slice(&line.bytes);
            line.dirty=false;
        }
        Ok(())
    }
    /// In this model dirty invalidation is forbidden, not silently discarded.
    pub fn invalidate_line(&mut self,index:usize)->Result<(),Error>{
        let line=self.cache.get_mut(index).ok_or(Error::Range)?;
        if line.dirty{return Err(Error::DirtyInvalidate);}
        line.valid=false;Ok(())
    }
}

#[derive(Debug,Clone,Copy)]
struct Active{span:Span,direction:Direction}
#[derive(Debug,Default)]
pub struct Managed{memory:RawMemory,active:Option<Active>}
impl Managed{
    fn cpu_span(&self,start:usize,len:usize)->Result<Span,Error>{
        let span=Span::new(start,len)?;
        if self.active.is_some_and(|a|a.span.overlaps(span)){return Err(Error::CpuOwnedByDevice);}
        Ok(span)
    }
    pub fn cpu_read(&mut self,start:usize,out:&mut[u8])->Result<(),Error>{
        self.cpu_span(start,out.len())?;self.memory.cpu_read(start,out)
    }
    pub fn cpu_write(&mut self,start:usize,data:&[u8])->Result<(),Error>{
        self.cpu_span(start,data.len())?;self.memory.cpu_write(start,data)
    }
    /// Single active whole-cache-line buffer. Clean first to preserve bytes
    /// even if a device writes only part of the owned buffer.
    pub fn begin(&mut self,start:usize,len:usize,direction:Direction)->Result<(),Error>{
        if self.active.is_some(){return Err(Error::Busy);}
        let span=Span::new(start,len)?;
        if len==0||!start.is_multiple_of(LINE)||!len.is_multiple_of(LINE){return Err(Error::Alignment);}
        for i in span.lines(){
            self.memory.clean_line(i)?;
            if direction!=Direction::ToDevice{self.memory.invalidate_line(i)?;}
        }
        self.active=Some(Active{span,direction});Ok(())
    }
    fn device_span(&self,start:usize,len:usize,write:bool)->Result<Span,Error>{
        let active=self.active.ok_or(Error::NotActive)?;
        let span=Span::new(start,len)?;
        if !active.span.contains(span){return Err(Error::Range);}
        if (write&&active.direction==Direction::ToDevice)||(!write&&active.direction==Direction::FromDevice){
            return Err(Error::Direction);
        }
        Ok(span)
    }
    pub fn device_read(&self,start:usize,out:&mut[u8])->Result<(),Error>{
        self.device_span(start,out.len(),false)?;self.memory.device_read(start,out)
    }
    pub fn device_write(&mut self,start:usize,data:&[u8])->Result<(),Error>{
        self.device_span(start,data.len(),true)?;self.memory.device_write(start,data)
    }
    /// Model completion means the device has stopped touching the range.
    /// Actual device completion/quiescence is an external obligation.
    pub fn finish(&mut self)->Result<(),Error>{
        let active=self.active.ok_or(Error::NotActive)?;
        if active.direction!=Direction::ToDevice{
            for i in active.span.lines(){self.memory.invalidate_line(i)?;}
        }
        self.active=None;Ok(())
    }
}
