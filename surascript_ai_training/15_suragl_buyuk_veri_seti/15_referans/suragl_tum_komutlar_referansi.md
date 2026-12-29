# SuraGL — Tüm Komutlar Kapsamlı Referansı

**Modül:** SuraGL 3D Render Motoru  
**Kategori:** 4 (Dünya, Motor, 3D & CHUNK)  
**Yazar:** Supra  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)

---

## 1. Komut Listesi — Kategori Bazlı

### A. Başlatma ve Döngü

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.init` | `.suragl.init` | SuraGL 3D motorunu başlatır |
| `.suragl.render.frame` | `.suragl.render.frame` | Tek bir 3D karesi render eder |
| `.suragl.run.loop` | `.suragl.run.loop/<fps>` | Sürekli render döngüsü başlatır |

### B. Kamera

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.camera` | `.suragl.set.camera/<adi>` | Aktif kamerayı seçer |
| `.surascript.3d.camera.pos` | `.surascript.3d.camera.pos/x/y/z` | Kamera pozisyonunu ayarlar |
| `.surascript.3d.camera.look` | `.surascript.3d.camera.look/x/y/z` | Kamera bakış yönünü ayarlar |
| `.camera2d.follow` | `.camera2d.follow/nesne/x/y` | Kamerayı nesneye bağlar |
| `.camera2d.pos` | `.camera2d.pos/x/y` | 2D kamera konumu |
| `.camera2d.shake` | `.camera2d.shake/şiddet/süre` | Kamera titreşimi |
| `.camera2d.zoom` | `.camera2d.zoom/oran` | Yakınlaştırma oranı |

### C. Işıklandırma

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.add.light` | `.suragl.add.light/adi/x/y/z` | Yeni ışık kaynağı ekler |
| `.suragl.light.set.color` | `.suragl.light.set.color/adi/r/g/b` | Işık rengini ayarlar (0-255) |
| `.surascript.3d.light.sun` | `.surascript.3d.light.sun/x/y/z` | Yönlü güneş ışığı ekler |

### D. Malzeme ve PBR

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.material.pbr` | `.suragl.material.pbr/nesne/metal/puruztuluk` | PBR malzeme ayarları |
| `.suragl.material.emission` | `.suragl.material.emission/nesne/guc` | Kendine ait ışık gücü |
| `.suragl.material.tessellation` | `.suragl.material.tessellation/nesne/seviye` | Yüzey detay seviyesi |

### E. Post-İşleme

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.post` | `.suragl.set.post/efekt` | Post-processing zinciri |
| `.suragl.set.bloom` | `.suragl.set.bloom/guc` | Parlama gücü (0-2) |
| `.suragl.set.ssao` | `.suragl.set.ssao/true|false` | Ambient oklüzyon |
| `.suragl.set.godrays` | `.suragl.set.godrays/true|false` | Işın ışığı |
| `.suragl.set.lut` | `.suragl.set.lut/adi` | Renk tablosu |
| `.suragl.set.quality` | `.suragl.set.quality/seviye` | low/medium/high/ultra |
| `.suragl.set.render_scale` | `.suragl.set.render_scale/oran` | Render çözünürlük oranı |
| `.suragl.post.depth_of_field` | `.suragl.post.depth_of_field/true|false` | Derinlik efekti |
| `.suragl.post.lens_flare` | `.suragl.post.lens_flare/true|false` | Lens flare |
| `.suragl.post.vhs_glitch` | `.suragl.post.vhs_glitch/guc` | VHS bozulma gücü |

### F. Gökyüzü ve Çevre

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.set.skybox` | `.suragl.set.skybox/adi` | Gökyüzü tekstürü |
| `.suragl.set.scene_mode` | `.suragl.set.scene_mode/mod` | Sahne temas modu |
| `.suragl.set.fog` | `.suragl.set.fog/baslangic/bitis` | Sis mesafesi aralığı |
| `.suragl.shadow.softness` | `.suragl.shadow.softness/0.0-1.0` | Gölge yumuşaklığı |

### G. Gölge ve Yansıma

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.shadow.softness` | `.suragl.shadow.softness/0.0-1.0` | Gölge kenar yumuşaklığı |
| `.suragl.set.ssao` | `.suragl.set.ssao/true|false` | Ambient oklüzyon |
| `.suragl.ssr.enable` | `.suragl.ssr.enable/true|false` | Ekran uzayı yansımaları |

### H. Volumetrik Efektler

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.volumetric.fog` | `.suragl.volumetric.fog/true|false` | Hacimsel sis |
| `.suragl.volumetric.light` | `.suragl.volumetric.light/true|false` | Hacimsel ışık |
| `.suragl.fluid.blood_pool` | `.suragl.fluid.blood_pool/x/y` | Sıvı havzası |

### I. Shader ve İleri Efektler

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.shader.inject` | `.suragl.shader.inject/adi` | Özel shader yükle |
| `.suragl.shader.ascii_mode` | `.suragl.shader.ascii_mode/true|false` | ASCII render modu |
| `.suragl.gi.enable` | `.suragl.gi.enable/true|false` | Global illumination |

### J. Model ve Animasyon (SuraGL ile birlikte)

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

---

## 2. Kategori Hiyerarjisinde SuraGL'nın Yeri

SuraGL komutları **Kademe 4** (Dünya, Motor, 3D & CHUNK) içinde yer alır.

Doğru sıralama örneği:
```
.data.coin/50          # Kademe 1 (Veri)
.gameplay.set.hp/100   # Kademe 2 (Oyun)
.world.load.2d/maze_01 # Kademe 4 (Dünya) - SuraGL'den önce
.suragl.init           # Kademe 4 (SuraGL)
.suragl.render.frame   # Kademe 4 (SuraGL)
.ui.show_message/Merhaba # Kademe 9 (UI)
.runtime.loop/60       # Kademe 10 (Çalışma Zamanı)
```

---

## 3. Minimum SuraGL Şablonu

```
.suragl.init
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/10/25
.surascript.3d.camera.look/0/0/0
.suragl.add.light/gunes/10/20/30
.suragl.light.set.color/gunes/255/255/255
.suragl.render.frame
.suragl.run.loop/60
EXIT
```

---

## 4. Hızlı Başlangıç Çekişi (AI İçin)

Bir AI'nin SuraGL kod yazarken unutmaması gerekenler:

1. **İlk komut her zaman `.suragl.init` olmalı**
2. **Kamera seçildikten sonra konum ve bakış yönü ayarlanmalı**
3. **Işık önce eklenir, sonra rengi ayarlanır**
4. **Model önce spawn edilir, sonra pozisyonlandırılır ve malzeme atanır**
5. **`.suragl.render.frame` her karede çağrılmalı**
6. **`.suragl.run.loop/60` program sonuna yazılır**
7. **Kategori hiyerarjisine uygun sıralama izlenir**
