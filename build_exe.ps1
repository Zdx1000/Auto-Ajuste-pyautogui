param(
    [switch]$Clean,
    [string]$DistPath = "dist",
    [string]$AppName = "Painel-Automacao"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$ResolvedDistPath = if ([System.IO.Path]::IsPathRooted($DistPath)) { $DistPath } else { Join-Path $ProjectRoot $DistPath }
$EntryScript = Join-Path $ProjectRoot "painel.py"
$IconPath = Join-Path $ProjectRoot "favicon.ico"
$SpecPath = Join-Path $ProjectRoot ("{0}.spec" -f $AppName)

$PythonExe = Join-Path $ProjectRoot "venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $PythonExe)) {
    $PythonExe = "python"
}

if (-not (Test-Path -LiteralPath $EntryScript)) {
    throw "Arquivo principal nao encontrado: $EntryScript"
}

if (-not (Test-Path -LiteralPath $IconPath)) {
    throw "Icone nao encontrado: $IconPath"
}

if ($Clean) {
    Remove-Item -LiteralPath "$ProjectRoot\build" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $ResolvedDistPath $AppName) -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $SpecPath -Force -ErrorAction SilentlyContinue
}

$DataArgs = @(
    "--add-data", "favicon.ico;."
)

if (Test-Path -LiteralPath (Join-Path $ProjectRoot "Banco de dados.xlsx")) {
    $DataArgs += @("--add-data", "Banco de dados.xlsx;.")
}

$PyInstallerArgs = @(
    "--noconfirm",
    "--windowed",
    "--onedir",
    "--name", $AppName,
    "--distpath", "$ResolvedDistPath",
    "--icon", "$IconPath",
    "--paths", "$ProjectRoot"
) + $DataArgs + @(
    "--hidden-import", "openpyxl.cell._writer",
    "$EntryScript"
)

& $PythonExe -m PyInstaller @PyInstallerArgs

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller falhou com codigo $LASTEXITCODE. Verifique se ele esta instalado no ambiente Python usado: $PythonExe"
}

$DistDir = Join-Path $ResolvedDistPath $AppName
$ExePath = Join-Path $DistDir ("{0}.exe" -f $AppName)
if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "Build nao gerou $AppName.exe em $DistDir"
}

Write-Host ""
Write-Host "Build concluido:"
Write-Host "  $ExePath"
Write-Host ""
Write-Host "Teste recomendado:"
Write-Host "  & `"$ExePath`""
