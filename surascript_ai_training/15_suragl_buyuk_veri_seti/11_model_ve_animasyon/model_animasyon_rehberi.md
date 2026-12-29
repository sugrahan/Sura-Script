# SuraGL — Model Yükleme ve Animasyon

**Modül:** `.model.*`, `.surascript.3d.spawn.*`, `.model.anim.*`, `.model.set.*`, `.model.position`  
**Kategori:** 4  
**Amaç:** 3D modelleri yüklemek, oluşturmak, pozisyonlandırmak ve animasyonlarını çalıştırmak.

---

## 1. Model İçe Aktarma — `.model.import`

Harici bir 3D model dosyasını projeye dahil eder.

```
.model.import/<dosya_yolu>
```

**Örnekler:**
```
.model.import/karakter.obj
.model.import/dusman.fbx
.model.import/kale.glb
```

---

## 2. Model Oluşturma — `.model.spawn`

İçe aktarılan modelden bir örneği sahneye ekler.

```
.model.spawn/<nesne_adi>
```

**Örnekler:**
```
.model.spawn/karakter_01
.model.spawn/kutu_01
.model.spawn/dusman_01
```

---

## 3. 3D Nesne Oluşturma — `.surascript.3d.spawn.cube` ve `.spawn.model`

### Küp Oluşturma

```
.surascript.3d.spawn.cube/<nesne_adi>
```

**Örnek:**
```
.surascript.3d.spawn.cube/kutu_01
```

### Model Oluşturma

```
.surascript.3d.spawn.model/<nesne_adi>
```

---

## 4. Nesne Dönüşümleri

### Pozisyon — `.model.position` / `.surascript.3d.move`

```
.model.position/<nesne>/<x>/<y>/<z>
```

veya

```
.surascript.3d.move/<nesne>/<x>/<y>/<z>
```

**Örnekler:**
```
.model.position/karakter_01/0/0/0
.surascript.3d.move/kutu_01/5/0/10
```

### Rotasyon — `.model.rotate` / `.surascript.3d.rotate`

```
.model.rotate/<nesne>/<x>/<y>/<z>
```

veya

```
.surascript.3d.rotate/<nesne>/<x>/<y>/<z>
```

**Örnek:**
```
.surascript.3d.rotate/kutu_01/0/45/0
```

### Ölçek — `.model.scale` / `.surascript.3d.scale`

```
.model.scale/<nesne>/<x>/<y>/<z>
```

veya

```
.surascript.3d.scale/<nesne>/<x>/<y>/<z>
```

**Örnek:**
```
.surascript.3d.scale/kutu_01/2/2/2
```

---

## 5. Malzeme ve Renk

### `.model.set.material` / `.model.set.color`

```
.model.set.material/<nesne>/<malzeme_adi>
.model.set.color/<nesne>/<renk_adi>
```

**Örnekler:**
```
.model.set.material/karakter_01/metalik
.model.set.color/dusman_01/kirmizi
```

---

## 6. Animasyon Kontrolü

### `.model.anim.play` — Animasyonu Oynat

```
.model.anim.play/<nesne>/<animasyon_adi>
```

**Örnekler:**
```
.model.anim.play/karakter_01/koşu
.model.anim.play/dusman_01/saldırı
.model.anim.play/kale_01/kapı_acılışı
```

### `.model.anim.pause` — Durdur

```
.model.anim.pause/<nesne>
```

### `.model.anim.stop` — Tamamen Durdur

```
.model.anim.stop/<nesne>
```

### `.model.anim.crossfade` — Geçiş Süresi

```
.model.anim.crossfade/<saniye>
```

**Örnek:**
```
.model.anim.crossfade/0.5
```

### `.model.anim.speed` — Animasyon Hızı

```
.model.anim.speed/<nesne>/<oran>
```

**Örnek:**
```
.model.anim.speed/karakter_01/1.5
```

---

## 7. Tam Model ve Animasyon Örneği

```
LABEL model_animasyon_dongusu

# Model içe aktar ve spawn et
.model.import/karakter.obj
.model.spawn/karakter_01

# Pozisyonlandır
.model.position/karakter_01/0/0/0
.model.rotate/karakter_01/0/90/0
.model.scale/karakter_01/1.5/1.5/1.5

# Malzeme ve renk
.model.set.material/karakter_01/metalik
.model.set.color/karakter_01/gri

# Animasyon
.model.anim.play/karakter_01/koşu
.model.anim.speed/karakter_01/1.2
.model.anim.crossfade/0.3

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 8. Model Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.model.import` | `.model.import/dosya` | 3D model içe aktar |
| `.model.spawn` | `.model.spawn/nesne` | Model örneği oluştur |
| `.surascript.3d.spawn.cube` | `.surascript.3d.spawn.cube/nesne` | Küp oluştur |
| `.surascript.3d.move` | `.surascript.3d.move/nesne/x/y/z` | Pozisyon |
| `.surascript.3d.rotate` | `.surascript.3d.rotate/nesne/x/y/z` | Rotasyon |
| `.surascript.3d.scale` | `.surascript.3d.scale/nesne/x/y/z` | Ölçek |
| `.model.set.material` | `.model.set.material/nesne/malzeme` | Malzeme ata |
| `.model.set.color` | `.model.set.color/nesne/renk` | Renk ata |
| `.model.anim.play` | `.model.anim.play/nesne/anim` | Animasyonu oynat |
| `.model.anim.pause` | `.model.anim.pause/nesne` | Animasyonu durdur |
| `.model.anim.stop` | `.model.anim.stop/nesne` | Animasyonu durdur |
| `.model.anim.crossfade` | `.model.anim.crossfade/saniye` | Geçiş süresi |
| `.model.anim.speed` | `.model.anim.speed/nesne/oran` | Animasyon hızı |
