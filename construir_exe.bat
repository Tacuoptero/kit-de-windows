@echo off
rem Pasa las pruebas y fabrica dist\KitWindows.exe (un solo archivo).
cd /d "%~dp0"
set PY=py -3.13
%PY% -c "import PyInstaller" 2>nul || set PY=python
%PY% catalogo.py || exit /b 1
%PY% pruebas\probar.py || (echo Las pruebas fallan: no se fabrica el .exe. & exit /b 1)
%PY% pruebas\probar_ajustes.py || (echo Fallan las pruebas de ajustes: no se fabrica el .exe. & exit /b 1)
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name KitWindows --icon icono.ico --version-file version_exe.py --add-data "icono.ico;." --add-data "programas.json;." --add-data "iconos;iconos" --exclude-module PIL --exclude-module numpy KitWindows.pyw || exit /b 1
