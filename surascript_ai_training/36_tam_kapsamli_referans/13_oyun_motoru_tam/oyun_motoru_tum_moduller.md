# Oyun Motoru — Tam Referans

**Modül:** `surascript/engine/`  
**Kategori:** Tüm kategoriler  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraScript oyun motorunun tüm alt sistemlerini öğrenmek.

---

## 1. Modül Haritası

| Dosya | Bileşen | Kategori | Açıklama |
|-------|---------|----------|----------|
| `commands.py` | Komut Hub'ı | 1-10 | Tüm komutların merkezi kayıt ve dağıtımı |
| `runner.py` | Interpreter | 1-10 | Lexer, Parser, Interpreter, 60 FPS döngüsü |
| `renderer.py` | Renderer | 9 | ANSI/ASCII terminal render |
| `engine_2d.py` | Engine2D | 3-4 | 2D grafik motoru |
| `security.py` | Security | 1 | Güvenlik, ShadowMemory, Sandbox |
| `bug_engine.py` | Bug Engine | 10 | Deterministik hata tespiti ve tamir |
| `sart.py` | SART | 8 | Davranış ağacı derleyici |
| `ai_engine.py` | AI Engine | 8 | AI API entegrasyonu |
| `enemy_engine.py` | Enemy Engine | 8 | Düşman AI ve pathfinding |
| `gameplay_engine.py` | Gameplay Engine | 2 | Oyun mekaniği, envanter, görevler |
| `audio_engine.py` | Audio Engine | 5 | Ses, müzük, 3D ses |
| `asset_engine.py` | Asset Engine | 3 | Sprite, harita, animasyon varlıkları |
| `input_engine.py` | Input Engine | 6 | Klavye, fare, dokunmatik |
| `mini_war_engine.py` | Mini-War | 7-10 | Fizik, silahtar, besoin, DIPlomacy |
| `mobile_controls.py` | Mobile Controls | 6 | Dokunmatik kontroller |
| `native_bridge.py` | Native Bridge | 4 | C/Zig native köprüsü |
| `file_registry.py` | File Registry | 1 | Dosya format yönetimi |
| `gis_importer.py` | GIS Importer | 4 | Coğrafi bilgi sistemi içe aktarımı |
| `sura_logger.py` | SuraLogger | 10 | Günlük kaydı |
| `sura_intelligence.py` | Sura Intelligence | 8 | AI kod zekası ve hata ayıklama |
| `test_engine.py` | Test Engine | 10 | Test ve karşılaştırma suitesi |
| `turkey_mapper.py` | Turkey Mapper | 4 | Türkiye harita yönetici |
| `world_builder_core.py` | World Builder | 4 | Dünya ve harita yapıcı |

---

## 2. Komut Hub'ı (commands.py) — Önemli Komutlar

### 2.1 Komut Kayıt Sistemi

```
@commands_hub.register(".kategori.eylem", "Açıklama", legacy_name="LEGACY:ISIM")
```

### 2.2 Komut Çalıştırma Akışı

1. Komut satırı parse edilir (`.kategori.eylem/arg1/arg2` veya `KATEGORI:EYLEM arg1, arg2`)
2. Komut Hub'da aranır
3. Bulunursa handler çalıştırılır
4. Bulunamazsa KeyError fırlatılır

---

## 3. Interpreter (runner.py) — Akış Kontrolü

### 3.1 Desteklenen Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `LABEL <isim>` | Etiket tanımla | `LABEL başlat` |
| `GOTO <isim>` | Zıpla | `GOTO başlat` |
| `CALL <isim>` | Alt rutin çağır | `CALL dusman_hareket` |
| `RETURN` | Geri dön | `RETURN` |
| `IF <koşul> GOTO <isim>` | Koşullu zıpla | `IF $can <= 0 GOTO ölüm` |
| `SLEEP <ms>` | Bekle | `SLEEP 1000` |
| `EXIT` | Çıkış | `EXIT` |

### 3.2 Değişkenler

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `VAR $isim = değer` | Tanımla | `VAR $can = 100` |
| `$isim = değer` | Ata | `$can = 80` |
| `$isim` | Kullan | `.gameplay.set.hp/$can` |

---

## 4. Gameplay Engine — Detaylı

### 4.1 Player Stats

| Özellik | Varsayılan | Açıklama |
|---------|-----------|----------|
| `hp` | 100 | Can |
| `max_hp` | 100 | Maksimum can |
| `mp` | 50 | Mana |
| `max_mp` | 50 | Maksimum mana |
| `attack` | 10 | Saldırı gücü |
| `defense` | 2 | Savunma |
| `level` | 1 | Seviye |
| `xp` | 0 | Deneyim |
| `xp_to_next` | 100 | Sonraki seviye için XP |
| `gold` | 0 | Altın |

