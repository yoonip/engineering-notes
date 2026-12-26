//! Read-only inspection of saved ELF images and PCI endpoint configuration snapshots.
pub mod elf;
pub mod pcie;

pub(crate) fn field<const N:usize>(data:&[u8], offset:usize)->Option<[u8;N]> {
    data.get(offset..offset.checked_add(N)?)?.try_into().ok()
}
pub(crate) fn le16(data:&[u8],offset:usize)->Option<u16>{Some(u16::from_le_bytes(field(data,offset)?))}
pub(crate) fn le32(data:&[u8],offset:usize)->Option<u32>{Some(u32::from_le_bytes(field(data,offset)?))}
pub(crate) fn le64(data:&[u8],offset:usize)->Option<u64>{Some(u64::from_le_bytes(field(data,offset)?))}
