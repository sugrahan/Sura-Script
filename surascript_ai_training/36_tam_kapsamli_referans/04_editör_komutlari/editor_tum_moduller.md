# Editör Komutları — Tam Referans

**Modül:** `surascript/editor/`  
**Kategori:** 9 (UI / Editör)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraScript editör araçlarının tüm komutlarını ve özelliklerini öğrenmek.

---

## 1. Genel Bakış

SuraScript editörü, kod düzenleme, proje yönetimi, varlık yönetimi, APK/EXE export, piksel editör, model editör, dünya yapıcı ve daha fazlasını içeren tam bir geliştirme ortamıdır.

### Editör Modülleri

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `apk_builder.py` | APK Builder | Android APK export motoru |
| `exe_builder.py` | EXE Builder | Windows EXE export motoru |
| `swift_builder.py` | Swift Builder | Apple/iOS export motoru |
| `code_editor.py` | Code Editor | Kod düzenleyici arayüzü |
| `file_studio.py` | File Studio | Dosya yönetimi stüdyosu |
| `project_manager.py` | Project Manager | Proje hub'ı (2D & 3D) |
| `pixel_editor.py` | Pixel Editor | Piksel editörü |
| `model_editor.py` | Model Editor | 3D model editörü |
| `world_builder_studio.py` | World Builder | Dünya ve harita yapıcı |
| `sprite_studio.py` | Sprite Studio | Sprite yönetimi |
| `animation_modes.py` | Animation Modes | Animasyon modları |
| `apple_theme.py` | Apple Theme | macOS Tahoe tema sistemi |
| `settings_dialog.py` | Settings Dialog | Ayarlar diyaloğu |
| `splash_screen.py` | Splash Screen | Açılış ekranı |
| `test_dialog.py` | Test Dialog | Test diyaloğu |
| `automation_builder.py` | Automation Builder | Otomasyon oluşturucu |
| `automation_engine.py` | Automation Engine | Otomasyon motoru |
| `build_optimizer_2d.py` | Build Optimizer | 2D derleme optimizasyonu |
| `gl_viewer.py` | GL Viewer | OpenGL görüntüleyici |
| `live_preview.py` | Live Preview | Canlı önizleme |
| `prisma_modeling_engine.py` | Prisma Modeling | 3D modelleme motoru |
| `project_analytics.py` | Project Analytics | Proje analitiği |
| `rigging_engine.py` | Rigging Engine | Rigging motoru |
| `sculpt_engine.py` | Sculpt Engine | Heykelleşme motoru |
| `security_center.py` | Security Center | Güvenlik merkezi |
| `sura_intelligence_panel.py` | Intelligence Panel | AI zeka paneli |
| `sura_workspace_views.py` | Workspace Views | Çalışma alanı görünümleri |
| `texture_paint_engine.py` | Texture Paint | Doku boyama motoru |
| `about_dialog.py` | About Dialog | Hakkında diyaloğu |
| `assets_loader.py` | Assets Loader | Varlık yükleyici |
| `npc_studio/npc_studio.py` | NPC Studio | NPC yönetim stüdyosu |
| `npc_studio/vroid_tab.py` | Vroid Tab | Vroid entegrasyonu |

---

## 2. APK Builder — Android Export

### 2.1 Temel Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.apk.build/<proje_adi>` | APK derle | `.apk.build/Oyunum` |
| `.apk.sign/<dosya>/<anahtar>` | APK imzala | `.apk.sign/oyun.apk,debug` |
| `.apk.icons/<kaynak>/<cikti>` | Multi-DPI simgeler | `.apk.icons/logo.png,res/` |

### 2.2 Android Icon Yoğunlukları

| Yoğunluk | Boyut |
|----------|-------|
| mipmap-mdpi | 48×48 |
| mipmap-hdpi | 72×72 |
| mipmap-xhdpi | 96×96 |
| mipmap-xxhdpi | 144×144 |
| mipmap-xxxhdpi | 192×192 |

### 2.3 Paket Adı Formatı

`com.supra.<proje_adi>` (Türkçe karakterler temizlenir, küçük harf)

---

## 3. EXE Builder — Windows Export

### 3.1 Temel Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.exe.build/<proje_adi>` | EXE derle | `.exe.build/Oyunum` |
| `.exe.icon/<kaynak>` | İcon ayarla | `.exe.icon/logo.ico` |
| `.exe.version/<sürüm>` | Versiyon ayarla | `.exe.version/1.0.0` |

---

## 4. Swift Builder — Apple/iOS Export

### 4.1 Temel Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.swift.build/<proje_adi>` | Swift paketi derle | `.swift.build/Oyunum` |
| `.swift.target/<hedef>` | Hedef platform | `.swift.target/ios` |

---

## 5. Project Manager — Proje Hub'ı

### 5.1 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.project.create/<adi>/<tip>` | Proje oluştur | `.project.create/YeniOyun,2d` |
| `.project.open/<adi>` | Proje aç | `.project.open/Oyunum` |
| `.project.list` | Projeleri listele | `.project.list` |
| `.project.delete/<adi>` | Proje sil | `.project.delete/EskiOyun` |

### 5.2 Proje Tipleri

`2d`, `3d`, `hybrid`

---

## 6. Apple Theme — Tema Sistemi

### 6.1 Renk Paletleri

| Palet | Açıklama |
|-------|----------|
| `Sura Frost` | Buz mavisi ana tema |
| `Light` | Açık tema |
| `Dark` | Koyu tema |
| `System` | Sistem teması |
| `Dark Studio` | Koyu stüdyo teması |
| `Midnight Obsidian` | Gece obsidian teması |
| `Classic Slate` | Klasik slate teması |

### 6.2 Tema Değiştirme

```
.editor.theme.set/<palet_adi>
```

**Örnek:**
```
.editor.theme.set/Sura Frost
```

---

## 7. Dosya Yönetimi — File Studio

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.file.open/<yol>` | Dosya aç | `.file.open/kayit.ss` |
| `.file.save/<yol>` | Dosya kaydet | `.file.save/kayit.ss` |
| `.file.create/<yol>` | Dosya oluştur | `.file.create/yeni.ss` |
| `.file.delete/<yol>` | Dosya sil | `.file.delete/eski.ss` |
| `.file.folder.create/<adi>` | Klasör oluştur | `.file.folder.create/yeni_klasor` |

---

## 8. Build Optimizer — Derleme Optimizasyonu

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.build.audit/<proje>` | Derleme denetimi | `.build.audit/Oyunum` |
| `.build.optimize/<proje>` | Derleme optimizasyonu | `.build.optimize/Oyunum` |
| `.build.tree.shake/<proje>` | Kullanılmayan varlıkları temizle | `.build.tree.shake/Oyunum` |

---

## 9. Tam Editör Örnek Programı

```
LABEL editor_ornek

# 1. Yeni proje oluştur
.project.create/MaceraOyunu,2d

# 2. Tema ayarla
.editor.theme.set/Sura Frost

# 3. APK derle
.apk.build/MaceraOyunu

# 4. EXE derle
.exe.build/MaceraOyunu

# 5. Build denetimi
.build.audit/MaceraOyunu

EXIT
```
