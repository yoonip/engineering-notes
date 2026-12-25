//! SVIM is a custom educational boot envelope, not U-Boot FIT or an ELF image.
//! CRC detects accidental corruption; it is not authentication or secure boot.

const HEADER: usize = 32;
const MAGIC: &[u8; 4] = b"SVIM";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct MemoryWindow {
    pub base: u64,
    pub length: u64,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BootError {
    Header, Magic, Version, Reserved, HeaderCrc, Length, Empty, PayloadCrc,
    AddressOverflow, LoadOutsideWindow, EntryOutsideImage, EntryAlignment,
}
#[derive(Debug, PartialEq, Eq)]
pub struct Image<'a> {
    pub load: u64,
    pub entry: u64,
    pub payload: &'a [u8],
}

pub fn crc32(data: &[u8]) -> u32 {
    let mut c = u32::MAX;
    for &byte in data {
        c ^= u32::from(byte);
        for _ in 0..8 {
            c = if c & 1 != 0 { (c >> 1) ^ 0xedb8_8320 } else { c >> 1 };
        }
    }
    !c
}

fn u32_at(data: &[u8], index: usize) -> Option<u32> {
    Some(u32::from_le_bytes(data.get(index..index.checked_add(4)?)?.try_into().ok()?))
}

// Header: magic[4], version u8, flags/reserved[3], load u32, entry u32,
// payload length u32, payload CRC u32, reserved u32, header CRC u32.
// The header CRC covers bytes 0..28. All integer fields are little endian.
pub fn parse(image: &[u8], window: MemoryWindow) -> Result<Image<'_>, BootError> {
    let h = image.get(..HEADER).ok_or(BootError::Header)?;
    if h.get(..4) != Some(MAGIC.as_slice()) { return Err(BootError::Magic); }
    if h[4] != 1 { return Err(BootError::Version); }
    if h[5..8] != [0; 3] || h[24..28] != [0; 4] { return Err(BootError::Reserved); }
    let field = |index| u32_at(h, index).ok_or(BootError::Header);
    if crc32(&h[..28]) != field(28)? { return Err(BootError::HeaderCrc); }
    let length = usize::try_from(field(16)?).map_err(|_| BootError::Length)?;
    if length == 0 { return Err(BootError::Empty); }
    if HEADER.checked_add(length) != Some(image.len()) { return Err(BootError::Length); }
    let payload = &image[HEADER..];
    if crc32(payload) != field(20)? { return Err(BootError::PayloadCrc); }

    // Addresses are widened before addition, and the exclusive end is checked.
    let load = u64::from(field(8)?);
    let entry = u64::from(field(12)?);
    let end = load.checked_add(u64::from(field(16)?)).ok_or(BootError::AddressOverflow)?;
    let limit = window.base.checked_add(window.length).ok_or(BootError::AddressOverflow)?;
    if end > 0x1_0000_0000 || load < window.base || end > limit {
        return Err(BootError::LoadOutsideWindow);
    }
    if entry < load || entry >= end { return Err(BootError::EntryOutsideImage); }
    // This format explicitly defines a 4-byte-aligned entry, not Thumb-bit semantics.
    if entry & 3 != 0 { return Err(BootError::EntryAlignment); }
    Ok(Image { load, entry, payload })
}

/// Build a reproducible test image. The parser, not the builder, enforces the load window.
pub fn fixture(load: u32, entry: u32, payload: &[u8]) -> Option<Vec<u8>> {
    let length = u32::try_from(payload.len()).ok()?;
    let mut out = vec![0_u8; HEADER];
    out[..4].copy_from_slice(MAGIC);
    out[4] = 1;
    out[8..12].copy_from_slice(&load.to_le_bytes());
    out[12..16].copy_from_slice(&entry.to_le_bytes());
    out[16..20].copy_from_slice(&length.to_le_bytes());
    out[20..24].copy_from_slice(&crc32(payload).to_le_bytes());
    let checksum = crc32(&out[..28]);
    out[28..32].copy_from_slice(&checksum.to_le_bytes());
    out.extend_from_slice(payload);
    Some(out)
}
