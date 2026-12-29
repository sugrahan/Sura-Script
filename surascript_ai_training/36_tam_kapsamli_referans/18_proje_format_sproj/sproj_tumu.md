# Proje Formatı (.sproj) — Tam Referans

**Modül:** `surascript/engine/file_registry.py`  
**Kategori:** 1 (DATA)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Sura Project (.sproj) dosya formatının tamamını öğrenmek.

---

## 1. Genel Yapı

`.sproj` dosyası, SuraScript projesinin tamamını tanımlayan JSON tabanlı bir yapılandırma dosyasıdır.

---

## 2. Ana Alanlar

| Alan | Tür | Zorunlu | Açıklama |
|------|-----|---------|----------|
| `project_name` | string | Evet | Proje adı |
| `project_type` | string | Evet | `2d`, `3d`, veya `hybrid` |
| `version` | string | Evet | Proje versiyonu (örn: `1.0.0`) |
| `author` | string | Hayır | Yazar adı |
| `assets` | list | Hayır | Varlık listesi |
| `scenes` | list | Hayır | Sahne listesi |
| `security` | dict | Hayır | Güvenlik ayarları |
| `created_at` | string | Hayır | Oluşturma tarihi |
| `modified_at` | string | Hayır | Son değişiklik tarihi |

---

## 3. Örnek .sproj Dosyası

```json
{
  "project_name": "MaceraOyunu",
  "project_type": "2d",
  "version": "1.0.0",
  "author": "Supra",
  "created_at": "2026-12-28T20:39:00Z",
  "modified_at": "2026-12-28T20:39:00Z",
  "assets": [
    {
      "id": "hero_sprite",
      "path": "assets/sprites/hero.png",
      "type": "sprite",
      "width": 32,
      "height": 32
    },
    {
      "id": "dungeon_map",
      "path": "assets/maps/dungeon.tmx",
      "type": "tilemap",
      "tile_width": 32,
      "tile_height": 32
    },
    {
      "id": "main_theme",
      "path": "assets/audio/main_theme.mp3",
      "type": "audio",
      "audio_type": "bgm"
    }
  ],
  "scenes": [
    {
      "id": "menu",
      "name": "Ana Menü",
      "type": "ui",
      "start_scene": true
    },
    {
      "id": "gameplay_01",
      "name": "Oyun Sahnesi 1",
      "type": "gameplay",
      "map": "dungeon_map",
      "start_position": [0, 0]
    }
  ],
  "security": {
    "passcode_protected": false,
    "encryption": "AES-256-GCM",
    "shadow_memory_enabled": true
  },
  "settings": {
    "target_fps": 60,
    "window_width": 1280,
    "window_height": 720,
    "vsync": true
  }
}
```

---

## 4. Güvenlik Ayarları

| Alan | Tür | Varsayılan | Açıklama |
|------|-----|-----------|----------|
| `passcode_protected` | boolean | false | Şifre korumalı mı? |
| `encryption` | string | "AES-256-GCM" | Şifreleme algoritması |
| `shadow_memory_enabled` | boolean | true | Güvenli bellek etkin mi? |

---

## 5. Ayarlar

| Alan | Tür | Varsayılan | Açıklama |
|------|-----|-----------|----------|
| `target_fps` | integer | 60 | Hedef kare hızı |
| `window_width` | integer | 1280 | Pencere genişliği |
| `window_height` | integer | 720 | Pencere yüksekliği |
| `vsync` | boolean | true | Eşzamanlamalı kare |

---

## 6. Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.project.create/<adi>/<tip>` | Proje oluştur | `.project.create/MaceraOyunu,2d` |
| `.project.save/<adi>` | Projeyi kaydet | `.project.save/MaceraOyunu` |
| `.project.load/<adi>` | Projeyi yükle | `.project.load/MaceraOyunu` |
| `.project.export/<adi>/<format>` | Projeyi dışa aktar | `.project.export/MaceraOyunu,apk` |
