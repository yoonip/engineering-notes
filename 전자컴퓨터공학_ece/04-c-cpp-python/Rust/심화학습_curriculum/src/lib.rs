//! Executable learning examples, grouped by chapter.
//!
//! Moving a Vec invalidates the old binding.
//! ```compile_fail
//! let value=vec![1,2];
//! let moved=value;
//! assert_eq!(value.len(),2);
//! ```
//!
//! Borrow conflict: the shared reference remains live.
//! ```compile_fail
//! let mut value=vec![1];
//! let shared=&value;
//! let exclusive=&mut value;
//! exclusive.push(2);
//! assert_eq!(shared.len(),1);
//! ```
//!
//! Returning a reference to a local String is invalid.
//! ```compile_fail
//! fn dangling<'a>() -> &'a str {
//!     let value=String::from("local");
//!     &value
//! }
//! ```
//!
//! Fixed-size array types with different lengths cannot be assigned.
//! ```compile_fail
//! let data: [u8;2] = [1,2,3];
//! ```
//!
//! Thread safety: Rc is not Send.
//! ```compile_fail
//! let v=std::rc::Rc::new(7);
//! std::thread::spawn(move || *v);
//! ```
//!
//! Typestate: a method not provided on a type cannot be called.
//! ```compile_fail
//! struct Unconfigured;
//! impl Unconfigured { fn configure(self) {} }
//! Unconfigured.start();
//! ```
#[cfg(test)]
mod ch01;
#[cfg(test)]
mod ch02;
#[cfg(test)]
mod ch03;
#[cfg(test)]
mod ch04;
#[cfg(test)]
mod ch05;
#[cfg(test)]
mod ch06;
#[cfg(test)]
mod ch07;
#[cfg(test)]
mod ch08;
#[cfg(test)]
mod ch09;
#[cfg(test)]
mod ch10;
#[cfg(test)]
mod no_std_link {
    #[test]
    fn core_library_examples() {
        assert_eq!(core_model::xor_checksum(&[1,2,3]),0);
        assert_eq!(core_model::adc_to_mv(4095),Some(3300));
        assert_eq!(core_model::adc_to_mv(4096),None);
    }
}

#[cfg(test)]
mod ch11;
#[cfg(test)]
mod ch12;

#[cfg(test)]
mod ch13;
#[cfg(test)]
mod ch14;
pub mod public_api;
