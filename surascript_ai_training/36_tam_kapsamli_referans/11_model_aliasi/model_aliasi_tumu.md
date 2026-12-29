# Model İçeri Aktarma — Tam Referans

**Modül:** `surascript/engine/model_importer/model_importer_validator.py`  
**Kategori:** 4 (Engine / Model)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Model içeri aktarma ve doğrulama sisteminin tümünü öğrenmek.

---

## 1. Desteklenen Formatlar

| Uzantı | İsim | Açıklama |
|--------|------|----------|
| `.obj` | Wavefront Obj | Klasik 3D model formatı |
| `.fbx` | Autodesk FBX | Gelişmiş 3D model formatı |
| `.glb` | Binary glTF | Sıkıştırılmış glTF |
| `.gltf` | glTF JSON | JSON tabanlı glTF |
| `.s3d` | SuraScript Native 3D | SuraScript özel formatı |
| `.json` | JSON Model | JSON tabanlı model |

---

## 2. Texture Slot Sınıflandırma

Model içeri aktarma sırasında texture dosyaları otomatik olarak sınıflandırılır:

| Slot | Anahtar Kelimeler | Açıklama |
|------|------------------|----------|
| `diffuse` | diffuse, albedo, basecolor, base_color, color, col, _d., _d_, diff | Temel renk |
| `normal` | normal, norm, nrm, bump, _n., _n_, normalmap | Normal harita |
| `roughness` | roughness, rough, rgh, gloss, glossiness, _r., _r_ | Pürüzlülük |
| `metallic` | metallic, metal, mtl, specular, spec, metallicroughness, refl, _m., _m_ | Metaliklik |
| `ao` | ao, ambient, occlusion, ambientocclusion, lightmap, _ao., _ao_ | Ambient oklüzyon |
| `emission` | emission, emissive, emit, glow, _e., _e_ | Kendine ait ışık |
| `height` | height, disp, displacement, depth, _h., _h_ | Yükseklik |
| `opacity` | opacity, alpha, mask, transparency, _a., _a_ | Şeffaflık |

---

## 3. Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.model.import/<dosya>` | Model içe aktar | `.model.import/karakter.obj` |
| `.model.validate/<dosya>` | Model doğrula | `.model.validate/karakter.obj` |
| `.model.texture.classify/<dosya>` | Texture slot sınıflandır | `.model.texture.classify/tekstur.png` |
| `.model.anim.import/<dosya>` | Animasyon içe aktar | `.model.anim.import/koşu.anim` |
| `.model.anim.apply/<model>/<anim>` | Animasyon uygula | `.model.anim.apply/karakter,koşu` |

---

## 4. Model Doğrulama Kontrol Listesi

| Kontrol | Açıklama |
|---------|----------|
| Dosya varlığı | Dosya mevcut mu? |
| Format desteği | Uzantı destekleniyor mu? |
| Mesh integritesi | Ağ geçerli mi? |
| Texture uyumu | Texture'lar modelle eşleşiyor mu? |
| Animasyon uyumu | Animasyon rig ile uyumlu mu? |
| Boyut kontrolü | Model boyutu makul aralıkta mı? |

---

## 5. Tam Model İçeri Aktarma Örneği

```
LABEL model_import_ornek

# 1. Model içe aktar
.model.import/assets/models/karakter.obj

# 2. Model doğrula
.model.validate/assets/models/karakter.obj

# 3. Model spawn et
.model.spawn/karakter_01

# 4. Pozisyonlandır
.surascript.3d.move/karakter_01/0/0/0
.surascript.3d.rotate/karakter_01/0/90/0
.surascript.3d.scale/karakter_01/1.5/1.5/1.5

# 5. Malzeme ayarla
.model.set.material/karakter_01/metalik
.model.set.color/karakter_01/gri

# 6. Texture sınıflandır
.model.texture.classify/assets/textures/karakter_diffuse.png

EXIT
```
