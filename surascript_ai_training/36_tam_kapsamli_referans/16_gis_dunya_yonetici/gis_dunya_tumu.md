# GIS (Coğrafi Bilgi Sistemi) ve Dünya Yöneticisi — Tam Referans

**Modül:** `surascript/engine/turkey_mapper.py`, `surascript/engine/world_builder_core.py`, `surascript/engine/gis_importer/`  
**Kategori:** 4 (Dünya, Motor, 3D & CHUNK)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Coğrafi bilgi sistemi ve dünya yöneticisinin tümünü öğrenmek.

---

## 1. Turkey Mapper — Türkiye Harita Yöneticisi

### 1.1 Açıklama

Türkiye'nin 81 ilinin ve büyük ilçelerin harita verilerini yöneten sistem. WGS84 koordinat sistemi kullanır.

### 1.2 İl Listesi (Örnek)

| İl | Enlem | Boylam |
|----|-------|--------|
| Adana | 37.0000 | 35.3213 |
| Ankara | 39.9334 | 32.8597 |
| İstanbul | 41.0082 | 28.9784 |
| İzmir | 38.4192 | 27.1287 |
| Bursa | 40.1885 | 29.0610 |
| Antalya | 36.8969 | 30.7133 |

### 1.3 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.turkey.map.load/<il>` | İl haritasını yükle | `.turkey.map.load/Ankara` |
| `.turkey.map.region/<il>/<ilce>` | Bölge haritasını yükle | `.turkey.map.region/Ankara,Çankaya` |
| `.turkey.map.tile/<bolge>/<x>/<y>` | Parça haritası | `.turkey.map.tile/Ankara,0,0` |

---

## 2. World Builder — 2D ve 3D Dünya Yapıcı

### 2.1 2D Tilemap

#### Tile Türleri

| ID | Karakter | İsim | Renk | Katı | Kategori |
|----|----------|------|------|------|----------|
| 0 | ` ` | Boşluk | #0d1117 | Hayır | empty |
| 1 | `#` | Taş Duvar | #4c567a | Evet | wall |
| 2 | `.` | Taş Zemin | #25293d | Hayır | terrain |
| 3 | `,` | Çimen | #2d6a4f | Hayır | terrain |
| 4 | `~` | Su | #1d6fa5 | Evet | hazard |
| 5 | `=` | Köprü | #8b5a2b | Hayır | decor |
| 6 | `+` | Kilitli Kapı | #c8963e | Evet | decor |
| 7 | `/` | Açık Kapı | #7a5824 | Hayır | decor |
| 8 | `:` | Kum | #c2a878 | Hayır | terrain |
| 9 | `^` | Kaya | #6b705c | Evet | wall |
| 10 | `!` | Lav | #d62828 | Hayır | hazard |
| 11 | `T` | Ağaç | #1b4332 | Evet | wall |
| 12 | `B` | Tuğla Duvar | #9b2226 | Evet | wall |
| 13 | `I` | Buz | #72efdd | Hayır | terrain |
| 14 | `-` | Platform | #adb5bd | Evet | wall |

#### Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.tilemap.create/<adi>` | Harita oluştur | `.world.tilemap.create/harita_01` |
| `.world.tilemap.from_ascii/<adi>/<dosya>` | ASCII'den yükle | `.world.tilemap.from_ascii/harita_01,harita.txt` |
| `.world.tilemap.set_tile/<adi>/<x>/<y>/<tur>` | Kutu ayarla | `.world.tilemap.set_tile/harita_01,0,0,yer` |
| `.world.tilemap.set_solid/<adi>/<x>/<y>/<true|false>` | Katı ayarla | `.world.tilemap.set_solid/harita_01,0,0,true` |

### 2.2 3D World

#### Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.3d.create/<adi>` | 3D dünya oluştur | `.world.3d.create/dunya_01` |
| `.world.3d.heightmap/<adi>/<dosya>` | Yükseklik haritası | `.world.3d.heightmap/dunya_01,yukseklik.png` |
| `.world.3d.biome/<bolge>/<tipleri>` | Biyom ayarla | `.world.3d.biome/bolge_01,orman` |
| `.world.3d.foliage/<bolge>/<sayi>` | Bitki yeşilmesi | `.world.3d.foliage/bolge_01,100` |

---

## 3. GIS Importer

### 3.1 Desteklenen Formatlar

| Format | Açıklama |
|--------|----------|
| `.shp` | Shapefile |
| `.geojson` | GeoJSON |
| `.osm` | OpenStreetMap |
| `.tif` / `.tiff` | Görüntü |

### 3.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.gis.import/<dosya>` | GIS içe aktar | `.gis.import/harita.shp` |
| `.gis.crs.set/<kodu>` | CRS kodu | `.gis.crs.set/EPSG:4326` |
| `.gis.streaming.enable/<bolge>` | Akış etkinleştir | `.gis.streaming.enable/bolge_01` |

---

## 4. Tam Dünya Yönetimi Örneği

```
LABEL dunya_yonetici_ornek

# 1. 2D harita oluştur
.world.tilemap.create/ana_harita
.world.tilemap.from_ascii/ana_harita,harita.txt

# 2. Parçaları yükle
.world.chunk.load/0,0
.world.chunk.load/1,0
.world.chunk.load/0,1
.world.chunk.load/1,1

# 3. Türkiye haritası
.turkey.map.load/İstanbul
.turkey.map.region/İstanbul,Beşiktaş

# 4. 3D dünya
.world.3d.create/dunya_01
.world.3d.heightmap/dunya_01,yukseklik.png
.world.3d.biome/bolge_01,orman

# 5. GIS içe aktar
.gis.import/kent_harita.shp
.gis.crs.set/EPSG:4326

EXIT
```
