# Model Değerlendirme ve Karşılaştırma (Model Evaluation)

**Hedef:** Eski ve yeni Sura Script modellerini karşılaştırarak, hangisinin daha iyi olduğunu belirlemek.

---

## 1. Değerlendirme Metrikleri

| Metrik | Açıklama | İyiyi Belirten |
|--------|----------|----------------|
| Val Loss | Doğrulama verisindeki ortalama kayıp | Düşük daha iyidir |
| Perplexity | exp(val_loss), tahmin kararsızlığı | Düşük daha iyidir |
| Doğruluk | Doğru üretilen kod oranı | Yüksek daha iyidir |
| Kategori Sırası | 10 kademe hiyerarjisine uygunluk | Yüksek daha iyidir |
| Hata Oranı | Lint tespit ettiği hata sayısı | Düşük daha iyidir |

---

## 2. Model Karşılaştırma Tablosu (Örnek)

| Metrik | Eski Model (v1) | Yeni Model (v2) | Kazanan | Fark |
|--------|-----------------|-----------------|---------|------|
| Val Loss | 4.00 | 3.40 | Yeni | -0.60 |
| Perplexity | 54.51 | 29.96 | Yeni | -24.55 |
| Doğruluk | %75 | %92 | Yeni | +17% |
| Hata Oranı | %30 | %8 | Yeni | -22% |
| Eğitim Süresi | 84.7s | 92.5s | Eski | +7.8s |

**Sonuç:** Yeni model (v2) her metrikte daha iyidir, geçilir.

---

## 3. Karşılaştırma Betiği (`model_comparator.py`)

```python
# Basit model karşılaştırıcı
def compare_models(old_val_loss, new_val_loss, old_acc, new_acc):
    improvements = []
    
    if new_val_loss < old_val_loss:
        improvements.append(f"Val loss: {old_val_loss} -> {new_val_loss} (düşüş: {old_val_loss - new_val_loss:.2f})")
    
    if new_acc > old_acc:
        improvements.append(f"Doğruluk: {old_acc}% -> {new_acc}% (artış: {new_acc - old_acc}%)")
    
    perplexity_old = math.exp(old_val_loss)
    perplexity_new = math.exp(new_val_loss)
    improvements.append(f"Perplexity: {perplexity_old:.1f} -> {perplexity_new:.1f}")
    
    return improvements
```

---

## 4. Geçiş Kuralı (Promotion Rule)

Yeni model, eski modelden **geçer** şu koşulları sağladığında:

1. Val loss en az %5 düşmüş olmalı
2. Perplexity en az %10 düşmüş olmalı
3. Hata oranı artmamalı
4. Hiçbir önemli komut unutulmamalı (regression yok)

Eğer koşullar sağlanmazsa, eski model korunur, yeni model yedeğe alınır.

---

## 5. Regresyon Kontrolü (Regression Test)

Yeni modelin eski komutları unutmadığı kontrol edilir:

| Test Komutu | Eski Model Sonucu | Yeni Model Sonucu | Durum |
|-------------|-------------------|-------------------|-------|
| .gameplay.set.hp/100 | Doğru | Doğru | ✅ |
| .ai.npc.spawn/goblin,10,20 | Doğru | Doğru | ✅ |
| .suragl.init | Doğru | Doğru | ✅ |
| .data.coin/50 | Doğru | Yanlış | ❌ REGRESYON |

Regresyon varsa yeni model geri alınır.

---

## 6. Telefonla Entegrasyon

Telefondaki `sura_eval.py` betiği bu değerlendirmeyi yapabilir:

```
python sura_eval.py --model best_model_v2.npz --compare best_model.npz
```

Çıktı: Val loss, perplexity, doğruluk karşılaştırması.
