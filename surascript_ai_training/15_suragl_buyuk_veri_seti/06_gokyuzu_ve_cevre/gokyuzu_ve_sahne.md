# SuraGL — Gökyüzü, Sahne Modu ve Çevre

**Modül:** `.suragl.set.skybox`, `.suragl.set.scene_mode`, `.suragl.set.fog`, `.suragl.set.shadow.softness`  
**Kategori:** 4  
**Amaç:** 3D sahnenin ortam çevresini, gökyüzünü, sisli efektini ve gölge yumuşaklığını yapılandırmak.

---

## 1. Gökyüzü — `.suragl.set.skybox`

Sahnenin arkaplan gökyüzü tekstürünü belirler.

```
.suragl.set.skybox/<skybox_adi>
```

**Örnekler:**
```
.suragl.set.skybox/gecelik       # Gece gölgesi
.suragl.set.skybox/gunesli       # Güneşli gündüz
.suragl.set.skybox/bulutlu       # Bulutlu gökyüzü
.suragl.set.skybox/mağara        # Yeraltı/mağara ortamı
.suragl.set.skybox/uzay          # Uzay gezegeni
.suragl.set.skybox/orlando       # Orman gökyüzü
```

---

## 2. Sahne Modu — `.suragl.set.scene_mode`

Sahnenin genel temasını ve render mode'unu belirler.

```
.suragl.set.scene_mode/<mod>
```

**Örnekler:**
```
.suragl.set.scene_mode/dungeon   # Mağara / zon temas
.suragl.set.scene_mode/outdoor   # Açık mekan
.suragl.set.scene_mode/indoor    # Kapalı mekan
.suragl.set.scene_mode/cyberpunk # Cyberpunk temas
.suragl.set.scene_mode/noir      # Siyah-beyaz temas
```

---

## 3. Sis (Fog) — `.suragl.set.fog`

Sahne uzaklaştıkça görünürlüğü azalan sis efekti ekler.

```
.suragl.set.fog/<baslangic_mesafe>/<bitis_mesafe>
```

**Örnekler:**
```
.suragl.set.fog/0.1/100    # Hafif sis, uzun mesafe
.suragl.set.fog/10/50      # Yoğun sis, kısa mesafe
.suragl.set.fog/5/200      # Orta sis
```

**Parametreler:**
- `baslangic_mesafe`: Sis başlangıç mesafesi
- `bitis_mesafe`: Sis tam görünürlük kapanış mesafesi

---

## 4. Gölge Yumuşaklığı — `.suragl.shadow.softness`

Gölgelerin kenarlarının ne kadar yumuşak olacağını ayarlar.

```
.suragl.shadow.softness/<deger>
```

**Örnekler:**
```
.suragl.shadow.softness/0.0   # Keskin gölge
.suragl.shadow.softness/0.5   # Orta yumuşaklık
.suragl.shadow.softness/1.0   # Çok yumuşak gölge
```

**Değer aralığı:** 0.0 ile 1.0

---

## 5. Tam Çevre Kurulumu Örneği

```
LABEL cevre_kurulumu

# Gökyüzü ve tema
.suragl.set.skybox/gecelik
.suragl.set.scene_mode/dungeon

# Sis efekti
.suragl.set.fog/5/100

# Gölge yumuşaklığı
.suragl.shadow.softness/0.6

# Kalite
.suragl.set.quality/high

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 6. Çevre Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.skybox` | `.suragl.set.skybox/adi` | Gökyüzü tekstürü |
| `.suragl.set.scene_mode` | `.suragl.set.scene_mode/mod` | Sahne temas modu |
| `.suragl.set.fog` | `.suragl.set.fog/baslangic/bitis` | Sis mesafesi aralığı |
| `.suragl.shadow.softness` | `.suragl.shadow.softness/0.0-1.0` | Gölge yumuşaklığı |
