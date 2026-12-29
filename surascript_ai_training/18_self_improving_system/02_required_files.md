# Kendi Kendine Geliştirme İçin Gerekli Dosyalar

**Hedef:** Modelin kendisinden daha iyi bir model yapabilmesi için repoda ve telefonunda olması gereken tüm dosyaların listesi.

---

## 1. Repoda Olması Gereken Dosyalar (`surascript_ai_training/`)

Bu dosyalar zaten repoda mevcut, modelin eğitimi için kullanılır:

| Dosya | Yol | Amacı |
|-------|-----|-------|
| Dil spesifikasyonu | `01_language_spec/dil_spesifikasyonu.md` | Sura Script sözdizimi ve kategori hiyerarjisi |
| Komut referansı | `02_command_reference/komut_referansi.md` | ~300 komutun açıklaması ve örnekleri |
| Akıcı örnekler | `03_fluent_examples/` | 8 alanda örnek .ss dosyaları |
| Hata tespiti | `04_bug_detection/hata_ornekleri.jsonl` | Geçersiz/düzlü kod çiftleri |
| Akıl yürütme | `05_reasoning/akil_yurutme_izleri.jsonl` | Zincirli (CoT) örnekler |
| Alıştırmalar | `06_exercises/` | 3 seviyeli alıştırmalar + çözümler |
| Özdürüm formatı | `07_self_training/` | Kendi kendine eğitim formatı ve örnekleri |
| Fine-tune format | `08_finetune_format/` | JSONL eğitim dosyaları |
| Derin motor inceleme | `09_deep_engine/` | Tüm alt sistemlerin detaylı rehberi |
| SuraGL APK | `10_suragl_apk/` | APK çıkarma rehberi |
| Holobench | `11_holobench/` | Kıyaslama mantığı |
| Gelişmiş desenler | `12_advanced_patterns/` | ARG/Breakwall, güvenlik, SART/NPC3D |
| Telefon entegrasyon | `13_integration_examples/` | Telefon ile nasıl entegre edilir |
| Telefon AI varlıkları | `14_phone_ai_assets/` | Telefon dosyalarının rehberi |
| SuraGL büyük veri | `15_suragl_buyuk_veri_seti/` | 15 kategori, 22 dosya, 52 JSONL |
| Motor derin eğitim | `16_class_engine_deep_training/` | Tüm alt sistemler (bu dosya) |
| Loss düşürme | `17_loss_reduction_exercises/` | Val loss, perplexity, train loss alıştırmaları |
| Kendi kendine geliştirme | `18_self_improving_system/` | Bu sistem (self-improvement) |
| Araçlar | `tools/corpus_builder.py` | Korusu derleyici |
| Araçlar | `tools/sura_train_simple.py` | Basit eğitici |

---

## 2. Telefonda Olması Gereken Dosyalar (`/storage/emulated/0/Sura Script Aİ/`)

Telefon zaten şu dosyalara sahip, bunlar silinmemeli:

| Dosya | Boyut | Amacı |
|-------|-------|-------|
| `best_model.npz` | ~4.7 MB | Eğitilmiş dil modeli (v1) |
| `best_model.npz.meta.json` | ~30 KB | Model meta verisi (stoi, itos, vocab, embed, hidden, context) |
| `best_model_v2.npz` | ~4.4 MB | Gelişmiş model (v2) |
| `best_model_v2.npz.meta.json` | ~51 KB | v2 meta verisi (vocab ~1523, büyük sözlük) |
| `corpus.json` | ~12 MB | Birleştirilmiş eğitim korusu |
| `corpus_chunk_000…058.json` | 58 parça, ~53 MB/parça | Parçalı eğitim korusu (~3 GB toplam) |
| `memory.json` | Küçük | Kalıcı hafıza (facts, users, documents, links, history) |
| `requirements.txt` | Küçük | `numpy>=1.24.0` |
| `Script` | Küçük | Script dosyası |

### Betikler

| Betik | İşlev | Self-Improvement Rolü |
|-------|-------|----------------------|
| `sura_corpus.py` | Korusu derleyici | Yeni kaynaklardan corpus.json üretir |
| `sura_corpus_chunks.py` | Parçalı korusu derleyici | Büyük corpus'u parçalara böler |
| `sura_train.py` | Model eğitimi (numpy, SGD) | Yeni veriyle modeli yeniden eğitir |
| `sura_train_v2.py` | v2 model eğitimi | Daha büyük sözlükle eğitir |
| `sura_model.py` | SuraLM dil modeli | Model sınıfı (numpy tabanlı) |
| `sura_model_v2.py` | v2 model sınıfı | Daha büyük model sınıfı |
| `sura_generate.py` | Kod üretme, tamamlama, açıklama, lint, fix | Yeni kod üretir, hata düzeltir |
| `sura_lint.py` | .ss hata tespiti | Kendi çıktısını denetler |
| `sura_memory.py` | Kalıcı hafıza (SuraMemory) | Öğrendiklerini saklar, hatırlar |
| `sura_eval.py` | Model değerlendirme | Val loss, perplexity hesaplar |
| `sura_projects.py` | Proje yönetimi | Eğitim projelerini yönetir |

### Eğitim Günlükleri

| Dosya | Amacı |
|-------|-------|
| `train_chunk_001.log` … `train_chunk_010.log` | Eğitim süreci kayıtları, loss değerleri |

---

## 3. Self-Improvement İçin Oluşturulacak Yeni Dosyalar

Modelin kendi kendine geliştirmesi için repoda şu dosyaların da bulunması önerilir:

| Dosya | Yol | Amacı |
|-------|-----|-------|
| İyileşme döngüsü betiği | `18_self_improving_system/tools/self_improve_pipeline.py` | Otomatik iyileşme döngüsünü çalıştırır |
| Model karşılaştırma | `18_self_improving_system/model_comparator.py` | Eski ve yeni modeli karşılaştırır |
| Güven skoru | `18_self_improving_system/scorer.py` | Çıktı puanlama sistemi |
| Keşif listesi | `18_self_improving_system/discovery_queue.json` | Henüz öğrenilmeyen komut listesi |
| İyileşme geçmişi | `18_self_improving_system/improvement_history.jsonl` | Her turdaki iyileşme kaydı |

---

## 4. Minimum Kurulum (MVP)

Modelin kendi kendine eğitilmesi için minimum şu dosyalar yeterlidir:

1. **Eğitim verisi:** `instruction_tuning.jsonl` (en az 20 örnek)
2. **Hata denetleyici:** `sura_lint.py` (telefonda mevcut)
3. **Eğitici:** `sura_train.py` (telefonda mevcut)
4. **Üretici:** `sura_generate.py` (telefonda mevcut)
5. **Hafıza:** `memory.json` (telefonda mevcut)
6. **Model:** `best_model.npz` (telefonda mevcut)

Bu dosyalarla model şu döngüyü başlatabilir:

```
üret → denetle → düzelt → ekle → yeniden eğit → karşılaştır → geç
```
