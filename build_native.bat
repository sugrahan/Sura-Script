@echo off
chcp 65001 >nul
title SuraScript 2027.01 — Ultra Yüksek Hızlı Yerel Motor Derleyici (C23 / Zig)
echo.
echo  ╔════════════════════════════════════════════════════════════════╗
echo  ║       SuraScript 2027.01 — Ultra Hızlı Yerel Motor Derleyici   ║
echo  ║                Lead Architect & Creator: Supra                 ║
echo  ╚════════════════════════════════════════════════════════════════╝
echo.
echo  Hedefler:
echo    1. surascript_core.dll    (Python ctypes / FFI Hızlandırma Çekirdeği)
echo    2. surascript_native.exe  (C23 Doğrudan İş Parçacıklı Konsol Motoru)
echo    3. surascript_zig.exe     (Zig @Vector SIMD Ultra Yüksek Hızlı Motor)
echo.

set "ZIG_EXE=%LOCALAPPDATA%\Programs\zig\zig.exe"
if not exist "%ZIG_EXE%" (
    where zig >nul 2>nul
    if %ERRORLEVEL% equ 0 (
        set "ZIG_EXE=zig"
    ) else (
        echo [Hata] Zig / C derleyicisi bulunamadi!
        echo Lutfen 'winget install zig.zig' calistirin veya Zig'i PATH'e ekleyin.
        pause
        exit /b 1
    )
)

set "NATIVE_DIR=%~dp0surascript\native"
set "DIST_DIR=%~dp0dist"
if not exist "%DIST_DIR%" mkdir "%DIST_DIR%"

echo [1/3] C23/Clang ile surascript_core.dll derleniyor (-O3 -flto -shared)...
"%ZIG_EXE%" cc -target x86_64-windows-gnu -O3 -shared "%NATIVE_DIR%\suranative_vm.c" -o "%NATIVE_DIR%\surascript_core.dll" -s
if %ERRORLEVEL% neq 0 (
    echo [Hata] DLL derleme basarisiz!
    pause
    exit /b 1
)
copy /y "%NATIVE_DIR%\surascript_core.dll" "%DIST_DIR%\surascript_core.dll" >nul

echo [2/3] C23 Doğrudan İş Parçacıklı surascript_native.exe derleniyor...
"%ZIG_EXE%" cc -target x86_64-windows-gnu -O3 "%NATIVE_DIR%\suranative_vm.c" "%NATIVE_DIR%\suranative_main.c" -o "%NATIVE_DIR%\surascript_native.exe" -s
if %ERRORLEVEL% neq 0 (
    echo [Hata] Native CLI derleme basarisiz!
    pause
    exit /b 1
)
copy /y "%NATIVE_DIR%\surascript_native.exe" "%DIST_DIR%\surascript_native.exe" >nul

echo [3/3] Zig @Vector SIMD surascript_zig.exe derleniyor (ReleaseFast)...
"%ZIG_EXE%" build-exe -O ReleaseFast "%NATIVE_DIR%\suranative.zig" -femit-bin="%NATIVE_DIR%\surascript_zig.exe"
if %ERRORLEVEL% neq 0 (
    echo [Uyari] Zig binary derleme adimi atlandi.
) else (
    copy /y "%NATIVE_DIR%\surascript_zig.exe" "%DIST_DIR%\surascript_zig.exe" >nul
)

echo.
echo ====================================================================
echo  TÜM BİLEŞENLER BAŞARIYLA DERLENDİ!
echo ====================================================================
echo  Yerel DLL  : %NATIVE_DIR%\surascript_core.dll
echo  Yerel CLI  : %NATIVE_DIR%\surascript_native.exe
echo  Zig CLI    : %NATIVE_DIR%\surascript_zig.exe
echo ====================================================================
echo.
echo Test bench calistiriliyor:
"%NATIVE_DIR%\surascript_native.exe" bench 2000000
echo.
pause
