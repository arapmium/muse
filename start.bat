@echo off
cd /d "%~dp0"
setlocal enabledelayedexpansion
chcp 65001 >nul
title Muse AI Creator Bot
color 0A

echo.
echo  ==============================================================
echo    MUSE AI CREATOR BOT
echo    Playwright + Stealth + Proxy USA + Outlook OTP
echo  ==============================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python tidak ditemukan! Jalankan install.bat dulu.
    pause
    exit /b 1
)

if not exist ".env" (
    echo  [ERROR] File .env tidak ada! Jalankan install.bat dulu.
    pause
    exit /b 1
)

if not exist "emails.txt" (
    echo  [ERROR] emails.txt tidak ditemukan!
    echo  Format per baris: email^|pass^|refresh_token^|client_id
    pause
    exit /b 1
)

set TOTAL=0
set USED=0
for /f %%i in ('type emails.txt ^| find /c /v ""') do set TOTAL=%%i
if exist "emails_used.txt" (
    for /f %%i in ('type emails_used.txt ^| find /c /v ""') do set USED=%%i
)
set /a FRESH=!TOTAL!-!USED!

echo  Email total     : !TOTAL!
echo  Sudah terpakai  : !USED!
echo  Fresh / Siap    : !FRESH!
echo.

if !FRESH! leq 0 (
    echo  [!] Tidak ada email fresh! Tambah email baru ke emails.txt
    pause
    exit /b 1
)

set PREV_OK=0
set PREV_TOTAL=0
if exist "result_account.txt" (
    for /f %%i in ('type result_account.txt ^| find /c /v ""') do set PREV_TOTAL=%%i
)
echo  Akun Muse tersimpan: !PREV_TOTAL! akun
echo.

set /p JUMLAH=Berapa akun yang ingin dibuat? (1-!FRESH!): 

echo !JUMLAH!| findstr /r "^[0-9][0-9]*$" >nul
if %errorlevel% neq 0 (
    echo  [ERROR] Harus angka!
    pause
    exit /b 1
)

if !JUMLAH! leq 0 (
    echo  [ERROR] Minimal 1!
    pause
    exit /b 1
)

echo.
echo  Membuat !JUMLAH! akun Muse AI... (Ctrl+C untuk berhenti)
echo  ==============================================================
echo.

python main.py --limit !JUMLAH! --yes

echo.
echo  ==============================================================
echo  SELESAI!
echo.

set NEW_TOTAL=0
if exist "result_account.txt" (
    for /f %%i in ('type result_account.txt ^| find /c /v ""') do set NEW_TOTAL=%%i
)
set /a ADDED=!NEW_TOTAL!-!PREV_TOTAL!

echo  Akun baru dibuat  : !ADDED!
echo  Total result_account.txt: !NEW_TOTAL! akun
echo.

set /p LIHAT=Buka result_account.txt sekarang? (y/n): 
if /i "!LIHAT!"=="y" start notepad "result_account.txt"

endlocal
exit /b 0
