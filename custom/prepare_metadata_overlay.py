"""Prepare a separate, hash-bound R5 overlay; never edit the preserved R4 corpus."""
import argparse
import hashlib
import json
from pathlib import Path

VERSION = "1.5.5.74"
FILES = ("build.rs", "libs/portable/build.rs", "flutter/windows/runner/Runner.rc")


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Expected one exact source anchor")
    return text.replace(old, new)


def fields(original_filename):
    return f'''
            .set("CompanyName", "Markatim Ltd. Şti.")
            .set("ProductName", "Mertege Destek")
            .set("FileDescription", "Mertege Destek - RustDesk-based remote support")
            .set("InternalName", "MertegeDestek")
            .set("OriginalFilename", {original_filename})
            .set("FileVersion", "{VERSION}")
            .set("ProductVersion", "{VERSION}")
            .set_version_info(winres::VersionInfo::FILEVERSION, (1u64 << 48) | (5u64 << 32) | (5u64 << 16) | 74)
            .set_version_info(winres::VersionInfo::PRODUCTVERSION, (1u64 << 48) | (5u64 << 32) | (5u64 << 16) | 74)'''


def prepare(source, output):
    client = Path(__file__).resolve().parents[1]
    manifest = json.loads((client / "SOURCE-FILES-SHA256.json").read_text())
    prepared = {}
    records = []
    for name in FILES:
        path = source / name
        if path.is_symlink():
            raise ValueError("Symbolic source member")
        data = path.read_bytes()
        expected = manifest["source/" + name]
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("R4 baseline mismatch: " + name)
        text = data.decode("utf-8")
        if name == "build.rs":
            function = '''#[cfg(all(windows, feature = "flutter"))]
fn build_support_metadata() {
    let mut res = winres::WindowsResource::new();
    res.set_language(winapi::um::winnt::MAKELANGID(
        winapi::um::winnt::LANG_ENGLISH,
        winapi::um::winnt::SUBLANG_ENGLISH_US,
    ))''' + fields('"librustdesk.dll"') + '''
        .set_version_info(winres::VersionInfo::FILETYPE, 2);
    if let Err(error) = res.compile() {
        eprintln!("{}", error);
        std::process::exit(1);
    }
}

'''
            text = once(text, 'fn main() {', function + 'fn main() {')
            text = once(text, '    hbb_common::gen_version();', '    hbb_common::gen_version();\n    #[cfg(all(windows, feature = "flutter"))]\n    build_support_metadata();')
        elif name == "libs/portable/build.rs":
            text = once(text, '.set_manifest_file("../../res/manifest.xml");', '.set_manifest_file("../../res/manifest.xml")' + fields('"MertegeDestek.exe"') + ';')
        else:
            start = text.index("#if defined(FLUTTER_VERSION_MAJOR)")
            end = text.index("\nVS_VERSION_INFO", start)
            text = text[:start] + '#define VERSION_AS_NUMBER 1,5,5,74\n#define VERSION_AS_STRING "1.5.5.74"\n' + text[end:]
            for key, value in {"CompanyName": "Markatim Ltd. Şti.", "FileDescription": "Mertege Destek - RustDesk-based remote support", "InternalName": "MertegeDestek", "OriginalFilename": "MertegeDestek.exe", "ProductName": "Mertege Destek"}.items():
                lines = text.splitlines(keepends=True)
                matches = [i for i, line in enumerate(lines) if f'VALUE "{key}",' in line]
                if len(matches) != 1:
                    raise ValueError("Unexpected runner metadata field")
                lines[matches[0]] = f'            VALUE "{key}", "{value}" "\\0"\n'
                text = "".join(lines)
        prepared[name] = text.encode("utf-8")
        records.append({"path": name, "beforeSha256": expected, "sha256": hashlib.sha256(prepared[name]).hexdigest()})
    output.mkdir(parents=True, exist_ok=False)
    for name, data in prepared.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    receipt = {"revision": 5, "productVersion": VERSION, "baseArchiveSha256": "acf05ddee3de676bf71f9b56debba7ebd4c3018a5f99226f0153a9361dd6bfa7", "files": records, "built": False, "signed": False, "customerAccepted": False}
    (output / "metadata-overlay.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output), indent=2))
