# SuraGL — Render Döngüsü, Kalite ve Performans

**Modül:** `.suragl.init`, `.suragl.render.frame`, `.suragl.run.loop`, `.suragl.set.quality`, `.suragl.set.render_scale`  
**Kategori:** 4  
**Amaç:** SuraGL 3D motorunu başlatmak, kareleri render etmek ve çalışma döngüsünü yönetmek.

---

## 1. SuraGL Başlatma — `.suragl.init`

3D motorunu başlatır ve render bağlamını oluşturur.

```
.suragl.init
```

**Örnek:**
```
.suragl.init
```

**Açıklama:** Bu komut çalıştırılmadan hiçbir 3D işlem yapılamaz. Tüm SuraGL komutlarından önce çağrılmalıdır.

---

## 2. Kare Render — `.suragl.render.frame`

Tek bir 3D karesini render eder.

```
.suragl.render.frame
```

**Açıklama:** Mevcut kamera, ışık, malzeme ve sahne ayarlarını kullanarak bir kare oluşturur ve ekrana çizer.

---

## 3. Çalışma Döngüsü — `.suragl.run.loop`

Sürekli render döngüsünü başlatır.

```
.suragl.run.loop/<fps>
```

**Örnekler:**
```
.suragl.run.loop/60    # 60 FPS
.suragl.run.loop/30    # 30 FPS (daha düşük performans gereksinimi)
.suragl.run.loop/144   # Yüksek FPS
```

**Açıklama:** Belirtilen FPS hızında sürekli olarak kareler render eder. Bu komut genellikle programın son bölümünde kullanılır.

---

## 4. Kalite Ayarları

### `.suragl.set.quality`

```
.suragl.set.quality/<seviye>
```

**Seviyeler:** `low`, `medium`, `high`, `ultra`

### `.suragl.set.render_scale`

```
.suragl.set.render_scale/<oran>
```

**Örnekler:**
```
.suragl.set.render_scale/1.0   # Yerel çözünürlük
.suragl.set.render_scale/1.5   # Süper örnekleme
.suragl.set.render_scale/0.5   # Düşük çözünürlük (hızlı)
```

---

## 5. Tam Render Döngüsü Örneği

```
LABEL suragl_ana_dongu

# 1. Motoru başlat
.suragl.init

# 2. Kamera
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/10/25
.surascript.3d.camera.look/0/0/0

# 3. Işık
.suragl.add.light/gunes/10/20/30
.suragl.light.set.color/gunes/255/255/255

# 4. Malzeme
.suragl.material.pbr/kutu_01/0.0/1.0

# 5. Post işleme
.suragl.set.bloom/0.5
.suragl.set.ssao/true

# 6. Kalite
.suragl.set.quality/high
.suragl.set.render_scale/1.0

# 7. Render döngüsü
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 6. Render Döngüsü Komut Özeti

| Komut | Biçim | Açıklama |
|-------|-------|----------|
| `.suragl.init` | `.suragl.init` | 3D motoru başlat |
| `.suragl.render.frame` | `.suragl.render.frame` | Tek kare render et |
| `.suragl.run.loop` | `.suragl.run.loop/fps` | Sürekli döngü |
| `.suragl.set.quality` | `.suragl.set.quality/seviye` | low/medium/high/ultra |
| `.suragl.set.render_scale` | `.suragl.set.render_scale/oran` | Render çözünürlük oranı |
