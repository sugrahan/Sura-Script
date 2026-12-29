# Engine2D Pro — Scene Core & World Core (Derin İnceleme)

**Modül:** `scene_core.py`, `world_core.py`  
**Kategori:** 4 (Engine / Dünya / Sahne)  
**Amaç:** AI'nın Engine2D Pro sahne yönetimi, dünya oluşturma, oda geçişleri ve prosedürel içerik üretimini öğrenebilmesi.

---

## 1. Scene Core — Sahne Yönetimi

Sahne (Scene), oyunun tek bir ekranı veya seviyesidir. Menü sahnesi, oyun sahnesi, bitiş ekranı gibi farklı senaryolar scene_core ile yönetilir.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `Scene` | Tek bir oyun sahnesi: nesneler, kamera, ışık, arka plan |
| `SceneManager` | Sahne geçişleri, yükleme, boşaltma, yığın (stack) yönetimi |
| `SceneNode` | Sahne içindeki hiyerarşik nesne (ebeveyn-çocuk ilişki) |

### Sahne Geçişi Akışı

```
1. Mevcut sahnedeki tüm nesneleri durdur
2. Yeni sahni belleğe yükle (preload varlıklar)
3. Kamera ve UI'ı sıfırla
4. Yeni sahni render etmeye başla
5. Eski sahni bellekten temizle (unload)
```

### Örnek: Menüden Oyuna Geçiş

```
LABEL scene_transition

# Menü sahnesini boşalt
.engine2d.scene.unload/menu

# Oyun sahnesini yükle
.engine2d.scene.load/gameplay_01

# Kamera sıfırla
.engine2d.camera.pos/400,300
.engine2d.camera.zoom/1.0

# Oyunu başlat
.engine2d.scene.start/gameplay_01

EXIT
```

---

## 2. World Core — Dünya Oluşturma

Dünya (World), çoklu chunk'lerden oluşan büyük bir oyun alanıdır. Prosedürel üretim, chunk yükleme/boşaltma ve biyom yönetimi burada yapılır.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `World` | Büyük oyun dünyası: chunk'lar, varlıklar, zaman |
| `Chunk` | Dünyanın küçük bir parçası (örnek: 32×32 kare) |
| `Biome` | Biyom tanımı: orman, çöl, mağara, kış |
| `WorldGenerator` | Prosedürel dünya üretici (perlin noise, cellular automata) |

### Chunk Yönetimi

Oyuncu hareket ettiğinde yalnızca çevresindeki chunk'lar bellekte tutulur (chunk culling).

```
LABEL world_setup

# Dünya oluştur
.world.create/dungeon_world,biome=dungeon,size=256,256

# Başlangıç chunk'ını yükle
.world.chunk.load/0,0
.world.chunk.load/1,0
.world.chunk.load/0,1
.world.chunk.load/1,1

# Oyuncu spawn et
.world.spawn.player/oyuncu,0,0

# Döngüde chunk'ları güncelle
LABEL world_loop
.world.chunk.update/oyuncu
.world.render/chunk_visible
.suragl.render.frame
.suragl.run.loop/60
GOTO world_loop
EXIT
```

---

## 3. Biyom ve Prosedürel Üretim

| Biyom | Özellik | Kullanım |
|-------|---------|----------|
| `dungeon` | Koyu, mağara, duvarlar | İç mekân |
| `forest` | Ağaçlar, yeşil, gölge | Açık mekân |
| `desert` | Kum, sıcak, az bitki | Açık mekân |
| `ice` | Buz, soğuk, muyunlu | Açık mekân |

Prosedürel üretim (perlin noise) ile belirli bir tohum (seed) ile tekrar edilebilir dünyalar oluşturulur.

```
.world.procgen.island/seed,12345,size,64
.world.procgen.dungeon/seed,67890,rooms,20
```

---

## 4. Hata Tespiti — Sahne ve Dünya

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Sahne bulunamadı | `.engine2d.scene.load` önce yok | Önce sahni tanımla |
| Chunk yükleme hatası | Koordinat sınır dışı | Dünya boyutunu kontrol et |
| Bellek şişmesi | Çok fazla chunk bellekte | Eski chunk'ları `.world.chunk.unload` ile temizle |

---

## 5. AI İçin Hızlı Komut Rehberi (Sahne/Dünya)

```
.engine2d.scene.create/<adi>
.engine2d.scene.load/<adi>
.engine2d.scene.unload/<adi>
.engine2d.scene.start/<adi>
.engine2d.scene.switch/<eski>/<yeni>
.world.create/<adi>/<biome>/<genislik>/<yukseklik>
.world.chunk.load/<x>/<y>
.world.chunk.unload/<x>/<y>
.world.chunk.update/<hedef>
.world.procgen.island/<seed>/<boyut>
.world.procgen.dungeon/<seed>/<oda_sayisi>
```
