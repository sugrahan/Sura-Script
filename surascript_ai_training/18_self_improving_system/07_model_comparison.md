# Model Karşılaştırma ve Geçiş Rehberi (Model Comparison & Promotion)

**Hedef:** Eski ve yeni Sura Script modellerini karşılaştırarak, hangisinin daha iyi olduğunu belirlemek ve yeni modeli geçmek.

---

## 1. Karşılaştırma Metrikleri

| Metrik | Açıklama | İyiyi Belirten |
|--------|----------|----------------|
| Val Loss | Doğrulama verisindeki ortalama kayıp | Düşük daha iyidir |
| Perplexity | exp(val_loss), tahmin kararsızlığı | Düşük daha iyidir |
| Doğruluk | Doğru üretilen kod oranı | Yüksek daha iyidir |
| Hata Oranı | Lint tespit ettiği hata oranı | Düşük daha iyidir |
| Komut Kapsamı | Öğrenilen komut sayısı | Yüksek daha iyidir |

---

## 2. Karşılaştırma Tablosu (Örnek)

| Metrik | Eski Model (v1) | Yeni Model (v2) | Kazanan | Fark |
|--------|-----------------|-----------------|---------|------|
| Val Loss | 4.00 | 3.40 | Yeni | -0.60 (-15%) |
| Perplexity | 54.51 | 29.96 | Yeni | -24.55 (-45%) |
| Doğruluk | %75 | %92 | Yeni | +17% |
| Hata Oranı | %30 | %8 | Yeni | -22% |
| Öğrenilen Komut | 45 | 85 | Yeni | +40 |

**Karar:** Yeni model (v2) her metrikte daha iyidir, geçilir.

---

## 3. Geçiş Kuralı (Promotion Rule)

Yeni model, eski modelden **geçer** şu TÜM koşulları sağladığında:

| Koşul | Eşiği | Açıklama |
|-------|-------|----------|
| Val loss düşüşü | ≥ %5 | Yeni val loss, eskinden en az %5 düşük olmalı |
| Perplexity düşüşü | ≥ %10 | Yeni perplexity, eskinden en az %10 düşük olmalı |
| Hata oranı | Artmamalı | Yeni hata oranı, eskimden fazla olmamalı |
| Regresyon yok | Yok | Önemli komutların unutulmaması gerekir |

Eğer herhangi bir koşul sağlanmazsa, yeni model **reddedilir**, eski model korunur.

---

## 4. Regresyon Testi (Regression Control)

Yeni modelin eski komutları unutmadığı kontrol edilir. Aşağıdaki test komutları her iki modelde de çalıştırılır:

| Test Komutu | Eski Model | Yeni Model | Durum |
|-------------|------------|------------|-------|
| `.gameplay.set.hp/100` | Doğru | Doğru | ✅ |
| `.ai.npc.spawn/goblin,10,20` | Doğru | Doğru | ✅ |
| `.suragl.init` | Doğru | Doğru | ✅ |
| `.data.coin/50` | Doğru | Doğru | ✅ |
| `.ui.show_message/Merhaba` | Doğru | Doğru | ✅ |
| `.world.load.2d/maze_01` | Doğru | Doğru | ✅ |
| `.physics2d.body.create/nesne,1.0,1.0` | Doğru | Doğru | ✅ |

Herhangi bir komutta regresyon varsa (eski model doğru, yeni model yanlış çıkıyor), yeni model **reddedilir**.

---

## 5. Karşılaştırma İş Akışı

```
1. Yeni modeli eğit (sura_train.py)
2. Eski modeli kaydet (yedek)
3. Her iki modeli de aynı test setiyle çalıştır
4. Val loss, perplexity, doğruluk karşılaştır
5. Regresyon testi yap
6. Tüm koşullar sağlanıyorsa → yeni modeli geçir
7. Koşullar sağlanmıyorsa → eski modeli koru, yeni modeli yedekle
```

---

## 6. Telefonla Entegrasyon

Telefondaki `sura_eval.py` betiği karşılaştırmayı yapabilir:

```bash
# Model karşılaştırması
python sura_eval.py --compare best_model.npz best_model_v2.npz

# Regresyon testi
python sura_generate.py lint --kod ".gameplay.set.hp/100"
python sura_generate.py lint --kod ".ai.npc.spawn/goblin,10,20"
```

---

## 7. Model Yedekleme

Her yeni model eğitilmeden önce eski model yedeklenir:

```
best_model.npz        → best_model_backup_v1.npz
best_model_v2.npz     → best_model_backup_v2.npz
```

Yeni model reddedilirse, yedekten eski model geri yüklenir.
