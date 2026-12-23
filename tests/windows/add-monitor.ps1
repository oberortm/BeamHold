# Installs a signed virtual display. Only for throwaway test machines.
$ErrorActionPreference = 'Stop'
if (-not $env:GITHUB_ACTIONS) { throw 'Nur für die Test-VM gedacht: Das Skript installiert einen Bildschirmtreiber.' }
$work = Join-Path $env:RUNNER_TEMP 'vdd'
New-Item -ItemType Directory -Force $work | Out-Null

function Get-Pinned($url, $sha256) {
    $zip = Join-Path $work (Split-Path -Leaf $url)
    Invoke-WebRequest -Uri $url -OutFile $zip
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $sha256) { throw "Prüfsumme falsch: $url" }
    Expand-Archive $zip $work -Force
}
Get-Pinned 'https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/download/25.7.23/VirtualDisplayDriver-x86.Driver.Only.zip' 'e24210692b442b39af763536330ce78b423f19342b7a7792c26de3944e418b3a'
Get-Pinned 'https://github.com/nefarius/nefcon/releases/download/v1.14.0/nefcon_v1.14.0.zip' 'a15557da24a9efca203158de3b43b0eaf982db231f0194031f1ed428bc13e669'

$driver = Join-Path $work 'VirtualDisplayDriver'
New-Item -ItemType Directory -Force C:\VirtualDisplayDriver | Out-Null
Copy-Item "$driver\vdd_settings.xml" C:\VirtualDisplayDriver

$certificates = [System.Security.Cryptography.X509Certificates.X509Certificate2Collection]::new()
$certificates.Import("$driver\mttvdd.cat")
$store = [System.Security.Cryptography.X509Certificates.X509Store]::new('TrustedPublisher', 'LocalMachine')
$store.Open('ReadWrite')
$certificates | ForEach-Object { $store.Add($_) }
$store.Close()

& "$work\x64\nefconc.exe" install "$driver\MttVDD.inf" 'Root\MttVDD'
Write-Host "nefcon: $LASTEXITCODE"
Start-Sleep 5
DisplaySwitch.exe /extend
Start-Sleep 5
Get-PnpDevice -Class Display | Format-Table Status, FriendlyName, InstanceId
exit 0
