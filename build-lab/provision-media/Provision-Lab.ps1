$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne 'MERTEGE-LAB') { throw 'Disposable MERTEGE-LAB VM only.' }
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
  Start-Process powershell.exe -Verb RunAs -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + $PSCommandPath + '"'))
  exit
}
$media = $PSScriptRoot
$root = 'C:\MertegeLab'
$env:CI='true'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:PUB_CACHE="$root\pub-cache"
New-Item -ItemType Directory -Force $root | Out-Null
Start-Transcript -Path "$root\provision.log" -Append
function Run-Installer($file, [string[]]$arguments) {
  $hashes = Get-Content -Raw "$media\asset-hashes.json" | ConvertFrom-Json
  $expected = $hashes.([IO.Path]::GetFileName($file))
  if (-not $expected -or (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) { throw "Media integrity failed: $file" }
  $sig = Get-AuthenticodeSignature -LiteralPath $file
  if ($sig.Status -notin @('Valid','NotSigned')) { throw "Installer signature invalid: $file" }
  Write-Host ([IO.Path]::GetFileName($file)) $sig.Status
  $p = Start-Process -FilePath $file -ArgumentList $arguments -PassThru -Wait
  if ($p.ExitCode -notin @(0,3010)) { throw "Installer failed: $file code $($p.ExitCode)" }
}
if (-not (Test-Path "$root\Git\cmd\git.exe")) {
  Run-Installer "$media\PortableGit-2.56.1.2-64-bit.7z.exe" @('-y',"-o$root\Git")
}
$env:Path = "$root\Git\cmd;$root\Git\usr\bin;$env:Path"
if (-not (Test-Path "$root\Python\python.exe")) {
  Run-Installer "$media\python-3.11.9-amd64.exe" @('/quiet','InstallAllUsers=1',"TargetDir=$root\Python",'Include_test=0','PrependPath=0')
}
$env:Path = "$root\Python;$root\Python\Scripts;$env:Path"
if (-not (Test-Path "$root\VS\Common7\Tools\VsDevCmd.bat")) {
  Run-Installer "$media\vs_buildtools.exe" @('--quiet','--wait','--norestart','--nocache','--installPath',"$root\VS",'--add','Microsoft.VisualStudio.Workload.VCTools','--add','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','--add','Microsoft.VisualStudio.Component.Windows11SDK.22621','--add','Microsoft.VisualStudio.Component.VC.CMake.Project','--includeRecommended')
}
if (-not (Test-Path "$root\LLVM\bin\libclang.dll")) {
  Run-Installer "$media\LLVM-15.0.6-win64.exe" @('/S',"/D=$root\LLVM")
}
$env:RUSTUP_HOME = "$root\rustup"
$env:CARGO_HOME = "$root\cargo"
if (-not (Test-Path "$root\cargo\bin\cargo.exe")) {
  Run-Installer "$media\rustup-init.exe" @('-y','--no-modify-path','--default-host','x86_64-pc-windows-msvc','--default-toolchain','1.75.0','--profile','minimal')
}
$env:Path = "$root\cargo\bin;$root\LLVM\bin;$env:Path"
if (-not (Test-Path "$root\source\Cargo.toml")) {
  Expand-Archive -LiteralPath "$media\source.zip" -DestinationPath "$root\source"
}
foreach ($v in @('3.22.3','3.24.5')) {
  if (-not (Test-Path "$root\flutter-$v\flutter\bin\flutter.bat")) {
    Expand-Archive -LiteralPath "$media\flutter_windows_$v-stable.zip" -DestinationPath "$root\flutter-$v"
  }
}
$engine = "$root\flutter-3.24.5\flutter\bin\cache\artifacts\engine\windows-x64-release"
& "$root\flutter-3.24.5\flutter\bin\flutter.bat" --no-version-check --verbose precache --windows
if ($LASTEXITCODE -ne 0) { throw 'Flutter Windows precache failed' }
if ((Get-FileHash "$media\windows-x64-release.zip" -Algorithm SHA256).Hash -ne 'ec8cabf36ee4ff24c8d98de25b00e70781eb03876265aee84d0fe554a110036e') { throw 'Pinned engine digest mismatch' }
Expand-Archive -LiteralPath "$media\windows-x64-release.zip" -DestinationPath "$root\engine-pinned" -Force
Get-ChildItem -LiteralPath "$root\engine-pinned" | Copy-Item -Destination $engine -Recurse -Force
& "$root\Git\cmd\git.exe" -C "$root\flutter-3.24.5\flutter" apply --check "$root\source\.github\patches\flutter_3.24.4_dropdown_menu_enableFilter.diff"
if ($LASTEXITCODE -eq 0) {
  & "$root\Git\cmd\git.exe" -C "$root\flutter-3.24.5\flutter" apply "$root\source\.github\patches\flutter_3.24.4_dropdown_menu_enableFilter.diff"
  if ($LASTEXITCODE -ne 0) { throw 'Upstream Flutter dropdown patch failed' }
}
if (-not (Test-Path "$root\vcpkg\.git")) {
  git clone https://github.com/microsoft/vcpkg.git "$root\vcpkg"
  if ($LASTEXITCODE -ne 0) { throw 'vcpkg clone failed' }
  git -C "$root\vcpkg" checkout 9e593bb18ea69cc5095e012465dcd675a822ed0d
  if ($LASTEXITCODE -ne 0) { throw 'vcpkg checkout failed' }
}
& "$root\vcpkg\bootstrap-vcpkg.bat" -disableMetrics
if ($LASTEXITCODE -ne 0) { throw 'vcpkg bootstrap failed' }
Copy-Item "$media\Build-Lab.ps1" "$root\Build-Lab.ps1" -Force
Copy-Item "$media\package-portable.ps1" "$root\package-portable.ps1" -Force
@{
  lab = $env:COMPUTERNAME
  provisionedAt = (Get-Date).ToUniversalTime().ToString('o')
  userProfilesImported = $false
  customerEndToEndPassed = $false
} | ConvertTo-Json | Set-Content "$root\provision-receipt.json"
Stop-Transcript
Write-Host 'Toolchain provisioned. Run C:\MertegeLab\Build-Lab.ps1 in this VM.'
