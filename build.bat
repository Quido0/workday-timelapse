@echo off
echo Installing dependencies...
pip install -r requirements.txt

echo Building executable...
pip install pyinstaller
pyinstaller --onefile --windowed --icon=icon.ico --name=WorkdayTimelapse main.py

echo Done! Executable is in dist\WorkdayTimelapse.exe
pause
