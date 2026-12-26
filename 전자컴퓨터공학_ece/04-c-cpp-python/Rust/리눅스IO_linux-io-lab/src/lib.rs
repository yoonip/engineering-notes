//! Linux user-space validation of real OS primitives with a simulated device.
//! This crate does not open UIO, VFIO, /dev/mem, or physical PCI devices.
#![cfg(target_os = "linux")]
#![deny(unsafe_op_in_unsafe_fn)]
pub mod shared;
pub mod notification;
