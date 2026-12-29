# SuraGL — Tam 3D Render Motoru Referansı

**Modül:** `surascript/engine/suragl/`  
**Kategori:** 4 (Dünya, Motor, 3D & CHUNK)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraGL'in tüm bileşenlerini, komutlarını ve iç çalışmalarını derinlemesine öğrenmek.

---

## 1. Genel Mimari

SuraGL, Pyglet ve OpenGL (GLSL 330 Core Profile) üzerine inşa edilmiş donanım hızlandırılmış 3D render motorudur. Deferred rendering, raymarching, PBR, SSAO, volumetrik ışık, bloom, tone mapping ve hibrit ASCII modunu destekler.

### Temel Bileşenler

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `suragl_engine.py` | SuraGL Engine | Ana motor: başlatma, render döngüsü, shader yönetimi, frame buffer |
| `camera.py` | Camera3D | 3D kamera: Model/View/Projection matrisleri, 6DOF, raycast |
| `gl_shaders.py` | Shader Suite | GLSL 330 shader'ları: raymarching, PBR, SSAO, bloom, tone mapping, ASCII |
| `lighting.py` | Lighting | PointLight, DirectionalLight, LightingEnvironment, PBR malzeme |
| `gbuffer.py` | GBuffer | Deferred rendering MRT: Albedo, Normal, Position, Material |
| `model_loader.py` | Model Loader | OBJ, glTF, glB, S3D model yükleme, animasyon, multi-texture |

---

## 2. Kamera Sistemi — `.suragl.set.camera` ve `.surascript.3d.camera.*`

### 2.1 Kamera Seçimi

```
.suragl.set.camera/<kamera_adi>
```

**Örnek:**
```
.suragl.set.camera/ana_kamera
.suragl.set.camera/fps_kamerasi
.suragl.set.camera/sinematic_kamera
```

### 2.2 Kamera Pozisyonu

```
.surascript.3d.camera.pos/<x>/<y>/<z>
```

**Örnek:**
```
.surascript.3d.camera.pos/0/10/25
.surascript.3d.camera.pos/-5/3/15
.surascript.3d.camera.pos/$oyuncu_x/$oyuncu_y/$oyuncu_z
```

### 2.3 Kamera Bakış Yönü

```
.surascript.3d.camera.look/<x>/<y>/<z>
```

**Örnek:**
```
.surascript.3d.camera.look/0/0/0
.surascript.3d.camera.look/$hedef_x/$hedef_y/$hedef_z
```

### 2.4 Kamera Takip (2D/3D Karma)

```
.camera2d.follow/<hedef_nesne>/<ofset_x>/<ofset_y>
```

**Örnek:**
```
.camera2d.follow/oyuncu,5,8
```

### 2.5 Kamera Yakınlaştırma

```
.camera2d.zoom/<oran>
```

**Örnek:**
```
.camera2d.zoom/1.5
```

### 2.6 Kamera Sallama

```
.camera2d.shake/<şiddet>/<süre_ms>
```

**Örnek:**
```
.camera2d.shake/8/300
```

---

## 3. Işıklandırma Sistemi

### 3.1 Işık Kaynağı Ekleme

```
.suragl.add.light/<isik_adi>/<x>/<y>/<z>
```

**Örnek:**
```
.suragl.add.light/ana_gunes/10/20/30
.suragl.add.light/mum/5/5/5
```

### 3.2 Işık Rengi

```
.suragl.light.set.color/<isik_adi>/<r>/<g>/<b>
```

**Örnek:**
```
.suragl.light.set.color/ana_gunes/255/255/255
.suragl.light.set.color/mum/255/200/150
```

### 3.3 Güneş Işığı (Directional Light)

```
.surascript.3d.light.sun/<x>/<y>/<z>
```

**Örnek:**
```
.surascript.3d.light.sun/1/1/1
.surascript.3d.light.sun/-1/0.5/-1
```

### 3.4 Işık Türleri Karşılaştırması

| Tür | Komut | Kullanım | Gölge | Renk |
|-----|-------|----------|-------|------|
| Nokta ışığı | `.suragl.add.light` | Lamba, mum | Evet | `.suragl.light.set.color` |
| Güneş ışığı | `.surascript.3d.light.sun` | Açık mekan | Evet | Beyaz (sabit) |

---

## 4. Malzeme ve PBR

### 4.1 PBR Malzeme

```
.suragl.material.pbr/<nesne>/<metaliklik>/<puruztuluk>
```

**Değer aralığı:** metaliklik 0.0-1.0, puruztuluk 0.0-1.0

**Örnek:**
```
.suragl.material.pbr/kutu/0.0/1.0      # Mat plastik
.suragl.material.pbr/altin/1.0/0.2     # Parlak metal
.suragl.material.pbr/cam/0.1/0.1       # Cam
```

### 4.2 Emissive (Kendine Ait Işık)

```
.suragl.material.emission/<nesne>/<guc>
```

**Örnek:**
```
.suragl.material.emission/neon/0.8
.suragl.material.emission/lava/1.0
```

### 4.3 Tessellation

```
.suragl.material.tessellation/<nesne>/<seviye>
```

**Örnek:**
```
.suragl.material.tessellation/yuz/16
```

---

## 5. Post-İşleme Efektleri

### 5.1 Bloom

```
.suragl.set.bloom/<guc>
```

### 5.2 SSAO

```
.suragl.set.ssao/true   veya   .suragl.set.ssao/false
```

### 5.3 God Rays

