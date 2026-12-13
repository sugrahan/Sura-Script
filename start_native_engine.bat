@echo off
chcp 65001 >nul
title SuraScript 2027.01 — Ultra Yüksek Hızlı Yerel Motor (Native Runner)
echo.
echo  ╔════════════════════════════════════════════════════════════════╗
echo  ║       SuraScript 2027.01 — Ultra Hızlı Yerel Motor (Native)    ║
echo  ║                Lead Architect & Creator: Supra                 ║
echo  ╚════════════════════════════════════════════════════════════════╝
echo.
cd /d "%~dp0"
if not exist "surascript\native\surascript_native.exe" (
    echo [Bilgi] Yerel ikili dosya henuz derlenmemis, otomatik derleniyor...
    call build_native.bat
)

echo [SuraNative] Yerel motor benchmark testi calistiriliyor:
surascript\native\surascript_native.exe bench 3000000
echo.
echo [SuraNative] Ornek betik calistiriliyor:
surascript\native\surascript_native.exe examples\modern_game.ss
echo.
pause
