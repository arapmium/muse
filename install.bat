@echo off
cd /d "%~dp0"
setlocal enabledelayedexpansion
chcp 65001 >nul
title Install - Muse AI Creator Bot
color 0B

echo.
echo  ==============================================================
echo    INSTALASI - MUSE AI CREATOR BOT
echo  ==============================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python tidak ditemukan!
    echo  Download: https://python.org/downloads
    echo  Centang "Add Python to PATH" saat install.
    pause
    exit /b 1
)

for /f "tokens=*" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo  [OK] !PYVER! terdeteksi
echo.

echo  [1/4] Upgrade pip...
python -m pip install --upgrade pip --quiet
echo  [OK] pip diperbarui

echo.
echo  [2/4] Install library Python...
pip install -r requirements.txt
if !errorlevel! neq 0 (
    echo  [ERROR] Gagal install library! Cek koneksi internet.
    pause
    exit /b 1
)
echo  [OK] Library Python terinstall

echo.
echo  [3/4] Install browser Playwright Chromium...
playwright install chromium
if !errorlevel! neq 0 (
    echo  [ERROR] Gagal install Chromium!
    pause
    exit /b 1
)
echo  [OK] Browser Chromium terinstall

echo.
echo  [4/4] Menyiapkan folder dan file...
if not exist "emails_used.txt" echo.> emails_used.txt
if not exist "result.txt"      echo.> result.txt
if not exist "result_account.txt" echo.> result_account.txt
if not exist "failed.txt"      echo.> failed.txt
if not exist "logs"            mkdir logs
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo  [OK] .env dibuat dari .env.example
    )
)
echo  [OK] Folder dan file siap

echo.
echo  ==============================================================
echo  [OK] INSTALASI SELESAI!
echo.
echo  Langkah selanjutnya:
echo    1. Edit .env  ^(isi API key, proxy, invite code^)
echo    2. Isi emails.txt  ^(lihat PANDUAN.txt^)
echo    3. Double-klik start.bat untuk mulai
echo  ==============================================================
echo.

set /p BUKA=Buka .env sekarang untuk dikonfigurasi? (y/n): 
if /i "!BUKA!"=="y" start notepad ".env"

endlocal
exit /b 0
