@echo off
rem Double-click launcher for disable-installed-skins.ps1
rem (bypasses the execution policy for this one run and keeps the window open)
rem To restore the skins instead, run from a command prompt:  disable-installed-skins.cmd -Restore
setlocal
set "PS1=%~dp0disable-installed-skins.ps1"
if not exist "%PS1%" (
    echo ERROR: disable-installed-skins.ps1 not found next to this file.
    echo Expected: %PS1%
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
set "RC=%ERRORLEVEL%"
echo.
echo [exit code %RC%]  0 = OK, 1 = error (see above)
pause
exit /b %RC%
