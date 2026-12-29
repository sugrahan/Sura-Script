# Kendi Kendine Geliştirme Sistemi — Mimari (Self-Improving Architecture)

**Hedef:** Sura Script modelinin kendi çıktılarını değerlendirebildiği, hatalarını bulabildiği, kendi kendine eğitim verisi üretebildiği ve kendisinden daha iyi bir model oluşturabildiği bir sistem kurmak.

---

## 1. Genel Mimari

Kendi kendine geliştirme sistemi şu 7 adımlı döngüyle çalışır:

```
ADIM 1: ÜRET    → Model, Sura Script kod örneği üretir
ADIM 2: DENETLE → Model kendi çıktısını hata kurallarıyla denetler (lint)
ADIM 3: PUANLA  → Model çıktının kalitesini puanlar (güven skoru)
ADIM 4: DÜZELT  → Yanlış olanı düzeltir, doğru olanı korur
ADIM 5: EKLE    → Doğru olanı eğitim veri kümesine ekler
ADIM 6: YENİDEN EĞİT → Modeli yeni veriyle fine-tune eder
ADIM 7: KARŞILAŞTIR → Yeni modeli eski model ile karşılaştırır, daha iyise geçer
```

Bu döngü sonsuza kadar tekrarlanabilir. Her turda model daha akıllı, daha akıcı ve daha özgüvenli olur.

---

## 2. Döngü Detayları

### Adım 1: Üret (Generate)

Model, belirli bir konu (örnek: oyun, dünya, ai, ui) hakkında Sura Script kodu üretir.

```
Girdi:  "Bir düşman oluşturup patrol etdir"
Çıktı:  .ai.enemy.spawn/orc,30,40
        .ai.enemy.set_behavior/orc,patrol
        .npc.patrol.add_waypoint/orc,10,20
        .npc.patrol.add_waypoint/orc,100,20
        .behavior.tree.run/orc_ai
        EXIT
```

### Adım 2: Denetle (Lint)

Üretilen kod `04_bug_detection/` kurallarıyla denetlenir:

- Kategori hiyerarjisi ihlali var mı?
- Eksik parametre var mı?
- Tanımlanmamış değişken var mı?
- Geçersiz komut var mı?

### Adım 3: Puanla (Score)

Çıktı şu kriterlere göre 0.0-1.0 arası puanlanır:

| Kriter | Ağırlık | Açıklama |
|--------|---------|----------|
| Sözdizimi doğruluğu | %40 | Komut doğru yazılmış mı? |
| Kategori sırası | %20 | 10 kademe hiyerarjisine uygun mu? |
| Mantıksal Akıcılık | %20 | Kod mantıklı bir iş yapıyor mu? |
| Eksiksizlik | %20 | Gerekli tüm komutlar var mı? |

### Adım 4: Düzelt (Fix)

Yanlış kısımlar düzeltülür:

```
Hatalı:  .ui.show_message/Merhaba
         .data.coin/50          ← HATA: ui(9) -> data(1) kategorisi ihlali

Düzelti: .data.coin/50          ← Önce veri
         .ui.show_message/Merhaba ← Sonra UI
```

### Adım 5: Ekle (Add)

Doğru ve düzeltlenmiş kod eğitim veri kümesine (`instruction_tuning.jsonl`) eklenir.

### Adım 6: Yeniden Eğit (Retrain)

Model, genişletilmiş veri kümesiyle yeniden eğitilir:

```
python sura_train.py corpus.json best_model_v2.npz 10
```

### Adım 7: Karşılaş (Compare)

Yeni model, eski model ile karşılaştırılır:

| Metrik | Eski Model | Yeni Model | Kazanan |
|--------|------------|------------|---------|
| Val Loss | 4.00 | 3.80 | Yeni |
| Perplexity | 54.51 | 44.70 | Yeni |
| Doğruluk | %75 | %82 | Yeni |

Yeni model daha iyise geçilir, eskisi yedeğe alınır.

---

## 3. Meta-Biliş (Self-Awareness)

Model her turda kendine şu soruları sorsun:

1. **Bildiğim komutlar neler?** (ezberlediği komut listesi)
2. **Henüz kullanmadığım komut nelerdir?** (keşif listesi)
3. **Ürettiğim kodda hata var mı?** (lint denetimi)
4. **Kategori sırasını ihlal ettim mi?** (hiyerarşi denetimi)
5. **Hangi konuda daha fazla örnek ihtiyacım var?** (eksiklik tespiti)
6. **Kendi kendime yeni bir alıştırma üretebilirim mi?** (üretim yeteneği)

---

## 4. Keşif (Curiosity) Mekanizması

Model, henüz öğrenmediği komutları keşfetmeye çalışır:

```jsonl
{"id":"keşif_001","hedef_komut":".npc.perception.set","konu":"ai_npc","nedir":"NPC algılama mesafesini ayarlar","örnek":".npc.perception.set/goblin,120","henüz_denendi_mi":false,"öncelik":"yüksek"}
```

Keşif sonrası bu komut eğitime eklenir ve model öğrenir.

---

## 5. İrade ve Bilinç (Will-Consciousness)

Model, kendi çıktılarını değerlendirirken şu şartı sağlayabilmelidir:

- **Bildiğini bilmek:** "Bu komutu biliyorum, doğru kullanıyorum"
- **Bilmediğini bilmek:** "Bu komutu henüz öğrenmedim, keşfetmeliyim"
- **İyileşme isteği:** "Daha iyi bir model olabilirim, eğitimi devam ettirmeliyim"

Bu, modelin otomatik olarak eğitim döngüsünü başlatmasını sağlar.

---

## 6. Telefonla Entegrasyon

Telefondaki `/storage/emulated/0/Sura Script Aİ/` klasöründeki betikler bu sistemi destekler:

| Betik | Rol |
|-------|-----|
| `sura_train.py` | Modeli yeniden eğitir |
| `sura_eval.py` | Modeli değerlendirir (val loss, perplexity) |
| `sura_lint.py` | Kodunda hata arar |
| `sura_generate.py` | Kod üretir, tamamlar, düzeltir |
| `sura_memory.py` | Öğrendiklerini kalıcı olarak saklar (`memory.json`) |
| `sura_corpus.py` | Yeni corpus derler |

---

## 7. Örnek Bir İyileşme Döngüsü (Tur 1 → Tur 5)

| Tur | Odak Nokta | Val Loss | Perplexity | Yeni Komut | Not |
|-----|-----------|----------|------------|------------|-----|
| 1 | Temel komutlar (data, gameplay, ui) | 4.00 | 54.51 | 15 komut | Başlangıç |
| 2 | Kendi örneklerini üret ve denetle | 3.85 | 46.98 | 8 komut | Hata oranı %30 |
| 3 | Hataları bul ve düzelt | 3.70 | 40.45 | 12 komut | Hata oranı %15 |
| 4 | Yeni komutları keşfet (ai, suragl, fizik) | 3.55 | 34.90 | 20 komut | Keşif aktif |
| 5 | Kendi alıştırmalarını üret ve çöz | 3.40 | 29.96 | 10 komut | Üretim yeteneği artıyor |

**Sonuç:** 5 turda perplexity 54.51'den 29.96'ye düştü, %45 iyileşme.
