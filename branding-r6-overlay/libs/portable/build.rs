fn main() {
    #[cfg(windows)]
    {
        use std::io::Write;
        let mut res = winres::WindowsResource::new();
        res.set_icon("../../res/icon.ico")
            .set_language(winapi::um::winnt::MAKELANGID(
                winapi::um::winnt::LANG_ENGLISH,
                winapi::um::winnt::SUBLANG_ENGLISH_US,
            ))
            .set_manifest_file("../../res/manifest.xml")
            .set("CompanyName", "Markatim Ltd. Şti.")
            .set("ProductName", "Mertege Destek")
            .set("FileDescription", "Mertege Destek - RustDesk-based remote support")
            .set("InternalName", "MertegeDestek")
            .set("OriginalFilename", "MertegeDestek.exe")
            .set("FileVersion", "1.5.5.75")
            .set("ProductVersion", "1.5.5.75")
            .set_version_info(winres::VersionInfo::FILEVERSION, (1u64 << 48) | (5u64 << 32) | (5u64 << 16) | 75)
            .set_version_info(winres::VersionInfo::PRODUCTVERSION, (1u64 << 48) | (5u64 << 32) | (5u64 << 16) | 75);
        match res.compile() {
            Err(e) => {
                write!(std::io::stderr(), "{}", e).unwrap();
                std::process::exit(1);
            }
            Ok(_) => {}
        }
    }
}
