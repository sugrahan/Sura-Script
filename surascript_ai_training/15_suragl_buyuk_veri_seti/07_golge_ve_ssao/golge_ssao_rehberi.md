# SuraGL — Gölge ve SSAO: Derinlik ve Gerçekçilik

**Modül:** `.suragl.shadow.softness`, `.suragl.ssr.enable`, `.suragl.set.ssao`  
**Kategori:** 4  
**Amaç:** 3D sahnenin gölgelerini, ekran uzayı yansıtımlarını ve ambient oklüzyonunu yapılandırmak.

---

## 1. Gölge Yumuşaklığı — `.suragl.shadow.softness`

Gölge kenarlarının keskinlik seviyesini ayarlar.

```
.suragl.shadow.softness/<0.0-1.0>
```

**Örnekler:**
```
.suragl.shadow.softness/0.0    # Keskin, sert gölge (gece)
.suragl.shadow.softness/0.3    # Hafif yumuşaklık
.suragl.shadow.softness/0.7    # Çok yumuşak gölge (sisli)
.suragl.shadow.softness/1.0    # Maksimum yumuşaklık
```

**Açıklama:** 0.0 değeri keskin gölgeler verir, 1.0 değeri gölgeleri büyük ölçüde yumuşatır. Yumuşak gölgeler daha gerçekçi görünür ancak daha fazla performans tüketir.

---

## 2. SSAO (Ekran Uzayı Ambient Oklüzyonu) — `.suragl.set.ssao`

Köşeler, dar alanlar ve nesne kenarlarında gerçekçi gölgeler yaratır.

```
.suragl.set.ssao/true   veya   .suragl.set.ssao/false
```

**Örnek:**
```
.suragl.set.ssao/true
```

**Açıklama:** Etkinleştirildiğinde, nesnelerin birbirine değiştiği noktalar ve iç köşeler daha koyu gölgelenir. Bu, sahneye derinlik hissi katar.

---

## 3. SSR (Ekran Uzayı Yansıtımları) — `.suragl.ssr.enable`

Yansıtımlı yüzeylerde (su, cam, metal) ekran uzayı yansımaları sağlar.

```
.suragl.ssr.enable/true   veya   .suragl.ssr.enable/false
```

**Örnek:**
```
.suragl.ssr.enable/true
```

**Açıklama:** Su yüzeyleri, cam camları ve parlak metal yüzeylerde çevresel yansımalar görünür olur.

---

## 4. Tam Gölge ve Yansıma Kurulumu

```
LABEL golge_ayarlari

# Keskin gölgeler (mağara teması)
.suragl.shadow.softness/0.2

# Ambient oklüzyon açık
.suragl.set.ssao/true

# Yansıtımlar açık (su ve cam için)
.suragl.ssr.enable/true

# Kalite
.suragl.set.quality/ultra

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 5. Gölge ve SSAO Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.shadow.softness` | `.suragl.shadow.softness/0.0-1.0` | Gölge kenar yumuşaklığı |
| `.suragl.set.ssao` | `.suragl.set.ssao/true|false` | Ambient oklüzyon |
| `.suragl.ssr.enable` | `.suragl.ssr.enable/true|false` | Ekran uzayı yansımaları |
