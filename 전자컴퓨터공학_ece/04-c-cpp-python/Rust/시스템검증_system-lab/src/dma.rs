//! A deterministic software model of a bounded descriptor queue.
//! It has no cache maintenance, MMIO, DMA mapping, or device synchronization.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Descriptor {
    pub address: u64,
    pub length: u32,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket {
    pub epoch: u64,
    pub serial: u64,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Completion {
    pub ticket: Ticket,
    pub bytes: u32,
    pub success: bool,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DmaError {
    Config, Range, Alignment, Empty, Full, Overlap, Stale, OutOfOrder,
    TooManyBytes, PartialSuccess, Exhausted,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Pending {
    ticket: Ticket,
    descriptor: Descriptor,
}
#[derive(Debug)]
pub struct Queue {
    window: (u64, u64),
    alignment: u64,
    capacity: usize,
    epoch: u64,
    serial: u64,
    pending: std::collections::VecDeque<Pending>,
}

impl Queue {
    pub fn new(base: u64, size: u64, alignment: u64, capacity: usize) -> Result<Self,DmaError> {
        let end = base.checked_add(size).ok_or(DmaError::Config)?;
        if size == 0 || capacity == 0 || !alignment.is_power_of_two() {
            return Err(DmaError::Config);
        }
        Ok(Self { window:(base,end), alignment, capacity, epoch:0, serial:0,
            pending:std::collections::VecDeque::new() })
    }
    pub fn outstanding(&self) -> usize { self.pending.len() }
    pub fn submit(&mut self, d: Descriptor) -> Result<Ticket,DmaError> {
        if d.length == 0 { return Err(DmaError::Empty); }
        if !d.address.is_multiple_of(self.alignment) { return Err(DmaError::Alignment); }
        let end = d.address.checked_add(u64::from(d.length)).ok_or(DmaError::Range)?;
        if d.address < self.window.0 || end > self.window.1 { return Err(DmaError::Range); }
        if self.pending.len() == self.capacity { return Err(DmaError::Full); }
        // Active byte ranges may not overlap in this exclusive-ownership model.
        if self.pending.iter().any(|p| {
            let other_end = p.descriptor.address + u64::from(p.descriptor.length);
            d.address < other_end && p.descriptor.address < end
        }) { return Err(DmaError::Overlap); }
        let next = self.serial.checked_add(1).ok_or(DmaError::Exhausted)?;
        let ticket = Ticket { epoch:self.epoch, serial:self.serial };
        self.pending.push_back(Pending { ticket, descriptor:d });
        self.serial = next;
        Ok(ticket)
    }
    pub fn complete(&mut self, completion: Completion) -> Result<Descriptor,DmaError> {
        // Reject stale or duplicate completions before touching queue state.
        if completion.ticket.epoch != self.epoch { return Err(DmaError::Stale); }
        let Some(front) = self.pending.front() else { return Err(DmaError::Stale); };
        if front.ticket != completion.ticket {
            return Err(if self.pending.iter().any(|p| p.ticket == completion.ticket) {
                DmaError::OutOfOrder
            } else { DmaError::Stale });
        }
        if completion.bytes > front.descriptor.length { return Err(DmaError::TooManyBytes); }
        // A successful completion must account for the entire descriptor.
        // Error completions can report zero or partial bytes.
        if completion.success && completion.bytes != front.descriptor.length {
            return Err(DmaError::PartialSuccess);
        }
        let p = self.pending.pop_front().expect("front checked");
        Ok(p.descriptor)
    }
    /// Model reset only. Actual hardware must first be quiesced.
    /// Return all canceled descriptors; stale tokens can no longer complete.
    pub fn reset(&mut self) -> Result<Vec<Descriptor>,DmaError> {
        let epoch = self.epoch.checked_add(1).ok_or(DmaError::Exhausted)?;
        let canceled = self.pending.drain(..).map(|p|p.descriptor).collect();
        self.epoch = epoch;
        self.serial = 0;
        Ok(canceled)
    }
}
