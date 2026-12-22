$ErrorActionPreference = "Stop"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\DataTech\DTIV"
$RegistryPath = "HKCU:\Software\DataTech\DTIV"
$UninstallRegistryPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DTIV"
$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\DataTech"
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "DataTech Instagram Vault.lnk"
$StartMenuShortcut = Join-Path $StartMenuDir "DataTech Instagram Vault.lnk"
$DataRoot = Join-Path $env:LOCALAPPDATA "DataTech\DTIV"

Write-Host "Uninstalling DataTech Instagram Vault..." -ForegroundColor Cyan
Remove-Item $DesktopShortcut -Force -ErrorAction SilentlyContinue
Remove-Item $StartMenuShortcut -Force -ErrorAction SilentlyContinue
if ((Test-Path $StartMenuDir) -and -not (Get-ChildItem $StartMenuDir -Force -ErrorAction SilentlyContinue)) {
    Remove-Item $StartMenuDir -Force -ErrorAction SilentlyContinue
}
Remove-Item $RegistryPath -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item $UninstallRegistryPath -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Application files will be removed." -ForegroundColor Yellow
Write-Host "Your DTIV database, Saved index, Library metadata and user data are PRESERVED at:" -ForegroundColor Green
Write-Host "  $DataRoot"

# Remove the install directory from a detached helper after this script exits.
$escaped = $InstallRoot.Replace("'", "''")
$command = "Start-Sleep -Milliseconds 800; Remove-Item -LiteralPath '$escaped' -Recurse -Force -ErrorAction SilentlyContinue"
Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-Command',$command)
Write-Host "Uninstall scheduled. You may close this window."
