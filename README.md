# SuraScript 2027.01 (Genesis Edition) — 2D / 3D Hibrit Oyun Motoru & Geliştirme Ekosistemi

**Mimari & Tasarım:** Supra (`(C) 2027 Supra. Tüm Hakları Saklıdır.`)  
**Sürüm:** `2027.01 (Genesis Edition)` (`BUILD_NUMBER: 2027.01.100`)

SuraScript, hem piksel/ANSI ve donanım hızlandırmalı 2D oyunları (`Engine2D Pro`) hem de 6-pass deferred rendering destekli 3D sahneleri (`SuraGL`) tek bir geliştirme platformunda birleştiren, kendi yerel dosya ekosistemine, kurumsal güvenlik çerçevesine (**Sura Shield SSA v1.0**), deterministik hata onarım motoruna (**BugEngine 2.0**) ve çoklu platform paketleyicilerine (Windows EXE, Android APK, Linux AppDir, **Swift 6.x / Apple SwiftPM**) sahip oyun geliştirme platformudur.

---

## 🚀 Temel Özellikler ve Platform Mimarisi

| Katman | Bileşen | Teknik Özeti |
| :--- | :--- | :--- |
| **Dil & Komut Hub'ı** | `commands.py` + `runner.py` | `663` kayıtlı komut girişi (`89` modern `.kategori.*` öneki altında `586` nokta-notasyonu komutu + `80` tam geriye dönük `KATEGORI:KOMUT` legacy eşlemesi), AST matematik çözücü, `IF`/`GOTO`/`CALL`/`RETURN` akış kontrolü ve `10` kademeli kategori hiyerarşisi. |
| **2D Motor** | `Engine2D` & `Engine2D Pro` | Çift tamponlu ANSI renderer ve Pygame/SDL donanım hızlandırmalı 2D pencere (`Camera2D`, `Tilemap2D`, `Sprite2D`, parçacıklar, dinamik 2D ışıklar, post-process efektleri, fizik & ragdoll/eklem simülasyonu). |
| **3D Motor** | `SuraGL` & `SuraWorld` | Deferred PBR (`Cook-Torrance GGX`), SSAO, God Rays, HDR Bloom, SSR, hacimsel sis, prosedürel gökyüzü (`day`, `sunset`, `night`, `cyberpunk`), özel arazi yükseklik shader'ı ve OSM/GIS şehir haritası içe aktarma. |
| **IDE & Stüdyo** | `code_editor.py` + Stüdyolar | Sura Frost / Light / Dark / System / **Custom Tema & Yumuşatma (`0.0–1.0`)** + akıcı crossfade geçişleri, canlı 2D/3D ön izleme (`live_preview.py`), katı **2D/3D mod yalıtımı**, Pixel/Sprite Stüdyosu, 3D Model Stüdyosu, NPC/Behavior (`.sart`) Stüdyosu, World Builder, Otomasyon Oluşturucu ve `SuraIntelligence`. |
| **Ekonomik & Yapay Zekâsız Onarım** | `BugEngine 2.0` | Sıfır LLM — Damerau-Levenshtein yazım düzeltme, alıntı-farkındalıklı `/` bölme, eksik tırnak/parantez tamamlama, sonsuz döngü koruması, eksik varlık yedekleme ve çalışma zamanı hot-patching. |
| **Dosya Ekosistemi** | `file_registry.py` + `file_studio.py` | **10 resmî format** (`.ss`, `.sart`, `.sproj`, `.sreplay`, `.sprof`, `.strace`, `.sdiag`, `.sbench`, `.sassert`, `.ssnap`), `SURABIN1` bloklu ikili kapsayıcı, `SURAEXCL1:` harici IDE erişim kilidi, 8/8 ekosistem bütünlük doğrulaması ve **Sura File Studio**. |
| **Kurumsal Güvenlik** | **Sura Shield (SSA v1.0)** | **SSC** (Default-deny politika), **Sura Vault** (`AES-256-GCM`, `Argon2id`, `HKDF-SHA-256`, `Ed25519` — `SURAVAULT1`), **SHSB** (Windows DPAPI/CNG/TPM 2.0, macOS Keychain, Android Keystore, Linux Secret Service), **SuraFileGuard**, **STM**, **SRG** (yalıtılmış eklenti sandbox'ı), **SAIG**, **SSC-UI**, **SSL** ve `ide_guard.py`. |
| **Çoklu Platform & Swift** | `exe_builder.py`, `apk_builder.py`, `platform_linux.py`, `platform_swift.py` | Windows `.exe` (PyInstaller), Android `.apk` (DEX + Gradle), Linux `AppDir` + XDG `.desktop`, ve **Swift 6.x** (`Package.swift` `swift-tools-version:6.0`, saf Swift `SuraRuntimeCore`, `SuraNativeC` C-köprüsü, Apple **SwiftUI + SpriteKit (2D) / RealityKit + Metal (3D)**). |
| **Yerel Hızlandırma** | `surascript/native/` | C23 (`surascript_core.dll`, `surascript_native.exe`) ve Zig (`surascript_zig.exe`) doğrudan iş parçacıklı sanal makine + Arena allocator + SIMD. |

---

## 📁 Proje Dizin Yapısı

```text
surascript_project/
├── surascript/
│   ├── config.py                    # Ayarlar yöneticisi (Custom tema, smoothing, deneysel/güvenlik bayrakları)
│   ├── version.py                   # Sürüm ve sürüm metadatası (2027.01 Genesis Edition)
│   ├── main.py                      # Tüm IDE, CLI, güvenlik ve paketleme komutları için giriş noktası
│   ├── platform_linux.py            # Resmi Linux XDG .desktop & AppDir paketleyicisi
│   ├── platform_swift.py            # Swift 6.x araç zinciri denetimi, SwiftPM 6.0 & Apple SwiftUI/SpriteKit/RealityKit üreticisi
│   ├── editor/
│   │   ├── code_editor.py           # SuraScript Studio (Canlı 2D/3D ön izleme, 2D/3D yalıtımı, temalar)
│   │   ├── apple_theme.py           # Sura Frost, Light, Dark, Custom palet motoru, smoothing & crossfade animasyonları
│   │   ├── settings_dialog.py       # Ayarlar & Custom Tema / Yumuşatma Stüdyosu
│   │   ├── project_manager.py       # Project Hub (8/8 format zorunluluğu, EXE / APK / Swift dışa aktarım)
│   │   ├── file_studio.py           # Sura File Studio (10 format açma, inceleme, doğrulama, JSON <-> SURABIN1)
│   │   ├── security_center.py       # Sura Security Center (SSC-UI)
│   │   ├── swift_builder.py         # SuraScript Swift 6.x & Apple Paket Stüdyosu (SuraScriptSwiftBuilder)
│   │   ├── exe_builder.py           # Windows EXE paketleyicisi
│   │   ├── apk_builder.py           # Android APK / Gradle paketleyicisi
│   │   ├── world_builder_studio.py  # 2D Harita & 3D Arazi / Şehir Stüdyosu
│   │   ├── model_editor.py          # 3D Model, Doku & İskelet Animasyon Stüdyosu (SuraMesh)
│   │   ├── sprite_studio.py         # Advanced Sprite Studio 2.0
│   │   ├── pixel_editor.py          # Piksel & Animasyon Editörü
│   │   ├── automation_builder.py    # Genişletilmiş Otomasyon Oluşturucu
│   │   ├── live_preview.py          # Gerçek zamanlı betik ön izleme ayrıştırıcısı ve tuvali
│   │   └── npc_studio/              # Advanced Behavior Creator Studio Pro (.sart) & VRoid
│   ├── engine/
│   │   ├── commands.py              # 663 komut kaydı (586 modern + 80 legacy eşleme)
│   │   ├── runner.py                # Lexer, parser, AST eval, IF/GOTO/CALL/RETURN, 60 FPS döngü
│   │   ├── bug_engine.py            # Deterministik BugEngine 2.0 (sıfır AI onarım & legacy modernizasyonu)
│   │   ├── file_registry.py         # Sura File Format Registry, SURABIN1 & SURAEXCL1 özel kilidi
│   │   ├── sart.py                  # Sura Artificial Runtime Tree (.sart) ayrıştırıcı ve derleyici
│   │   ├── sura_intelligence.py     # Yerel kod zekâsı, tamamlama & analiz
│   │   ├── sura_logger.py           # Çalışma zamanı ve harita loglayıcısı
│   │   ├── engine_2d.py / engine2d_pro/ # 2D çekirdek ve pro alt sistemleri
│   │   ├── suragl/                  # 3D Deferred PBR render motoru
│   │   └── npc3d/, humanoid/, model_importer/, external_bridges/
│   ├── frameworks/                  # SUPER GAME (sura_world, sura_vehicle, sura_environment, sura_asset_pipeline, sura_performance, sura_save)
│   ├── security_shield/             # Sura Shield SSA v1.0 (core, vault, hardware_bridge, file_guard, trust_manager, runtime_guard, ai_gate, security_lab, ide_guard)
│   ├── holobench/                   # Çoklu dil kıyaslama paketi
│   └── native/                      # C23 ve Zig SuraNative motor kaynakları
├── examples/                        # Oynanabilir 2D, 3D, AI ve Legacy örnek betikler
└── tests/                           # 350+ birim ve entegrasyon testi
```

---

## 🎮 CLI ve Stüdyo Komutları (`python surascript/main.py ...`)

### Temel IDE ve Çalıştırma
```bash
python surascript/main.py editor                  # SuraScript Studio GUI editörünü açar
python surascript/main.py projects                # Proje Yöneticisini (Project Hub) açar
python surascript/main.py run examples/game.ss    # Betik dosyasını çalıştırır (--strict eklenebilir)
python surascript/main.py demo                    # Etkileşimli Zindan RPG demosunu başlatır
python surascript/main.py suragl                  # SuraGL 3D / Hibrit sinematik demoyu açar
python surascript/main.py settings                # Ayarlar Stüdyosunu açar (Custom Tema dahil)
```

### Stüdyolar & Analiz Araçları
```bash
python surascript/main.py filestudio [dosya]      # Sura File Studio (tüm yerel formatları açar/dönüştürür)
python surascript/main.py worldbuilder            # 2D/3D World Building Studio
python surascript/main.py pixel                   # Piksel & Animasyon Editörü
python surascript/main.py sprite                  # Advanced Sprite Studio 2.0
python surascript/main.py npc                     # Behavior Tree (.sart) & NPC Stüdyosu
python surascript/main.py ai                      # Canlı Yapay Zeka Chatbot
python surascript/main.py doctor                  # Motor ve komut kayıt havuzu sağlık denetimi
python surascript/main.py fix <dosya_veya_klasor> # BugEngine 2.0 ile deterministik onarım
python surascript/main.py test                    # Test Engine 2.0 (--gui / --benchmark destekli)
```

### Sura File Ecosystem & Sura Shield (SSA v1.0)
```bash
python surascript/main.py file-validate <dosya>                  # Ekosistem format şemasını ve bütünlüğünü doğrular
python surascript/main.py file-convert <dosya> [--binary|--json] # JSON <-> SURABIN1 ikili biçime dönüştürür
python surascript/main.py shield                                 # Sura Security Center (SSC-UI) panosunu açar
python surascript/main.py security-lab [--sdiag <rapor>]         # Kriptografi, Vault, AI Gate ve sandbox testlerini çalıştırır
python surascript/main.py ide-check <proje_klasoru>              # Yetkili IDE & 8/8 ekosistem bütünlüğü denetimi
python surascript/main.py register-associations                  # Windows dosya uzantı ilişkilendirmelerini kaydeder
```

### Çoklu Platform Dışa Aktarım (Windows / Android / Linux / Swift 6.x)
```bash
python surascript/main.py export                                 # Windows EXE derleyicisi
python surascript/main.py apk                                    # Android APK / Gradle derleyicisi
python surascript/main.py linux-check                            # Linux / XDG masaüstü uyumluluk raporu
python surascript/main.py linux-desktop                          # Linux .desktop kısayolu kurulumu
python surascript/main.py build-linux <proje_veya_script>        # Linux AppDir paketi oluşturur
python surascript/main.py swift-check                            # Swift 6.x araç zinciri ve Apple/Windows/Android denetimi
python surascript/main.py swift-builder                          # SuraScript Swift 6.x & Apple Paket Stüdyosu
python surascript/main.py build-swift <proje> [--out dir] [--compile] [--test] # SwiftPM 6.0 paketi üretir
```

---

## 📜 Sözdizimi: Modern Dot-Notation & Tam Legacy Uyumluluğu

SuraScript hem modern nokta-notasyonunu hem de geriye dönük büyük/küçük harf duyarsız `KATEGORI:KOMUT` (**Legacy**) biçimini sorunsuz çalıştırır:

```sura
// Modern Dot-Notation (Önerilen Standart)
.data.memory.secure/hp/100/Parola2027
.gameplay.set.hp/100
.gameplay.add.coin/50
.ui.show.notification/"Görev"/"Ormanı Koru"/3

// Legacy (Tam Geriye Dönük Uyumluluk — 80 Resmî Alias)
GAMEPLAY:SET_HP 100
GAMEPLAY:ADD_GOLD 50
IMAGE:DRAW_TEXT 14, 8, "W / A / S / D veya Oklar", "white"
ASSETS:REGISTER_MAP oda, "#####\n#@.$#\n#####"
ASSETS:LOAD_MAP oda
ENGINE2D:RENDER
```

Detaylı komut kataloğu ve tüm 80 legacy eşleme tablosu için [surascript_komutlar.md](file:///C:/Users/Asus/.gemini/antigravity/scratch/surascript_project/surascript_komutlar.md), kapsamlı mimari ve öğretici anlatım için [SURASCRIPT_OGRETICI_KILAVUZ.md](file:///C:/Users/Asus/.gemini/antigravity/scratch/surascript_project/SURASCRIPT_OGRETICI_KILAVUZ.md) dosyalarına bakın.
