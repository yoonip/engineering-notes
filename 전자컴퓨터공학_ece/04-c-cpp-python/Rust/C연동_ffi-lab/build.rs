// Build the independent C reference with the host C toolchain.
use std::{env, path::PathBuf, process::Command};

fn require_success(command: &mut Command) {
    let status = command.status().expect("could not start the C build tool");
    assert!(status.success(), "C build tool failed: {command:?}");
}

fn main() {
    println!("cargo:rerun-if-changed=c/reference.c");
    println!("cargo:rerun-if-changed=c/validation.h");
    let target = env::var("TARGET").expect("Cargo TARGET");
    let host = env::var("HOST").expect("Cargo HOST");
    assert_eq!(target, host, "this lesson deliberately supports a native host build only");
    let out = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo OUT_DIR"));
    let object = out.join("reference.o");
    let archive = out.join("libreference.a");
    require_success(Command::new("cc").args(["-std=c17", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-O2", "-c", "c/reference.c", "-o"]).arg(&object));
    require_success(Command::new("ar").arg("crs").arg(&archive).arg(&object));
    println!("cargo:rustc-link-search=native={}", out.display());
    println!("cargo:rustc-link-lib=static=reference");
}
