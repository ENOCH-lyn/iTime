$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dir = Join-Path $root '.local\itime-home'
$keys = Join-Path $dir 'signing.p12'
$pass = Join-Path $dir 'signing.secret'
$target = Join-Path $root 'output\iTime-0.1.11-home.apk'
$env:JAVA_HOME = 'C:\Program Files\Java\jdk-23'
$env:Path = "$env:JAVA_HOME\bin;$root\.local\sdk\build-tools\35.0.0;$env:Path"
if (!(Test-Path -LiteralPath $keys)) {
    $bytes = New-Object byte[] 36
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [IO.File]::WriteAllText($pass,[Convert]::ToBase64String($bytes))
    keytool.exe -genkeypair -keystore $keys -storepass:file $pass -alias home -dname 'CN=iTime Home' -keyalg RSA -keysize 3072 -validity 10000 -storetype PKCS12
    if ($LASTEXITCODE) { throw "Key generation failed" }
}
$source = Join-Path $root 'android\app\build\outputs\apk\release\app-release-unsigned.apk'
apksigner.bat sign --ks $keys --ks-pass "file:$pass" --ks-key-alias home --v4-signing-enabled false --out $target $source
if ($LASTEXITCODE) { throw "Signing failed" }
apksigner.bat verify --verbose $target
if ($LASTEXITCODE) { throw "Invalid APK" }
aapt.exe dump badging $target | Select-String -Pattern "^package:|^sdkVersion:|^application-label:" | Select-Object -First 3
Get-FileHash -Algorithm SHA256 $target
