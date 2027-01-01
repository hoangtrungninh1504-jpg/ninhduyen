@echo off
setlocal DisableDelayedExpansion
title NTV Render Video Game
chcp 65001 >nul

rem Khong can quyen quan tri. App chi chay tren may nay.
rem Tep nay phai la ASCII va CRLF: cmd doc sai tep .bat co dau. Chu co dau nam trong app\chu_mo.
rem Tep dai nhat trong goi la 138 ky tu, Windows mac dinh chi mo duoc duong dan duoi 260.
set "GOC=%~dp0"
if not "%GOC:~121,1%"=="" goto dai
if not exist "%~dp0app\mo_app.mjs" goto giainen
cd /d "%~dp0" 2>nul
type "%~dp0app\chu_mo\khoi_dong.txt" 2>nul

set "NODE=%~dp0bo_chay\node\node.exe"
if exist "%NODE%" goto conode
set "NODE=node"
where node >nul 2>nul
if not errorlevel 1 goto conode
set "NODE=%ProgramFiles%\nodejs\node.exe"
if exist "%NODE%" goto conode
type "%~dp0app\chu_mo\dang_cai_node.txt"
winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
if exist "%NODE%" goto conode
type "%~dp0app\chu_mo\thieu_node.txt"
start "" https://nodejs.org
goto dung

:conode
"%NODE%" -e "process.exit(Number(process.versions.node.split('.')[0])>=18?0:3)"
if "%errorlevel%"=="3" goto nodecu
if not "%errorlevel%"=="0" goto loi
"%NODE%" "%~dp0app\mo_app.mjs"
if "%errorlevel%"=="0" exit /b 0
if "%errorlevel%"=="2" goto dung
goto loi

:nodecu
type "%~dp0app\chu_mo\node_cu.txt"
start "" https://nodejs.org
goto dung

:loi
type "%~dp0app\chu_mo\co_loi.txt"
goto dung

:dai
type "%~dp0app\chu_mo\duong_dan_dai.txt" 2>nul
if errorlevel 1 echo Duong dan toi thu muc app qua dai. Chuyen ca thu muc app sang D:\NTV roi mo lai.
goto dung

:giainen
rem Mo thang trong tep zip thi Windows chi lay ra moi tep nay, nen khong co tep chu nao de doc.
echo.
echo   CHUA GIAI NEN: thieu cac tep di kem cua app.
echo.
echo   Cach sua:
echo     1. Dong cua so nay.
echo     2. Bam chuot phai vao tep zip, chon Extract All - Giai nen tat ca.
echo     3. Giai nen vao noi de nho, vi du D:\NTV.
echo     4. Vao thu muc vua giai nen, bam dup NTVRenderVideoGame.
echo.
goto dung

rem Loi tat mo cua so thu nho; co loi thi mo lai cua so thuong de nguoi dung doc duoc.
:dung
if not "%~1"=="nho" goto cho
start "NTV Render Video Game" "%ComSpec%" /d /c "%~nx0"
exit /b 1
:cho
type "%~dp0app\chu_mo\nhan_phim.txt" 2>nul
if errorlevel 1 echo   Nhan phim bat ky de dong cua so nay.
pause >nul
exit /b 1
