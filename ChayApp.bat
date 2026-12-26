@echo off
setlocal
cd /d "%~dp0"
title NTV - Nghien cuu san pham

rem Khong can quyen quan tri. Lan dau se tai ve khoang vai tram MB.
where node >nul 2>nul
if errorlevel 1 (
  echo [1/4] Chua co Node.js, dang cai bang winget...
  winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
  if errorlevel 1 goto nonode
)
where node >nul 2>nul
if errorlevel 1 set "PATH=%ProgramFiles%\nodejs;%PATH%"
where node >nul 2>nul
if errorlevel 1 goto reopen

if not exist "node_modules\playwright\package.json" (
  echo [2/4] Dang cai thu vien...
  call npm install --no-audit --no-fund
  if errorlevel 1 goto failed
)

echo [3/4] Kiem tra trinh duyet...
call npx playwright install chromium
if errorlevel 1 goto failed

if not exist "bin\yt-dlp.exe" (
  echo [4/4] Dang tai yt-dlp cho phan TikTok...
  if not exist bin mkdir bin
  curl.exe -fL --retry 3 -o "bin\yt-dlp.tmp" https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe
  if errorlevel 1 (
    echo Khong tai duoc yt-dlp. Phan Facebook van dung duoc.
  ) else (
    move /y "bin\yt-dlp.tmp" "bin\yt-dlp.exe" >nul
  )
)

echo.
echo App dang chay tai http://localhost:3000
echo Giu cua so nay mo. Muon tat app thi dong cua so nay.
start "" /min cmd /c "ping -n 4 127.0.0.1 >nul & start http://localhost:3000"
node src\server.js
goto failed

:nonode
echo.
echo Khong tu cai duoc Node.js. Tai ban LTS tai https://nodejs.org, cai xong thi mo lai file nay.
start https://nodejs.org
pause
exit /b 1

:reopen
echo.
echo Da cai Node.js. Dong cua so nay roi bam dup ChayApp.bat mot lan nua.
pause
exit /b 1

:failed
echo.
echo Co loi. Chup man hinh cua so nay gui lai de duoc sua.
pause
exit /b 1
