# Telefonla Entegrasyon — Mevcut Sura Script AI Ortamı ve Yeni Veri Kümesi

**Hedef:** Telefondaki mevcut Sura Script AI ortamını (`/storage/emulated/0/Sura Script Aİ/`) repodaki yeni veri kümesiyle birleştirmek.

---

## 1. Telefondaki Mevcut AI Varlıkları

| Dosya / Klasör | Boyut / Adet | Açıklama |
|----------------|--------------|----------|
| `best_model.npz` | ~4.7 MB | Karakter seviyesi dil modeli (v1) |
| `best_model.npz.meta.json` | ~30 KB | Model meta verisi (stoi, itos, vocab, embed, hidden, context) |
| `best_model_v2.npz` | ~4.4 MB | Gelişmiş model (v2) |
| `best_model_v2.npz.meta.json` | ~51 KB | v2 meta verisi (vocab 1523, büyük sözlük) |
| `corpus.json` | ~12 MB | Birleştirilmiş eğitim korusu |
| `corpus_chunk_000…058.json` | 58 parça, ~53 MB/parça | Parçalı eğitim korusu (~3 GB toplam) |
| `memory.json` | Küçük | Kalıcı hafıza (facts, users, documents, links, history) |
| `requirements.txt` | Küçük | `numpy>=1.24.0` |
| `Script` | Küçük | Script dosyası |

### Betikler

| Betik | İşlev |
|-------|-------|
| `sura_corpus.py` | Korusu derleyici (kaynaklardan corpus.json üretir) |
| `sura_corpus_chunks.py` | Parçalı korusu derleyici |
| `sura_train.py` | Model eğitimi (numpy, mini-batch SGD) |
| `sura_train_v2.py` | v2 model eğitimi |
| `sura_model.py` | SuraLM dil modeli (numpy tabanlı) |
| `sura_model_v2.py` | v2 model |
| `sura_generate.py` | Kod üretme, tamamlama, açıklama, lint, fix |
| `sura_lint.py` | .ss hata tespiti |
| `sura_memory.py` | Kalıcı hafıza (SuraMemory) |
| `sura_eval.py` | Model değerlendirme |
| `sura_projects.py` | Proje yönetimi |

### Eğitim Günlükleri

`train_chunk_001.log` … `train_chunk_010.log` — Eğitim süreci kayıtları.

---

## 2. Yeni Veri Kümesi ile Entegrasyon

Repodaki `surascript_ai_training/` dizini, telefon ortamına şu şekilde entegre edilir:

### Adım 1: Korusu Derlemek

`tools/corpus_builder.py` betiği, repodaki Sura Script kaynak kodundan yeni bir `corpus.json` üretir. Telefon dizinleri de eklenebilir:

```python
CORPUS_DIRS = [
    "surascript",              # repodaki motor
    "config",                  # ayarlar
    "tests",                   # test örnekleri
    "examples",                # örnekler
    "scripts",                 # betikler
    "docs",                    # belgeler
    "/storage/emulated/0/Sura Script Aİ",  # telefon AI ortamı (opsiyonel)
]
```

Çalıştırma:
```bash
python3 surascript_ai_training/tools/corpus_builder.py
```

### Adım 2: Modeli Eğitmek

Üretilen `corpus.json` ile model eğitilir:

```bash
python3 surascript_ai_training/tools/sura_train_simple.py \
    surascript_ai_training/08_finetune_format/corpus.json \
    best_model.npz 10
```

### Adım 3: Telefona Aktarmak

Üretilen `best_model.npz` ve `best_model.npz.meta.json` dosyaları, telefondaki `/storage/emulated/0/Sura Script Aİ/` klasörüne kopyalanır. Mevcut `sura_generate.py` ile kod üretimi yapılır.

---

## 3. Fine-Tune Formatı

`08_finetune_format/` klasöründe iki JSONL dosyası vardır:

| Dosya | İçerik | Kayıt Sayısı |
|-------|--------|--------------|
| `instruction_tuning.jsonl` | Talimat → Yanıt çiftleri | 46 |
| `code_completion.jsonl` | Kod başlığı → Tamamlama çiftleri | 26 |

Bu dosyalar her LLM fine-tuning işlemine beslenebilir.

---

## 4. AI'nin Kendi Kendine Eğitilmesi (Özdürüm)

`07_self_training/` klasöründeki formatla:
1. Model yeni Sura Script kodu üretir
2. `04_bug_detection/` kurallarıyla kendi çıktısını denetler
3. Doğru olanı veri kümesine ekler, yanlış olanı düzeltir
4. `sura_train.py` ile yeniden eğitilir

Bu döngü sonsuza kadar tekrarlanabilir.

---

## 5. Önemli Uyarılar

- **Mevcut npz ve corpus dosyaları silinmez veya değiştirilmez.**
- Yeni corpus, mevcut corpus'un yanına eklenir.
- Model meta verisi (stoi/itos) tutarlı tutulmalıdır; aksi takdirde eski model yeni veriyle uyumsuz olur.
- Telefon depolaması sınırlı olduğundan, corpus_chunk dosyaları dikkatli yönetilmelidir.
