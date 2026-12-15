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

if (Test-Path dist\Meow-windows.zip) { Remove-Item dist\Meow-windows.zip }
Compress-Archive -Path dist\Meow -DestinationPath dist\Meow-windows.zip -Force
Write-Host ""
Write-Host "Done. Test it: dist\Meow\Meow.exe   Share it: dist\Meow-windows.zip"
