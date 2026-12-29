# Frameworks — Tam Referans

**Modül:** `surascript/frameworks/`  
**Kategori:** 4 (Dünya, Motor, 3D & CHUNK)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraScript framework sisteminin tüm modüllerini öğrenmek.

---

## 1. Framework Listesi

| Klasör | Bileşen | Açıklama |
|--------|---------|----------|
| `sura_asset_pipeline` | Varlık Boru Hattı | Varlık yönetimi, boru hattı, prosedürel varlık |
| `sura_environment` | Ortam | Ortam yönetimi |
| `sura_performance` | Performans | Performans izleme ve optimizasyon |
| `sura_save` | Kayıt | Kayıt yönetimi |
| `sura_vehicle` | Araç | Fizik, trafik, AV |
| `sura_world` | Dünya | BlenderGIS köprüsü, CRS, GIS formatları, akış, şehri geometri |

---

## 2. Sura Asset Pipeline

### 2.1 Modüller

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `asset_library.py` | Varlık Kütüphanesi | Varlık kayıt ve yönetimi |
| `pipeline.py` | Boru Hattı | Varlık işleme boru hattı |
| `procedural_assets.py` | Prosedürel Varlık | Prosedürel varlık üretimi |

### 2.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.asset.pipeline.build/<veri>` | Boru hattı çalıştır | `.asset.pipeline.build/veri_dosyasi` |
| `.asset.library.add/<adi>/<yol>` | Varlık ekle | `.asset.library.add/kutu,assets/kutu.png` |
| `.asset.procedural.generate/<tip>` | Prosedürel üret | `.asset.procedural.generate/oroman` |

---

## 3. Sura Environment — Ortam Yönetimi

### 3.1 Modüller

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `environment.py` | Ortam | Ortam yönetimi |

### 3.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.environment.set/<anahtar>/<deger>` | Ortam değişkeni ayarla | `.environment.set/gun_isigi,0.8` |
| `.environment.get/<anahtar>` | Ortam değişkeni oku | `.environment.get/gun_isigi` |

---

## 4. Sura Performance — Performans

### 4.1 Modüller

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `performance.py` | Performans | Performans izleme ve optimizasyon |

### 4.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.performance.monitor/<metrik>` | Performans izle | `.performance.monitor/fps` |
| `.performance.optimize/<hedef>` | Performans optimize et | `.performance.optimize/60fps` |
| `.performance.benchmark/<test>` | Karşılaştırma testi | `.performance.benchmark/astar` |

---

## 4. Sura Save — Kayıt Yönetimi

### 4.1 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.save.create/<slot>` | Kayıt oluştur | `.save.create/slot1` |
| `.save.load/<slot>` | Kayıt yükle | `.save.load/slot1` |
| `.save.delete/<slot>` | Kayıt sil | `.save.delete/slot1` |
| `.save.list` | Kayıtları listele | `.save.list` |

---

## 5. Sura Vehicle — Araç ve Trafik

### 5.1 Modüller

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `physics.py` | Fizik | Araç fizik sistemi |
| `traffic_and_av.py` | Trafik ve AV | Trafik ve otonom araç |

### 5.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.vehicle.create/<tip>/<x>/<y>` | Araç oluştur | `.vehicle.create/araba,0,0` |
| `.vehicle.physics/<adi>/<agirlik>` | Araç fizik ayarı | `.vehicle.physics/araba,1500` |
| `.traffic.simulate/<sehir>` | Trafik simülasyonu | `.traffic.simulate/istanbul` |

---

## 6. Sura World — Dünya ve Coğrafya

### 6.1 Modüller

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `blendergis_bridge.py` | BlenderGIS Köprüsü | Blender ve GIS entegrasyonu |
| `crs.py` | CRS | Koordinat Referans Sistemi |
| `gis_formats.py` | GIS Formatları | GIS dosya formatları |
| `streaming.py` | Akış | Veri akışı yönetimi |
| `urban_geometry.py` | Şehri Geometrisi | Kentsel geometri |

### 6.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.crs.set/<kodu>` | CRS kodu ayarla | `.world.crs.set/EPSG:4326` |
| `.world.gis.import/<dosya>` | GIS içe aktar | `.world.gis.import/harita.shp` |
| `.world.urban.generate/<sehir>` | Kent geometri üret | `.world.urban.generate/istanbul` |
| `.world.streaming.enable/<bolge>` | Akışı etkinleştir | `.world.streaming.enable/bolge_01` |
