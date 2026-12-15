# Builds a Windows app folder: dist\Meow\Meow.exe  (and dist\Meow-windows.zip to share)
# Run in Windows PowerShell from the project folder:
#     cd D:\meow_assistant
#     .\build_exe.ps1
# It uses the virtual environment at D:\desktop_agent\venv if it exists, otherwise your default Python.
$ErrorActionPreference = "Stop"

$venvPy = "D:\desktop_agent\venv\Scripts\python.exe"
if (Test-Path $venvPy) { $py = $venvPy } else { $py = "python" }
Write-Host "Using Python: $py"

function Run($exe, $argList) {
    & $exe @argList
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $exe $($argList -join ' ')" }
}

Run $py @("-m", "pip", "install", "-r", "requirements.txt", "pyinstaller")
Run $py @("-m", "PyInstaller", "--noconfirm", "--clean", "--noconsole", "--name", "Meow",
          "--icon", "assets\icon.ico", "--add-data", "assets;assets",
          "--collect-data", "customtkinter", "meow.py")

# Zip the app. Windows Defender often scans the fresh files for a few seconds and locks them,
# so wait a moment and retry. tar.exe (built into Windows 10/11) makes the zip.
$zip = "dist\Meow-windows.zip"
$ok = $false
for ($i = 1; $i -le 6 -and -not $ok; $i++) {
    Start-Sleep -Seconds 8
    if (Test-Path $zip) { Remove-Item $zip -Force -ErrorAction SilentlyContinue }
    tar -a -cf $zip -C dist Meow
    if ($LASTEXITCODE -eq 0) { $ok = $true } else { Write-Host "Zip attempt $i failed, retrying..." }
}
if (-not $ok) { throw "Could not create $zip. Close File Explorer windows showing dist\Meow and run the tar command by hand." }
Write-Host ""
Write-Host "Done. Test it: dist\Meow\Meow.exe   Share it: $zip"
