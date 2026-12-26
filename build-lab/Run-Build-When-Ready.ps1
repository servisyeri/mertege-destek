$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'MERTEGE-LAB'){throw 'Disposable lab only'}
$root='C:\MertegeLab'
@{status='BUILD_PREPARING';at=(Get-Date).ToUniversalTime().ToString('o');endToEndAccepted=$false} | ConvertTo-Json | Set-Content "$root\pipeline-result.json"
try {
  while(-not(Test-Path "$root\provision-receipt.json")) {
    $provisionPid=[int](Get-Content "$root\provision.pid")
    if(-not(Get-Process -Id $provisionPid -ErrorAction SilentlyContinue)){throw 'Provisioning stopped; inspect provision-retry-stderr.log'}
    Start-Sleep -Seconds 5
  }
  Copy-Item "$root\overlays\config.rs" "$root\source\libs\hbb_common\src\config.rs" -Force
  Copy-Item "$root\overlays\tabbar_widget.dart" "$root\source\flutter\lib\desktop\widgets\tabbar_widget.dart" -Force
  Copy-Item "$root\overlays\source-overlay-manifest.json" "$root\source-overlay-manifest.json" -Force
  Copy-Item "$root\overlays\Build-Lab.ps1" "$root\Build-Lab.ps1" -Force
  $env:CI='true'
  $env:FLUTTER_SUPPRESS_ANALYTICS='true'
  $build=Start-Process powershell.exe -ArgumentList '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\MertegeLab\Build-Lab.ps1' -PassThru -WindowStyle Hidden -RedirectStandardOutput "$root\build-console.log" -RedirectStandardError "$root\build-console-err.log"
  $build.Id | Set-Content "$root\build.pid"
  $null=$build.Handle
  $build.WaitForExit()
  $build.Refresh()
  if($build.ExitCode -ne 0){throw "Build process failed with exit code $($build.ExitCode); inspect build-console-err.log"}
  if(-not(Test-Path "$root\output\MertegeDestek.exe")){throw 'Build ended without support executable'}
  @{status='COMPILED_E2E_PENDING';at=(Get-Date).ToUniversalTime().ToString('o');endToEndAccepted=$false} | ConvertTo-Json | Set-Content "$root\pipeline-result.json"
} catch {
  @{status='BUILD_OR_PROVISION_FAILED';message=$_.Exception.Message;at=(Get-Date).ToUniversalTime().ToString('o');endToEndAccepted=$false} | ConvertTo-Json | Set-Content "$root\pipeline-result.json"
  throw
}
