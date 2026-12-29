@echo off
cd /d "%~dp0"
for /d %%D in ("%ProgramFiles%\WindowsApps\OpenAI.CodexPrimaryRuntime*") do if exist "%%D\dependencies\python\python.exe" (
 "%%D\dependencies\python\python.exe" site_app.py
 exit /b
)
python site_app.py
pause