### 4.2 Item Sistemi

| Özellik | Varsayılan | Açıklama |
|---------|-----------|----------|
| `id` | - | Eşya kimliği |
| `name` | - | Eşya adı |
| `type` | misc | Eşya türü |
| `quantity` | 1 | Miktar |
| `value` | 10 | Değer |

### 4.3 Quest Sistemi

| Durum | Açıklama |
|-------|----------|
| `NOT_STARTED` | Başlamamış |
| `ACTIVE` | Aktif |
| `COMPLETED` | Tamamlanmış |
| `FAILED` | Başarısız |

---

## 5. Enemy Engine — Detaylı

### 5.1 Enemy AI State

| Durum | Açıklama |
|-------|----------|
| `IDLE` | Boşta |
| `PATROL` | Görev noktası geziyor |
| `ALERT` | Uyarıda |
| `CHASE` | Takip ediyor |
| `ATTACK` | Saldırıyor |
| `FLEE` | Kaçıyor |

### 5.2 A* Pathfinding

A* algoritması ile grid tabanlı yol bulma. Maksimum derinlik 150.

---

## 6. Audio Engine — Detaylı

### 6.1 Ses Efektleri Presetleri

| Efekt | Frekanslar (Hz) | Süreler (ms) |
|-------|----------------|--------------|
| `COIN` | 988, 1319 | 60, 120 |
| `HIT` | 220, 140, 80 | 50, 70, 80 |
| `JUMP` | 300, 450, 600 | 40, 40, 60 |
| `EXPLOSION` | 150, 110, 70, 50 | 60, 80, 100, 120 |
| `VICTORY` | 523, 659, 784, 1046 | 100, 100, 100, 300 |
| `GAME_OVER` | 400, 370, 340, 300 | 120, 120, 150, 350 |
| `STEP` | 180 | 25 |
| `DOOR` | 220, 260, 320 | 80, 90, 100 |
| `ATTACK` | 440, 350, 260 | 40, 50, 60 |
| `LEVEL_UP` | 523, 659, 784, 988, 1046 | 80, 80, 80, 80, 250 |
| `POTION` | 600, 750, 900 | 50, 60, 80 |
| `BIRDS` | 3200, 4100, 4600, 3500, 4300 | 50, 70, 90, 60, 80 |

---

## 6. Asset Engine — Detaylı

### 6.1 Sprite Türleri

| Sprite | Karakter | Renk | Açıklama |
|--------|----------|------|----------|
| `HERO` | `@` | bright_yellow | Kahraman |
| `GOBLIN` | `g` | bright_green | Goblin |
| `SKELETON` | `S` | bright_white | İskelet |
| `BOSS` | `/o\\`, `|X|`, `/ \\` | bright_red | Şef dusman |
| `CHEST` | `[$]` | gold | Hazine sandığı |
| `POTION` | `(h)` | bright_red | İksir |

### 6.2 Tile Karakterleri

| Karakter | Renk | Katı | Açıklama |
|----------|------|------|----------|
| ` ` | #0d1117 | Hayır | Boşluk |
| `#` | #4c567a | Evet | Taş duvar |
| `.` | #25293d | Hayır | Taş zemin |
| `,` | #2d6a4f | Hayır | Çimen |
| `~` | #1d6fa5 | Evet | Su |
| `=` | #8b5a2b | Hayır | Köprü |
| `+` | #c8963e | Evet | Kilitli kapı |
| `/` | #7a5824 | Hayır | Açık kapı |
| `:` | #c2a878 | Hayır | Kum |
| `^` | #6b705c | Evet | Kaya |
| `!` | #d62828 | Hayır | Lav |
| `T` | #1b4332 | Evet | Ağaç |
| `B` | #9b2226 | Evet | Tuğla duvar |
| `I` | #72efdd | Hayır | Buz |
| `-` | #adb5bd | Evet | Platform |

---

## 7. Input Engine — Detaylı

### 7.1 Klavye Tuşları

| Tuş | Anahtar |
|-----|---------|
| `w` | İleri |
| `a` | Sol |
| `s` | Geri |
| `d` | Sağ |
| `ENTER` | Enter |
| `ESCAPE` | Escape |
| `SPACE` | Boşluk |
| `TAB` | Sekme |
| `BACKSPACE` | Geri silme |
| `UP` | Yukarı ok |
| `DOWN` | Aşağı ok |
| `LEFT` | Sol ok |
| `RIGHT` | Sağ ok |

### 7.2 Dokunmatik Bölgeler

| Özellik | Varsayılan |
|---------|-----------|
| `shape` | circle |
| `radius` | 32.0 |
| `color_normal` | (40, 44, 52, 160) |
| `color_pressed` | (0, 229, 255, 230) |

