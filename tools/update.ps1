# FILE ORGANIZER - mise a jour depuis le zip d'une nouvelle version, puis recompilation
param([Parameter(Mandatory = $true)][string]$ZipPath)

$ErrorActionPreference = 'Continue'

$Root     = Split-Path -Parent $PSScriptRoot
$EnvDir   = Join-Path $Root '_env'
$TmpDir   = Join-Path $EnvDir 'update_tmp'
$VersDir  = Join-Path $EnvDir 'versions'

function Fail($msg) {
    Write-Host ''
    Write-Host "ERREUR : $msg" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $ZipPath)) { Fail "zip introuvable : $ZipPath" }
if ([IO.Path]::GetExtension($ZipPath) -ne '.zip') { Fail 'deposez un fichier .zip' }

foreach ($d in @($EnvDir, $VersDir)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
$env:TEMP = Join-Path $EnvDir 'tmp'; $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null

# 1. Extraction
if (Test-Path $TmpDir) { Remove-Item -Recurse -Force $TmpDir }
Expand-Archive -Path $ZipPath -DestinationPath $TmpDir -Force

# 2. Racine contenant VERSION.txt
$VerFile = Get-ChildItem -Path $TmpDir -Filter 'VERSION.txt' -Recurse -File |
    Sort-Object { $_.FullName.Length } | Select-Object -First 1
if (-not $VerFile) { Fail 'VERSION.txt absent du zip : ce n est pas une version du projet.' }
$NewRoot = $VerFile.DirectoryName

# 3. Comparaison des versions
$NewVer = (Get-Content $VerFile.FullName -First 1).Trim()
$CurFile = Join-Path $Root 'VERSION.txt'
$CurVer = if (Test-Path $CurFile) { (Get-Content $CurFile -First 1).Trim() } else { '0.0.0' }
Write-Host "Version actuelle : $CurVer"
Write-Host "Version du zip   : $NewVer"
try { $isNewer = ([version]$NewVer -gt [version]$CurVer) } catch { $isNewer = $false }
if (-not $isNewer) {
    $ans = Read-Host "Le zip n'est pas plus recent. Installer quand meme ? (O/N)"
    if ($ans -notmatch '^[oOyY]') { Write-Host 'Mise a jour annulee.'; exit 0 }
}

# 4. Archivage du zip
Copy-Item -Force $ZipPath (Join-Path $VersDir ([IO.Path]::GetFileName($ZipPath)))

# 5. Copie en miroir (DATA, APP et _env jamais touches)
foreach ($sub in @('src', 'tools', 'assets')) {
    $from = Join-Path $NewRoot $sub
    if (Test-Path $from) {
        & robocopy $from (Join-Path $Root $sub) /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { Fail "copie de $sub echouee (robocopy $LASTEXITCODE)." }
    }
}
Get-ChildItem -Path $NewRoot -File | ForEach-Object { Copy-Item -Force $_.FullName (Join-Path $Root $_.Name) }
Remove-Item -Recurse -Force $TmpDir

Write-Host "OK - Sources mises a jour en $NewVer" -ForegroundColor Green

# 6. Recompilation
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root 'tools\build.ps1')
exit $LASTEXITCODE
