fn main() {
    println!("cargo:rerun-if-changed=src/mac.m");
    cc::Build::new()
        .file("src/mac.m")
        .flag("-Wno-unused-parameter")
        .flag("-fobjc-arc")
        .flag("-fblocks")
        .compile("sala_mac");
}
