@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Gerando o Gato de Desktop...

where python >nul 2>nul && (set PY=python) || (set PY=py)

echo [1/3] Instalando o PyInstaller (na primeira vez demora um pouco)...
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 goto erro

echo.
echo [2/3] Gerando o GatoDesktop.exe...
%PY% -m PyInstaller --noconfirm --onefile --windowed --name GatoDesktop --icon gato.ico --version-file versao.txt gato_desktop.py
if errorlevel 1 goto erro

echo.
echo [3/3] Limpando arquivos temporarios...
rmdir /s /q build 2>nul
del /q GatoDesktop.spec 2>nul

echo.
echo Pronto! O executavel esta em:  dist\GatoDesktop.exe
echo E so mandar esse arquivo para quem quiser.
explorer dist
pause
exit /b 0

:erro
echo.
echo Algo deu errado. Confira se o Python esta instalado e tente de novo.
pause
exit /b 1
