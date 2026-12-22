$ErrorActionPreference = "Stop"

$ProductName = "DataTech Instagram Vault"
$Version = "0.2.0-test.4"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\DataTech\DTIV"
$RegistryPath = "HKCU:\Software\DataTech\DTIV"
$UninstallRegistryPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DTIV"
$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\DataTech"
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "DataTech Instagram Vault.lnk"
$StartMenuShortcut = Join-Path $StartMenuDir "DataTech Instagram Vault.lnk"

Write-Host "Installing $ProductName $Version" -ForegroundColor Cyan
Write-Host "Target: $InstallRoot"

New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null

# Stop only DTIV Python processes launched from the registered install path. This prevents
# stale/locked source files during an in-place update without touching unrelated Python apps.
try {
    $escapedRoot = [Regex]::Escape($InstallRoot)
    Get-CimInstance Win32_Process | Where-Object {
        $_.CommandLine -and $_.CommandLine -match $escapedRoot -and
        ($_.Name -match '^(python|pythonw)\.exe$')
    } | ForEach-Object {
        Write-Host "Stopping running DTIV process PID $($_.ProcessId)..."
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Milliseconds 350
} catch {
    Write-Warning "Could not inspect running DTIV processes: $($_.Exception.Message)"
}

# Keep the virtual environment for faster upgrades, but delete every other installed file first.
# This prevents removed/renamed modules from surviving as stale files across versions.
if ((Resolve-Path $PSScriptRoot).Path -ne (Resolve-Path $InstallRoot).Path) {
    Get-ChildItem -Force $InstallRoot | Where-Object { $_.Name -ne '.venv' } | ForEach-Object {
        Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop
    }
}

Get-ChildItem -Force $PSScriptRoot | Where-Object { $_.Name -notin @('.venv', '__pycache__') } | ForEach-Object {
    Copy-Item $_.FullName -Destination $InstallRoot -Recurse -Force
}

Write-Host "Preparing Python environment..."
& (Join-Path $InstallRoot "setup_windows.ps1")
if ($LASTEXITCODE -ne 0) { throw "DTIV setup failed." }

New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null
New-Item -Path $RegistryPath -Force | Out-Null
Set-ItemProperty -Path $RegistryPath -Name "InstallPath" -Value $InstallRoot
Set-ItemProperty -Path $RegistryPath -Name "Version" -Value $Version
Set-ItemProperty -Path $RegistryPath -Name "DataPath" -Value (Join-Path $env:LOCALAPPDATA "DataTech\DTIV")

New-Item -Path $UninstallRegistryPath -Force | Out-Null
Set-ItemProperty -Path $UninstallRegistryPath -Name "DisplayName" -Value $ProductName
Set-ItemProperty -Path $UninstallRegistryPath -Name "DisplayVersion" -Value $Version
Set-ItemProperty -Path $UninstallRegistryPath -Name "Publisher" -Value "DataTech Labs"
Set-ItemProperty -Path $UninstallRegistryPath -Name "InstallLocation" -Value $InstallRoot
Set-ItemProperty -Path $UninstallRegistryPath -Name "DisplayIcon" -Value (Join-Path $InstallRoot "assets\dtiv-camera.ico")
Set-ItemProperty -Path $UninstallRegistryPath -Name "UninstallString" -Value ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $InstallRoot "uninstall_dtiv.ps1") + '"')
Set-ItemProperty -Path $UninstallRegistryPath -Name "NoModify" -Type DWord -Value 1
Set-ItemProperty -Path $UninstallRegistryPath -Name "NoRepair" -Type DWord -Value 1

$WshShell = New-Object -ComObject WScript.Shell
$launcher = Join-Path $InstallRoot "launch_dtiv.vbs"
$icon = Join-Path $InstallRoot "assets\dtiv-camera.ico"
foreach ($shortcutPath in @($DesktopShortcut, $StartMenuShortcut)) {
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = "$env:WINDIR\System32\wscript.exe"
    $shortcut.Arguments = '"' + $launcher + '"'
    $shortcut.WorkingDirectory = $InstallRoot
    if (Test-Path $icon) { $shortcut.IconLocation = "$icon,0" }
    $shortcut.Description = $ProductName
    $shortcut.Save()
}

Write-Host "Installed successfully." -ForegroundColor Green
Write-Host "Desktop and Start Menu shortcuts created."
Write-Host "User data remains separate under %LOCALAPPDATA%\DataTech\DTIV."
