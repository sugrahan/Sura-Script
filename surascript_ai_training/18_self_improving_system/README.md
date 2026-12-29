# Kendi Kendine Geliştirme Sistemi (Self-Improving System)

**Hedef:** Sura Script modelinin kendi çıktılarını değerlendirebildiği, hatalarını bulabildiği, kendi kendine eğitim verisi üretebildiği ve kendisinden daha iyi bir model oluşturabildiği bir sistem kurmak.

## Dizin Yapısı

| Dosya / Klasör | İçerik |
|----------------|--------|
| `01_self_improvement_mimari.md` | 7 adımlı iyileşme döngüsü mimarisi |
| `02_required_files.md` | Gerekli dosya listesi (repoda ve telefonunda) |
| `03_improvement_loop.jsonl` | 5 turlu örnek iyileşme döngüsü (JSONL) |
| `04_model_evaluation.md` | Model karşılaştırma ve geçiş kuralları |
| `05_recursive_training.jsonl` | Özyinelemeli eğitim örnekleri (JSONL) |
| `06_will_consciousness.md` | İrade ve bilinç (meta-biliş, keşif, durdurma kriterleri) |
| `07_model_comparison.md` | Model karşılaştırma ve geçiş rehberi |
| `08_self_training_pipeline.py` | Otomatik iyileşme boru hattı betiği |
| `README.md` | Bu dosya |

## Nasıl Çalışır?

### 7 Adımlı Döngü

```
ADIM 1: ÜRET    → Model, Sura Script kod örneği üretir
ADIM 2: DENETLE → Model kendi çıktısını hata kurallarıyla denetler (lint)
ADIM 3: PUANLA  → Model çıktının kalitesini puanlar (güven skoru)
ADIM 4: DÜZELT  → Yanlış olanı düzeltir, doğru olanı korur
ADIM 5: EKLE    → Doğru olanı eğitim veri kümesine ekler
ADIM 6: YENİDEN EĞİT → Modeli yeni veriyle fine-tune eder
ADIM 7: KARŞILAŞIR → Yeni modeli eski model ile karşılaştırır, daha iyise geçer
```

## Telefonla Entegrasyon

Telefondaki `/storage/emulated/0/Sura Script Aİ/` klasöründeki betikler:

| Betik | Rol |
|-------|-----|
| `sura_train.py` | Modeli yeniden eğitir |
| `sura_eval.py` | Modeli değerlendirir (val loss, perplexity) |
| `sura_lint.py` | Kodunda hata arar |
| `sura_generate.py` | Kod üretir, tamamlar, düzeltir |
| `sura_memory.py` | Öğrendiklerini kalıcı olarak saklar (`memory.json`) |
| `sura_corpus.py` | Yeni corpus derler |

## Örnek Kullanım

```bash
# Boru hattı çalıştır
python 18_self_improving_system/tools/self_improve_pipeline.py --tur 5 --hedef-perplexity 20

# Model karşılaştır
python /storage/emulated/0/Sura Script Aİ/sura_eval.py --compare best_model.npz best_model_v2.npz
```

## Örnek Sonuç (5 Tur)

| Tur | Val Loss | Perplexity | Yeni Komut | Not |
|-----|----------|------------|------------|-----|
| 1 | 4.00 | 54.51 | 15 | Temel komutlar |
| 2 | 3.85 | 46.98 | 8 | Hata düzeltme |
| 3 | 3.70 | 40.45 | 12 | Yeni komut keşfi |
| 4 | 3.55 | 34.90 | 20 | Akıl yürütme |
| 5 | 3.40 | 29.96 | 10 | Kendi alıştırma üretimi |

**Toplam iyileşme:** Perplexity %45, val loss %15 düştü.
