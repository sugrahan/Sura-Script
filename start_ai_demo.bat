@echo off
chcp 65001 >nul
title SuraScript 2027.01 — Yapay Zeka Canlı Chatbot
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║   SuraScript 2027.01 — Yapay Zeka Canlı Chatbot          ║
echo  ║   Lead Architect & Creator: Supra                        ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  GEREKSINIM: Ayarlar ^> Yapay Zeka API ^> API Anahtari girin
echo  DESTEKLENEN: EVREN SAYZEK, OpenAI, Anthropic, Gemini, Özel
echo.
cd /d "%~dp0"
python surascript/main.py ai
echo.
pause
