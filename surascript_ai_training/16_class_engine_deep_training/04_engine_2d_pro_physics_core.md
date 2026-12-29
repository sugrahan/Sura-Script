# Engine2D Pro — Physics Core (Derin İnceleme)

**Modül:** `surascript/engine/engine2d_pro/physics_core.py`  
**Kategori:** 7 (Fizik / Fizik 2D)  
**Amaç:** AI'nın Engine2D Pro fizik sistemini öğrenebilmesi, ağırlık, çarpışma, rigidbody ve hitbox yönetimi.

---

## 1. Genel Mimari

`physics_core.py`, 2D fizik simülasyonu sağlar. AABB (Axis-Aligned Bounding Box) çarpışma, dairesel çarpışma, rigidbody (kütle, hız, ivme), ağırlık ve çarpışma yanıtı (response) destekler.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `RigidBody2D` | Kütle, hız, ivme, sürünme olan fiziksel nesne |
| `Collider2D` | Çarpışma şekli (kutu, daire) |
| `PhysicsWorld` | Tüm fiziksel nesnelerin simülasyonu |
| `CollisionManifold` | Çarpışma sonucu (normal, derinlik, temas noktası) |

---

## 2. RigidBody2D — Fiziksel Nesne

```python
class RigidBody2D:
    def __init__(self, mass=1.0, gravity_scale=1.0, friction=0.1, restitution=0.3)
    def apply_force(self, fx, fy)
    def apply_impulse(self, jx, jy)
    def set_velocity(self, vx, vy)
    def set_gravity_scale(self, scale)
    def is_static(self) -> bool  # Sabit nesne (duvar, zemin)
```

### Örnek: Zıplama Karakteri

```
LABEL physics_setup

# Rigidbody oluştur
.physics2d.body.create/oyuncu,1.0,1.0,0.1,0.3  # mass, gravity, friction, restitution

# Collider (hitbox) ekle
.physics2d.collider.box/oyuncu,0,0,32,32  # x, y, w, h

# Zemin (statik)
.physics2d.body.create/zemin,0,0,0,0  # static
.physics2d.collider.box/zemin,0,400,800,20

# Döngüde 힘을 uygula
LABEL physics_loop
.physics2d.body.apply_force/oyuncu,0,9.8  # Ağırlık
.physics2d.body.update/oyuncu
.physics2d.collision.check/oyuncu
SLEEP 16
GOTO physics_loop
EXIT
```

---

## 3. Çarpışma Türleri

| Tür | Açıklama | Komut |
|-----|----------|-------|
| AABB | Kutu-kutu çarpışma | `.physics2d.collider.box` |
| Daire | Daire-daire çarpışma | `.physics2d.collider.circle` |
| Nokta-Daire | Tıklama/carpan kontrol | `.physics2d.collider.point` |
| Raycast | Işınla çarpışma (line of sight) | `.physics2d.raycast` |

---

## 4. Raycast (Görüş / Line of Sight)

Düşmanın oyuncuyu görüp göremediğini kontrol etmek için kullanılır.

```
.physics2d.raycast/<baslangic_x>/<baslangic_y>/<bitis_x>/<bitis_y>
```

Dönüş: Çarpan nesne ID'si veya `null`.

---

## 5. Hata Tespiti — Fizik

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Fizik cisim yok | `.physics2d.body.create` çağrılmamış | Önce fizik gövdesi oluştur |
| Çarpışma algılanmıyor | Collider eksik | `.physics2d.collider.*` ekle |
| Ağırlık çok yüksek | `gravity_scale` 10'dan büyük | 0.1 ile 5 arası kullan |
| Tünelleme (tünelden geçme) | Hız çok yüksek, fizik adımı düşük | Fizik adım frekansını artır |

---

## 6. AI İçin Hızlı Komut Rehberi (Fizik)

```
.physics2d.body.create/<adi>/<agirlik>/<gravity_scale>/<friction>/<restitution>
.physics2d.body.apply_force/<adi>/<fx>/<fy>
.physics2d.body.apply_impulse/<adi>/<jx>/<jy>
.physics2d.body.set_velocity/<adi>/<vx>/<vy>
.physics2d.body.set_gravity_scale/<adi>/<scale>
.physics2d.collider.box/<adi>/<x>/<y>/<genislik>/<yukseklik>
.physics2d.collider.circle/<adi>/<x>/<y>/<yaricap>
.physics2d.collision.check/<adi>
.physics2d.raycast/<x1>/<y1>/<x2>/<y2>
.physics2d.world.gravity/<scale>
```
