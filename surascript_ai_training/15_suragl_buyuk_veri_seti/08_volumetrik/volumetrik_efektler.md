# SuraGL — Volumetrik Efektler: Sis, Işık ve Sıvı

**Modül:** `.suragl.volumetric.fog`, `.suragl.volumetric.light`, `.suragl.fluid.blood_pool`  
**Kategori:** 4  
**Amaç:** 3D sahneye volumetrik (hacimsel) sis, ışın ışığı ve sıvı efektleri eklemek.

---

## 1. Volumetrik Sis — `.suragl.volumetric.fog`

Normal sisten farklı olarak, hacimsel sis ışığa göre sichtbar olur ve ışın効果 yaratır.

```
.suragl.volumetric.fog/true   veya   .suragl.volumetric.fog/false
```

**Örnek:**
```
.suragl.volumetric.fog/true
```

**Açıklama:** Etkinleştirildiğinde, ışın ışığı (god rays) ile birlikte hacimsel sis görünür olur. Gece sahnesi veya mağara ortamı için ideal.

---

## 2. Volumetrik Işık — `.suragl.volumetric.light`

Işık kaynağının hacimsel olarak görünmesini sağlar. Işınlar nemli havada görünebilir.

```
.suragl.volumetric.light/true   veya   .suragl.volumetric.light/false
```

**Örnek:**
```
.suragl.volumetric.light/true
```

**Açıklama:** Işık kaynağının etrafında hacimsel bir parılma ve ışın efekti oluşur.

---

## 3. Sıvı Efektleri — `.suragl.fluid.blood_pool`

Sahneye sıvı havzaları ekler (ör: kan havzası, su çamuru).

```
.suragl.fluid.blood_pool/<x>/<y>
```

**Örnekler:**
```
.suragl.fluid.blood_pool/10/20
.suragl.fluid.blood_pool/0/0
.suragl.fluid.blood_pool/50/100
```

**Parametreler:**
- `x`: Havzanın yatay konumu
- `y`: Havzanın dikey konumu

**Açıklama:** Belirtilen koordinatlara bir sıvı havzası oluşturulur. Genellikle oyun olayları sonrasında (düşman yenildiğinde) kullanılır.

---

## 4. Tam Volumetrik Kurulumu

```
LABEL volumetrik_sahne

# Hacimsel sis açık
.suragl.volumetric.fog/true

# Hacimsel ışık açık
.suragl.volumetric.light/true

# Gökyüzü gece modu
.suragl.set.skybox/gecelik

# Işık ekle
.suragl.add.light/mum/5/5/5
.suragl.light.set.color/mum/255/200/150

# Sıvı havzası (örnek: mağara yerinde)
.suragl.fluid.blood_pool/0/0

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 5. Volumetrik Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.volumetric.fog` | `.suragl.volumetric.fog/true|false` | Hacimsel sis |
| `.suragl.volumetric.light` | `.suragl.volumetric.light/true|false` | Hacimsel ışık |
| `.suragl.fluid.blood_pool` | `.suragl.fluid.blood_pool/x/y` | Sıvı havzası |
