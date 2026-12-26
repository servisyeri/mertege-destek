param([Parameter(Mandatory=$true)][string]$Source,[Parameter(Mandatory=$true)][string]$CompiledRelease,[Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'MERTEGE-LAB'){throw 'Only run inside the disposable build/test VM'}
$stage=Join-Path $Output 'MertegeDestek-stage'
if(Test-Path -LiteralPath $stage){throw 'Use a fresh output directory'}
New-Item -ItemType Directory -Path $stage -Force|Out-Null
Get-ChildItem -LiteralPath $CompiledRelease -Force | Copy-Item -Destination $stage -Recurse
# Inner EXE controls the portable extraction directory, not only the output filename.
Rename-Item -LiteralPath (Join-Path $stage 'rustdesk.exe') -NewName 'MertegeDestek.exe'
Push-Location (Join-Path $Source 'libs\portable')
try {
 & python.exe -m pip install -r requirements.txt
 if($LASTEXITCODE -ne 0){throw 'Portable requirements failed'}
 & python.exe generate.py -f $stage -o . -e (Join-Path $stage 'MertegeDestek.exe')
 if($LASTEXITCODE -ne 0){throw 'Portable generation failed'}
 Copy-Item -LiteralPath (Join-Path $Source 'target\release\rustdesk-portable-packer.exe') -Destination (Join-Path $Output 'MertegeDestek.exe')
} finally {Pop-Location}
# No claim of signing or acceptance: release wrapper remains held until real tests pass.
Get-FileHash -LiteralPath (Join-Path $Output 'MertegeDestek.exe') -Algorithm SHA256
