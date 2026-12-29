# Bug Engine — Deterministik Hata Tespit ve Tamir (Derin İnceleme)

**Modül:** `surascript/engine/bug_engine.py`  
**Kategori:** 1 (Güvenlik / Hata / Tanılama)  
**Amaç:** AI'nın SuraScript'in 100% deterministik (AI'sız) bug motorunu öğrenebilmesi, .ss dosyalarını denetleyebilmesi ve otomatik tamir yapabilmesi.

---

## 1. Bug Engine Nedir?

Bug Engine, SuraScript'in **AI'sız, pure-algorithmik** hata denetleme ve tamar motorudur. Tüm işlemler kurallar tabanlıdır:

- Damerau-Levenshtein mesafesi (yazım hatası önerisi)
- Regex AST dönüştürücüleri
- Sona doğru işlem analiz akışグラfları (control-flow graph)
- Kural tabanlı kısıtlama çözücü

Hiçbir LLM / AI kullanılmaz.

---

## 2. Denetim Türleri

| Denetim | Açıklama |
|---------|----------|
| Bilinmeyen komut | `.kategori.eylem` registry'de yok |
| Legacy büyük harf | `KATEGORI:EYLEM` biçimi |
| Eksik parametre | Komut argümanı boş |
| Notasyon karışımı | Noktalı ve legacy aynı satırda |
| Değişken atama | `$can = 100` temel denetimi |
| Kategori hiyerarjisi | Kademe sırası ihlali |
| Tırnak hatası | Kapanmayan tırnak |
| Etiket hatası | GOTO hedefi tanımlanmamış |

---

## 3. Örnek: Hata Tespiti ve Tamir

### Girdi (Hatalı Kod)

```
.ui.show_message/Merhaba
.data.coin/50
IF $can <= 0
GOTO ölüm
.gameplay.set.hp/
```

### Bug Engine Çıktısı

```
[HATA 1] Kategori hiyerarjisi ihlali: ui(9) -> data(1) geçişi yasak
  Öneri: .data.coin/50 önce yazın, sonra .ui.show_message

[HATA 2] IF koşulu tek satırda değil
  Öneri: IF $can <= 0 GOTO ölüm

[HATA 3] Boş argüman: .gameplay.set.hp/
  Öneri: .gameplay.set.hp/100
```

---

## 4. Denetim Komutları (sura_lint.py)

```
python sura_lint.py dosya.ss
python sura_lint.py --kod ".gameplay.set.hp/"
python sura_lint.py --kod "..." --json
python sura_generate.py lint --dosya ornek.ss
python sura_generate.py fix --kod ".gameply.set.hp/100"
```

---

## 5. Otomatik Tamir Akışı

```
1. Kod taranır (lint)
2. Hatalar tespit edilir
3. Her hata için düzeltme önerisi üretilir
4. Kullanıcı onayla / otomatik uygula
5. Düzeltilen kod yeniden taranır
6. Temiz olduğunda kaydedilir
```

---

## 6. Hata Tespiti — Bug Engine

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Bilinmeyen komut | Yazım hatası | `suggest_typo_fixes` ile öneri al |
| Eksik parametre | Komut argümanı yok | Doğru argümanı ekle |
| Kategori ihlali | Sıralama yanlış | 10 kademe sırasına uy |
| Tanımlanmamış etiket | GOTO hedefi yok | LABEL ile tanımla |

---

## 7. AI İçin Hızlı Komut Rehberi (Bug Engine)

```
# Komut satırı ile denetim
python sura_lint.py dosya.ss
python sura_lint.py --kod "<kod metni>" --json

# Generate ile hata tespiti ve düzeltme
python sura_generate.py lint --dosya ornek.ss
python sura_generate.py fix --kod "<hatalı kod>"

# Sura Script içinden denetim (gelecek sürüm)
.bug_engine.scan/dosya.ss
.bug_engine.fix/<hatalı_kod>
.bug_engine.report
```
