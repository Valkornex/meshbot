@echo off
rem MeshBot pe Windows: dublu-clic pe acest fisier.
setlocal
cd /d "%~dp0.."
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 sau mai nou nu e instalat. Descarca-l de pe https://www.python.org/downloads/ si bifeaza "Add python.exe to PATH".
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Pregatesc mediul Python, o singura data...
  py -3 -m venv .venv || goto :fail
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt || goto :fail
echo MeshBot porneste. Se deschide http://127.0.0.1:8080 ; inchide fereastra ca sa-l opresti.
start "" /min cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8080"
".venv\Scripts\python.exe" -m meshbot
exit /b 0
:fail
echo Instalarea a esuat. Vezi mesajul de mai sus.
pause
exit /b 1
