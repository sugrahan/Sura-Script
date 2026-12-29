# SuraGL — Shader Enjeksiyonu ve Özel Shader Modları

**Modül:** `.suragl.shader.inject`, `.suragl.shader.ascii_mode`, `.suragl.gi.enable`  
**Kategori:** 4  
**Amaç:** Özel shader kodlarını enjekte etmek, ASCII render modunu etkinleştirmek ve global aydınlatmayı yapılandırmak.

---

## 1. Shader Enjeksiyonu — `.suragl.shader.inject`

Özel bir shader kodunu render zincirine enjekte eder.

```
.suragl.shader.inject/<shader_adi>
```

**Örnekler:**
```
.suragl.shader.inject/neon_outline
.suragl.shader.inject/cell_shading
.suragl.shader.inject/thermal_vision
.suragl.shader.inject/xray_mode
```

**Açıklama:** `shader_adi`, önceden tanımlı veya özel bir shader tanımlayıcısıdır. Bu komut, render işlemlerinin nasıl yapılacağını değiştiren özel bir şader kodu yükler.

---

## 2. ASCII Modu — `.suragl.shader.ascii_mode`

3D sahneyi ASCII karakterlerle render eder (retro terminal görünümü).

```
.suragl.shader.ascii_mode/true   veya   .suragl.shader.ascii_mode/false
```

**Örnek:**
```
.suragl.shader.ascii_mode/true
```

**Açıklama:** Etkinleştirildiğinde, SuraGL 3D sahnesi ASCII karakterler kullanılarak çizilir. Bu, retro oyun görünümü veya hata ayıklama için kullanışlıdır.

---

## 3. Global Illumination — `.suragl.gi.enable`

Global ışınlandırma (GI) etkinleştirilir. Işıkların yüzeylerden yansıp diğer yüzelere u etmesi hesaplanır.

```
.suragl.gi.enable/true   veya   .suragl.gi.enable/false
```

**Örnek:**
```
.suragl.gi.enable/true
```

**Açıklama:** Gerçekçi ışık yansımaları sağlar ancak performans maliyeti yüksektir.

---

## 4. Tam Shader Kurulumu

```
LABEL shader_kurulum

# Özel shader yükle
.suragl.shader.inject/cell_shading

# ASCII modu kapalı (normal 3D render)
.suragl.shader.ascii_mode/false

# Global illumination açık
.suragl.gi.enable/true

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 5. Shader Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.shader.inject` | `.suragl.shader.inject/adi` | Özel shader yükle |
| `.suragl.shader.ascii_mode` | `.suragl.shader.ascii_mode/true|false` | ASCII render modu |
| `.suragl.gi.enable` | `.suragl.gi.enable/true|false` | Global illumination |
