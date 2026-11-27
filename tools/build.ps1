# FILE ORGANIZER - compilation (exe en dossier, sans Python installe sur le poste)
# Tout ce qui est telecharge, installe ou genere reste dans le dossier du projet (_env, APP).

$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$AppName   = 'FILE_ORGANIZER'
$PyVersion = '3.12.8'
$PyArch    = 'amd64'

$Root    = Split-Path -Parent $PSScriptRoot
$EnvDir  = Join-Path $Root '_env'
$PyDir   = Join-Path $EnvDir "python-$PyVersion-$PyArch"
$PyExe   = Join-Path $PyDir 'python.exe'
$TmpDir  = Join-Path $EnvDir 'tmp'
$BuildDir = Join-Path $EnvDir 'build'
$AppDir  = Join-Path $Root 'APP'
$Req     = Join-Path $Root 'requirements.txt'
$ReqMark = Join-Path $EnvDir 'requirements.installed.sha256'

function Fail($msg) {
    Write-Host ''
    Write-Host "ERREUR : $msg" -ForegroundColor Red
    exit 1
}

Write-Host ''
Write-Host '============================================================'
Write-Host "  $AppName - compilation v$((Get-Content (Join-Path $Root 'VERSION.txt') -First 1).Trim())"
Write-Host '============================================================'
Write-Host ''

# --- Refuser si l'application tourne ---
if (Get-Process -Name $AppName -ErrorAction SilentlyContinue) {
    Fail "$AppName est ouvert. Fermez-le puis relancez la compilation."
}

# --- Tout rediriger dans _env ---
foreach ($d in @($EnvDir, $TmpDir, $BuildDir)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
$env:TEMP = $TmpDir
$env:TMP  = $TmpDir
$env:PYINSTALLER_CONFIG_DIR = Join-Path $EnvDir 'pyinstaller'
$env:PYTHONPYCACHEPREFIX    = Join-Path $EnvDir 'pycache'
$env:PYTHONNOUSERSITE       = '1'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
$env:PIP_NO_CACHE_DIR       = '1'

# --- Python portable (NuGet officiel), une seule fois ---
if (-not (Test-Path $PyExe)) {
    Write-Host "[1/4] Telechargement de Python $PyVersion portable..."
    $Nupkg = Join-Path $TmpDir "python-$PyVersion.zip"
    $Unz   = Join-Path $TmpDir "python-$PyVersion"
    $Pkg   = if ($PyArch -eq 'amd64') { 'python' } else { 'pythonx86' }
    try {
        Invoke-WebRequest -UseBasicParsing -Uri "https://www.nuget.org/api/v2/package/$Pkg/$PyVersion" -OutFile $Nupkg
    } catch { Fail "telechargement de Python impossible ($($_.Exception.Message))" }
    if (Test-Path $Unz) { Remove-Item -Recurse -Force $Unz }
    Expand-Archive -Path $Nupkg -DestinationPath $Unz -Force
    Move-Item -Path (Join-Path $Unz 'tools') -Destination $PyDir
    Remove-Item -Recurse -Force $Unz, $Nupkg
    if (-not (Test-Path $PyExe)) { Fail 'Python portable introuvable apres extraction.' }
} else {
    Write-Host "[1/4] Python $PyVersion portable deja present"
}

# --- tkinter : absent du paquet NuGet, ajoute depuis tcltk.msi officiel (python.org) ---
& $PyExe -c "import tkinter; tkinter.Tcl()" *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host '      Ajout de tkinter (Tcl/Tk) au Python portable...'
    $Msi    = Join-Path $TmpDir 'tcltk.msi'
    $MsiOut = Join-Path $TmpDir 'tcltk'
    try {
        Invoke-WebRequest -UseBasicParsing -Uri "https://www.python.org/ftp/python/$PyVersion/$PyArch/tcltk.msi" -OutFile $Msi
    } catch { Fail "telechargement de tcltk.msi impossible ($($_.Exception.Message))" }
    if (Test-Path $MsiOut) { Remove-Item -Recurse -Force $MsiOut }
    New-Item -ItemType Directory -Force -Path $MsiOut | Out-Null
    # Installation administrative = simple extraction des fichiers, rien d'enregistre dans Windows
    $p = Start-Process -FilePath 'msiexec.exe' -ArgumentList @('/a', "`"$Msi`"", '/qn', "TARGETDIR=`"$MsiOut`"") -Wait -PassThru
    if ($p.ExitCode -ne 0) { Fail "extraction de tcltk.msi echouee (msiexec $($p.ExitCode))." }
    $Pyd = Get-ChildItem -Path $MsiOut -Filter '_tkinter.pyd' -Recurse -File | Select-Object -First 1
    if (-not $Pyd) { Fail '_tkinter.pyd introuvable dans tcltk.msi.' }
    $TkRoot = Split-Path -Parent $Pyd.DirectoryName
    foreach ($sub in @('DLLs', 'Lib', 'tcl')) {
        $from = Join-Path $TkRoot $sub
        if (Test-Path $from) {
            & robocopy $from (Join-Path $PyDir $sub) /E /NFL /NDL /NJH /NJS /NP | Out-Null
            if ($LASTEXITCODE -ge 8) { Fail "copie de $sub echouee (robocopy $LASTEXITCODE)." }
        }
    }
    Remove-Item -Recurse -Force $MsiOut, $Msi
    & $PyExe -c "import tkinter; tkinter.Tcl()" *> $null
    if ($LASTEXITCODE -ne 0) { Fail 'tkinter toujours indisponible apres ajout de Tcl/Tk.' }
    Write-Host '      OK - tkinter disponible'
}

& $PyExe -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    & $PyExe -m ensurepip --default-pip
    if ($LASTEXITCODE -ne 0) { Fail 'installation de pip impossible.' }
}

