@echo off
chcp 65001 >nul
title HoloBench — Independent & Scientific Benchmark Suite
cls

echo ==============================================================================
echo   HoloBench — SuraScript ^& SuraNative Bağımsız Benchmark Sistemi
echo   Lead Architect ^& Creator: Supra
echo ==============================================================================
echo.
echo   [1] Tam Kıyaslama Testi (11 Kategori, Bütün Sistemler, 10 Tekrar)
echo   [2] Hızlı Kıyaslama Testi (11 Kategori, Bütün Sistemler, 3 Tekrar)
echo   [3] Hedef Sistemleri Yeniden Derle (Rebuild All)
echo   [4] Son Üretilen Markdown Raporunu Görüntüle
echo   [5] Çıkış
echo.
set /p SECIM="Lütfen seçiminizi girin [1-5]: "

if "%SECIM%"=="1" (
    echo.
    echo Tam kıyaslama başlatılıyor...
    python "%~dp0runner\holobench.py" --passes 10 --warmup 2
    pause
    goto :eof
)

if "%SECIM%"=="2" (
    echo.
    echo Hızlı kıyaslama başlatılıyor...
    python "%~dp0runner\holobench.py" --passes 3 --warmup 1
    pause
    goto :eof
)

if "%SECIM%"=="3" (
    echo.
    echo Sistemler derleniyor...
    python "%~dp0runner\holobench.py" --build --passes 1
    pause
    goto :eof
)

if "%SECIM%"=="4" (
    if exist "%~dp0results\holobench_report.md" (
        start notepad "%~dp0results\holobench_report.md"
    ) else (
        echo Rapor henüz üretilmedi! Lütfen önce bir test çalıştırın.
        pause
    )
    goto :eof
)

if "%SECIM%"=="5" (
    exit /b 0
)

echo Geçersiz seçim!
pause
