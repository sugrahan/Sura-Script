# SuraGL — Kamera Sistemi: Temel Ayarlar

**Modül:** `.suragl.set.camera` ve `.surascript.3d.camera.*`  
**Kategori:** 4 (Dünya, Motor, 3D & CHUNK)  
**Amaç:** 3D sahne içinde kamera konumu, yönü, görüş alanı ve takip davranışını yapılandırmak.

---

## 1. Kamera Seçimi ve Başlatma

Kamera, 3D sahnenin gözüdür. Önce bir kamera nesnesi seçilmeli veya oluşturulmalıdır.

### `.suragl.set.camera` — Kamera Seçme

Kullanılacak aktif kamerayı belirler.

```
.suragl.set.camera/<kamera_adi>
```

**Örnek:**
```
.suragl.set.camera/ana_kamera
.suragl.set.camera/oyuncu_kamerasi
.suragl.set.camera/sinematic_kamera
```

**Açıklama:** `kamera_adi`, sahne içinde daha önce tanımlı veya varsayılan bir kamera tanımlayıcısıdır. Komut çalıştırıldığında, sonraki tüm kamera işlemleri bu Kamera nesnesi üzerinde uygulanır.

---

## 2. Kamera Konumu ve Yönü

### `.surascript.3d.camera.pos` — Kamera Pozisyonu

Kameranın 3D uzaydaki konumunu (x, y, z) ayarlar.

```
.surascript.3d.camera.pos/<x>/<y>/<z>
```

**Örnekler:**
```
.surascript.3d.camera.pos/0/10/0
.surascript.3d.camera.pos/-5/3/15
.surascript.3d.camera.pos/100/50/200
```

**Parametreler:**
- `x`: Yatay eksen (sağ-sola)
- `y`: Dikey eksen (yukarı-aşağı)
- `z`: Derinlik eksen (öne-geriye)

---

### `.surascript.3d.camera.look` — Kamera Yönü (Hedef)

Kameranın hangi noktaya bakacağını belirler.

```
.surascript.3d.camera.look/<x>/<y>/<z>
```

**Örnekler:**
```
.surascript.3d.camera.look/0/0/0
.surascript.3d.camera.look/50/10/50
.surascript.3d.camera.look/$hedef_x/$hedef_y/$hedef_z
```

**Açıklama:** Kamera pozisyasından bu noktaya doğru bir görünüş vektörü hesaplanır. Oyuncu takibi için `$oyuncu_x`, `$oyuncu_y`, `$oyuncu_z` değişkenleri kullanılabilir.

---

## 3. Kamera Takip ve Dinamik Davranış

### `.camera2d.follow` — 2D/3D Karma Takip

Kamerayı belirli bir nesneye bağlar ve otomatik olarak takip eder.

```
.camera2d.follow/<hedef_nesne>/<ofset_x>/<ofset_y>
```

**Örnek:**
```
.camera2d.follow/oyuncu,0,5
.camera2d.follow/kahraman,10,0
```

**Açıklama:** `hedef_nesne` hareket ettiğinde kamera otomatik olarak güncellenir. Ofset değerleri, kameranın hedefden ne kadar uzakta kalacağını belirler.

---

### `.camera2d.pos` — Kamera2D Pozisyonu

2D kamera koordinatlarını ayarlar (SuraGL 3D ile karıştırmamalıdır).

```
.camera2d.pos/<x>/<y>
```

---

### `.camera2d.shake` — Kamera Sallama

Kameraya titreşim efekti ekler (patlama, terrem, vurma anı için).

```
.camera2d.shake/<şiddet>/<süre_ms>
```

**Örnek:**
```
.camera2d.shake/8/300
.camera2d.shake/15/500
```

---

### `.camera2d.zoom` — Kamera Yakınlaştırma

Kamera zoom seviyesini ayarlar.

```
.camera2d.zoom/<oran>
```

**Örnek:**
```
.camera2d.zoom/1.0   # Normal
.camera2d.zoom/1.5   # Yakınlaştır
.camera2d.zoom/0.5   # Uzaklaştır
```

---

## 4. Kamera İle İlgili Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.camera` | `.suragl.set.camera/<adi>` | Aktif kamerayı seçer |
| `.surascript.3d.camera.pos` | `.surascript.3d.camera.pos/x/y/z` | Kamera pozisyonunu ayarlar |
| `.surascript.3d.camera.look` | `.surascript.3d.camera.look/x/y/z` | Kamera bakış yönünü ayarlar |
| `.camera2d.follow` | `.camera2d.follow/nesne/x/y` | Kamerayı nesneye bağlar |
| `.camera2d.pos` | `.camera2d.pos/x/y` | 2D kamera konumu |
| `.camera2d.shake` | `.camera2d.shake/şiddet/süre` | Kamera titreşimi |
| `.camera2d.zoom` | `.camera2d.zoom/oran` | Yakınlaştırma oranı |

---

## 5. Tam Örnek: Kamera Kurulumu

```
LABEL kamera_kurulum

# 1. Aktif kamerayı seç
.suragl.set.camera/ana_kamera

# 2. Pozisyonu ayarla (bir becerin başında)
.surascript.3d.camera.pos/0/12/25

# 3. Merkeze bak
.surascript.3d.camera.look/0/0/0

# 4. Oyuncuyu takip et (opsiyonel)
.camera2d.follow/oyuncu,5,8

# 5. Zoom ayarla
.camera2d.zoom/1.2

# 6. Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```
