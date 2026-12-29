# Humanoid — Tam Referans

**Modül:** `surascript/engine/humanoid/`  
**Kategori:** 8 (AI & ENEMIES / Humanoid)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Humanoid (insan benzeri karakter) sisteminin tüm modüllerini öğrenmek.

---

## 1. Modül Listesi

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `blend_shapes.py` | Blend Shapes | Mimik blend şekilleri |
| `bone_mapper.py` | Bone Mapper | Kemik eşleme (rigging) |
| `humanoid_ik.py` | Humanoid IK | İnvers Kinematik (IK) |
| `humanoid_skeleton.py` | Humanoid Skeleton | İnsan kaynağı yapısı |
| `mesh_optimizer.py` | Mesh Optimizer | Ağ (mesh) optimizasyonu |

---

## 2. Blend Shapes — Mimik Kontrolü

### 2.1 Açıklama

Karakter yüz mimiklerini kontrol etmek için kullanılan blend shape (morph target) sistemi.

### 2.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.humanoid.blendshape.set/<karakter>/<shape>/<deger>` | Blend shape değeri ayarla | `.humanoid.blendshape.set/karakter_01,goz_kirpma,1.0` |
| `.humanoid.blendshape.get/<karakter>/<shape>` | Blend shape değeri oku | `.humanoid.blendshape.get/karakter_01,goz_kirpma` |
| `.humanoid.blendshape.list/<karakter>` | Tüm blend shape'leri listele | `.humanoid.blendshape.list/karakter_01` |

### 2.3 Yaygın Blend Shapes

| Shape | Açıklama |
|-------|----------|
| `goz_kirpma` | Göz kırpma |
| `gulumseme` | Gülümseme |
| `susuz` | Susuzluk ifadesi |
| `askin` | Aşık ifadesi |
| `korku` | Korku ifadesi |
| `şafak` | Şafak ifadesi |

---

## 3. Bone Mapper — Kemik Eşleme

### 3.1 Açıklama

3D model kemiklerini SuraScript hareket sistemine eşleyen rigging sistemi.

### 3.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.humanoid.bone.map/<model>/<kemik>/<hedef>` | Kemik eşle | `.humanoid.bone.map/karakter,right_hand,el_sag` |
| `.humanoid.bone.unmap/<model>/<kemik>` | Eşleme kaldır | `.humanoid.bone.unmap/karakter,right_hand` |
| `.humanoid.bone.list/<model>` | Tüm kemik eşlemelerini listele | `.humanoid.bone.list/karakter` |

### 3.3 Standart Kemik Haritası

| Kemik | Açıklama |
|-------|----------|
| `root_bone` | Kök kemik |
| `head_bone` | Baş kemik |
| `spine_02` | Omurga |
| `hand_L` | Sol el |
| `hand_R` | Sağ el |
| `foot_L` | Sol ayak |
| `foot_R` | Sağ ayak |

---

## 4. Humanoid IK — İnvers Kinematik

### 4.1 Açıklama

Karakter kol ve ayak hareketlerini hedef noktaya göre otomatik hesaplayan IK sistemi.

### 4.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.humanoid.ik.set_target/<karakter>/<kol_ayak>/<x>/<y>/<z>` | IK hedef noktası ayarla | `.humanoid.ik.set_target/karakter_01,sol_el,10,5,0` |
| `.humanoid.ik.enable/<karakter>` | IK etkinleştir | `.humanoid.ik.enable/karakter_01` |
| `.humanoid.ik.disable/<karakter>` | IK devre dışı bırak | `.humanoid.ik.disable/karakter_01` |
| `.humanoid.ik.solve/<karakter>` | IK çözümle | `.humanoid.ik.solve/karakter_01` |

### 4.3 IK Türleri

| Tür | Açıklama |
|-------|----------|
| `full_body` | Tam vücut IK |
| `upper_body` | Üst vücut IK |
| `lower_body` | Alt vücut IK |
| `hand_only` | Sadece el IK |
| `foot_only` | Sadece ayak IK |

---

## 5. Humanoid Skeleton — İnsan Kaynağı

### 5.1 Açıklama

İnsan karakterinin kemik yapısını tanımlayan iskelet sistemi.

### 5.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.humanoid.skeleton.load/<model>` | Iskelet yükle | `.humanoid.skeleton.load/karakter_model` |
| `.humanoid.skeleton.save/<model>/<dosya>` | Iskelet kaydet | `.humanoid.skeleton.save/karakter_model,kayit.skel` |
| `.humanoid.skeleton.list/<model>` | Kemik listesi | `.humanoid.skeleton.list/karakter_model` |

### 5.3 Standart Iskelet Yapısı

| Bölüm | Kemikler |
|-------|----------|
| Baş | head_bone, jaw, left_eye, right_eye |
| Omurga | spine_01, spine_02, spine_03, neck |
| Sol Kol | clavicle_L, upper_arm_L, lower_arm_L, hand_L |
| Sağ Kol | clavicle_R, upper_arm_R, lower_arm_R, hand_R |
| Sol Bacak | thigh_L, calf_L, foot_L, toes_L |
| Sağ Bacak | thigh_R, calf_R, foot_R, toes_R |

---

## 6. Mesh Optimizer — Ağ Optimizasyonu

### 6.1 Açıklama

3D model ağlarını (mesh) optimize ederek performansı artıran sistem.

### 6.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.humanoid.mesh.optimize/<model>/<seviye>` | Ağ optimizasyonu | `.humanoid.mesh.optimize/karakter,high` |
| `.humanoid.mesh.lod/<model>/<mesafe>` | LOD (Level of Detail) ayarla | `.humanoid.mesh.lod/karakter,50` |
| `.humanoid.mesh.compress/<model>` | Ağ sıkıştır | `.humanoid.mesh.compress/karakter` |

### 6.2 Optimizasyon Seviyeleri

| Seviye | Açıklama |
|--------|----------|
| `low` | Düşük kalite, yüksek performans |
| `medium` | Orta kalite, orta performans |
| `high` | Yüksek kalite, düşük performans |
| `ultra` | Maksimum kalite, minimum performans |

---

## 7. Tam Humanoid Örnek Programı

```
LABEL humanoid_ornek

# 1. Model yükle
.humanoid.skeleton.load/karakter_model.obj

# 2. Kemik eşle
.humanoid.bone.map/karakter_model,right_hand,el_sag
.humanoid.bone.map/karakter_model,left_hand,el_sol

# 3. Blend shape ayarla
.humanoid.blendshape.set/karakter_01,gulumseme,0.8

# 4. IK etkinleştir
.humanoid.ik.enable/karakter_01
.humanoid.ik.set_target/karakter_01,sol_el,5,2,0

# 5. Mesh optimize et
.humanoid.mesh.optimize/karakter_model,high

EXIT
```
