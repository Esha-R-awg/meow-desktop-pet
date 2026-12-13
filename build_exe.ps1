# Builds a Windows app folder: dist\Meow\Meow.exe  (and dist\Meow-windows.zip to share)
# Run this from the project folder, inside the virtual environment:
#     .\build_exe.ps1
$ErrorActionPreference = "Stop"
pip install pyinstaller
pyinstaller --noconfirm --clean --noconsole --name Meow --icon assets\icon.ico --add-data "assets;assets" meow.py
Compress-Archive -Path dist\Meow -DestinationPath dist\Meow-windows.zip -Force
Write-Host ""
Write-Host "Done. Test it: dist\Meow\Meow.exe   Share it: dist\Meow-windows.zip"
