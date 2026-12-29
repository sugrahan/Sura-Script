# Engine2D Pro — Asset Core (Derin İnceleme)

**Modül:** `surascript/engine/engine2d_pro/asset_core.py`  
**Kategori:** 3 (Assets / Varlıklar)  
**Amaç:** AI'nın Engine2D Pro varlık yönetim sistemini öğrenebilmesi, sprite, harita, ses ve yazı tipi varlıklarını yükleyebilmesi.

---

## 1. Genel Mimari

`asset_core.py`, Engine2D Pro'nun tüm varlıklarını (sprite, tilemap, font, sfx, bgm) merkezi bir kayıt defteri (registry) ile yönetir. Lazy loading (gerektiğinde yükleme) ve önbellek (cache) mekanizması kullanır.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `AssetRegistry` | Tüm varlıkların merkezi kaydı |
| `SpriteAsset` | 2D sprite veya animasyon kaydı |
| `TilemapAsset` | Harita/ızgara kaydı |
| `FontAsset` | Yazı tipi kaydı |
| `AudioAsset` | Ses efekti veya müziği kaydı |
| `AssetCache` | Bellek önbelleği (LRU) |

---

## 2. AssetRegistry — Merkezi Kayıt

```python
class AssetRegistry:
    def register_sprite(self, name, path, width, height, transparent_color=None)
    def register_tilemap(self, name, path, tile_width, tile_height)
    def register_font(self, name, path, size)
    def register_audio(self, name, path, audio_type)  # sfx / bgm
    def get_sprite(self, name) -> SpriteAsset
    def get_tilemap(self, name) -> TilemapAsset
    def get_font(self, name) -> FontAsset
    def get_audio(self, name) -> AudioAsset
    def preload(self, names)  # Önceki yükleme
    def unload(self, name)  # Bellekten kaldır
    def get_memory_usage(self) -> int  # Toplam bayt
```

### Örnek: Varlık Kayıt Zinciri

```
LABEL asset_setup

# Sprite kaydı
.assets.register.sprite/hero,assets/sprites/hero.png,32,32
.assets.register.sprite/goblin,assets/sprites/goblin.png,32,32
.assets.register.sprite/kalkan,assets/sprites/shield.png,16,16

# Harita kaydı
.assets.register.map/dungeon_01,assets/maps/dungeon_01.tmx,32,32

# Yazı tipi kaydı
.assets.register.font/pixel_font,assets/fonts/pixel.ttf,16

# Ses kaydı
.assets.register.audio/jump,assets/audio/jump.wav,sfx
.assets.register.audio/bgm_main,assets/audio/main_theme.mp3,bgm

# Önce yükle (preload)
.assets.preload/hero,goblin,dungeon_01,pixel_font,jump,bgm_main

# Bellek durumu kontrol et
.assets.memory.usage

EXIT
```

---

## 3. Lazy Loading ve Önbellek

- **Lazy Loading:** Varlık ilk kullanıldığında diskten yüklenir, bellekte tutulur.
- **LRU Cache:** Bellek dolduğunda en az kullanılan varlık kaldırılır.
- **Preload:** Önemli varlıklar oyun başında yüklenir (örnek: oyuncu sprite'ı, ana müzık).

---

## 4. Hata Tespiti — Varlık

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Dosya bulunamadı | Yol yanlış veya dosya yok | `.assets.register.sprite` yolunu kontrol et |
| Bellek doldu | Çok fazla varlık bellekte | `.assets.unload` ile kullanılmayanları temizle |
| Yanlış tür | `.png` yerine `.wav` verildi | Tür parametresini kontrol et (sfx/bgm) |

---

## 5. AI İçin Hızlı Komut Rehberi (Varlık)

```
.assets.register.sprite/<adi>/<dosya>/<genislik>/<yukseklik>
.assets.register.map/<adi>/<dosya>/<tile_genislik>/<tile_yukseklik>
.assets.register.font/<adi>/<dosya>/<boyut>
.assets.register.audio/<adi>/<dosya>/<sfx|bgm>
.assets.preload/<adi1>,<adi2>,<adi3>
.assets.unload/<adi>
.assets.memory.usage
```
