@echo off
cd /d "%~dp0"
echo Building ISLM_ADAS_Model.exe...
python -m PyInstaller ISLM_ADAS_Model.spec
if %errorlevel% neq 0 (
    echo.
    echo BUILD FAILED.
    pause
    exit /b 1
)
echo.
echo Build complete. Executable is in the dist\ folder.
pause
