//! Scatter-gather planner for already mapped DMA addresses.
//! No physical mapping, IOMMU programming, or actual descriptor submission.
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Segment{pub address:u64,pub len:u64}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Policy{
    pub max_bytes:u32,
    pub boundary:u64,
    pub alignment:u64,
    pub dma_mask:u64,
    pub max_descriptors:usize,
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Descriptor{pub dma_address:u64,pub len:u32,pub logical_offset:u64}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error{Policy,Empty,Alignment,AddressRange,LengthOverflow,Overlap,DescriptorLimit,Coverage}

impl Policy{
    fn validate(self)->Result<(),Error>{
        if !self.alignment.is_power_of_two()||!self.boundary.is_power_of_two()
            ||self.alignment>self.boundary||u64::from(self.max_bytes)<self.alignment
            ||!u64::from(self.max_bytes).is_multiple_of(self.alignment)
            || self.dma_mask==0 || self.dma_mask&(self.dma_mask.wrapping_add(1))!=0
            ||self.max_descriptors==0||self.max_descriptors>1_000_000{
            return Err(Error::Policy);
        }
        Ok(())
    }
}
/// This exclusive-buffer policy rejects overlap in the DMA address space.
/// Input order is the logical stream order, not address-sort order.
/// All input ranges and descriptor lengths must be aligned.
pub fn plan(input:&[Segment],policy:Policy)->Result<Vec<Descriptor>,Error>{
    policy.validate()?;
    if input.is_empty(){return Err(Error::Empty);}
    let mut intervals=Vec::with_capacity(input.len());
    let mut total=0_u64;
    for s in input{
        if s.len==0{return Err(Error::Empty);}
        if !s.address.is_multiple_of(policy.alignment)||!s.len.is_multiple_of(policy.alignment){
            return Err(Error::Alignment);
        }
        // Inclusive end permits the final byte at u64::MAX.
        let last=s.address.checked_add(s.len-1).ok_or(Error::AddressRange)?;
        if last>policy.dma_mask{return Err(Error::AddressRange);}
        total=total.checked_add(s.len).ok_or(Error::LengthOverflow)?;
        intervals.push((s.address,last));
    }
    intervals.sort_unstable();
    if intervals.windows(2).any(|w|w[0].1>=w[1].0){return Err(Error::Overlap);}
    let mut out=Vec::new();
    let mut logical=0_u64;
    for s in input{
        let mut consumed=0_u64;
        while consumed<s.len{
            let address=s.address+consumed; // validated inclusive end
            let until_boundary=policy.boundary-address%policy.boundary;
            let n=(s.len-consumed).min(u64::from(policy.max_bytes)).min(until_boundary);
            if out.len()==policy.max_descriptors{return Err(Error::DescriptorLimit);}
            out.push(Descriptor{dma_address:address,len:n as u32,logical_offset:logical});
            consumed+=n;logical+=n;
        }
    }
    debug_assert_eq!(logical,total);
    Ok(out)
}

/// Check a candidate plan independently of the planner's greedy choice.
/// A valid plan may split more finely than plan() but must preserve exact coverage.
pub fn verify(input:&[Segment],policy:Policy,descriptors:&[Descriptor])->Result<(),Error>{
    policy.validate()?;
    if input.is_empty()||descriptors.is_empty(){return Err(Error::Empty);}
    if descriptors.len()>policy.max_descriptors{return Err(Error::DescriptorLimit);}
    let mut ranges=Vec::new();
    for s in input{
        if s.len==0{return Err(Error::Empty);}
        if !s.address.is_multiple_of(policy.alignment)||!s.len.is_multiple_of(policy.alignment){return Err(Error::Alignment);}
        let last=s.address.checked_add(s.len-1).ok_or(Error::AddressRange)?;
        if last>policy.dma_mask{return Err(Error::AddressRange);}
        ranges.push((s.address,last));
    }
    ranges.sort_unstable();
    if ranges.windows(2).any(|w|w[0].1>=w[1].0){return Err(Error::Overlap);}
    let(mut segment,mut within,mut logical)=(0_usize,0_u64,0_u64);
    for d in descriptors{
        let s=input.get(segment).ok_or(Error::Coverage)?;
        let n=u64::from(d.len);
        if n==0||d.len>policy.max_bytes||!n.is_multiple_of(policy.alignment)
            ||!d.dma_address.is_multiple_of(policy.alignment){return Err(Error::Coverage);}
        if d.logical_offset!=logical||d.dma_address!=s.address+within
            ||n>s.len-within{return Err(Error::Coverage);}
        let last=d.dma_address.checked_add(n-1).ok_or(Error::AddressRange)?;
        if last>policy.dma_mask||d.dma_address/policy.boundary!=last/policy.boundary{return Err(Error::Coverage);}
        logical=logical.checked_add(n).ok_or(Error::LengthOverflow)?;
        within+=n;
        if within==s.len{segment+=1;within=0;}
    }
    if segment!=input.len(){return Err(Error::Coverage);}
    Ok(())
}
