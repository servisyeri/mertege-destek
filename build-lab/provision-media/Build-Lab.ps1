$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne 'MERTEGE-LAB') { throw 'Disposable lab only.' }
$root = 'C:\MertegeLab'
$env:CI='true'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:PUB_CACHE="$root\pub-cache"
$env:RUSTUP_HOME = "$root\rustup"
$env:CARGO_HOME = "$root\cargo"
$env:VCPKG_ROOT = "$root\vcpkg"
$env:VCPKG_DEFAULT_HOST_TRIPLET = 'x64-windows-static'
$env:LIBCLANG_PATH = "$root\LLVM\bin"
$env:Path = "$root\cargo\bin;$root\Git\cmd;$root\Git\usr\bin;$root\Python;$root\Python\Scripts;$root\LLVM\bin;$env:Path"
function Check($label) { if ($LASTEXITCODE -ne 0) { throw "$label failed: $LASTEXITCODE" } }
Start-Transcript "$root\build.log" -Append
Set-Location "$root\source"
# The source ZIP contained files only, so empty refs directories were omitted.
# Restore directory structure without changing HEAD, refs, objects or source bytes.
Get-ChildItem -LiteralPath "$root\source\.git" -Recurse -Force -File -Filter HEAD | ForEach-Object {
  $dir=$_.DirectoryName
  if((Test-Path (Join-Path $dir 'objects')) -and -not(Test-Path (Join-Path $dir 'refs'))){New-Item -ItemType Directory (Join-Path $dir 'refs') | Out-Null}
}
if ((git rev-parse HEAD).Trim() -ne 'c8fcee54fa301850cbe22190e0c2dc38ba4f67bf') { throw 'Source commit mismatch' }
git cat-file -e 'HEAD^{commit}'
Check 'Pinned source commit object'
$overlay = Get-Content -LiteralPath "$root\source-overlay-manifest.json" -Raw | ConvertFrom-Json
foreach($file in $overlay.files) {
  if((Get-FileHash -LiteralPath (Join-Path "$root\source" $file.path) -Algorithm SHA256).Hash -ne $file.sha256){throw "Source overlay mismatch: $($file.path)"}
}
if (-not (Select-String -Quiet -LiteralPath libs\hbb_common\src\config.rs -SimpleMatch 'RwLock::new("MertegeDestek".to_owned())')) { throw 'Namespace patch missing' }
if (-not (Select-String -Quiet -LiteralPath src\common.rs -SimpleMatch 'sign::verify(&data, &pk)')) { throw 'Signed configuration verifier must remain intact' }
# Import the vendor development environment only into this process.
$hostCompiler='x64'
if(Get-ChildItem "$root\VS\VC\Tools\MSVC\*\bin\Hostarm64\x64\cl.exe" -ErrorAction SilentlyContinue){$hostCompiler='arm64'}
$lines = & cmd.exe /s /c "`"$root\VS\Common7\Tools\VsDevCmd.bat`" -arch=x64 -host_arch=$hostCompiler >nul && set"
Check 'MSVC environment'
foreach ($line in $lines) { if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process') } }
# VsDevCmd also defines its own bundled vcpkg path; restore this pinned build's root.
$env:VCPKG_ROOT="$root\vcpkg"
$env:VCPKG_INSTALLED_ROOT="$root\vcpkg\installed"
$env:VCPKG_DEFAULT_HOST_TRIPLET='x64-windows-static'
# This portable support build uses the upstream flutter feature without optional
# hwcodec/vram. Build its software-codec dependencies at the pinned vcpkg commit.
Push-Location $root
try {
  & "$root\vcpkg\vcpkg.exe" install aom libjpeg-turbo opus libvpx libyuv --triplet x64-windows-static --overlay-ports="$root\source\res\vcpkg" --overlay-triplets="$root\source\res\vcpkg-triplets" --x-install-root="$root\vcpkg\installed"
  Check 'vcpkg dependencies'
} finally {Pop-Location}
if (-not (Test-Path "$root\bridge-generated.ok")) {
  rustup component add rustfmt --toolchain 1.75.0-x86_64-pc-windows-msvc
  Check 'pinned rustfmt component'
  cargo install cargo-expand --version 1.0.95 --locked
  Check 'cargo-expand'
  cargo install flutter_rust_bridge_codegen --version 1.80.1 --features uuid --locked
  Check 'bridge codegen tool'
  $oldPath = $env:Path
  $env:Path = "$root\flutter-3.22.3\flutter\bin;$env:Path"
  $yaml = [IO.File]::ReadAllBytes("$root\source\flutter\pubspec.yaml")
  $lock = [IO.File]::ReadAllBytes("$root\source\flutter\pubspec.lock")
  try {
    $text = [IO.File]::ReadAllText("$root\source\flutter\pubspec.yaml").Replace('extended_text: 14.0.0','extended_text: 13.0.0')
    [IO.File]::WriteAllText("$root\source\flutter\pubspec.yaml",$text)
    git apply .github/patches/flutter_3.22_bridge_pubspec.lock.diff
    Check 'bridge lock patch'
    Push-Location flutter
    flutter.bat --no-version-check pub get --enforce-lockfile
    Check 'bridge pub dependencies'
    Pop-Location
    flutter_rust_bridge_codegen --rust-input ./src/flutter_ffi.rs --dart-output ./flutter/lib/generated_bridge.dart --c-output ./flutter/macos/Runner/bridge_generated.h --llvm-path C:\MertegeLab\LLVM
    Check 'bridge generation'
  } finally {
    Set-Location "$root\source"
    [IO.File]::WriteAllBytes("$root\source\flutter\pubspec.yaml",$yaml)
    [IO.File]::WriteAllBytes("$root\source\flutter\pubspec.lock",$lock)
    $env:Path = $oldPath
  }
  Set-Content -LiteralPath "$root\bridge-generated.ok" -Value "FRB 1.80.1 completed; Rust 1.75.0; Flutter 3.22.3"
}
$env:Path = "$root\flutter-3.24.5\flutter\bin;$env:Path"
Push-Location flutter
flutter.bat --no-version-check pub get --enforce-lockfile
Check 'release pub dependencies'
Pop-Location
python.exe build.py --portable --flutter --skip-portable-pack
Check 'Rust and Flutter build'
& "$root\package-portable.ps1" -Source "$root\source" -CompiledRelease "$root\source\flutter\build\windows\x64\runner\Release" -Output "$root\output"
@{ compiledAt=(Get-Date).ToUniversalTime().ToString('o'); appName='MertegeDestek'; coexistenceAccepted=$false; endToEndAccepted=$false; unsignedLabBuild=$true } | ConvertTo-Json | Set-Content "$root\output\lab-build-status.json"
Stop-Transcript
