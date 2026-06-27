@echo off
setlocal

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv || goto :error
)

call venv\Scripts\activate.bat

python -m pip install --upgrade pip
python -m pip install -r requirements.txt || goto :error
python -m pip install --upgrade pyinstaller pillow || goto :error

pyinstaller --noconfirm --onefile --windowed ^
  --name "Verba" ^
  --icon "verba.ico" ^
  --add-data "verba.png;." ^
  --collect-all keyring ^
  verba.pyw || goto :error

echo.
echo Done. The executable is here:  dist\Verba.exe
pause
exit /b 0

:error
echo.
echo Build failed. See the messages above.
pause
exit /b 1
