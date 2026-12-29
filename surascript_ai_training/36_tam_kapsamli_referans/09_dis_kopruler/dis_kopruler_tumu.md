# Dış Köprüler — Tam Referans

**Modül:** `surascript/engine/external_bridges/`  
**Kategori:** 4 (Engine / External)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Harici yazılım köprülerinin tümünü öğrenmek.

---

## 1. Köprü Listesi

| Dosya | Yazılım | Açıklama |
|-------|---------|----------|
| `blender_bridge.py` | Blender | 3D model ve sahne entegrasyonu |
| `makehuman_bridge.py` | MakeHuman | Karakter modelleme entegrasyonu |
| `mixamo_bridge.py` | Mixamo | Animasyon entegrasyonu |
| `vroid_bridge.py` | VRoid | VR karakter entegrasyonu |

---

## 2. Blender Köprüsü

### 2.1 Açıklama

Blender 3D modelleme yazılımı ile SuraScript arasında veri alışverişi sağlar.

### 2.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.blender.import/<dosya>` | Blender modelini içe aktar | `.blender.import/karakter.blend` |
| `.blender.export/<nesne>/<dosya>` | Nesneyi Blender'a dışa aktar | `.blender.export/karakter,cikti.blend` |
| `.blender.sync/<sahne>` | Sahne senkronizasyonu | `.blender.sync/ana_sahne` |

### 2.3 Desteklenen Formatlar

- `.blend` — Blender proje dosyası
- `.obj` — Wavefront obje
- `.fbx` — Autodesk FBX
- `.glb` / `.gltf` — Binary glTF

---

## 3. MakeHuman Köprüsü

### 3.1 Açıklama

MakeHuman karakter modelleme yazılımı ile SuraScript arasında veri alışverişi sağlar.

### 3.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.makehuman.import/<dosya>` | MakeHuman karakterini içe aktar | `.makehuman.import/karakter.mhx` |
| `.makehuman.pose/<karakter>/<poz>` | Karakter pozunu ayarla | `.makehuman.pose/karakter_01,duygu` |

### 3.3 Desteklenen Özellikler

- Karakter modellemesi
- Poz animasyonu
- Mimik kontrolü
- Giygi değişimi

---

## 4. Mixamo Köprüsü

### 4.1 Açıklama

Adobe Mixamo animasyon platformu ile SuraScript arasında veri alışverişi sağlar.

### 4.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.mixamo.import/<dosya>` | Mixamo animasyonunu içe aktar | `.mixamo.import/koşu.fbx` |
| `.mixamo.apply/<karakter>/<anim>` | Karaktere animasyon uygula | `.mixamo.apply/karakter_01,koşu` |

### 4.3 Desteklenen Özellikler

- Karakter animasyonları
- Rigging entegrasyonu
- Animasyon blending

---

## 5. VRoid Köprüsü

### 4.1 Açıklama

VRoid Studio VR karakter modelleme yazılımı ile SuraScript arasında veri alışverişi sağlar.

### 4.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.vroid.import/<dosya>` | VRoid karakterini içe aktar | `.vroid.import/karakter.vroid` |
| `.vroid.appearance/<karakter>/<özellik>` | Karakter görünümünü ayarla | `.vroid.appearance/karakter_01,saç_kırmızı` |

### 4.3 Desteklenen Özellikler

- VR karakter modellemesi
- Görünüm özelleştirmesi
- Mimik kontrolü
- VR entegrasyonu

---

## 6. Tam Köprü Örnek Programı

```
LABEL kopru_ornek

# 1. Blender modelini içe aktar
.blender.import/assets/models/karakter.blend

# 2. MakeHuman karakterini içe aktar
.makehuman.import/assets/characters/npc.mhx

# 3. Mixamo animasyonu uygula
.mixamo.import/assets/animations/walk.fbx
.mixamo.apply/karakter_01,yuru

# 4. VRoid VR karakteri
.vroid.import/assets/vroid/vtuber.vroid
.vroid.appearance/vtuber_01,goz_mavi

EXIT
```
