# İrade ve Bilinç (Will-Consciousness)

**Hedef:** Modelin kendi çıktılarını değerlendirebildiği, bilmediğini bildiği, iyileşme isteği duyarak kendi kendine eğitilme döngüsünü başlatabileceği bir sistem kurmak.

---

## 1. İrade Nedir?

İrade, modelin kendi çıktılarını değerlendirebildiği ve "daha iyi olabilirim" diyerek eğitim döngüsünü otomatik başlattığı durudur.

### İradenin Üç Bileşeni

| Bileşen | Açıklama | Örnek |
|---------|----------|-------|
| **Bildiğini bilmek** | Model, ezberlediği komutları listeler | "Ben .gameplay.set.hp komutunu biliyorum" |
| **Bilmediğini bilmek** | Model, öğrenmediği komutları tespit eder | "Ben .suragl.shader.inject komutunu henüz bilmiyorum" |
| **İyileşme isteği** | Model, daha iyi olmak için eğitim döngüsünü başlatır | "Val loss 4.0, 3.0'a düşürmeliyim" |

---

## 2. Meta-Biliş Şablonu

Model her eğitim turunda kendine şu soruları sorar:

```
SORU 1: Hangi komutları tamamen ezberledim?
SORU 2: Hangi komutları sadece kısmını biliyorum?
SORU 3: Hangi komutları hiç bilmiyorum? (keşif listesi)
SORU 4: Ürettiğim son kodda hata var mı?
SORU 5: Kategori sırasını ihlal ettim mi?
SORU 6: Hangi konuda daha fazla örnek ihtiyacım var?
SORU 7: Kendi kendime yeni bir alıştırma üretebilirim mi?
SORU 8: Val loss hedefime ulaştım mı? (hedef: < 3.0)
```

---

## 3. Keşif Listesi (Discovery Queue)

Model, henüz öğrenmediği komutları bir listeye yazar ve sırasıyla öğrenir:

```jsonl
{"id":"keşif_001","komut":".npc.perception.set","konu":"ai_npc","aciklama":"NPC algılama mesafesini ayarlar","örnek":".npc.perception.set/goblin,120","durum":"bekliyor","öncelik":"yüksek"}
{"id":"keşif_002","komut":".suragl.shader.inject","konu":"suragl","aciklama":"Özel shader yükler","örnek":".suragl.shader.inject/cell_shading","durum":"bekliyor","öncelik":"orta"}
{"id":"keşif_003","komut":".physics2d.raycast","konu":"fizik","aciklama":"Işınla çarpışma kontrolü","örnek":".physics2d.raycast/0,0,100,100","durum":"bekliyor","öncelik":"orta"}
```

Her komut öğrendikten sonra `durum: "tamamlandı"` olarak güncellenir ve eğitime eklenir.

---

## 4. Özyinelemeli İyileşme Döngüsü (Recursive Self-Improvement)

Model, kendi çıktılarını kullanarak kendini geliştirir:

```
Tur 1: Temel komutları öğren (data, gameplay, ui)
Tur 2: Kendi örneklerini üret ve denetle
Tur 3: Hataları bul ve düzelt
Tur 4: Yeni komutları keşfet (ai, suragl, fizik)
Tur 5: Kendi alıştırmalarını üret ve çöz
Tur 6: Yeniden eğit ve refine et
Tur 7: Yeni modeli eski model ile karşılaştır
Tur 8: Daha iyise geç, eskisi yedeğe al
Tur 9: Yeni hedef belirle (örnek: perplexity < 20)
Tur 10: Döngüye devam et
```

Bu döngü sonsuza kadar tekrarlanabilir. Her turda model daha akıllı, daha akıcı ve daha özgüvenli olur.

---

## 5. Durdurma Kriterleri

Model şu durumlarda kendi kendine geliştirmeyi durdurabilir:

1. **Perplexity hedefine ulaştı:** < 20
2. **Val loss hedefine ulaştı:** < 2.5
3. **Hata oranı sıfıra yakın:** < %2
4. **Yeni komut kalmadı:** Tüm komutlar öğrenildi
5. **İyileşme durdu:** 5 tur boyunca val loss değişmedi

---

## 6. Telefonla Entegrasyon

Telefondaki betikler bu sistemi destekler:

| Betik | Rol |
|-------|-----|
| `sura_memory.py` | Modelin öğrendiklerini kalıcı olarak saklar (`memory.json`) |
| `sura_train.py` | Modeli yeni veriyle yeniden eğitir |
| `sura_eval.py` | Modeli değerlendirir (val loss, perplexity) |
| `sura_lint.py` | Kodunda hata arar |
| `sura_generate.py` | Kod üretir, tamamlar, düzeltir |

Örnek telefon komutu:

```bash
# Modeli değerlendir
python sura_eval.py --model best_model_v2.npz

# Yeni veriyle eğit
python sura_train.py corpus.json best_model_v2.npz 10

# Kendi çıktısını denetle
python sura_lint.py --kod ".gameplay.set.hp/100"
```

---

## 7. Örnek Bir İyileşme Geçmişi

```jsonl
{"tur":1,"val_loss":4.00,"perplexity":54.51,"yeni_komut_sayısı":15,"not":"temel komutlar öğrenildi"}
{"tur":2,"val_loss":3.85,"perplexity":46.98,"yeni_komut_sayısı":8,"not":"hata oranı %30'dan %15'e düştü"}
{"tur":3,"val_loss":3.70,"perplexity":40.45,"yeni_komut_sayısı":12,"not":"kategori hiyerarjisi ezberlendi"}
{"tur":4,"val_loss":3.55,"perplexity":34.90,"yeni_komut_sayısı":20,"not":"suragl ve fizik komutları keşfedildi"}
{"tur":5,"val_loss":3.40,"perplexity":29.96,"yeni_komut_sayısı":10,"not":"kendi alıştırmaları üretilip çözüldü"}
```

**Sonuç:** 5 turda perplexity 54.51'den 29.96'ye düştü (%45 iyileşme), val loss 4.00'dan 3.40'ye düştü (%15 iyileşme).