---

## 8. Mini-War Engine — Detaylı

### 8.1 Needs (İhtiyaçlar)

| İhtiyaç | Varsayılan | Açıklama |
|---------|-----------|----------|
| `hunger` / `aclik` | 100.0 | Tokluk (100 = doygun) |
| `sleep` / `uyku` | 100.0 | Dinçlik (100 = dinç) |
| `toilet` / `tuvalet` | 0.0 | Tuvalet (0 = boş) |
| `warmth` / `sicaklik` | 100.0 | Sıcaklık (100 = sıcak) |
| `morale` / `moral` | 100.0 | Moral (100 = yüksek) |

### 8.2 Censored Words

Türkçe ve İngilizce küfür kelimeleri otomatik olarak `[BİİİP]`, `[KUŞ SESİ 🐦]`, vb. ile değiştirilir.

---

## 9. SuraLogger — Detaylı

### 9.1 Log Seviyeleri

| Seviye | Açıklama |
|--------|----------|
| `INFO` | Bilgi |
| `WARN` | Uyarı |
| `ERROR` | Hata |

### 9.2 Log Biçimi

```json
{
  "ts": "2026-12-28 20:39:00",
  "epoch": 1798500944.123,
  "level": "INFO",
  "category": "GAMEPLAY",
  "message": "Can 100 yapıldı",
  "meta": {}
}
```

---

## 10. Sura Intelligence — Detaylı

### 10.1 Sekme Kategorileri

| Sekme | Açıklama |
|-------|----------|
| `data` | Veri / ShadowMemory |
| `gameplay` | Oyun mekaniği |
| `assets` | Varlıklar |
| `ui` | Arayüz |
| `ai` | Yapay zeka |
| `suragl` | SuraGL 3D |
| `physics` | Fizik |
| `audio` | Ses |
| `input` | Girdi |
| `security` | Güvenlik |

### 10.2 Hata Türleri

| Tür | Açıklama |
|-----|----------|
| `Kritik` | Kritik hata |
| `Yüksek` | Yüksek öncelikli hata |
| `Orta` | Orta öncelikli hata |
| `Düşük` | Düşük öncelikli hata |
| `Bilgilendirme` | Bilgilendirme |

---

## 11. Test Engine — Detaylı

### 11.1 Test Kategorileri

| Kategori | Testler |
|----------|---------|
| `core` | TestCommandsHub, TestGameplayEngine, TestSuraScriptRunner, vb. |
| `render2d` | TestANSIRenderer, TestAnimationAndPixelEditor, TestAssetEngine |
| `render3d` | TestSuraGLEngine, TestModelAndAnimationEngine, vb. |
| `ai` | TestEnemyEngine, vb. |
| `security` | TestSuraShield, vb. |
| `mobile` | TestMobileControls, vb. |
| `editor` | TestCodeEditor, TestPixelEditor, vb. |
| `audio` | TestAudioEngine, vb. |
| `healer` | TestBugEngine, vb. |
| `all` | Tüm testler |

---

## 12. World Builder — Detaylı

### 12.1 Tile Katalogu

| ID | Karakter | İsim | Renk | Katı | Kategori |
|----|----------|------|------|------|----------|
| 0 | ` ` | Boşluk | #0d1117 | Hayır | empty |
| 1 | `#` | Taş Duvar | #4c567a | Evet | wall |
| 2 | `.` | Taş Zemin | #25293d | Hayır | terrain |
| 3 | `,` | Çimen | #2d6a4f | Hayır | terrain |
| 4 | `~` | Su | #1d6fa5 | Evet | hazard |
| 5 | `=` | Köprü | #8b5a2b | Hayır | decor |
| 6 | `+` | Kilitli Kapı | #c8963e | Evet | decor |
| 7 | `/` | Açık Kapı | #7a5824 | Hayır | decor |
| 8 | `:` | Kum | #c2a878 | Hayır | terrain |
| 9 | `^` | Kaya | #6b705c | Evet | wall |
| 10 | `!` | Lav | #d62828 | Hayır | hazard |
| 11 | `T` | Ağaç | #1b4332 | Evet | wall |
| 12 | `B` | Tuğla Duvar | #9b2226 | Evet | wall |
| 13 | `I` | Buz | #72efdd | Hayır | terrain |
| 14 | `-` | Platform | #adb5bd | Evet | wall |

### 12.2 Prosedürel Üretim Algoritmaları

| Algoritma | Açıklama |
|-----------|----------|
| `BSP Dungeon` | Bölünebilen Alan Oluşturma mağarası |
| `Cellular Automata Cave` | Hücresel Otomat Mağarası |
| `Island Biome` | Adalı Biyom |
| `Platformer` | Platform oyunu haritası |
