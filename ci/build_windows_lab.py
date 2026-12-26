"""Build a source-bound unsigned R6b candidate in the owned Windows CI guest."""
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


def build(root, attempt, overlay):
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
        run([str(root / "cargo/bin/cargo.exe"), "build", "--locked", "--offline", "--features", "flutter", "--lib", "--release"], source)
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


def verify_native_source(checkout, root):
    manifest = json.loads((checkout / 'SOURCE-FILES-SHA256.json').read_text())
    count = 0
    for name, expected in manifest.items():
        if not name.startswith('source/'):
            continue
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Unsafe source path')
        path = root / relative
        if path.is_symlink() or not path.is_file() or sha(path) != expected:
            raise ValueError('Native build input differs from fetched source: ' + name)
        count += 1
    if count < 1000:
        raise ValueError('Incomplete source corpus')
    return count


def load_module(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if os.name != 'nt' or socket.gethostname().upper() != 'MERTEGE-LAB':
        raise RuntimeError('Owned disposable Windows build guest only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-sha', required=True)
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    if len(args.source_sha) != 40 or any(c not in '0123456789abcdef' for c in args.source_sha):
        raise ValueError('Invalid source SHA')
    if not args.run_id.isascii() or not args.run_id.isdigit() or len(args.run_id) > 12:
        raise ValueError('Invalid Gitea run ID')
    checkout = Path(__file__).resolve().parents[1]
    root = Path(r'C:\MertegeLab')
    attempt = 'r6ci' + args.run_id
    result = root / ('ci-build-' + args.run_id + '-result.json')
    if result.exists():
        raise FileExistsError('Preserve the existing CI build receipt')
    lock = root / 'ci-build.lock'
    with lock.open('x', encoding='utf-8') as f:
        json.dump({'pid': os.getpid(), 'runId': args.run_id, 'sourceSha': args.source_sha}, f)
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt = {'startedAt': started, 'sourceSha': args.source_sha, 'runId': args.run_id,
               'signed': False, 'customerAccepted': False, 'coldBuild': False,
               'toolchainSource': 'existing pinned offline lab toolchain and caches'}
    code = 1
    original_lock = None
    lock_path = root / 'source/flutter/pubspec.lock'
    canonical_lock = (checkout / 'source/flutter/pubspec.lock').read_bytes()
    known_canonical = '7cc8954805c2d98afea0f46285b6b21c6fd3b19e8b7780bf6b70baaade928f7a'
    known_quoted = 'd8737a0d2858cdd741f7364e0873a9f31e1ca6db349143cbec8f8e6e8d704c7f'
    try:
        subprocess.run([sys.executable, '-X', 'utf8', str(checkout / 'ci/verify_source.py')], check=True)
        # Flutter's earlier pub operation quoted exactly two identical git-ref scalars.
        # Only this measured byte pair is admitted; dependency changes fail closed.
        if lock_path.read_bytes() != canonical_lock:
            if sha(lock_path) != known_quoted or hashlib.sha256(canonical_lock).hexdigest() != known_canonical:
                raise ValueError('Unrecognized dependency lock drift')
            original_lock = lock_path.read_bytes()
            before = root / ('ci-build-' + args.run_id + '-pubspec-before.lock')
            with before.open('xb') as f:
                f.write(original_lock)
            lock_path.write_bytes(canonical_lock)
            receipt['lockPreparation'] = {'reason': 'two scalar quoting differences only',
                                          'beforeSha256': known_quoted, 'compileSha256': known_canonical}
        receipt['nativeSourceFilesVerified'] = verify_native_source(checkout, root)
        build(root, attempt, checkout / 'branding-r6-overlay')
        if lock_path.read_bytes() != canonical_lock:
            if sha(lock_path) != known_quoted or hashlib.sha256(canonical_lock).hexdigest() != known_canonical:
                raise ValueError('Unexpected dependency change during compilation')
            lock_path.write_bytes(canonical_lock)
            receipt['flutterReformattedLock'] = True
        receipt['nativeSourceFilesRestored'] = verify_native_source(checkout, root)
        output = root / ('output-' + attempt)
        inspector = load_module(checkout / 'build-lab/inspect_version.py', 'inspect_ci_pe')
        verifier = load_module(checkout / 'build-lab/verify_pe_metadata.py', 'verify_ci_pe')
        paths = [output / 'MertegeDestek.exe', output / 'MertegeDestek-stage/MertegeDestek.exe',
                 output / 'MertegeDestek-stage/librustdesk.dll']
        metadata = [inspector.inspect(p) for p in paths]
        receipt['nativeMetadata'] = verifier.verify(metadata, '1.5.5.75')
        artifacts = output / 'ci-artifacts'
        artifacts.mkdir()
        shutil.copyfile(paths[0], artifacts / 'MertegeDestek-UNSIGNED-CI.exe')
        (artifacts / 'native-metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
        receipt['artifact'] = {'path': str(artifacts / 'MertegeDestek-UNSIGNED-CI.exe'),
                               'sha256': sha(paths[0]), 'bytes': paths[0].stat().st_size}
        receipt['sourceManifestSha256'] = sha(checkout / 'SOURCE-FILES-SHA256.json')
        receipt['recipeSha256'] = sha(Path(__file__))
        receipt['outputDirectory'] = str(artifacts)
        code = 0
    except Exception:
        import traceback
        traceback.print_exc()
    finally:
        if original_lock is not None:
            current = sha(lock_path)
            if current not in {known_canonical, known_quoted}:
                code = 1
                receipt['originalLockRestored'] = False
            else:
                lock_path.write_bytes(original_lock)
                receipt['originalLockRestored'] = sha(lock_path) == known_quoted
        receipt['exitCode'] = code
        receipt['compiled'] = code == 0
        receipt['finishedAt'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        result.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
        if code == 0:
            shutil.copyfile(result, Path(receipt['outputDirectory']) / 'build-provenance.json')
        state = json.loads(lock.read_text())
        if state.get('pid') == os.getpid() and state.get('runId') == args.run_id:
            lock.unlink()
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
    sys.exit(code)


if __name__ == '__main__':
    main()
