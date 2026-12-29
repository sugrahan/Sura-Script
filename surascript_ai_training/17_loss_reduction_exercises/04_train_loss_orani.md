# Train Loss Oranı ve Overfitting/Underfitting Kontrolü

**Hedef:** Train loss / val loss oranını analiz ederek modelin overfitting veya underfitting durumunu belirlemek.

---

## 1. Train Loss / Val Loss Oranı

```
oran = train_loss / val_loss
```

Bu oran, modelin eğitim verisine ne kadar çok odaklandığını (overfitting) veya öğrenemediğini (underfitting) gösterir.

### Oran Yorum Tablosu

| Oran Aralığı | Durum | Ne Anlama Gelir | Aksiyon |
|--------------|-------|-----------------|---------|
| 0.80 - 1.20 | Dengeli | Model iyi genelleştiriyor | Devam et |
| 0.50 - 0.79 | Hafif overfitting | Eğitim verisine biraz çok odaklanıyor | Daha fazla veri ekle |
| < 0.50 | Ciddi overfitting | Model eğitim verisini ezberledi | Early stopping, dropout ekle, daha fazla veri |
| > 1.20 | Underfitting | Model henüz öğrenemedi | Daha fazla epoch, daha büyük model, daha fazla veri |

---

## Alıştırma 1: Oran Hesaplama

### Görev
Her epoch'taki train loss ve val loss'u kullanarak oranı hesapla.

### Örnek Veri

| Epoch | Train Loss | Val Loss | Oran | Durum |
|-------|------------|----------|------|-------|
| 1 | 7.1051 | 6.6717 | 1.065 | Dengeli |
| 2 | 6.1502 | 5.7811 | 1.064 | Dengeli |
| 3 | 5.5288 | 5.2512 | 1.053 | Dengeli |
| 4 | 4.9689 | 4.7088 | 1.055 | Dengeli |
| 5 | 4.5244 | 4.3758 | 1.034 | Dengeli |
| 6 | 4.2714 | 4.1934 | 1.018 | Stabil |
| 7 | 4.1239 | 4.0768 | 1.012 | Stabil |
| 8 | 4.0272 | 3.9984 | 1.007 | En iyi |

### Görev
Kendi eğitim verinizde bu tabloyu oluşturun ve oranın 0.8-1.2 arasında kaldığından emin olun.

---

## Alıştırma 2: Overfitting Tespiti ve Durdurma

### Görev
Val loss artmaya başladığında (overfitting başladığında) eğitimi durdur.

### Adımlar

1. Eğitimi başlat
2. Her epoch'ta val loss'u kaydet
3. Val loss 3 epoch artarsa: **durdur**
4. En düşük val loss'a sahip modeli seç (`best_model.npz`)

### Overfitting Belirtileri

- Train loss düşmeye devam ediyor ama val loss artıyor
- Train/val oranı 0.50'nin altına düşüyor
- Perplexity val setinde artıyor ama train setinde düşüyor

---

## Alıştırma 3: Underfitting Tespiti ve Düzelme

### Görev
Modelin öğrenemediğini (underfitting) tespit edip düzel.

### Underfitting Belirtileri

- Train loss yüksek kaldı (> 5.0)
- Val loss da yüksek kaldı (> 5.0)
- Train/val oranı 1.20'nin üstünde
- Perplexity yüksek (> 100)

### Düzeltme Adımları

1. **Daha fazla epoch:** EPOCHS değerini artır (10 → 20)
2. **Daha büyük model:** EMBED_DIM ve HIDDEN_DIM'i artır
3. **Daha fazla veri:** Corpus boyutunu iki kat çıkar
4. **Daha yüksek learning rate:** LR değerini biraz artır (0.003 → 0.005)

---

## Alıştırma 4: Veri Miktarını İki Kat Çıkarmak

### Görev
Corpus boyutunu artırarak overfitting'i azalt ve genelleştirmeyi iyileştir.

### Teknikler

1. Aynı komutların farklı argüman varyasyonlarını ekle
2. Sura Script kaynak kodundan daha fazla örnek ekle
3. `surascript_ai_training/` içindeki tüm örnekleri corpus'a ekle
4. Telefonundaki `corpus_chunk_*.json` dosyalarını birleştir

### Beklenen Etki
- Overfitting azalır (train/val oranı 1.0'ın yaklaşır)
- Val loss düşer
- Perplexity düşer

---

## Alıştırma 5: Learning Rate Decay ile Stabilite

### Görev
Öğrenme oranını her epoch'ta azaltarak eğitimi stabilize et.

### Mevcut Değer

```python
LR_DECAY = 0.90  # Her epoch'ta %10 azalır
```

### Denenecek Değerler

| LR_DECAY | Etki |
|----------|------|
| 0.95 | Çok yavaş azalma, eğitim uzun sürer |
| 0.90 | Dengeli (mevcut) |
| 0.85 | Hızlı azalma, erken konuşabilir |
| 0.80 | Çok hızlı, öğrenme erken durabilir |

### Görev
Farklı LR_DECAY değerleriyle deney yapıp, hangisinin val loss'ı daha düşürdüğünü karşılaştır.

---

## Alıştırma 6: Batch Size Etkisi

### Görev
Mini-batch boyutunun loss üzerindeki etkiyi incele.

### Mevcut Değer

```python
BATCH_SIZE = 128
```

### Denenecek Değerler

| Batch Size | Etki |
|------------|------|
| 32 | Daha gizli gradientler, daha yavaş ama daha stabil |
| 64 | Dengeli |
| 128 | Mevcut, iyi hız |
| 256 | Daha hızlı ama daha az stabil |

### Görev
Farklı batch size'larla deney yap, hangisinin val loss'ı daha düşük olduğunu gör.

---

## Alıştırma 7: Loss Eğrisi Çizdirme

### Görev
Eğitim sonrası loss eğrisini görselleştir ve analiz et.

### Adımlar

1. Her epoch'taki train_loss ve val_loss'u kaydet
2. Basit bir grafik çiz (veya tablo yap)
3. Aşağıdaki noktaları belirle:
   - En düşük val loss noktası
   - Overfitting başladığı nokta (val loss artmaya başladığında)
   - Eğitimin durması gereken nokta

### Örnek Çıktı

```
Epoch: 1 | Train: 7.11 | Val: 6.67 | Ratio: 1.07
Epoch: 2 | Train: 6.15 | Val: 5.78 | Ratio: 1.06
Epoch: 3 | Train: 5.53 | Val: 5.25 | Ratio: 1.05
Epoch: 4 | Train: 4.97 | Val: 4.71 | Ratio: 1.05
Epoch: 5 | Train: 4.52 | Val: 4.38 | Ratio: 1.03
Epoch: 6 | Train: 4.27 | Val: 4.19 | Ratio: 1.02
Epoch: 7 | Train: 4.12 | Val: 4.08 | Ratio: 1.01
Epoch: 8 | Train: 4.03 | Val: 4.00 | Ratio: 1.01  <-- EN İYİ
Epoch: 9 | Train: 3.90 | Val: 4.05 | Ratio: 0.96  <-- OVERFITTING BAŞLIYOR
Epoch: 10 | Train: 3.80 | Val: 4.15 | Ratio: 0.92  <-- CESIT OVRFTTING
```

### Karar
Epoch 8'de durdur, `best_model.npz`'i kullan.
