# SuraLogger ve Sura Intelligence — Tam Referans

**Modül:** `surascript/engine/sura_logger.py`, `surascript/engine/sura_intelligence.py`  
**Kategori:** 8 (AI & ENEMIES) ve 10 (Runtime & System)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Günlük kaydı ve AI kod zeka sistemini öğrenmek.

---

## 1. SuraLogger — Günlük Kaydı

### 1.1 Log Seviyeleri

| Seviye | Açıklama |
|--------|----------|
| `INFO` | Bilgi |
| `WARN` | Uyarı |
| `ERROR` | Hata |

### 1.2 Log Biçimi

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

### 1.3 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.log.info/<kategori>/<mesaj>` | Bilgi kaydı | `.log.info/GAMEPLAY,Can 100 yapıldı` |
| `.log.warn/<kategori>/<mesaj>` | Uyarı kaydı | `.log.warn/GAMEPLAY,Düşük can` |
| `.log.error/<kategori>/<mesaj>` | Hata kaydı | `.log.error/RENDERER,Kamera bulunamadı` |
| `.log.get_recent/<limit>` | Son kayıtları al | `.log.get_recent/50` |
| `.log.clear` | Kayıtları temizle | `.log.clear` |

---

## 2. Sura Intelligence — AI Kod Zekası

### 2.1 Genel Bakış

Sura Intelligence, SuraScript kodunu analiz eden, hata tespit eden ve düzeltme önerisi sunan yerel AI zeka sistemidir. Harici LLM kullanmaz, tüm işlemler deterministiktir.

### 2.2 Bileşenler

| Bileşen | Açıklama |
|---------|----------|
| `SuraCommandKnowledgeBase` | Komut bilgi tabanı |
| `SuraIntelligenceEngine` | Ana zeka motoru |

### 2.3 Sekme Kategorileri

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

### 2.4 Hata Türleri

| Tür | Açıklama |
|-----|----------|
| `Kritik` | Kritik hata |
| `Yüksek` | Yüksek öncelikli hata |
| `Orta` | Orta öncelikli hata |
| `Düşük` | Düşük öncelikli hata |
| `Bilgilendirme` | Bilgilendirme |

### 2.5 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.intelligence.analyze/<dosya>` | Kodu analiz et | `.intelligence.analyze/oyun.ss` |
| `.intelligence.explain/<kod>` | Kodu açıkla | `.intelligence.explain/.gameplay.set.hp/100` |
| `.intelligence.fix/<kod>` | Kodu düzelt | `.intelligence.fix/.gameply.set.hp/100` |
| `.intelligence.complete/<kod>` | Kodu tamamla | `.intelligence.complete/.gameplay.set.hp/` |
| `.intelligence.suggest/<konu>` | Öneri al | `.intelligence.suggest/dusman_ai` |

---

## 3. Tam Sura Intelligence Örnek

```
LABEL zeka_ornek

# 1. Kodu analiz et
.intelligence.analyze/assets/scripts/oyun_sistemi.ss

# 2. Belirli bir komutu açıkla
.intelligence.explain/.ai.npc.spawn/goblin,10,20

# 3. Hatalı kodu düzelt
.intelligence.fix/.gameply.set.hp/100

# 4. Eksik komutu tamamla
.intelligence.complete/.suragl.init

# 5. Konu için öneri al
.intelligence.suggest/dusman_patrol

EXIT
```
