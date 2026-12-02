@echo off
setlocal
cd /d "%~dp0"
title Museu Bit a Bit
set "PYGAME_HIDE_SUPPORT_PROMPT=1"

if not exist "runtime\win64\python.exe" goto incomplete_package
if not exist "runtime\win64\python312.dll" goto incomplete_package
if not exist "runtime\win64\pygame\__init__.py" goto incomplete_package

"runtime\win64\python.exe" -B main.py
set "GAME_STATUS=%ERRORLEVEL%"
if not "%GAME_STATUS%"=="0" (
    echo.
    echo O jogo encontrou um erro. Copie a mensagem acima para diagnosticar.
    echo Este pacote usa o Python da propria pasta e precisa de Windows 64 bits.
    pause
)
exit /b %GAME_STATUS%

:incomplete_package
echo O pacote esta incompleto.
echo Extraia TODO o ZIP em uma pasta antes de abrir INICIAR_WINDOWS.bat.
echo Mantenha as pastas runtime, game e assets junto deste arquivo.
pause
exit /b 1
