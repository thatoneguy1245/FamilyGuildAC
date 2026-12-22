@echo off
REM Family Guild: patch the Family Guild client copy's Wow.exe (4 GB LAA + GlueXML unlock).
REM Put this .bat in the Family Guild client folder (next to Wow.exe) OR pass the folder as the first argument.
REM Always backs up Wow.exe before changing it. Never use this on your main WoW client.
setlocal
set "CLIENT=%~1"
if "%CLIENT%"=="" set "CLIENT=%~dp0"
set "SCRIPT=%~dp0patch_wow_exe.py"
if not exist "%SCRIPT%" set "SCRIPT=%~dp0..\scripts\patch_wow_exe.py"
set "PY=py -3"
where py >nul 2>nul || set "PY=python"
echo Family Guild client folder: %CLIENT%
%PY% "%SCRIPT%" --wow-dir "%CLIENT%" --status
echo.
choice /C YN /M "Back up and apply the 4 GB + GlueXML patch to this Wow.exe"
if errorlevel 2 goto end
%PY% "%SCRIPT%" --wow-dir "%CLIENT%" --apply
:end
pause
