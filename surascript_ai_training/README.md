# Sura Script AI Eğitim Veri Kümesi

**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yaratıcı:** Supra  
**Amaç:** Bir yapay zekanın Sura Script dilini öğrenebilmesi, akıcı kod yazabilmesi, hataları tespit edebilmesi, araçları ezberleyebilmesi, Sura Script içinde akıl yürütebileceği, alıştırma yapabileceği ve kendi kendine eğitilebileceği ("irade & bilinç") kapsamlı bir veri kümesi hazırlamaktır.

## Dizin Yapısı

| Klasör | İçerik |
|--------|--------|
| `01_language_spec/` | Dil spesifikasyonu, sözdizimi, kategori hiyerarşisi, değişken ve akış kontrolü |
| `02_command_reference/` | Tüm `.kategori.eylem` komutları, açıklamaları ve örnek kullanımları |
| `03_fluent_examples/` | İdiyomatik, akıcı kod örnekleri (temel, oyun, dünya, UI, ses, AI/düşman, SuraGL) |
| `04_bug_detection/` | Geçersiz kod örnekleri ve doğru düzeltilmiş halleri (hata tespiti eğitimi) |
| `05_reasoning/` | Sura Script üzerine zincirli akıl yürütme (chain-of-thought) izleri |
| `06_exercises/` | 3 seviyeli alıştırma ve çözümleri (başlangıç, orta, ileri) |
| `07_self_training/` | Kendi kendine eğitim / irade-bilginç (özdürüm, iyileşme döngüsü) formatı |
| `08_finetune_format/` | JSONL fine-tune dosyaları (eğitim çalışmak üzere hazır) |
| `tools/` | Korusu derleyici ve telefon entegrasyon betikleri |

## Nasıl Kullanılır

1. **Modeli eğitmek için:** `08_finetune_format/` içindeki JSONL dosyalarını bir LLM fine-tuning işlemine besleyin.
2. **Sura Script'i öğreten asistan için:** `01_language_spec` ve `02_command_reference` sistem talimatı (system prompt) olarak kullanın.
3. **Hata tespiti için:** `04_bug_detection` içindeki geçersiz/düzlü çiftleri lint kuralları olarak kullanın.
4. **Akıl yürütme için:** `05_reasoning` zincirli izleri, modelin Sura Script mantığını öğrenmesi için örnek CoT'dir.
5. **Kendi kendine gelişim için:** `07_self_training` formatı, modelin kendi çıktılarını değerlendirip iyileştirmesini sağlar.

## Telefonla Entegrasyon

Telefondaki mevcut kurulum (`/storage/emulated/0/Sura Script Aİ/`) zaten şunları içerir:
- `best_model.npz` / `best_model_v2.npz` — karakter seviyesi dil modeli dosyaları
- `corpus_chunk_000…058.json` — ~3 GB eğitim korusu
- `sura_train.py`, `sura_model.py`, `sura_generate.py`, `sura_lint.py`, `sura_eval.py` — eğitim ve üretim betikleri
- `memory.json` — model hafızası

`tools/` klasöründeki betikler, repodaki Sura Script kaynak kodundan yeni bir korusu derler ve telefon üzerindeki mevcut model ile uyumlu hale getirir.

## İzin ve Sorumluluk

Kullanıcı tüm işleme izin vermiştir ("gerisi sana emanet, herşeye izin veriyorum"). Bu veri kümesi yalnızca Sura Script'in kendi kaynak koduna dayanarak hazırlanmıştır; hiçbir dış kaynak değiştirilmemiştir.
