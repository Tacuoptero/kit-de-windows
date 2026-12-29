@echo off
rem Pasa las pruebas y fabrica dist\KitWindows.exe (un solo archivo).
cd /d "%~dp0"
py -3.13 catalogo.py || exit /b 1
py -3.13 pruebas\probar.py || (echo Las pruebas fallan: no se fabrica el .exe. & exit /b 1)
py -3.13 pruebas\probar_ajustes.py || (echo Fallan las pruebas de ajustes: no se fabrica el .exe. & exit /b 1)
py -3.13 -m PyInstaller --noconfirm --clean --onefile --windowed --name KitWindows --icon icono.ico --version-file version_exe.py --add-data "icono.ico;." --add-data "programas.json;." --add-data "iconos;iconos" --exclude-module PIL --exclude-module numpy KitWindows.pyw || exit /b 1
