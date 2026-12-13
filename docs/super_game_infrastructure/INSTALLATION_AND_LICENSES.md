# SUPER GAME — Kurulum, Bağımlılıklar ve Veri Lisans Rehberi

Bu belge, **SUPER GAME** serisinin beş projesi için SuraScript üzerinde kurulan ortak teknik üretim altyapısının ücretsiz araç kurulumlarını, Python bağımlılıklarını, desteklenen dosya formatlarını ve zorunlu açık veri lisans / atıf gereksinimlerini belgeler.

---

## 1. Yerel Sistem Durumu ve Araç Kurulumları (Ücretsiz & Açık Kaynak)

### A. Blender + BlenderGIS (`domlysz/BlenderGIS`)
- **Blender Resmi İndirme:** <https://www.blender.org/download/> (`winget id: BlenderFoundation.Blender`)
- **Minimum Blender Sürümü:** `v2.83` (Blender `4.x` ve `5.x` uyumluluğu BlenderGIS `v2.2.11`–`v2.2.15` ile doğrulanmıştır).
- **BlenderGIS Eklentisi:**
  - Kaynak & Sürümler: <https://github.com/domlysz/BlenderGIS/releases> (En güncel sürüm: **`v2.2.15`**)
  - Lisans: **GNU GPL v3.0** (<https://github.com/domlysz/BlenderGIS/blob/master/LICENSE>)
- **Kurulum Adımları:**
  1. Blender kurulduktan sonra yukarıdaki Releases sayfasından kaynak `.zip` dosyasını indirin.
  2. Blender içinde `Edit > Preferences > Add-ons > Install...` yolundan `.zip` arşivini seçin ve **BlenderGIS** eklentisini etkinleştirip tercihleri kaydedin (veya `BlenderGISBridge.install_blendergis_zip()` yardımcı metodunu kullanın).
  3. Eklenti tercihlerinden önbellek (cache) klasörünü belirleyin (`View3D > Tools > GIS` menüsü aktif olur).
  4. Çevrimdışı ortamda ilk açılışta `No ImageIO` hatası alınırsa, BlenderGIS Wiki FAQ belgesine göre `freeimage` kütüphanesi `BlenderGIS/core/lib/imageio/resources/freeimage/` altına konabilir.

### B. QGIS (`qgis.org` — Coğrafi Veri İşleme & `qgis_process` CLI)
- **Önerilen Uzun Süreli Sürüm (LTR):** **QGIS `3.44.15 'Solothurn'`**
- **En Güncel Sürüm:** **QGIS `4.2.3 'Belém do Pará'`**
- **Windows 64-bit Kurulum Bağlantıları (Tamamen Ücretsiz):**
  - OSGeo4W Ağ Kurucusu: <https://download.osgeo.org/osgeo4w/v2/osgeo4w-setup.exe> (`qgis-ltr` veya `qgis`)
  - Çevrimdışı LTR MSI: <https://download.qgis.org/downloads/QGIS-OSGeo4W-3.44.15-2.msi>
  - Çevrimdışı Güncel MSI: <https://download.qgis.org/downloads/QGIS-OSGeo4W-4.2.3-2.msi>
- **Lisans:** **GNU GPL v2 veya üzeri (`GPLv2+`)** (<https://qgis.org/license/>)
- **Headless CLI Kullanımı:** `qgis_process` (`QT_QPA_PLATFORM=offscreen`) ile `Sura World Framework` içindeki `QGISBridge` sınıfı katman yeniden projeksiyonu (`native:reprojectlayer`) ve format dönüşümü başlatabilir.

### C. Python Bağımlılıkları
Mevcut çekirdek Python çalışma zamanında (`3.12`) tüm altı `surascript.frameworks.*` modülü **harici ücretli veya ek paket zorunluluğu olmadan** yalnızca şu yerleşik / ücretsiz paketlerle tam çalışır:
- `numpy`, `Pillow (PIL)`, `pyglet`, `pygame`
- Standart kütüphane: `sqlite3` (OGC GeoPackage `.gpkg` okuyucu/yazıcı), `json` (GeoJSON & Save), `urllib` (OSM), `gzip`, `hashlib`, `tracemalloc`

> **Not:** `Blender` ve `QGIS` ikili dosyaları bu geliştirme makinesinde kurulu olmadığı için `BlenderGISBridge` ve `QGISBridge` durum denetiminde bunu dürüstçe `installed: False` olarak raporlar; kurulum yapıldığında otomatik algılanırlar.

---

## 2. Desteklenen Formatlar (Kaynak Kodundan Doğrulanmış)

- **3D Model & Sahne Yükleyiciler (`surascript/engine/suragl/model_loader.py` & `ModelImporterValidator`):**
  - Mesh: `.obj`, `.mtl`, `.gltf`, `.glb`, `.s3d`, `.blend` (Blender headless veya yerleşik saf Python ayrıştırıcı), `.vrm`, `.fbx`
  - Doku (Texture): `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tga`, `.dds`, `.webp`, `.tif`, `.tiff`
  - Animasyon: `.anim`, `.json`, `.s3d`, `.gltf`, `.glb`, `.fbx`, `.bvh`
  - PBR Kanalları: `diffuse`, `normal`, `roughness`, `metallic`, `ao`, `emission`, `height`, `opacity`
- **GIS & Harita Formatları (`surascript/frameworks/sura_world/gis_formats.py`):**
  - **GeoJSON (`.geojson` / `.json`)** — okuma ve yazma
  - **OGC GeoPackage (`.gpkg`)** — SQLite + GeoPackage Binary WKB ile okuma ve yazma (Point, LineString, Polygon)
  - **GeoTIFF (`.tif` / `.tiff`) & WorldFile (`.tfw`, `.pgw`, `.jgw`, `.wld`)** — GeoTIFF etiketleri (`33550`, `33922`, `34735`) + Pillow raster okuma

---

## 3. Açık Veri Lisansları ve Zorunlu Atıf Metinleri

| Veri Kaynağı | Lisans | Ticari Kullanım | Zorunlu Atıf / Kaynakça Metni |
|---|---|---|---|
| **OpenStreetMap (OSM)** | **ODbL 1.0** | Evet | `© OpenStreetMap contributors` ve tıklanabilir/görünür bağlantı: `https://www.openstreetmap.org/copyright` |
| **Copernicus DEM (`GLO-30` / `GLO-90`)** | **ESA CCM User License (Ücretsiz)** | Evet | `produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved` (DOI: `https://doi.org/10.5270/ESA-c5d3d65`) |
| **NASA SRTM (`SRTMGL1 V003`)** | **CC0 (Kamu Malı)** | Evet | `NASA JPL. (2013). NASA Shuttle Radar Topography Mission Global 1 arc second [Data set]. NASA LP DAAC. https://doi.org/10.5067/MEASURES/SRTM/SRTMGL1.003` |
| **Open-Meteo Elevation API (`GLO-90`)** | **CC BY 4.0** | **Hayır** (Ücretsiz sürüm yalnızca ticari olmayan kullanım `<10.000` istek/gün) | `Elevation data by Open-Meteo.com (https://open-meteo.com/) / Copernicus GLO-90` |

> **Önemli Ticari Uyarı:** Ticari oyun sürümlerinde ücretsiz yükseklik verisi için **Open-Meteo ücretsiz API yerine** doğrudan **Copernicus DEM (`GLO-30`/`GLO-90`)** veya **NASA SRTM (`CC0`)** GeoTIFF dosyaları kullanılmalıdır.
