@echo off
setlocal
cd /d "%~dp0"
title NTV Render Video Game

rem Khong can quyen quan tri. App chi chay tren may nay.
if exist "%~dp0bo_chay\node\node.exe" goto kem
where node >nul 2>nul
if not errorlevel 1 goto conode
if exist "%ProgramFiles%\nodejs\node.exe" goto duongdan
echo Chua co Node.js, dang cai bang winget...
winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
if exist "%ProgramFiles%\nodejs\node.exe" goto duongdan
goto nonode

:kem
set "PATH=%~dp0bo_chay\node;%PATH%"
goto conode

:duongdan
set "PATH=%ProgramFiles%\nodejs;%PATH%"

:conode
node -e "process.exit(Number(process.versions.node.split('.')[0])>=18?0:1)"
if errorlevel 1 goto nodecu
chcp 65001 >nul
node app\server.mjs
if errorlevel 1 goto failed
exit /b 0

:nonode
echo.
echo Khong tu cai duoc Node.js. Tai ban LTS tai https://nodejs.org, cai xong thi mo lai file nay.
start "" https://nodejs.org
pause
exit /b 1

:nodecu
echo.
echo Node.js tren may da cu, can ban 18 tro len. Tai ban LTS tai https://nodejs.org, cai xong thi mo lai file nay.
start "" https://nodejs.org
pause
exit /b 1

:failed
echo.
echo Co loi. Chup man hinh cua so nay gui lai de duoc sua.
pause
exit /b 1
