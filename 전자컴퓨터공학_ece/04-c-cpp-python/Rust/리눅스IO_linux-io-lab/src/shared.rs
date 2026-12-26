//! Two mappings of a private memfd: actual Linux shared memory, not DMA/MMIO.
use std::{io,marker::PhantomData,os::fd::{AsRawFd,FromRawFd,OwnedFd},ptr::NonNull,rc::Rc};

const MAX_BYTES:usize=1024*1024;
fn invalid(msg:&'static str)->io::Error{io::Error::new(io::ErrorKind::InvalidInput,msg)}

/// The region and its mappings are intentionally confined to one thread.
/// This prevents safe callers from making concurrent aliased byte accesses.
///
/// ```compile_fail
/// let region = rust_linux_io_lab::shared::Region::new(4096).unwrap();
/// std::thread::spawn(move || drop(region));
/// ```
pub struct Region{fd:OwnedFd,len:usize,_single_thread:PhantomData<Rc<()>>}
impl Region{
    pub fn new(len:usize)->io::Result<Self>{
        if len==0||len>MAX_BYTES{return Err(invalid("invalid region size"));}
        // SAFETY: static NUL-terminated name; memfd_create returns an owned FD.
        let raw=unsafe{libc::memfd_create(c"validation-region".as_ptr(),libc::MFD_CLOEXEC)};
        if raw<0{return Err(io::Error::last_os_error());}
        // SAFETY: raw is a newly returned, valid descriptor, not already owned.
        let fd=unsafe{OwnedFd::from_raw_fd(raw)};
        // SAFETY: fd remains live and len has been bounded to 1 MiB.
        if unsafe{libc::ftruncate(fd.as_raw_fd(),len as libc::off_t)}!=0{
            return Err(io::Error::last_os_error());
        }
        Ok(Self{fd,len,_single_thread:PhantomData})
    }
    pub fn map(&self)->io::Result<Mapping>{
        // SAFETY: the private memfd has len bytes. The returned mapping is
        // checked before use; only this API accesses the mapped bytes.
        let raw=unsafe{libc::mmap(std::ptr::null_mut(),self.len,libc::PROT_READ|libc::PROT_WRITE,
                                  libc::MAP_SHARED,self.fd.as_raw_fd(),0)};
        if raw==libc::MAP_FAILED{return Err(io::Error::last_os_error());}
        let Some(ptr)=NonNull::new(raw.cast::<u8>()) else{
            // SAFETY: a successful mmap, even if null, must be released.
            unsafe{libc::munmap(raw,self.len);}
            return Err(io::Error::other("null mapping unsupported"));
        };
        Ok(Mapping{ptr,len:self.len,_single_thread:PhantomData})
    }
}

/// No references to the mapped storage are handed out. Mappings may alias
/// the same memfd; they are !Send and !Sync, and accesses must stay sequential.
/// The private file is not exposed and is never resized through this API.
/// Assumes no external process modifies/truncates the private memfd.
///
/// ```compile_fail
/// let region = rust_linux_io_lab::shared::Region::new(4096).unwrap();
/// let mapping = region.map().unwrap();
/// std::thread::spawn(move || drop(mapping));
/// ```
pub struct Mapping{ptr:NonNull<u8>,len:usize,_single_thread:PhantomData<Rc<()>>}
impl Mapping{
    fn range(&self,offset:usize,count:usize)->io::Result<()>{
        if offset.checked_add(count).is_none_or(|end|end>self.len){Err(invalid("mapping range exceeded"))}
        else{Ok(())}
    }
    pub fn write_at(&mut self,offset:usize,data:&[u8])->io::Result<()>{
        self.range(offset,data.len())?;
        for (i,&byte) in data.iter().enumerate(){
            // SAFETY: checked range, live writable mapping, sequential access.
            unsafe{std::ptr::write_volatile(self.ptr.as_ptr().add(offset+i),byte);}
        }
        Ok(())
    }
    pub fn read_at(&self,offset:usize,out:&mut[u8])->io::Result<()>{
        self.range(offset,out.len())?;
        for (i,byte) in out.iter_mut().enumerate(){
            // SAFETY: checked range, live readable initialized memfd bytes.
            *byte=unsafe{std::ptr::read_volatile(self.ptr.as_ptr().add(offset+i))};
        }
        Ok(())
    }
}
impl Drop for Mapping{
    fn drop(&mut self){
        // SAFETY: exactly this mmap range, released once by its owner.
        unsafe{libc::munmap(self.ptr.as_ptr().cast(),self.len);}
    }
}
