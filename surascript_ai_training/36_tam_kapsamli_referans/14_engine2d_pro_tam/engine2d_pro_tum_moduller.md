# Engine2D Pro — Tam Referans

**Modül:** `surascript/engine/engine2d_pro/`  
**Kategori:** 4 (Engine / 2D)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Engine2D Pro'nun tüm 12 alt modülünü öğrenmek.

---

## 1. Modül Listesi

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `animation_core.py` | Animasyon Çekirdeği | Sprite sheet animasyon, crossfade, hızı kontrolü |
| `asset_core.py` | Varlık Çekirdeği | Varlık kaydı, lazy loading, önbellek |
| `benchmark_core.py` | Karşılaştırma Çekirdeği | Performans karşılaştırma testi |
| `diagnostic_core.py` | Tanılama Çekirdeği | Hata denetimi ve raporlama |
| `hot_reload.py` | Sıfırdan Yeniden Yükleme | Çalışırken dosya güncelleme |
| `input_core.py` | Girdi Çekirdeği | Klavye, fare, dokunmatik girdi |
| `inspector_core.py` | İnceleyici Çekirdeği | Oyun içi inceleyici pano |
| `opt_core.py` | Optimizasyon Çekirdeği | Performans optimizasyonu |
| `physics_core.py` | Fizik Çekirdeği | 2D fizik, çarpışma, rigidbody |
| `render_core.py` | Render Çekirdeği | 2D render, katmanlı çizim, kamera |
| `scene_core.py` | Sahne Çekirdeği | Sahne yönetimi, geçişler |
| `world_core.py` | Dünya Çekirdeği | Dünya, chunk, biyom, procgen |

---

## 2. Animation Core — Detaylı

### 2.1 AnimationClip

```python
@dataclass
class AnimationClip:
    name: str
    frames: List[AnimationFrame]
    fps: float = 12.0
    loop: bool = True
    ping_pong: bool = False
    crossfade_duration: float = 0.15
```

### 2.2 AnimationPlayer Metodları

| Metod | Açıklama |
|-------|----------|
| `play(clip_name, crossfade=False)` | Clip'i oynat |
| `stop()` | Durdur |
| `pause()` / `resume()` | Duraklat / devam et |
| `set_speed(multiplier)` | Hızı değiştir |
| `update(delta_time)` | Kare ilerlet |
| `current_frame()` | Şu anki kare |
| `is_finished()` | Bitti mi? |

### 2.3 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.engine2d.animation.load/<adi>/<dosya>` | Animasyon yükle | `.engine2d.animation.load/koşu,koşu.png` |
| `.engine2d.animation.set_fps/<adi>/<fps>` | FPS ayarla | `.engine2d.animation.set_fps/koşu,12` |
| `.engine2d.animation.loop/<adi>/<true|false>` | Döngü ayarla | `.engine2d.animation.loop/koşu,true` |
| `.engine2d.animation.play/<adi>` | Oynat | `.engine2d.animation.play/koşu` |
| `.engine2d.animation.crossfade/<eski>/<yeni>/<sure>` | Geçiş | `.engine2d.animation.crossfade/idle,koşu,0.15` |
| `.engine2d.animation.speed/<adi>/<oran>` | Hız | `.engine2d.animation.speed/koşu,1.5` |
| `.engine2d.animation.stop/<adi>` | Durdur | `.engine2d.animation.stop/koşu` |

---

## 3. Asset Core — Detaylı

### 3.1 AssetRegistry Metodları

| Metod | Açıklama |
|-------|----------|
| `register_sprite(name, path, width, height, transparent_color)` | Sprite kaydet |
| `register_tilemap(name, path, tile_width, tile_height)` | Harita kaydet |
| `register_font(name, path, size)` | Yazı tipi kaydet |
| `register_audio(name, path, audio_type)` | Ses kaydet |
| `get_sprite(name)` | Sprite al |
| `preload(names)` | Önce yükle |
| `unload(name)` | Bellekten kaldır |
| `get_memory_usage()` | Bellek kullanımı |

### 3.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.assets.register.sprite/<adi>/<dosya>/<gen>/<yuk>` | Sprite kaydet | `.assets.register.sprite/kutu,kutu.png,32,32` |
| `.assets.register.map/<adi>/<dosya>/<gen>/<yuk>` | Harita kaydet | `.assets.register.map/harita,harita.tmx,32,32` |
| `.assets.register.font/<adi>/<dosya>/<boyut>` | Yazı tipi kaydet | `.assets.register.font/pixel,pixel.ttf,16` |
| `.assets.register.audio/<adi>/<dosya>/<tip>` | Ses kaydet | `.assets.register.audio/zil,zil.wav,sfx` |
| `.assets.preload/<adi1>,<adi2>` | Önce yükle | `.assets.preload/kutu,harita` |
| `.assets.unload/<adi>` | Bellekten kaldır | `.assets.unload/kutu` |
| `.assets.memory.usage` | Bellek kullanımı | `.assets.memory.usage` |

---

## 4. Render Core — Detaylı

### 4.1 Katmanlar

