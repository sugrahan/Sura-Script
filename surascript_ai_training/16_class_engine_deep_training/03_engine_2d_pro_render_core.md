# Engine2D Pro — Render Core (Derin İnceleme)

**Modül:** `surascript/engine/engine2d_pro/render_core.py`  
**Kategori:** 4 (Engine / Render)  
**Amaç:** AI'nın Engine2D Pro render sistemini öğrenebilmesi, kare oluşturma, katmanlı çizim ve kamera viewport yönetimi.

---

## 1. Genel Mimari

`render_core.py`, Engine2D Pro'nun GPU hızlandırılmış 2D render motorudur. Çift arabellekli (double-buffering) rendering, katmanlı çizim (multi-layer), kamera viewport, frustum culling ve 60/120 FPS hedef kare hızı sağlar.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `RenderContext` | Render durumu: renk, blend modu, transform |
| `RenderLayer` | Tek bir çizim katmanı (background, midground, foreground, UI) |
| `RenderBatch` | Aynı texture'daki nesnelerin tek seferde çizimi (batch) |
| `Viewport` | Kamera görünüş alanı ve frustum culling |

---

## 2. Katmanlı Çizim (Multi-Layer Rendering)

Sahne 4 ana katmanda çizilir:

| Katman | İçerik | Sıra |
|--------|--------|------|
| `background` | Arka plan, gökyüzü, uzak nesneler | 1 (en alt) |
| `midground` | Oyuncular, düşmanlar, eşyalar | 2 |
| `foreground` | Ön plan nesneler, çizerler | 3 |
| `ui` | HUD, menüler, metinler | 4 (en üst) |

### Örnek: Katmanlı Çizim

```
LABEL layered_render

# Arka plan
.engine2d.render.layer/background
.engine2d.render.sprite/bakgrund,0,0

# Midground (oyun nesneleri)
.engine2d.render.layer/midground
.engine2d.render.sprite/hero,100,200
.engine2d.render.sprite/goblin,300,200

# Foreground
.engine2d.render.layer/foreground
.engine2d.render.sprite/kalkan,110,210

# UI (en üstte, kamera etkilenmez)
.engine2d.render.layer/ui
.engine2d.render.text/20,20,Can: $hp,bright_white

# Tüm katmanları ekrana aktar
.engine2d.render.present
.suragl.run.loop/60
EXIT
```

---

## 3. Kamera ve Viewport

### Frustum Culling

Ekran dışındaki nesneler çizilmez (performans için).

### Kamera Transform

```
.engine2d.camera.pos/x/y
.engine2d.camera.zoom/oran
.engine2d.camera.rotation/derece
.engine2d.camera.shake/şiddet/süre
```

---

## 4. Render Batch (Toplu Çizim)

Aynı texture'daki sprite'lar tek draw call'da çizilir. Bu, GPU üzerinden çok sayıda nesne çizildiğinde performansı büyük ölçüde artırır.

---

## 5. Hata Tespiti — Render

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Katman bulunamadı | Geçersiz katman adı | `background`, `midground`, `foreground`, `ui` kullan |
| Texture yok | Sprite yüklenmedi | Önce `.assets.register.sprite` ile kaydet |
| FPS düşük | Çok fazla draw call | `.engine2d.render.batch` kullan |
| EKran dışı çizim | Frustum culling kapalı | Kamera viewport'unu ayarla |

---

## 6. AI İçin Hızlı Komut Rehberi (Render)

```
.engine2d.render.layer/<background|midground|foreground|ui>
.engine2d.render.sprite/<adi>/<x>/<y>
.engine2d.render.text/<x>/<y>/<metin>/<renk>
.engine2d.render.box/<x>/<y>/<genislik>/<yukseklik>/<renk>
.engine2d.render.line/<x1>/<y1>/<x2>/<y2>/<renk>
.engine2d.render.circle/<x>/<y>/<yaricap>/<renk>
.engine2d.render.camera.pos/<x>/<y>
.engine2d.render.camera.zoom/<oran>
.engine2d.render.camera.shake/<şiddet>/<süre>
.engine2d.render.present
```
