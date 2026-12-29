# Dosya Kayıtları (File Registry) — Tam Referans

**Modül:** `surascript/engine/file_registry.py`  
**Kategori:** 1 (DATA / Güvenlik)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Dosya kayıt sistemi ve SURABIN1 ikili konteynerinin tamamını öğrenmek.

---

## 1. Genel Bakış

File Registry, SuraScript'in 8 temel dosya formatını yöneten merkezi kayıt sistemidir. Büyük dosyalar için SURABIN1 ikili konteynerini kullanır.

---

## 2. Format Spesifikasyonu

Her format şu alanları içerir:

| Alan | Açıklama |
|------|----------|
| `extension` | Dosya uzantısı (örn: `.ss`) |
| `official_name` | Resmi isim |
| `category` | Kategori (DEVELOPMENT / DEBUGGING & ANALYSIS) |
| `studio_name` | Stüdyo ismi |
| `role_tr` | Türkçe rol açıklaması |

---

## 3. SURABIN1 İkili Konteyner

Büyük dosyalar (replay, snapshot, profiler) için kullanılan ikili konteyner.

### Bayt Düzeni

```
[0-7]:   Magic (SURABIN1) - 8 bayt
[8-11]:  Format Version (uint32) - 4 bayt
[12-15]: Flags (uint32) - 4 bayt
[16-19]: Chunk Size (uint32) - 4 bayt
[20-...]: Chunk verileri
```

### Flag Değerleri

| Flag | Değer | Açıklama |
|------|-------|----------|
| `FLAG_COMPRESSED` | 0x0001 | Sıkıştırılmış |
| `FLAG_CHUNKED` | 0x0002 | Parçalara bölünmüş |
| `FLAG_CHECKSUM` | 0x0004 | Kontrol toplamı var |

### Chunk Boyutu

| Değer | Açıklama |
|-------|----------|
| `DEFAULT_CHUNK_SIZE` | 1 MiB (1024 × 1024 bayt) |
| `MAX_CHUNK_SIZE` | 16 MiB |

---

## 4. Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.file.registry.list` | Tüm formatları listele | `.file.registry.list` |
| `.file.registry.info/<uzanti>` | Format bilgisi | `.file.registry.info/.sreplay` |
| `.file.registry.validate/<yol>` | Dosya doğrula | `.file.registry.validate/kayit.sreplay` |
| `.file.bin1.create/<hedef>/<kaynak>` | SURABIN1 oluştur | `.file.bin1.create/cikti.sreplay,kaynak.ss` |
| `.file.bin1.extract/<kaynak>/<hedef>` | SURABIN1 çıkart | `.file.bin1.extract/kayit.sreplay,cikti.ss` |

---

## 5. Dosya İntegrite Kontrolü

| Kontrol | Açıklama |
|---------|----------|
| Magic kontrolü | Dosya magic'ı doğru mu? |
| Versiyon kontrolü | Format versiyonu uygun mu? |
| Flag kontrolü | Flags geçerli mi? |
| Checksum kontrolü | Kontrol toplamı eşleşiyor mu? |
| Chunk kontrolü | Tüm chunk'lar mevcut mu? |
