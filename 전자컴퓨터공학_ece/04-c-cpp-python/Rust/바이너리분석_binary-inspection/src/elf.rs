//! Bounded program-header inspection, not an ELF loader.
//! Only little-endian ELF32 and ELF64, ET_EXEC and ET_DYN, regular PH count.
use crate::{le16,le32,le64};

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Class { Elf32, Elf64 }
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error {
    Header, Magic, Class, Endian, Version, FileType, HeaderSize,
    ProgramTable, UnsupportedCount, NoLoad, FileRange, MemoryRange,
    FileLargerThanMemory, Alignment, Order, EntryNotExecutable,
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Segment {
    pub offset:u64, pub vaddr:u64, pub paddr:u64,
    pub filesz:u64, pub memsz:u64, pub flags:u32, pub align:u64,
}
#[derive(Debug,PartialEq,Eq)]
pub struct Image {pub class:Class,pub machine:u16,pub file_type:u16,pub entry:u64,pub loads:Vec<Segment>}

impl Image {
    /// Additional strict boot policy, not a generic ELF validity rule:
    /// entry must point into file-backed executable bytes. ARM Thumb bit 0
    /// is removed for the address comparison; this does not verify instructions.
    pub fn check_entry(&self)->Result<(),Error>{
        let entry=if self.machine==40 && self.class==Class::Elf32 {self.entry&!1}else{self.entry};
        if self.loads.iter().any(|s|s.flags&1!=0 && entry>=s.vaddr && entry-s.vaddr<s.filesz){
            Ok(())
        }else{Err(Error::EntryNotExecutable)}
    }
}
pub fn parse(data:&[u8])->Result<Image,Error>{
    let ident=data.get(..16).ok_or(Error::Header)?;
    if &ident[..4]!=b"\x7fELF"{return Err(Error::Magic);}
    let class=match ident[4]{1=>Class::Elf32,2=>Class::Elf64,_=>return Err(Error::Class)};
    if ident[5]!=1{return Err(Error::Endian);}
    if ident[6]!=1||le32(data,20)!=Some(1){return Err(Error::Version);}
    let (header,phsize) = if class==Class::Elf32{(52_usize,32_usize)}else{(64,56)};
    if data.len()<header{return Err(Error::Header);}
    let h16=|i|le16(data,i).ok_or(Error::Header);
    let h32=|i|le32(data,i).map(u64::from).ok_or(Error::Header);
    let h64=|i|le64(data,i).ok_or(Error::Header);
    let file_type=h16(16)?;
    if !matches!(file_type,2|3){return Err(Error::FileType);}
    let machine=h16(18)?;
    let(entry,phoff,ehsize,phentsize,phnum)=match class{
        Class::Elf32=>(h32(24)?,h32(28)?,h16(40)?,h16(42)?,h16(44)?),
        Class::Elf64=>(h64(24)?,h64(32)?,h16(52)?,h16(54)?,h16(56)?),
    };
    if usize::from(ehsize)!=header || usize::from(phentsize)!=phsize{return Err(Error::HeaderSize);}
    if phnum==0||phnum==u16::MAX{return Err(Error::UnsupportedCount);}
    let start=usize::try_from(phoff).map_err(|_|Error::ProgramTable)?;
    let size=usize::from(phnum).checked_mul(phsize).ok_or(Error::ProgramTable)?;
    let end=start.checked_add(size).ok_or(Error::ProgramTable)?;
    if start<header{return Err(Error::ProgramTable);}
    let table=data.get(start..end).ok_or(Error::ProgramTable)?;
    let mut loads=Vec::new();
    for p in table.chunks_exact(phsize){
        let read32=|i|le32(p,i).ok_or(Error::ProgramTable);
        let wide32=|i|read32(i).map(u64::from);
        let read64=|i|le64(p,i).ok_or(Error::ProgramTable);
        if read32(0)?!=1{continue;}
        let s=match class{
            Class::Elf32=>Segment{offset:wide32(4)?,vaddr:wide32(8)?,paddr:wide32(12)?,
                filesz:wide32(16)?,memsz:wide32(20)?,flags:read32(24)?,align:wide32(28)?},
            Class::Elf64=>Segment{flags:read32(4)?,offset:read64(8)?,vaddr:read64(16)?,
                paddr:read64(24)?,filesz:read64(32)?,memsz:read64(40)?,align:read64(48)?},
        };
        if s.filesz>s.memsz{return Err(Error::FileLargerThanMemory);}
        // Zero-file-size segments do not consume bytes from the file.
        if s.filesz>0 && s.offset.checked_add(s.filesz).is_none_or(|end|end>data.len() as u64){
            return Err(Error::FileRange);
        }
        let end=s.vaddr.checked_add(s.memsz).ok_or(Error::MemoryRange)?;
        if class==Class::Elf32 && end>0x1_0000_0000{return Err(Error::MemoryRange);}
        if s.align>1 && (!s.align.is_power_of_two() || s.vaddr%s.align!=s.offset%s.align){
            return Err(Error::Alignment);
        }
        if loads.last().is_some_and(|prev:&Segment|prev.vaddr>s.vaddr){return Err(Error::Order);}
        loads.push(s);
    }
    if loads.is_empty(){return Err(Error::NoLoad);}
    Ok(Image{class,machine,file_type,entry,loads})
}
