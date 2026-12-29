# SuraGL — Malzeme ve PBR: Tür Seçimi ve Uygulama

**Modül:** `.suragl.material.pbr`, `.suragl.material.emission`, `.suragl.material.tessellation`  
**Kategori:** 4  
**Amaç:** 3D modellerin yüzey özelliklerini (metaliklik, pürüzlülük, emissive, tessellation) yapılandırmak.

---

## 1. PBR Malzeme — `.suragl.material.pbr`

Fiziksel tabanlı render (PBR) malzeme ayarları yapılır. Metalik ve pürüzlülük değerleri 0.0 ile 1.0 arasındadır.

```
.suragl.material.pbr/<nesne_adi>/<metaliklik>/<puruztuluk>
```

**Örnekler:**
```
.suragl.material.pbr/kutu_01/0.0/1.0      # Mat plastik (non-metal, rough)
.suragl.material.pbr/altin_kalkan/1.0/0.2 # Parlak altın (metal, smooth)
.suragl.material.pbr/demir_kilic/0.9/0.4  # Demir (metal, medium rough)
.suragl.material.pbr/cam_pencere/0.1/0.1  # Cam (non-metal, very smooth)
.suragl.material.pbr/oron_duvari/0.0/0.8  # Orman duvarı (non-metal, rough)
```

**Parametreler:**
- `metaliklik`: 0.0 (dielektrik/non-metal) → 1.0 (metal)
- `puruztuluk`: 0.0 (ayna gibi düz) → 1.0 (çok pürüzlü)

---

## 2. Emissive (Kendine Ait Işık) — `.suragl.material.emission`

Bir nesnenin kendi ışığından parlamasını sağlar. Değer 0.0 ile 1.0 arasındadır.

```
.suragl.material.emission/<nesne_adi>/<guc>
```

**Örnekler:**
```
.suragl.material.emission/neon_tableta/0.5   # Hafif parılama
.suragl.material.emission/lava/1.0            # Maksimum parılama
.suragl.material.emission/telefon_ekrani/0.3  # Ekran parıltısı
.suragl.material.emission/mum/0.2             # Hafif ışık
```

**Açıklama:** Emissive değer 0 ise parılma yok, 1 ise maksimum kendi ışığı. Bu, nesnenin çevresine ışık dökmez; sadece kendisi görünür olarak parlar.

---

## 3. Tessellation (Yüzey Bölünmesi) — `.suragl.material.tessellation`

Nesnenin yüzey poligon sayısını artırarak daha detaylı görünüm sağlar. Değer 1 ile 16 arasındadır.

```
.suragl.material.tessellation/<nesne_adi>/<seviye>
```

**Örnekler:**
```
.suragl.material.tessellation/kutu_01/1    # Normal (eks tessellation)
.suragl.material.tessellation/aran_yeri/4   # Orta detay
.suragl.material.tessellation/karakter_yuzu/16 # Maksimum detay
```

**Açıklama:** Yüksek tessellation değeri daha iyi görüntü verir ama daha çok GPU gücü tüketir.

---

## 4. Malzeme Zinciri Örneği

```
LABEL malzeme_hazirla

# Kutu: Mat plastik
.suragl.material.pbr/kutu_01/0.0/1.0

# Altın kalkan: Parlak metal
.suragl.material.pbr/altin_kalkan/1.0/0.2

# Neon tableta: Parlıyor
.suragl.material.emission/neon_tableta/0.8

# Karakter yüzü: Yüksek detay
.suragl.material.tessellation/karakter_yuzu/16

EXIT
```

---

## 5. Malzeme Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.material.pbr` | `.suragl.material.pbr/nesne/metal/puruztuluk` | PBR malzeme ayarları |
| `.suragl.material.emission` | `.suragl.material.emission/nesne/guc` | Kendine ait ışık gücü |
| `.suragl.material.tessellation` | `.suragl.material.tessellation/nesne/seviye` | Yüzey detay seviyesi |
