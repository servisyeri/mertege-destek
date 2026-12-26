param([ValidateSet('before','during','after')][string]$Stage='before')
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -notin @('MERTEGE-LAB','MERTEGE-OP')){throw 'Disposable lab only'}
$roots=@('C:\Users\SupportLab\AppData\Roaming\RustDesk','C:\Windows\System32\config\systemprofile\AppData\Roaming\RustDesk','C:\Windows\SysWOW64\config\systemprofile\AppData\Roaming\RustDesk','C:\Windows\ServiceProfiles\LocalService\AppData\Roaming\RustDesk')
$files=@(foreach($root in $roots){if(Test-Path "$root\config"){Get-ChildItem "$root\config" -File -Recurse | ForEach-Object {@{path=$_.FullName;sha256=(Get-FileHash $_.FullName -Algorithm SHA256).Hash;length=$_.Length}}}})
$processes=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(rustdesk|mertegedestek|RuntimeBroker_mertegedestek)\.exe$'} | Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine)
$stockPids=@($processes | Where-Object {$_.ExecutablePath -like 'C:\Program Files\RustDesk\*'} | ForEach-Object {$_.ProcessId})
$tcp=@(Get-NetTCPConnection -State Established -ErrorAction SilentlyContinue | Where-Object {$_.OwningProcess -in $stockPids} | Select-Object OwningProcess,LocalAddress,LocalPort,RemoteAddress,RemotePort)
$services=@(Get-CimInstance Win32_Service | Where-Object {$_.Name -match 'RustDesk|MertegeDestek'} | Select-Object Name,State,StartMode,PathName,ProcessId)
$receipt=@{at=(Get-Date).ToUniversalTime().ToString('o');hostName=$env:COMPUTERNAME;stage=$Stage;stockFiles=$files;processes=$processes;stockConnections=$tcp;services=$services;realUserProfileImported=$false;supportE2eAccepted=$false}
$path="C:\MertegeLab\coexistence-$Stage.json"
$receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $path -Encoding UTF8
@{path=$path;fileCount=$files.Count;stockProcessCount=$stockPids.Count;establishedStockConnections=$tcp.Count;at=$receipt.at} | ConvertTo-Json
