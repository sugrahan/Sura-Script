# SuraGL — Post-İşleme Efektleri

**Modül:** `.suragl.set.post`, `.suragl.post.*`, `.suragl.set.bloom`, `.suragl.set.ssao`, `.suragl.set.godrays`  
**Kategori:** 4  
**Amaç:** 3D kare oluşturulduktan sonra uygulanan görsel efektleri yapılandırmak.

---

## 1. Post-İşleme Seçme — `.suragl.set.post`

Hangi post-processing zincirinin uygulanacağını belirler.

```
.suragl.set.post/<efekt_adi>
```

**Örnekler:**
```
.suragl.set.post/vhs_glitch
.suragl.set.post/cinematik
.suragl.set.post/gece_modu
.suragl.set.post/yogun_sahne
```

---

## 2. Bloom (Parlama) — `.suragl.set.bloom`

Parlak alanların etrafında parıltı efekti yaratır.

```
.suragl.set.bloom/<guc>
```

**Örnekler:**
```
.suragl.set.bloom/0.0    # Bloom kapalı
.suragl.set.bloom/0.5    # Orta parılma
.suragl.set.bloom/1.0    # Tam bloom
.suragl.set.bloom/2.0    # Aşırı parılma
```

---

## 3. SSAO (Ekran Uzayı Ambient Oklüzyonu) — `.suragl.set.ssao`

Köşeler ve dar alanlarda gölge derinliği ekler.

```
.suragl.set.ssao/true   veya   .suragl.set.ssao/false
```

**Örnek:**
```
.suragl.set.ssao/true
```

---

## 4. God Rays (Işın Işığı) — `.suragl.set.godrays`

Güneş ışığının sisli ortamda visible ışınları oluşturur.

```
.suragl.set.godrays/true   veya   .suragl.set.godrays/false
```

**Örnek:**
```
.suragl.set.godrays/true
```

---

## 5. LUT (Renk Tablosu) — `.suragl.set.lut`

Sahnenin genel renk tonunu değiştiren bir LUT uygular.

```
.suragl.set.lut/<lut_adi>
```

**Örnekler:**
```
.suragl.set.lut/dungeon_amber   # Mağara ambarı tonu
.suragl.set.lut/natural         # Doğal renk
.suragl.set.lut/cyberpunk       # Neon cyberpunk tonu
.suragl.set.lut/noir            # Siyah-beyaz film noir
.suragl.set.lut/warm_sunset     # Güneş battısı sıcaklığı
```

---

## 6. Kalite ve Render Ölçeği

### `.suragl.set.quality` — Render Kalitesi

```
.suragl.set.quality/<seviye>
```

**Seviyeler:** `low`, `medium`, `high`, `ultra`

**Örnek:**
```
.suragl.set.quality/ultra
```

### `.suragl.set.render_scale` — Render Ölçeği

Çözünürlük oranını ayarlar.

```
.suragl.set.render_scale/<oran>
```

**Örnekler:**
```
.suragl.set.render_scale/1.0   # Yerel çözünürlük
.suragl.set.render_scale/1.5   # Süper örnekleme (daha net)
.suragl.set.render_scale/0.75  # Daha düşük çözünürlük (performans)
```

---

## 7. Post-İşleme Efektleri Detaylı

### `.suragl.post.depth_of_field` — Derinlik Alanı

```
.suragl.post.depth_of_field/true   veya   .suragl.post.depth_of_field/false
```

### `.suragl.post.lens_flare` — Lens Flare

```
.suragl.post.lens_flare/true   veya   .suragl.post.lens_flare/false
```

### `.suragl.post.vhs_glitch` — VHS Bozulma Efsanesi

```
.suragl.post.vhs_glitch/<guc>
```

**Örnek:**
```
.suragl.post.vhs_glitch/0.3   # Hafif bozulma
.suragl.post.vhs_glitch/1.0   # Tam bozulma
```

---

## 8. Tam Post-İşleme Örneği

```
LABEL post_efekt_kurulum

# Kalite ve ölçek
.suragl.set.quality/ultra
.suragl.set.render_scale/1.2

# Bloom ve SSAO
.suragl.set.bloom/0.8
.suragl.set.ssao/true

# God rays ve LUT
.suragl.set.godrays/true
.suragl.set.lut/dungeon_amber

# Post zinciri
.suragl.set.post/cinematik

# Ek efektler
.suragl.post.depth_of_field/true
.suragl.post.lens_flare/true
.suragl.post.vhs_glitch/0.2

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 9. Post-İşleme Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.post` | `.suragl.set.post/efekt` | Post-processing zinciri |
| `.suragl.set.bloom` | `.suragl.set.bloom/guc` | Parlama gücü (0-2) |
| `.suragl.set.ssao` | `.suragl.set.ssao/true|false` | Ambient oklüzyon |
| `.suragl.set.godrays` | `.suragl.set.godrays/true|false` | Işın ışığı |
| `.suragl.set.lut` | `.suragl.set.lut/adi` | Renk tablosu |
| `.suragl.set.quality` | `.suragl.set.quality/seviye` | low/medium/high/ultra |
| `.suragl.set.render_scale` | `.suragl.set.render_scale/oran` | Render çözünürlük oranı |
| `.suragl.post.depth_of_field` | `.suragl.post.depth_of_field/true|false` | Derinlik effetti |
| `.suragl.post.lens_flare` | `.suragl.post.lens_flare/true|false` | Lens flare |
| `.suragl.post.vhs_glitch` | `.suragl.post.vhs_glitch/guc` | VHS bozulma |
