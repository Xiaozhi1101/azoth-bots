# Build dist\AzothBots-<version>-windows-x64.zip. Needs 64-bit Python 3.13 on Windows.
param([string]$Python = "")
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
if (-not $Python) {
    if (-not (Test-Path .venv-build)) { python -m venv .venv-build }
    $Python = (Resolve-Path ".venv-build\Scripts\python.exe").Path
    & $Python -m pip install --quiet --disable-pip-version-check -r requirements-build.txt
    if ($LASTEXITCODE) { throw "Installing the build tools failed" }
}
New-Item -ItemType Directory -Force build | Out-Null
$net = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
& "$net\csc.exe" /nologo /codepage:65001 /optimize+ "/r:$net\WPF\UIAutomationClient.dll" "/r:$net\WPF\UIAutomationTypes.dll" "/r:$net\WPF\WindowsBase.dll" /out:build\Controls.exe src\Controls.cs
if ($LASTEXITCODE) { throw "Compiling Controls.cs failed" }
Copy-Item build\Controls.exe src\Controls.exe -Force   # lets the program run from source too
& $Python -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build\pyinstaller azoth-bots.spec
if ($LASTEXITCODE) { throw "Packaging failed" }
$app = "dist\AzothBots"
Copy-Item README.md, README.zh-CN.md, LICENSE, THIRD_PARTY_NOTICES.md $app
& $Python tools\collect_licenses.py "$app\licenses"
if ($LASTEXITCODE) { throw "Collecting licenses failed" }
$version = [regex]::Match((Get-Content src\app.pyw -Raw), "VERSION='([^']+)'").Groups[1].Value
$zip = "dist\AzothBots-$version-windows-x64.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $app -DestinationPath $zip
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
"$hash  $(Split-Path $zip -Leaf)" | Out-File "$zip.sha256" -Encoding ascii
"$zip  {0:N1} MB  $hash" -f ((Get-Item $zip).Length / 1MB)
