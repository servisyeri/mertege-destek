$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -notin @('MERTEGE-LAB','MERTEGE-OP')){throw 'Disposable lab only'}
if(Get-Process MertegeDestek -ErrorAction SilentlyContinue){throw 'Fixture must precede custom application launch'}
$base='C:\Users\SupportLab\AppData\Roaming\RustDesk\config'
if(-not(Test-Path "$base\RustDesk.toml")){throw 'Official lab client profile required'}
$peerDir=Join-Path $base 'peers'
New-Item -ItemType Directory $peerDir -Force | Out-Null
$fixture=Join-Path $peerDir '999999999999.toml'
if(Test-Path $fixture){throw 'Refuse to overwrite any existing peer record'}
# Deliberately non-authenticating public test bytes. This is not a working
# password, trust grant, or user credential. Let the official client load and
# normalize/encrypt this synthetic record ONCE, then capture its native before-image.
# Raw seed bytes and native stored bytes are not expected to be identical.
$body=@'
password = [77, 69, 82, 84, 69, 71, 69, 45, 76, 65, 66, 45, 70, 73, 88, 84, 85, 82, 69]
[info]
username = "SupportLab"
hostname = "synthetic-lab-only"
platform = "Windows"
[options]
alias = "SENTETIK KAYIT KORUMA DENEMESI - BAGLANMAYIN"
'@
[IO.File]::WriteAllText($fixture,$body,[Text.UTF8Encoding]::new($false))
$receipt=@{hostName=$env:COMPUTERNAME;at=(Get-Date).ToUniversalTime().ToString('o');path=$fixture;sha256=(Get-FileHash $fixture -Algorithm SHA256).Hash;nonAuthenticatingSyntheticData=$true;realUserCredential=$false;savedPasswordReconnectTest=$false;requiresNativeNormalizationBeforeBaseline=$true}
$receipt | ConvertTo-Json | Set-Content C:\MertegeLab\lab-fixture.json -Encoding UTF8
$receipt | ConvertTo-Json