```
.suragl.set.godrays/true   veya   .suragl.set.godrays/false
```

### 5.4 LUT (Renk Tablosu)

```
.suragl.set.lut/<lut_adi>
```

**Seçenekler:** `dungeon_amber`, `natural`, `cyberpunk`, `noir`, `warm_sunset`

### 5.5 Kalite

```
.suragl.set.quality/<low|medium|high|ultra>
```

### 5.6 Render Ölçeği

```
.suragl.set.render_scale/<oran>
```

### 5.7 Diğer Post Efektleri

| Komut | Açıklama |
|-------|----------|
| `.suragl.post.depth_of_field/true\|false` | Derinlik efekti |
| `.suragl.post.lens_flare/true\|false` | Lens flare |
| `.suragl.post.vhs_glitch/<0.0-1.0>` | VHS bozulma |
| `.suragl.shadow.softness/<0.0-1.0>` | Gölge yumuşaklığı |
| `.suragl.ssr.enable/true\|false` | Ekran uzayı yansımaları |
| `.suragl.gi.enable/true\|false` | Global illumination |
| `.suragl.volumetric.fog/true\|false` | Hacimsel sis |
| `.suragl.volumetric.light/true\|false` | Hacimsel ışık |
| `.suragl.shader.ascii_mode/true\|false` | ASCII render modu |
| `.suragl.shader.inject/<adi>` | Özel shader |
| `.suragl.fluid.blood_pool/<x>/<y>` | Sıvı havzası |

---

## 6. Render Döngüsü

### 6.1 Başlatma

```
.suragl.init
```

### 6.2 Tek Kare Render

```
.suragl.render.frame
```

### 6.3 Çalışma Döngüsü

```
.suragl.run.loop/<fps>
```

**Örnek:**
```
.suragl.run.loop/60
.suragl.run.loop/144
```

---

## 7. 3D Nesne ve Model

### 7.1 Model İçe Aktarma

```
.model.import/<dosya_yolu>
```

**Örnek:**
```
.model.import/karakter.obj
.model.import/dusman.fbx
.model.import/kale.glb
```

### 7.2 Model Oluşturma

```
.model.spawn/<nesne_adi>
```

### 7.3 Küp Oluşturma

```
.surascript.3d.spawn.cube/<nesne_adi>
```

### 7.4 Dönüşümler

| Komut | Açıklama |
|-------|----------|
| `.surascript.3d.move/<nesne>/x/y/z` | Pozisyon |
| `.surascript.3d.rotate/<nesne>/x/y/z` | Rotasyon |
| `.surascript.3d.scale/<nesne>/x/y/z` | Ölçek |
| `.model.position/<nesne>/x/y/z` | Pozisyon (alias) |
| `.model.rotate/<nesne>/x/y/z` | Rotasyon (alias) |
| `.model.scale/<nesne>/x/y/z` | Ölçek (alias) |

### 7.5 Malzeme ve Renk

| Komut | Açıklama |
|-------|----------|
| `.model.set.material/<nesne>/<malzeme>` | Malzeme ata |
| `.model.set.color/<nesne>/<renk>` | Renk ata |

### 7.6 Animasyon

| Komut | Açıklama |
|-------|----------|
| `.model.anim.play/<nesne>/<anim>` | Animasyonu oynat |
| `.model.anim.pause/<nesne>` | Durdur |
| `.model.anim.stop/<nesne>` | Tamamen durdur |
| `.model.anim.crossfade/<saniye>` | Geçiş süresi |
| `.model.anim.speed/<nesne>/<oran>` | Animasyon hızı |

---

## 8. Tam SuraGL Örnek Programı

```
LABEL suragl_tam_ornek

# 1. Motor başlat
.suragl.init

# 2. Kamera
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/12/30
.surascript.3d.camera.look/0/0/0

# 3. Işık
.suragl.add.light/gunes/10/20/30
.suragl.light.set.color/gunes/255/255/255
.suragl.add.light/mum/5/5/5
.suragl.light.set.color/mum/255/200/150

# 4. Model
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01/0/0/0
.surascript.3d.rotate/kutu_01/0/45/0
.surascript.3d.scale/kutu_01/2/2/2

.model.import/karakter.obj
.model.spawn/karakter_01
.model.position/karakter_01/0/0/0
.model.set.material/karakter_01/metalik
.model.set.color/karakter_01/gri

# 5. Çevre
.suragl.set.skybox/gecelik
.suragl.set.scene_mode/dungeon
.suragl.set.fog/5/100
.suragl.shadow.softness/0.6
.suragl.set.ssao/true

# 6. Post işleme
.suragl.set.bloom/0.7
.suragl.set.godrays/true
.suragl.set.lut/dungeon_amber
.suragl.set.post/cinematik

# 7. Kalite
.suragl.set.quality/high
.suragl.set.render_scale/1.0

# 8. Render
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 9. SuraGL Hata Tespiti

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Motor başlatılmadı | `.suragl.init` eksik | Önce init çağır |
| Kamera seçilmedi | `.suragl.set.camera` eksik | Kamera seçilmeli |
| Işık görünmüyor | `.suragl.add.light` eksik | Önce ışık ekle |
| Model görünmüyor | `.model.spawn` eksik | Önce spawn et |
| Render çıkmıyor | `.suragl.render.frame` yok | Döngüde çağır |
| Kategori ihlali | SuraGL (kademe 4) önce UI (kademe 9) | Sıralamaya dikkat et |
