param(
    [string]$Version = "latest"
)

$ErrorActionPreference = "Stop"

$installRoot = Join-Path $env:LOCALAPPDATA "Programs"
$installDir = Join-Path $installRoot "Tesseract-OCR"
$tempZip = Join-Path ([System.IO.Path]::GetTempPath()) "tesseract-portable.zip"

function Get-PortableAssetUrl {
    param([string]$ReleaseTag)

    $apiUrl = if ($ReleaseTag -eq "latest") {
        "https://api.github.com/repos/UB-Mannheim/tesseract/releases/latest"
    } else {
        "https://api.github.com/repos/UB-Mannheim/tesseract/releases/tags/$ReleaseTag"
    }

    $headers = @{ "User-Agent" = "TesseractInstallerScript" }
    $release = Invoke-RestMethod -Uri $apiUrl -Headers $headers

    $asset = $release.assets | Where-Object { $_.name -like '*portable.zip' } | Select-Object -First 1
    if (-not $asset) {
        throw "Não foi possível localizar o pacote portátil no release $ReleaseTag."
    }

    return @{
        Url = $asset.browser_download_url
        Version = $release.tag_name
    }
}

$releaseTag = if ($Version -eq "latest") { "latest" } else { if ($Version.StartsWith('v')) { $Version } else { "v$Version" } }

$assetInfo = Get-PortableAssetUrl -ReleaseTag $releaseTag
$downloadUrl = $assetInfo.Url
$resolvedVersion = $assetInfo.Version.TrimStart('v')

Write-Host "Instalando Tesseract OCR versão $resolvedVersion em $installDir" -ForegroundColor Cyan

if (-not (Test-Path $installRoot)) {
    Write-Host "Criando diretório raiz: $installRoot"
    New-Item -Path $installRoot -ItemType Directory | Out-Null
}

Write-Host "Baixando $downloadUrl" -ForegroundColor Cyan
Invoke-WebRequest -Uri $downloadUrl -OutFile $tempZip

Write-Host "Extraindo conteúdo" -ForegroundColor Cyan
$tempExtract = Join-Path $installRoot "Tesseract-OCR-temp"
if (Test-Path $tempExtract) {
    Remove-Item -Path $tempExtract -Recurse -Force
}
Expand-Archive -Path $tempZip -DestinationPath $tempExtract -Force

$extractedDir = Get-ChildItem -Path $tempExtract -Directory -Recurse |
    Where-Object { Test-Path (Join-Path $_.FullName "tesseract.exe") } |
    Sort-Object FullName |
    Select-Object -First 1

if (-not $extractedDir) {
    throw "Não foi possível localizar tesseract.exe após a extração."
}

if (Test-Path $installDir) {
    Write-Host "Removendo instalação anterior em $installDir" -ForegroundColor Yellow
    Remove-Item -Path $installDir -Recurse -Force
}

Move-Item -Path $extractedDir.FullName -Destination $installDir

if (Test-Path $tempExtract) {
    Remove-Item -Path $tempExtract -Recurse -Force
}

Remove-Item -Path $tempZip -Force

$tesseractExe = Join-Path $installDir "tesseract.exe"
if (-not (Test-Path $tesseractExe)) {
    throw "tesseract.exe não encontrado em $installDir"
}

$userPath = [Environment]::GetEnvironmentVariable("PATH", "User")
$normalizedInstall = $installDir.TrimEnd('\')

if ($userPath -and ($userPath.Split(';') -contains $normalizedInstall)) {
    Write-Host "Diretório já presente no PATH do usuário." -ForegroundColor Green
} else {
    $newPath = if ([string]::IsNullOrWhiteSpace($userPath)) {
        $normalizedInstall
    } else {
        "$userPath;$normalizedInstall"
    }
    Write-Host "Atualizando PATH do usuário." -ForegroundColor Cyan
    setx PATH $newPath | Out-Null
}

Write-Host "Instalação concluída. Reinicie o terminal para carregar o novo PATH." -ForegroundColor Green
