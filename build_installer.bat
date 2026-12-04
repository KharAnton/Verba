@echo off
setlocal

if not defined ISCC set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo Inno Setup not found. Install it from https://jrsoftware.org/isdl.php
    pause
    exit /b 1
)

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv || goto :error
)

call venv\Scripts\activate.bat

python -m pip install -r requirements-build.txt || goto :error

echo Building application...
pyinstaller --noconfirm --onedir --windowed ^
  --name "Verba" ^
  --icon "verba.ico" ^
  --add-data "verba.png;." ^
  --collect-all keyring ^
  verba.pyw || goto :error

echo Building installer...
"%ISCC%" Verba.iss || goto :error

echo.
echo Done. The installer is here:  installer\VerbaSetup.exe
pause
exit /b 0

:error
echo.
echo Build failed. See the messages above.
pause
exit /b 1
