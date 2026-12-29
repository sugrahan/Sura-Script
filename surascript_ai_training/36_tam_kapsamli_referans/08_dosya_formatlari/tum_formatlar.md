# Dosya Formatları — Tam Referans

**Modül:** `surascript/engine/file_registry.py`, `surascript/security_shield/file_guard.py`  
**Kategori:** 1 (DATA / Güvenlik)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Tüm SuraScript dosya formatlarını ve yapılarını öğrenmek.

---

## 1. Geliştirme Formatları

### 1.1 `.ss` — SuraScript Kaynak

SuraScript kaynak kodu dosyası. Metin tabanlıdır.

**Örnek İçerik:**
```
LABEL başlat
VAR $can = 100
.gameplay.set.hp/$can
.ui.show_message/Merhaba!
EXIT
```

### 1.2 `.sart` — Sura Artificial Runtime Tree

Davranış ağacı dosyası. JSON tabanlıdır.

**Örnek İçerik:**
```json
{
  "magic": "SURA-SART-RUNTIME-v1",
  "name": "DusmanAI",
  "tree_id": "sart_abc123",
  "visual_tree": {
    "nodes": [...],
    "viewport": {"zoom": 1.0, "pan": [80.0, 60.0]}
  },
  "npc_behaviors": [...],
  "map_interactions": {...},
  "conditions_and_events": {...},
  "animation_movement": {...},
  "variables_and_params": {...},
  "compatibility": {...},
  "version_info": {...}
}
```

### 1.3 `.sproj` — Sura Project

Proje yapılandırması dosyası. JSON tabanlıdır.

**Örnek İçerik:**
```json
{
  "project_name": "MaceraOyunu",
  "project_type": "2d",
  "version": "1.0.0",
  "author": "Supra",
  "assets": [...],
  "scenes": [...],
  "security": {...}
}
```

---

## 2. Debugging & Analiz Formatları

### 2.1 `.sreplay` — Sura Replay

Oyun oturumu tekrar oynatma dosyası. İkili (binary) format.

### 2.2 `.sprof` — Sura Profiler

Performans kayıt dosyası. İkili format.

### 2.3 `.strace` — Sura Trace

Kod ve sistem izleme dosyası. Metin tabanlı.

### 2.4 `.sdiag` — Sura Diagnostics

Hata teşhisi dosyası. Metin tabanlı.

### 2.5 `.sbench` — Sura Benchmark

Performans karşılaştırma dosyası. Metin tabanlı.

### 2.6 `.sassert` — Sura Assertions

Otomatik doğrulama kuralları dosyası. Metin tabanlı.

### 2.7 `.ssnap` — Sura Snapshot

Durum anlık görüntü dosyası. İkili format.

---

## 3. Format Özellikleri Karşılaştırması

| Uzantı | İsim | Taban | Şifreli | Sıkıştırılmış | Chunked |
|--------|------|-------|---------|---------------|---------|
| `.ss` | Kaynak | Metin | Hayır | Hayır | Hayır |
| `.sart` | Davranış Ağacı | JSON | Hayır | Hayır | Hayır |
| `.sproj` | Proje | JSON | Hayır | Hayır | Hayır |
| `.sreplay` | Tekrar Oynatma | İkili | Evet | Evet | Evet |
| `.sprof` | Profiler | İkili | Evet | Evet | Evet |
| `.strace` | İzleme | Metin | Hayır | Hayır | Hayır |
| `.sdiag` | Tanılama | Metin | Hayır | Hayır | Hayır |
| `.sbench` | Karşılaştırma | Metin | Hayır | Hayır | Hayır |
| `.sassert` | Doğrulama | Metin | Hayır | Hayır | Hayır |
| `.ssnap` | Anlık Görüntü | İkili | Evet | Evet | Evet |

---

## 4. SURABIN1 — İkili Konteyner Formatı

Büyük dosyalar (replay, snapshot, profiler) için kullanılan ikili konteyner formatı.

### Özellikler

| Özellik | Değer |
|---------|-------|
| Magic | `SURABIN1` |
| Format Version | 1 |
| FLAG_COMPRESSED | 0x0001 |
| FLAG_CHUNKED | 0x0002 |
| FLAG_CHECKSUM | 0x0004 |
| Default Chunk Size | 1 MiB |

---

## 5. SURAEXCL1 — Özel İkili Format

Özel (exclusive) dosyalar için kullanılan şifreli ikili format.

### Özellikler

| Özellik | Değer |
|---------|-------|
| Magic | `SURAEXCL1:` |
| Cipher | PBKDF2 + HMAC-SHA256 (Legacy) |

---

## 6. SURAVAULT1 — Güvenli Şifreli Format

Güvenlik kilidi ile kullanılan şifreli format.

### Özellikler

| Özellik | Değer |
|---------|-------|
| Magic | `SURAVAULT` |
| Format Version | 1 |
| Cipher | AES-256-GCM |
| KDF | Argon2id |

---

## 7. Dosya Kontrol Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.file.inspect/<yol>` | Dosya kapsayıcısını incele | `.file.inspect/kayit.ssnap` |
| `.file.validate/<yol>` | Dosya şemasini doğrula | `.file.validate/proje.sproj` |
| `.file.convert/<kaynak>/<hedef>` | Dosya formatını dönüştür | `.file.convert/eski.ss,yeni.sart` |
| `.file.encrypt/<dosya>/<anahtar>` | Dosyayı şifrele | `.file.encrypt/gizli.ss,anahtar123` |
| `.file.decrypt/<dosya>/<anahtar>` | Dosyayı şifresini çöz | `.file.decrypt/gizli.ss.enc,anahtar123` |
