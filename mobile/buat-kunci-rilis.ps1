# Sekali saja: membuat kunci rilis dan android/key.properties dengan password acak (mobile/README.md, "Rilis APK").
# Tidak pernah menimpa: kunci yang hilang atau terganti = app di semua HP harus dihapus dan dipasang ulang.
param(
    [string]$Kunci = 'D:\Kunci\kaffepos-rilis.p12',
    [string]$Properties = "$PSScriptRoot\android\key.properties"
)
$ErrorActionPreference = 'Stop'
foreach ($f in $Kunci, $Properties) {
    if (Test-Path -LiteralPath $f) { Write-Host "Berhenti, tidak ada yang diubah: $f sudah ada."; exit 1 }
}
$keytool = 'C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe'
$acak = New-Object byte[] 24
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($acak)
$env:KUNCI_PASS = -join ($acak | ForEach-Object { $_.ToString('x2') })
New-Item -ItemType Directory -Force (Split-Path $Kunci) | Out-Null
& $keytool -genkeypair -keystore $Kunci -storetype PKCS12 -storepass:env KUNCI_PASS -alias kaffepos -keyalg RSA -keysize 4096 -validity 10000 -dname 'CN=Arunika Solutions'
if ($LASTEXITCODE) { Remove-Item Env:KUNCI_PASS; Write-Host 'Kunci gagal dibuat.'; exit 1 }
"storeFile=$($Kunci.Replace('\', '/'))", "storePassword=$env:KUNCI_PASS" | Set-Content -LiteralPath $Properties -Encoding ascii
Remove-Item Env:KUNCI_PASS
Write-Host "Selesai.`n1. Salin $Kunci ke dua tempat selain PC ini.`n2. Simpan storePassword dari $Properties ke password manager."