| Katman | İçerik | Sıra |
|--------|--------|------|
| `background` | Arka plan, gökyüzü | 1 (en alt) |
| `midground` | Oyuncular, düşmanlar | 2 |
| `foreground` | Ön plan nesneler | 3 |
| `ui` | HUD, menüler | 4 (en üst) |

### 4.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.engine2d.render.layer/<katman>` | Katman seç | `.engine2d.render.layer/midground` |
| `.engine2d.render.sprite/<adi>/<x>/<y>` | Sprite çiz | `.engine2d.render.sprite/kutu,100,200` |
| `.engine2d.render.text/<x>/<y>/<metin>/<renk>` | Metin çiz | `.engine2d.render.text/20,20,Merhaba,beyaz` |
| `.engine2d.render.box/<x>/<y>/<gen>/<yuk>/<renk>` | Kutu çiz | `.engine2d.render.box/10,10,50,50,kirmizi` |
| `.engine2d.render.camera.pos/<x>/<y>` | Kamera pozisyonu | `.engine2d.render.camera.pos/0,0` |
| `.engine2d.render.camera.zoom/<oran>` | Kamera zoom | `.engine2d.render.camera.zoom/1.5` |
| `.engine2d.render.camera.shake/<şiddet>/<süre>` | Kamera sallama | `.engine2d.render.camera.shake/5,200` |
| `.engine2d.render.present` | Ekranı güncelle | `.engine2d.render.present` |

---

## 5. Physics Core — Detaylı

### 5.1 RigidBody2D Özellikleri

| Özellik | Varsayılan | Açıklama |
|---------|-----------|----------|
| `mass` | 1.0 | Kütle |
| `gravity_scale` | 1.0 | Ağırlık ölçeği |
| `friction` | 0.1 | Sürünme |
| `restitution` | 0.3 | Dayanıklılık (zıplama) |

### 5.2 Çarpışma Türleri

| Tür | Komut | Açıklama |
|-----|-------|----------|
| AABB | `.physics2d.collider.box` | Kutu-kutu |
| Daire | `.physics2d.collider.circle` | Daire-daire |
| Nokta-Daire | `.physics2d.collider.point` | Tıklama |
| Raycast | `.physics2d.raycast` | Işınla çarpışma |

### 5.3 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.physics2d.body.create/<adi>/<ag>/<gr>/<fr>/<re>` | Fizik gövdesi | `.physics2d.body.create/nesne,1.0,1.0,0.1,0.3` |
| `.physics2d.body.apply_force/<adi>/<fx>/<fy>` | Kuvvet uygula | `.physics2d.body.apply_force/nesne,0,9.8` |
| `.physics2d.collider.box/<adi>/<x>/<y>/<g>/<y>` | Hitbox kutu | `.physics2d.collider.box/nesne,0,0,50,50` |
| `.physics2d.collider.circle/<adi>/<x>/<y>/<r>` | Hitbox daire | `.physics2d.collider.circle/nesne,0,0,25` |
| `.physics2d.collision.check/<adi>` | Çarpışma kontrol | `.physics2d.collision.check/nesne` |
| `.physics2d.raycast/<x1>/<y1>/<x2>/<y2>` | Işın oluşturma | `.physics2d.raycast/0,0,100,100` |

---

## 6. Scene Core — Detaylı

### 6.1 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.engine2d.scene.create/<adi>` | Sahne oluştur | `.engine2d.scene.create/menu` |
| `.engine2d.scene.load/<adi>` | Sahne yükle | `.engine2d.scene.load/oyun_01` |
| `.engine2d.scene.unload/<adi>` | Sahne boşalt | `.engine2d.scene.unload/menu` |
| `.engine2d.scene.start/<adi>` | Sahne başlat | `.engine2d.scene.start/oyun_01` |
| `.engine2d.scene.switch/<eski>/<yeni>` | Sahne geçişi | `.engine2d.scene.switch/menu,oyun_01` |

---

## 7. World Core — Detaylı

### 7.1 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.create/<adi>/<biome>/<gen>/<yuk>` | Dünya oluştur | `.world.create/dungeon,karınca_köyü,256,256` |
| `.world.chunk.load/<x>/<y>` | Chunk yükle | `.world.chunk.load/0,0` |
| `.world.chunk.unload/<x>/<y>` | Chunk boşalt | `.world.chunk.unload/0,0` |
| `.world.chunk.update/<hedef>` | Chunk güncelle | `.world.chunk.update/oyuncu` |
| `.world.procgen.island/<seed>/<boyut>` | Adalı üret | `.world.procgen.island,12345,64` |
| `.world.procgen.dungeon/<seed>/<oda>` | Mağara üret | `.world.procgen.dungeon,67890,20` |

---

## 8. Diğer Modüller

| Modül | Komut Örnekleri |
|-------|----------------|
| `benchmark_core` | `.engine2d.benchmark.run/<test>` |
| `diagnostic_core` | `.engine2d.diagnostic.audit` |
| `hot_reload` | `.engine2d.hot_reload/<dosya>` |
| `input_core` | `.engine2d.input.bind/<tuş>/<eylem>` |
| `inspector_core` | `.engine2d.inspector.show` |
| `opt_core` | `.engine2d.opt.optimize/<proje>` |
