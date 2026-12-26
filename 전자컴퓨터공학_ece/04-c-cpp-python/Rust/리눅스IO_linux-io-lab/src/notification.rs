//! eventfd + epoll notification channel for an in-process device surrogate.
//! A notification count is not a DMA completion ID; the queue is authoritative.
use std::{collections::VecDeque,io,mem::MaybeUninit,
    os::fd::{AsRawFd,FromRawFd,OwnedFd},sync::{Arc,Mutex},time::{Duration,Instant}};

fn owned(raw:libc::c_int)->io::Result<OwnedFd>{
    if raw<0{return Err(io::Error::last_os_error());}
    // SAFETY: called only on a newly returned, otherwise unowned descriptor.
    Ok(unsafe{OwnedFd::from_raw_fd(raw)})
}

struct EventFd(OwnedFd);
impl EventFd{
    fn new()->io::Result<Self>{
        // SAFETY: valid Linux flags; the initial value is zero.
        Ok(Self(owned(unsafe{libc::eventfd(0,libc::EFD_NONBLOCK|libc::EFD_CLOEXEC)})?))
    }
    fn signal(&self)->io::Result<()>{
        let value=1_u64;
        loop{
            // SAFETY: eventfd is live; the kernel reads exactly eight initialized bytes.
            let n=unsafe{libc::write(self.0.as_raw_fd(),(&value as *const u64).cast(),8)};
            if n==8{return Ok(());}
            if n>=0{return Err(io::Error::other("short eventfd write"));}
            let e=io::Error::last_os_error();
            if e.kind()!=io::ErrorKind::Interrupted{return Err(e);}
        }
    }
    fn drain(&self)->io::Result<Option<u64>>{
        let mut value=0_u64;
        loop{
            // SAFETY: eventfd is live; output points to eight writable bytes.
            let n=unsafe{libc::read(self.0.as_raw_fd(),(&mut value as *mut u64).cast(),8)};
            if n==8{return Ok(Some(value));}
            if n>=0{return Err(io::Error::other("short eventfd read"));}
            let e=io::Error::last_os_error();
            match e.kind(){io::ErrorKind::Interrupted=>continue,io::ErrorKind::WouldBlock=>return Ok(None),_=>return Err(e)}
        }
    }
}
struct Poller(OwnedFd);
impl Poller{
    fn new(event:&EventFd)->io::Result<Self>{
        // SAFETY: valid epoll_create1 flags.
        let fd=owned(unsafe{libc::epoll_create1(libc::EPOLL_CLOEXEC)})?;
        let mut ev=libc::epoll_event{events:libc::EPOLLIN as u32,u64:1};
        // SAFETY: both descriptors are live, epoll copies the event specification.
        if unsafe{libc::epoll_ctl(fd.as_raw_fd(),libc::EPOLL_CTL_ADD,event.0.as_raw_fd(),&mut ev)}!=0{
            return Err(io::Error::last_os_error());
        }
        Ok(Self(fd))
    }
    fn wait(&self,budget:Duration)->io::Result<bool>{
        // Restrict this test channel to a bounded practical wait budget.
        if budget>Duration::from_secs(60){return Err(io::Error::new(io::ErrorKind::InvalidInput,"wait budget too large"));}
        let start=Instant::now();
        loop{
            let remaining=budget.saturating_sub(start.elapsed());
            let ms=remaining.as_nanos().div_ceil(1_000_000) as i32;
            let mut event=MaybeUninit::<libc::epoll_event>::uninit();
            // SAFETY: live epoll FD, storage for one event, bounded timeout.
            let n=unsafe{libc::epoll_wait(self.0.as_raw_fd(),event.as_mut_ptr(),1,ms)};
            if n==0{return Ok(false);}
            if n<0{
                let e=io::Error::last_os_error();
                if e.kind()!=io::ErrorKind::Interrupted{return Err(e);}
                if start.elapsed()>=budget{return Ok(false);}
                continue;
            }
            // SAFETY: epoll_wait returned one initialized event.
            let event=unsafe{event.assume_init()};
            let flags=event.events; // epoll_event can be packed; copy by value.
            if flags&(libc::EPOLLERR|libc::EPOLLHUP) as u32!=0{return Err(io::Error::other("epoll error or hangup"));}
            if flags&libc::EPOLLIN as u32!=0{return Ok(true);}
            return Err(io::Error::other("unexpected epoll event"));
        }
    }
}

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Completion{pub generation:u64,pub serial:u64,pub bytes:u32}
struct Shared{event:EventFd,queue:Mutex<VecDeque<Completion>>,capacity:usize}
#[derive(Clone)]
pub struct Sender(Arc<Shared>);
pub struct Receiver{shared:Arc<Shared>,poller:Poller}

pub fn channel(capacity:usize)->io::Result<(Sender,Receiver)>{
    if !(1..=4096).contains(&capacity){return Err(io::Error::new(io::ErrorKind::InvalidInput,"invalid capacity"));}
    let event=EventFd::new()?;
    let poller=Poller::new(&event)?;
    let shared=Arc::new(Shared{event,queue:Mutex::new(VecDeque::new()),capacity});
    Ok((Sender(shared.clone()),Receiver{shared,poller}))
}

impl Sender{
    pub fn send(&self,c:Completion)->io::Result<()>{
        let mut queue=self.0.queue.lock().map_err(|_|io::Error::other("poisoned queue"))?;
        if queue.len()==self.0.capacity{return Err(io::Error::new(io::ErrorKind::WouldBlock,"completion queue full"));}
        queue.push_back(c);
        // Queue and event counter are updated under the same lock. Roll back
        // the insertion on a failed notification. No hardware ordering claimed.
        if let Err(err)=self.0.event.signal(){queue.pop_back();return Err(err);}
        Ok(())
    }
}
impl Receiver{
    /// Single consumer. A timeout returns None, not a successful completion.
    pub fn receive(&mut self,budget:Duration)->io::Result<Option<Vec<Completion>>>{
        if !self.poller.wait(budget)?{return Ok(None);}
        let mut queue=self.shared.queue.lock().map_err(|_|io::Error::other("poisoned queue"))?;
        let count=self.shared.event.drain()?.ok_or_else(||io::Error::other("readiness without counter"))?;
        if count!=queue.len() as u64{return Err(io::Error::other("notification/queue invariant violated"));}
        Ok(Some(queue.drain(..).collect()))
    }
}
