# Telefon AI Varlıkları Rehberi — `/storage/emulated/0/Sura Script Aİ/`

**Yazar:** Supra  
**Amaç:** Telefondaki mevcut Sura Script AI ortamındaki her dosyanın ne işe yaradığını, yeni veri kümesiyle nasıl entegre edileceğini ve nasıl kullanılacağını açıklamak.

---

## 1. Model Dosyaları (`.npz`)

| Dosya | İşlev |
|-------|-------|
| `best_model.npz` | Karakter seviyesi dil modeli (v1). `sura_train.py` tarafından eğitilir, `sura_generate.py` tarafından kullanılır. |
| `best_model.npz.meta.json` | v1 model meta verisi: stoi, itos, vocab_size, embed_dim, hidden_dim, context_size. |
| `best_model_v2.npz` | Gelişmiş dil modeli (v2). `sura_train_v2.py` ile eğitilir. |
| `best_model_v2.npz.meta.json` | v2 model meta verisi (büyük sözlük, vocab ~1523). |

**Kullanım:** `python sura_generate.py generate --prefix ".gameplay." --uzunluk 150 --sicaklik 0.6`

---

## 2. Eğitim Verisi (Corpus)

| Dosya / Klasör | İşlev |
|----------------|-------|
| `corpus.json` | Birleştirilmiş eğitim korusu (train/val ayrımı, stoi/itos sözlükleriyle). |
| `corpus_chunk_000…058.json` | 58 adet parçalı koru dosyası. Her parça ~53 MB. Toplam ~3 GB. |
| `SuraScript_Model_Klasoru/veri/` | Koru dosyalarının yedeği (aynı 58 parça burada da var). |
| `SuraScript_Model_Klasoru/model/` | Model dosyalarının yedeği (best_model.npz, best_model_v2.npz + meta). |

**Önemli:** Corpus chunk dosyaları telefon depolamasını çok 사용한다. Yeni veri kümesi eklenirken bu dosyalar silinmemeli veya taşınmamalıdır.

---

## 3. Hafıza ve Yapılandırma

| Dosya | İşlev |
|-------|-------|
| `memory.json` | Kalıcı hafıza (SuraMemory). facts, users, documents, links, history içerir. Modelin öğrendiği bilgileri saklar. |
| `requirements.txt` | `numpy>=1.24.0` — model eğitimi için tek dış bağımlılık. |
| `Script` | Küçük script dosyası (başlatma/entegrasyon). |

---

## 4. Eğitim ve Üretim Betikleri

| Betik | İşlev | Komut Örneği |
|-------|-------|--------------|
| `sura_corpus.py` | Kaynaklardan corpus.json üretir. | `python sura_corpus.py` |
| `sura_corpus_chunks.py` | Parçalı corpus derleyici. | `python sura_corpus_chunks.py` |
| `sura_train.py` | Model eğitimi (numpy, mini-batch SGD, erken durdurma). | `python sura_train.py` |
| `sura_train_v2.py` | v2 model eğitimi. | `python sura_train_v2.py` |
| `sura_model.py` | SuraLM dil modeli sınıfı (Embedding → Flatten → Linear → Linear → Softmax). | Kütüphane olarak çağrılır. |
| `sura_model_v2.py` | v2 model sınıfı. | Kütüphane olarak çağrılır. |
| `sura_generate.py` | Kod üretme, tamamlama, açıklama, lint, fix, template. | `python sura_generate.py generate ...` |
| `sura_lint.py` | .ss dosyası hata tespiti. | `python sura_lint.py dosya.ss` |
| `sura_memory.py` | Kalıcı hafıza yönetimi (learn, recall, search, link). | `python sura_memory.py` |
| `sura_eval.py` | Model değerlendirme (perplexity, loss). | `python sura_eval.py` |
| `sura_projects.py` | Proje yönetimi. | `python sura_projects.py` |

---

## 5. Eğitim Günlükleri

| Dosya | İşlev |
|-------|-------|
| `train_chunk_001.log` … `train_chunk_010.log` | Eğitim süreci kayıtları (chunk bazlı). Her log, o parçanın eğitim sürecini içerir. |

---

## 6. Yedek Klasörü (`SuraScript_Model_Klasoru/`)

| Alt Klasör | İçerik |
|------------|--------|
| `dokuman/` | Model ve corpus dokümantasyonu |
| `kod/` | Kaynak betiklerin yedeği |
| `model/` | best_model.npz, best_model_v2.npz + meta dosyaları |
| `ornekler/` | Örnek Sura Script kodları |
| `veri/` | corpus.json + 58 corpus_chunk dosyası |
| `yedek/` | Boş yedek klasörü |

---

## 7. Yeni Veri Kümesiyle Entegrasyon Akışı

```
1. Repodaki surascript_ai_training/tools/corpus_builder.py çalıştırılır
   -> Yeni corpus.json üretilir (surascript/ + configs + tests + ...)

2. Telefon AI dizinine kopyalanır veya yeni bir corpus dosyası olarak eklenir.
   (Mevcut corpus.json ve chunk'lar korunur.)

3. sura_train.py ile model yeniden eğitilir:
   python sura_train.py corpus.json best_model.npz 10

4. Üretilen best_model.npz ve meta.json, telefon dizinine yazılır.

5. sura_generate.py ile Sura Script kodu üretilir:
   python sura_generate.py generate --prefix ".gameplay." --uzunluk 200
```

---

## 8. Önemli Kurallar

- **Mevcut `.npz`, `corpus.json`, `corpus_chunk_*.json` ve `memory.json` dosyaları silinmez.**
- Yeni corpus, mevcut corpus'un yanına eklenir veya yeni bir sürüm olarak kaydedilir.
- Model meta verisi (stoi/itos) tutarlı tutulmalıdır; aksi takdirde eski model yeni veriyle uyumsuz olur.
- `numpy` gereklidir (`requirements.txt`).

---

## 9. Telefon Üzerinde Çalıştırma Örneği

```bash
cd "/storage/emulated/0/Sura Script Aİ"

# 1. Yeni corpus'u derle (repo üzerinden kopyalanmışsa)
python sura_corpus.py

# 2. Modeli eğit
python sura_train.py corpus.json best_model.npz 10

# 3. Kod üret
python sura_generate.py generate --prefix ".ai.npc." --uzunluk 120 --sicaklik 0.7

# 4. Hata tespit
python sura_lint.py --kod ".gameply.set.hp/100"

# 5. Hafıza özeti
python sura_memory.py
```
