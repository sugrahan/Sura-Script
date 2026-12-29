# SuraGL — Global Illumination, SSR ve İleri Efektler

**Modül:** `.suragl.gi.enable`, `.suragl.ssr.enable`, `.suragl.set.post.vhs_glitch`, `.suragl.shader.ascii_mode`  
**Kategori:** 4  
**Amaç:** Işığın yüzeylerden yansımasını (GI), ekran uzayı yansıtımlarını (SSR) ve ileri görsel efektleri yapılandırmak.

---

## 1. Global Illumination — `.suragl.gi.enable`

Işık ışınlarının yüzeylerden yansıp çevredeki diğer nesnelere u etmesini sağlar.

```
.suragl.gi.enable/true   veya   .suragl.gi.enable/false
```

**Örnek:**
```
.suragl.gi.enable/true
```

**Açıklama:** Gerçekçi indirect lighting sağlar. Işık, duvardan yansıp karşısındaki nesneye uçar. Performans maliyeti yüksektir, `ultra` kalite ile birlikte kullanılmalıdır.

---

## 2. Screen Space Reflections — `.suragl.ssr.enable`

Yansıtımlı yüzeylerde (su, cam, metal) ekran uzayı yansımaları sağlar.

```
.suragl.ssr.enable/true   veya   .suragl.ssr.enable/false
```

**Örnek:**
```
.suragl.ssr.enable/true
```

**Açıklama:** Su, cam ve parlak metal yüzeylerde ortamın yansıması görünür olur.

---

## 3. VHS Glitch — `.suragl.post.vhs_glitch`

Retro VHS bozulma efektini uygular.

```
.suragl.post.vhs_glitch/<0.0-1.0>
```

**Örnekler:**
```
.suragl.post.vhs_glitch/0.0    # Kapalı
.suragl.post.vhs_glitch/0.3    # Hafif bozulma
.suragl.post.vhs_glitch/1.0    # Tam bozulma
```

---

## 4. ASCII Shader Modu — `.suragl.shader.ascii_mode`

3D sahneyi ASCII karakterlerle render eder.

```
.suragl.shader.ascii_mode/true   veya   .suragl.shader.ascii_mode/false
```

**Örnek:**
```
.suragl.shader.ascii_mode/true
```

**Açıklama:** Retro terminal görünümü veya hata ayıklama için kullanılır.

---

## 5. Tam İleri Efekt Kurulumu

```
LABEL ileri_efektler

# Global illumination açık
.suragl.gi.enable/true

# Ekran uzayı yansımaları açık
.suragl.ssr.enable/true

# VHS bozulma (retro geçiş sahnesi için)
.suragl.post.vhs_glitch/0.4

# ASCII modu kapalı
.suragl.shader.ascii_mode/false

# Kalite ultra
.suragl.set.quality/ultra

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 6. İleri Efekt Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.gi.enable` | `.suragl.gi.enable/true|false` | Global illumination |
| `.suragl.ssr.enable` | `.suragl.ssr.enable/true|false` | Ekran uzayı yansımaları |
| `.suragl.post.vhs_glitch` | `.suragl.post.vhs_glitch/0.0-1.0` | VHS bozulma gücü |
| `.suragl.shader.ascii_mode` | `.suragl.shader.ascii_mode/true|false` | ASCII render modu |
