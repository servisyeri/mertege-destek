"""Build the R6 branding candidate offline in the existing disposable guest."""
import datetime
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(root, attempt):
    overlay = root / "branding-r6b-overlay"
    source = root / "source"
    output = root / ("output-" + attempt)
    if output.exists():
        raise FileExistsError("Preserve the previous candidate")
    processes = subprocess.check_output(["tasklist", "/fi", "IMAGENAME eq MertegeDestek.exe", "/fo", "csv", "/nh"], text=True)
    if '"MertegeDestek.exe"' in processes:
        raise RuntimeError("Close only the lab support client before building")
    manifest = json.loads((overlay / "branding-overlay.json").read_text())
    files = manifest["files"]
    expected_paths = {"build.rs", "libs/portable/build.rs", "flutter/windows/runner/Runner.rc", "flutter/lib/desktop/pages/desktop_home_page.dart", "res/icon.ico", "res/icon.png", "flutter/windows/runner/resources/app_icon.ico", "flutter/assets/mertege_support.png", "flutter/lib/common.dart"}
    if manifest["revision"] != 6 or manifest["productVersion"] != "1.5.5.75" or len(files) != 9 or {x["path"] for x in files} != expected_paths:
        raise ValueError("Unexpected metadata overlay")
    for item in files:
        if ((sha(source / item["path"]) if (source / item["path"]).exists() else None) != item["beforeSha256"] or sha(overlay / item["path"]) != item["sha256"]):
            raise ValueError("Metadata source hash mismatch: " + item["path"])
    r4 = json.loads((root / "source-overlay-manifest.json").read_text())
    for item in r4["files"]:
        if sha(source / item["path"]) != item["sha256"]:
            raise ValueError("R4 support overlay mismatch: " + item["path"])
    vc = root / "VS/Common7/Tools/VsDevCmd.bat"
    imported = subprocess.check_output(["cmd.exe", "/d", "/u", "/c", "call", str(vc), "-arch=x64", "-host_arch=arm64", ">nul", "&&", "set"]).decode("utf-16le")
    env = os.environ.copy()
    for line in imported.splitlines():
        if "=" in line and not line.startswith("="):
            key, value = line.split("=", 1)
            env[key.upper()] = value
    env.update({"CI": "true", "FLUTTER_SUPPRESS_ANALYTICS": "true", "PUB_CACHE": str(root / "pub-cache"), "RUSTUP_HOME": str(root / "rustup"), "CARGO_HOME": str(root / "cargo"), "VCPKG_ROOT": str(root / "vcpkg"), "VCPKG_INSTALLED_ROOT": str(root / "vcpkg/installed"), "VCPKG_DEFAULT_HOST_TRIPLET": "x64-windows-static", "LIBCLANG_PATH": str(root / "LLVM/bin"), "CARGO_NET_OFFLINE": "true"})
    env["PATH"] = ";".join(str(root / x) for x in ("flutter-3.24.5/flutter/bin", "cargo/bin", "Python", "Python/Scripts", "LLVM/bin")) + ";" + env["PATH"] + ";" + str(root / "Git/cmd")
    linker = Path(env["VCTOOLSINSTALLDIR"]) / "bin/Hostarm64/x64/link.exe"
    if not linker.is_file() or not linker.resolve().is_relative_to(root / "VS"):
        raise RuntimeError("Expected the selected MSVC ARM64-host/x64-target linker")
    env["CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_LINKER"] = str(linker)
    output.mkdir()
    def run(args, cwd):
        print("BUILD", args, flush=True)
        subprocess.run(args, cwd=cwd, env=env, check=True)
    try:
        for item in files:
            before = output / "source-before" / item["path"]
            before.parent.mkdir(parents=True, exist_ok=True)
            if item["beforeSha256"] is not None:
                shutil.copyfile(source / item["path"], before)
        for item in files:
            shutil.copyfile(overlay / item["path"], source / item["path"])
        # Rust inputs stay identical to the verified R6a native overlay.
        prior = json.loads((root / "branding-r6-overlay/branding-overlay.json").read_text())
        old_native = {x["path"]: x["sha256"] for x in prior["files"] if x["path"] in {"build.rs", "libs/portable/build.rs"}}
        new_native = {x["path"]: x["sha256"] for x in files if x["path"] in old_native}
        if old_native != new_native or len(old_native) != 2:
            raise RuntimeError("R6 native inputs differ; full build required")
        expected_dll = "9317741b4049f3613f918043a1c4565fb4ebca3d674d753d06c58cd760f86632"
        if sha(source / "target/release/librustdesk.dll") != expected_dll or sha(root / "output-r6a/MertegeDestek-stage/librustdesk.dll") != expected_dll:
            raise RuntimeError("Verified native DLL changed; full build required")
        run(["cmd.exe", "/d", "/c", str(root / "flutter-3.24.5/flutter/bin/flutter.bat"), "--no-version-check", "build", "windows", "--release", "--no-pub"], source / "flutter")
        compiled = source / "flutter/build/windows/x64/runner/Release"
        for name, relative in {"librustdesk.dll": "target/release/librustdesk.dll", "dylib_virtual_display.dll": "target/release/deps/dylib_virtual_display.dll"}.items():
            shutil.copyfile(source / relative, compiled / name)
        stage = output / "MertegeDestek-stage"
        shutil.copytree(compiled, stage)
        (stage / "rustdesk.exe").rename(stage / "MertegeDestek.exe")
        run([str(root / "Python/python.exe"), "generate.py", "-f", str(stage), "-o", ".", "-e", str(stage / "MertegeDestek.exe")], source / "libs/portable")
        shutil.copyfile(source / "target/release/rustdesk-portable-packer.exe", output / "MertegeDestek.exe")
    finally:
        for item in files:
            before = output / "source-before" / item["path"]
            if item["beforeSha256"] is None:
                target = source / item["path"]
                if target.exists():
                    if sha(target) != item["sha256"]:
                        raise RuntimeError("Added source drift; preserve for inspection")
                    target.unlink()
            if before.exists():
                shutil.copyfile(before, source / item["path"])
                if sha(source / item["path"]) != item["beforeSha256"]:
                    raise RuntimeError("Source restoration mismatch")
    (output / "compiled.json").write_text(json.dumps({"revision": 6, "productVersion": "1.5.5.75", "sha256": sha(output / "MertegeDestek.exe"), "compiled": True, "signed": False, "endToEndAccepted": False, "sourceRestored": True}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if os.name != "nt" or socket.gethostname().upper() != "MERTEGE-LAB":
        raise RuntimeError("Disposable build guest only")
    root = Path(r"C:\MertegeLab")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    if not (args.attempt.startswith("r6") and args.attempt.isalnum() and len(args.attempt) <= 8):
        raise ValueError("Invalid build attempt")
    result = root / ("branding-" + args.attempt + "-result.json")
    if result.exists():
        raise FileExistsError("Keep the previous build result")
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    (root / ("branding-" + args.attempt + "-running.json")).write_text(json.dumps({"supervisorPid": os.getpid(), "startedAt": started}), encoding="utf-8")
    code = 0
    try:
        build(root, args.attempt)
    except Exception as error:
        import traceback
        traceback.print_exc()
        code = 1
    result.write_text(json.dumps({"startedAt": started, "finishedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(), "exitCode": code, "built": code == 0, "signed": False, "customerAccepted": False}), encoding="utf-8")
    sys.exit(code)
