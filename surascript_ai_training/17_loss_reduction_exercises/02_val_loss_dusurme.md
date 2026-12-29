# Val Loss Düşürme Alıştırmaları

**Hedef:** Doğrulama kaybını (val loss) sistematik olarak düşürmek, modelin genellememe yeteneğini artırmak.

---

## Alıştırma 1: Veri Kalitesini Artırmak

### Görev
Mevcut corpus'ta bozuk karakterleri temizleyip, Sura Script geçerli komut örneklerinin oranını artır.

### Adımlar

1. **Corpus'u incele:** `surascript_ai_training/08_finetune_format/instruction_tuning.jsonl` dosyasını aç
2. **Bozuk karakterleri bul:** Türkçe karakterler dışındaki, kontrol karakterlerini tespit et
3. **Geçerli komut oranını hesapla:** Toplam satırın yüzde kaçı `.kategori.eylem` ile başlıyor?
4. **Yeni örnek ekle:** Eksik komutları `instruction_tuning.jsonl` a ekle

### Beklenen Sonuç
- Geçerli komut oranı %80'in üstüne çıkmalı
- Val loss %10-%15 düşmeli

### Kontrol Listesi

- [ ] corpus.json'da bozuk karakter yok mu?
- [ ] Tüm `.kategori.eylem` komutları en az bir örnekle var mı?
- [ ] Train/val oranı 0.8-1.2 arasında mı?
- [ ] Val loss önceki epoch'dan düşük mü?

---

## Alıştırma 2: Öğrenme Oranı (Learning Rate) Optimizasyonu

### Görev
`LR` ve `LR_DECAY` parametrelerini ayarlayarak val loss'ı optimize et.

### Mevcut Değerler (`sura_train.py`)

```python
LR = 0.005
LR_DECAY = 0.90
EPOCHS = 10
BATCH_SIZE = 128
```

### Denenecek Değerler

| Deney | LR | LR_DECAY | EPOCHS | Beklenen Val Loss |
|-------|-----|----------|--------|-------------------|
| A | 0.005 | 0.90 | 10 | Bazlangıç (4.0) |
| B | 0.003 | 0.85 | 15 | Daha düşük |
| C | 0.001 | 0.95 | 20 | Daha stabil |

### Adımlar

1. `sura_train.py`'deki `LR` değerini `0.003` yap
2. `LR_DECAY`'yi `0.85` yap
3. `EPOCHS`'yi `15` yap
4. Eğitimi çalıştır: `python sura_train.py corpus.json best_model.npz 15`
5. Val loss'ı karşılaştır

---

## Alıştırma 3: Early Stopping ile Overfitting Önleme

### Görev
Val loss artmaya başladığında eğitimi durdur.

### Mevcut Değerler

```python
PATIENCE = 5
USE_FULL_TRAIN = True
```

### Adımlar

1. Eğitimi başlat
2. Her epoch'ta val loss'u not al
3. Val loss 3 epoch artarsa durdur (manuel early stopping)
4. En iyi modeli (`best_model.npz`) kullan

### Beklenen Sonuç
- Overfitting önlenir
- Val loss minimum seviyede kalır

---

## Alıştırma 4: Kontext Boyutunu Artırmak

### Görev
`context_size`'ı artırarak modelin daha uzun geçmişi hatırlamasını sağla.

### Mevcut Değer

```python
CONTEXT_SIZE = 32
```

### Denenecek

| CONTEXT_SIZE | Beklenen Etki |
|--------------|---------------|
| 32 | Mevcut (bazlangıç) |
| 64 | Daha uzun komut zincirlerini hatırlar |
| 128 | Çok uzun komut bloklarını öğrenir |

### Not
Daha büyük context_size daha fazla bellek ve daha yavaş eğitim anlamına gelir.

---

## Alıştırma 5: Model Kapasitesini Artırmak

### Görev
`embed_dim` ve `hidden_dim` değerlerini artırarak modelin öğrenme kapasitesini yükselt.

### Mevcut Değerler

```python
EMBED_DIM = 64
HIDDEN_DIM = 256
```

### Önerilen Yeni Değerler

| Parametre | Mevcut | Önerilen | Etki |
|-----------|--------|----------|------|
| EMBED_DIM | 64 | 128 | Karakter sembolü daha zengin temsil eder |
| HIDDEN_DIM | 256 | 512 | Daha karmaşık desenleri öğrenir |

### Not
Daha büyük model daha uzun eğitim süresi ister.

---

## Alıştırma 6: Veri Artırma (Data Augmentation)

### Görev
Aynı komutların farklı varyasyonlarını oluşturmak.

### Teknikler

1. **Argüman varyasyonu:** `.gameplay.set.hp/100` → `.gameplay.set.hp/50`, `.gameplay.set.hp/200`
2. **Komut sırası varyasyonu:** Aynı komutları farklı sıralarda yaz
3. **Yorum ekleme:** `#` ile yorum satırları ekle (model bu karakterleri öğrenir)

### Örnek

```
# Orijinal
.data.coin/50
.gameplay.set.hp/100

# Varyasyon 1
.data.coin/75
.gameplay.set.hp/80

# Varyasyon 2
.gameplay.set.hp/120
.data.coin/30
```

---

## Alıştırma 7: Loss İzleme ve Grafikleme

### Görev
Her epoch'taki train loss, val loss ve perplexity'yi kaydet ve karşılaştır.

### Çıktı Formatı (JSONL)

```jsonl
{"epoch": 1, "train_loss": 7.1051, "val_loss": 6.6717, "perplexity": 789.74, "lr": 0.005}
{"epoch": 2, "train_loss": 6.1502, "val_loss": 5.7811, "perplexity": 324.11, "lr": 0.0045}
```

### Analiz Soruları

1. Val loss en düşük epoch hangisi?
2. Train loss ve val loss arasındaki boşluk (gap) ne kadar?
3. Perplexity 100'nin altına düştü mü?
4. Train/val oranı 1.0'ın yakınında mı?

---

## Alıştırma 8: Karşılaştırmalı Eğitim

### Görev
İki farklı konfigürasyonla eğitim yapıp karşılaştır.

| Özellik | Konfigürasyon A | Konfigürasyon B |
|---------|-----------------|-----------------|
| LR | 0.005 | 0.003 |
| LR_DECAY | 0.90 | 0.85 |
| EPOCHS | 10 | 15 |
| EMBED_DIM | 64 | 128 |

### Karşılaştırma Kriterleri

- En düşük val loss hangisinde?
- En düşük perplexity hangisinde?
- Hangi konfigürasyon daha stabil?