# --- Dependances : seulement si requirements.txt a change ---
$ReqHash = (Get-FileHash -Algorithm SHA256 $Req).Hash
$OldHash = if (Test-Path $ReqMark) { (Get-Content $ReqMark -First 1).Trim() } else { '' }
if ($ReqHash -ne $OldHash) {
    Write-Host '[2/4] Installation des dependances...'
    & $PyExe -m pip install --no-cache-dir --no-warn-script-location -r $Req
    if ($LASTEXITCODE -ne 0) { Fail 'installation des dependances echouee.' }
    Set-Content -Path $ReqMark -Value $ReqHash -Encoding ASCII
} else {
    Write-Host '[2/4] Dependances a jour'
}

# --- Compilation PyInstaller ---
Write-Host '[3/4] Compilation...'
$Src    = Join-Path $Root 'src'
$Assets = Join-Path $Root 'assets'
$Icon   = Join-Path $Assets 'app.ico'
$Dist   = Join-Path $BuildDir 'dist'

$PyiArgs = @(
    '-m', 'PyInstaller',
    '--noconfirm', '--onedir', '--windowed', '--clean',
    '--name', $AppName,
    '--paths', $Src,
    '--add-data', "$Assets;assets",
    '--collect-data', 'customtkinter',
    '--collect-all', 'tkinterdnd2',
    '--hidden-import', 'psutil',
    '--hidden-import', 'win32gui',
    '--hidden-import', 'win32process',
    '--hidden-import', 'win32clipboard',
    '--hidden-import', 'win32com.client',
    '--hidden-import', 'pythoncom',
    '--distpath', $Dist,
    '--workpath', (Join-Path $BuildDir 'work'),
    '--specpath', (Join-Path $BuildDir 'spec')
)
if (Test-Path $Icon) { $PyiArgs += @('--icon', $Icon) }
$PyiArgs += (Join-Path $Src 'main.py')

& $PyExe @PyiArgs
if ($LASTEXITCODE -ne 0) { Fail 'compilation PyInstaller echouee.' }

# --- Copie vers APP (DATA jamais touche) ---
Write-Host '[4/4] Mise a jour du dossier APP...'
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
& robocopy (Join-Path $Dist $AppName) $AppDir /MIR /XD DATA /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { Fail "copie vers APP echouee (robocopy $LASTEXITCODE)." }
Copy-Item -Force (Join-Path $Root 'VERSION.txt') $AppDir
New-Item -ItemType Directory -Force -Path (Join-Path $AppDir 'DATA') | Out-Null

Write-Host ''
Write-Host "OK - Application prete : $AppDir\$AppName.exe" -ForegroundColor Green
exit 0
