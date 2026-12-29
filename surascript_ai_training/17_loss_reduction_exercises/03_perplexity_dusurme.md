# Perplexity Düşürme Alıştırmaları

**Hedef:** Modelin bir sonraki karakteri tahmin etme güvenini artırmak, perplexity'yi düşürmek.

---

## 1. Perplexity Nedir?

Perplexity = exp(val_loss). Modelin bir sonraki karakteri tahmin etmedeki kararsızlığını gösterir.

| Perplexity | Yorum | Durum |
|------------|-------|-------|
| 1000+ | Çok yüksek kararsızlık | Model sıfırdan başlıyor |
| 100-500 | Orta kararsızlık | Öğrenme başlıyor |
| 50-100 | İyi tahmin | Dil yapısını yakalıyor |
| 20-50 | Çok iyi tahmin | Sura Script komutlarını ezberliyor |
| < 20 | Mükemmel tahmin | Akıcı kod üretebiliyor |

---

## Alıştırma 1: Perplexity Hesaplama

### Görev
Mevcut modelin perplexity'sini hesapla ve hedefini belirle.

### Adımlar

1. Eğitimi çalıştır
2. Son epoch'taki val loss'u not al
3. `perplexity = exp(val_loss)` hesapla
4. Hedef: perplexity < 50

### Örnek Hesaplama

```
val_loss = 4.0
perplexity = exp(4.0) = 54.598...

# Hedef: val_loss < 3.0 olduğunda perplexity < 20.08
```

---

## Alıştırma 2: Sözlük Boyutunu Optimize Etmek

### Görev
Kullanılmayan karakterleri çıkararak sözlük boyutunu küçült, modelin odaklanmasını sağla.

### Teknik

1. Corpus'taki tüm karakterleri say
2. Nadir kullanılan karakterleri (tekrar sayısı < 5) çıkar
3. Yeni `stoi` / `itos` oluştur
4. Modeli yeniden eğit

### Beklenen Etki
- Daha küçük sözlük = daha hızlı converges
- Daha düşük perplexity

---

## Alıştırma 3: Veri Temizleme ve Normalizasyon

### Görev
Bozuk karakterleri ve çöp metinleri corpus'tan çıkar.

### Adımlar

1. `corpus.json`'u aç
2. `train` ve `val` metinlerini incele
3. Aşağıdakileri kaldır:
   - Kontrol karakterleri (\x00-\x1f, \x7f)
   - Çok uzun boşluk dizileri
   - Bozuk UTF-8 dizileri
4. Temizlenmiş metni yeniden kaydet
5. Modeli yeniden eğit

### Beklenen Etki
- Val loss düşer
- Perplexity düşer

---

## Alıştırma 4: Komut Odaklı Eğitim

### Görev
Modelin Sura Script komutlarını daha iyi öğrenmesi için komut odaklı veri artırma yap.

### Teknik

1. Tüm `.kategori.eylem` komutlarını listele
2. Her komut için 5-10 varyasyon oluştur (farklı argümanlar)
3. Bunları corpus'a ekle
4. %70 eğitim / %30 doğrulama olarak ayır
5. Eğit

### Örnek Varyasyonlar

```
.gameplay.set.hp/100
.gameplay.set.hp/50
.gameplay.set.hp/200
.gameplay.set.hp/$hp
.gameplay.set.hp/$max_hp
```

---

## Alıştırma 5: Perplexity İzleme Tablosu

Her eğitimden sonra bu tabloyu doldur:

| Epoch | Val Loss | Perplexity | Değişim | Not |
|-------|----------|------------|---------|-----|
| 1 | 6.67 | 789.74 | - | Başlangıç |
| 2 | 5.78 | 324.11 | -465.63 | Büyük düşüş |
| 3 | 5.25 | 190.79 | -133.32 | Devam ediyor |
| 4 | 4.71 | 110.99 | -79.80 | Devam ediyor |
| 5 | 4.38 | 79.50 | -31.49 | Yavaşlıyor |
| 6 | 4.19 | 66.25 | -13.25 | Stabil |
| 7 | 4.08 | 58.99 | -7.26 | Yaklaşık |
| 8 | 4.00 | 54.51 | -4.48 | En iyi |

### Hedef
Perplexity < 30 olduğunda eğitimi durdur.
