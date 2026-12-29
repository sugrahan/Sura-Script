# Loss Temelleri — Train Loss, Val Loss, Perplexity Nedir?

**Hedef:** AI'nın model eğitiminde loss kavramlarını derinlemesine öğrenebilmesi ve Sura Script modelini nasıl iyileştireceğini anlaması.

---

## 1. Train Loss (Eğitim Kaybı)

Modelin **eğitim verisi** üzerindeki tahmin hatasıdır. Düşük olması iyi bir şeydir, ancak çok düşük olursa **overfitting** (aşırı öğrenme) riski vardır.

### Formül (Karakter Seviyesinde Dil Modeli)

```
train_loss = -mean(log(predicted_probability_of_correct_char))
```

### Yorumlama

| Train Loss Değeri | Durum | Anlamı |
|-------------------|-------|--------|
| 7.0+ | Çok yüksek | Model henüz öğrenemedi, veri çok karmaşık |
| 4.0 - 6.0 | Orta | Öğrenme devam ediyor |
| 2.0 - 4.0 | İyi | Model dil yapısını yakalıyor |
| < 1.0 | Çok iyi | Overfitting riski var (doğrulama setine bakılmalı) |

---

## 2. Val Loss (Doğrulama Kaybı)

Modelin **hiç görmediği doğrulama verisi** üzerindeki tahmin hatasıdır. Genellenme yeteneğini gösterir.

### Train Loss ile Val Loss Karşılaştırması

| Durum | Train Loss | Val Loss | Anlamı |
|-------|------------|----------|--------|
| Öğrenme devam ediyor | Düşülüyor | Düşülüyor | Normal, iyi |
| Overfitting (aşırı öğrenme) | Çok düşük | Artmaya başladı | Model eğitim verisini ezberledi, yeni veriyi kullanamıyor |
| Underfitting (az öğrenme) | Yüksek | Yüksek | Model henüz öğrenemedi |
| İyi denge | Düşük ve stabilized | Düşük ve stabilized | İdeal durum |

---

## 3. Perplexity (Karmaşıklık / TF-IDF Benzeri)

Perplexity, modelin bir sonraki karakteri tahmin etmekte ne kadar "kararsız" olduğunu gösterir. Düşük perplexity = daha yüksek güven.

### Formül

```
perplexity = exp(val_loss)
```

### Örnek Hesaplama

| Val Loss | Perplexity (exp(val_loss)) | Yorum |
|----------|---------------------------|-------|
| 7.0 | ~1096 | Çok kararsız, tahmin başarısız |
| 5.0 | ~148 | Orta kararsızlık |
| 4.0 | ~55 | İyi tahmin |
| 3.0 | ~20 | Çok iyi tahmin |
| 2.0 | ~7.4 | Mükemmel tahmin |
| 1.0 | ~2.7 | Sıfırdan yakın tahmin |

**Hedef:** Sura Script modeli için perplexity'nin 20'nin altına düşmesi iyi bir başlangıçtır.

---

## 4. Train Loss / Val Loss Oranı

Bu oran, modelin overfitting durumunu gösterir.

### Formül

```
oran = train_loss / val_loss
```

### Yorumlama

| Oran | Durum | Aksiyon |
|------|-------|---------|
| 0.8 - 1.2 | Dengeli | Devam et |
| 0.5 - 0.8 | Hafif overfitting | Daha fazla veri ekle, dropout ekle |
| < 0.5 | Ciddi overfitting | Eğitimi durdur, erken durdurma (early stopping) |
| > 1.2 | Underfitting | Daha fazla epoch, daha büyük model |

---

## 5. Eğitim Metrikleri Tablosu (Örnek)

| Epoch | Train Loss | Val Loss | Perplexity | Train/Val Oranı | Durum |
|-------|------------|----------|------------|-----------------|-------|
| 1 | 7.1051 | 6.6717 | 789.74 | 1.065 | Başlangıç |
| 2 | 6.1502 | 5.7811 | 324.11 | 1.064 | İyileşiyor |
| 3 | 5.5288 | 5.2512 | 190.79 | 1.053 | İyileşiyor |
| 4 | 4.9689 | 4.7088 | 110.99 | 1.055 | İyileşiyor |
| 5 | 4.5244 | 4.3758 | 79.50 | 1.034 | İyileşiyor |
| 6 | 4.2714 | 4.1934 | 66.25 | 1.018 | Stabil |
| 7 | 4.1239 | 4.0768 | 58.99 | 1.012 | Stabil |
| 8 | 4.0272 | 3.9984 | 54.51 | 1.007 | En iyi (val loss en düşük) |

> Bu tablo telefonundaki `memory.json` dosyasındaki gerçek eğitim kayıtlarından türetilmiştir.

---

## 6. Loss Düşürme Teknikleri (Genel)

1. **Daha fazla eğitim verisi:** Corpus boyutunu artır (Sura Script kaynak kodu + örnekler)
2. **Learning rate decay:** Her epoch'ta öğrenme oranını %10-%15 azalt (LR_DECAY = 0.90)
3. **Early stopping:** Val loss durduğunda durdur (PATIENCE = 5)
4. **Model kapasitesi:** Hidden_dim veya embed_dim'i artır (64 → 128, 256 → 512)
5. **Kontext boyutu:** context_size'ı artır (32 → 64, daha uzun geçmiş)
6. **Veri temizleme:** Bozuk karakterleri, çöp metinleri kaldır
7. **Dropout:** Overfitting'i önlemek için (%10-%20)
