# SuraGL — Kamera: İlerleme, Sinematik ve Animasyon

**Modül:** `.suragl.set.camera`, `.camera2d.*`  
**Amaç:** Kamera hareketlerini canlandırmak, sinematik kareler oluşturmak ve dinamik bakış açıları yönetmek.

---

## 1. Kamera Animasyonu ve Sürekli Güncelleme

Kamera her karede güncellenebilir. Bu, oyun sırasında kameranın oyuncuyu takip etmesini veya belirli bir yola çıkmasını sağlar.

### Örnek: Oyuncu Takip Kamerası

```
LABEL kamera_takip_dongusu

# Oyuncu pozisyonlarını al (değişkenler oyun motorundan gelir)
VAR $cam_x = $oyuncu_x + 5
VAR $cam_y = $oyuncu_y + 10
VAR $cam_z = $oyuncu_z + 20

# Kamerayı güncelle
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/$cam_x/$cam_y/$cam_z
.surascript.3d.camera.look/$oyuncu_x/$oyuncu_y/$oyuncu_z

# Kare bekle ve döngüye devam et
SLEEP 16
GOTO kamera_takip_dongusu
```

**Açıklama:** `SLEEP 16` yaklaşık 60 FPS için (1000ms / 60 ≈ 16.6ms). Kamera her 16 ms'de bir oyuncu pozisyonunu takip eder.

---

## 2. Sinematik Kamera Küpü (Cinematic Camera Cube)

Sinematik kamera hareketleri, sabit noktalar arasında interpolasyon ile yapılır.

### Örnek: Sinematik Geçiş

```
LABEL sinematik_baslat

# Başlangıç kamera pozisyonu
.suragl.set.camera/sinematic_kamera
.surascript.3d.camera.pos/-20/15/30
.surascript.3d.camera.look/0/5/0

SLEEP 2000

# Orta nokta
.surascript.3d.camera.pos/0/20/10
.surascript.3d.camera.look/0/5/0

SLEEP 2000

# Bitiş noktası
.surascript.3d.camera.pos/20/15/30
.surascript.3d.camera.look/0/5/0

SLEEP 2000

EXIT
```

---

## 3. Kamera ve UI Entegrasyonu

Kamera hareketleriyle birlikte UI elemanları da güncellenebilir.

### Örnek: Kameraya Bağlı HUD

```
LABEL kamera_hud_dongusu

# Kamerayı güncelle
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/$cam_x/$cam_y/$cam_z
.surascript.3d.camera.look/$hedef_x/$hedef_y/$hedef_z

# HUD'u ekranda tut
.ui.draw.hud
.ui.set_text/kamera_pozisyon,$cam_x,$cam_y,$cam_z

SLEEP 16
GOTO kamera_hud_dongusu
```

---

## 4. Hata Tespiti — Kamera

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Kamera pozisyonu uygulanmıyor | `.suragl.set.camera` çağrılmamış | Önce kamera seçilmeli |
| Görüş eksik | `.surascript.3d.camera.look` yok | Look komutu eklenmeli |
| Titreşim sürekli | `.camera2d.shake` döngü içinde | SLEEP ile sınırlanmalı |
