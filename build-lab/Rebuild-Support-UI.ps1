$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'MERTEGE-LAB'){throw 'Disposable lab only'}
$root='C:\MertegeLab'
if(Get-Process MertegeDestek -ErrorAction SilentlyContinue){throw 'Close lab support client before building'}
$env:CI='true';$env:FLUTTER_SUPPRESS_ANALYTICS='true';$env:PUB_CACHE="$root\pub-cache"
$env:RUSTUP_HOME="$root\rustup";$env:CARGO_HOME="$root\cargo"
$env:Path="$root\flutter-3.24.5\flutter\bin;$root\cargo\bin;$root\Git\cmd;$root\Git\usr\bin;$root\Python;$root\Python\Scripts;$env:Path"
$lines=& cmd.exe /s /c "`"$root\VS\Common7\Tools\VsDevCmd.bat`" -arch=x64 -host_arch=arm64 >nul && set"
if($LASTEXITCODE -ne 0){throw 'MSVC environment'}
foreach($line in $lines){if($line -match '^([^=]+)=(.*)$'){[Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process')}}
$env:VCPKG_ROOT="$root\vcpkg"
$m=Get-Content "$root\source-overlay-manifest.json" -Raw | ConvertFrom-Json
foreach($f in $m.files){if((Get-FileHash (Join-Path "$root\source" $f.path) -Algorithm SHA256).Hash -ne $f.sha256){throw "Overlay mismatch $($f.path)"}}
Start-Transcript "$root\ui-revision4.log"
Set-Location "$root\source\flutter"
& flutter.bat --no-version-check build windows --release
if($LASTEXITCODE -ne 0){throw 'Flutter revision4 build failed'}
& "$root\package-portable.ps1" -Source "$root\source" -CompiledRelease "$root\source\flutter\build\windows\x64\runner\Release" -Output "$root\output-r4"
if($LASTEXITCODE -ne 0){throw 'Revision4 portable pack failed'}
@{revision=4;at=(Get-Date).ToUniversalTime().ToString('o');sha256=(Get-FileHash "$root\output-r4\MertegeDestek.exe" -Algorithm SHA256).Hash;endToEndAccepted=$false} | ConvertTo-Json | Set-Content "$root\output-r4\compiled.json"
Stop-Transcript
