# Sura Script Motoru — Derinlemesine İnceleme: Komut Mimarisi ve Interpreter

**Motor:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Bir AI'nin Sura Script motorunun iç çalışmalarını anlayabilmesi, komutları ezberleyebilmesi, kendi kendine kod yazabilmesi ve hata tespiti yapabilmesi.

---

## 1. Komut Kayıt ve Dağıtım Sistemi (`commands.py`)

`SuraScriptCommands` sınıfı, tüm Sura Script komutlarının merkezi kayıt ve dağıtım merkezidir.

### Temel Yapı

```python
class SuraScriptCommands:
    def __init__(self):
        self.registry: Dict[str, Callable] = {}      # canonical_name -> handler
        self.descriptions: Dict[str, str] = {}        # komut -> açıklama
        self.legacy_aliases: Dict[str, str] = {}      # Eski büyük harf isimleri
```

### Komut Kayıt Decorator'ı

Her komut `@commands_hub.register(".kategori.eylem", "Açıklama", legacy_name="ESKI_ISIM")` ile kaydedilir.

Örnek:
```python
@commands_hub.register(".gameplay.set.hp", "Set/Get player HP", legacy_name="GAMEPLAY:SET_HP")
def cmd_gameplay_set_hp(ctx, hp=None):
    ...
```

### Komut Ayrıştırma (`parse_command_line`)

İki notasyon desteklenir:

1. **Modern (nokta + çift noktalı):** `.kategori.eylem/arg1/arg2/[arg3]`
   - Köşeli parantez `[arg]` opsiyonel argümanları belirtir.
   - Tırnak içindeki değerler korunur.

2. **Legacy (büyük harf + iki nokta):** `KATEGORI:EYLEM arg1, arg2`

### Komut Çalıştırma (`execute`)

Her komut bir `context` söznesi alır. Context içinde şunlar otomatik hazırlanır:
- `shadow_memory`: Gizli/güvenli bellek (`ShadowMemory`)
- `security_sandbox`: Güvenlik kotası (`SecuritySandbox`)
- `gameplay`: Oyun durumu (`GameplayEngine`)
- Diğer motor modülleri (renderer, audio, input vb.)

Komut bulamazsa `None` döner ve bilinmeyen komut hatası fırlatılabilir.

---

## 2. 10 Kademe Kategori Hiyerarşisi (`runner.py`)

Komutlar 10 kademealtı sıraya göre düzenlenir. Hiyerarşi ihlali `SuraCategoryOrderError` tetikler.

| Kademe | Kategoriler | İçerik |
|--------|-------------|--------|
| 1 | `data`, `gameplaydata`, `imagedata`, `inputdata`, `musicdata`, `networkdata`, `physicsdata`, `suragldata`, `worlddata`, `enemydata`, `assetdata`, `encrypt`, `decrypt`, `json`, `security` | Veri, bellek, şifreleme |
| 2 | `gameplay`, `quest`, `needs`, `alchemy` | Oyun mekaniği |
| 3 | `assets`, `sprite`, `sprite2d`, `imagelayer`, `tileset`, `animation` | Varlıklar |
| 4 | `world`, `chunk`, `sector`, `biome`, `dungeon`, `suragl`, `engine`, `engine2d`, `camera2d`, `tilemap`, `tilemap2d`, `3d`, `model`, `weather`, `procgen`, `room` | Dünya ve motor |
| 5 | `audio`, `music`, `sfx`, `ambient` | Ses |
| 6 | `input`, `mobile`, `keyboard`, `mouse`, `touch`, `gamepad` | Girdi |
| 7 | `physics`, `weapon`, `fps`, `move`, `particle`, `particle2d` | Fizik ve silahtar |
| 8 | `enemy`, `ai`, `boss`, `unit`, `sart`, `npc`, `behavior`, `perception`, `faction` | AI ve NPC |
| 9 | `ui`, `window`, `button`, `text`, `panel`, `app` | Arayüz |
| 10 | `runtime`, `loop`, `frame`, `tick`, `exit` | Çalışma zamanı |

**Kural:** Kademe 1'den 10'a doğru ilerleme serbesttir; geri dönüş (10'dan 1'e) özel izin gerektirir.

Örnek (doğru sıralama):
```
.data.coin/50          # Kademe 1
.gameplay.set.hp/100   # Kademe 2
.world.load.2d/maze_01 # Kademe 4
.ui.show_message/Merhaba # Kademe 9
.runtime.loop/60       # Kademe 10
```

---

## 3. Interpreter ve Çalışma Döngüsü (`runner.py`)

`SuraScriptRunner` sınıfı şu işlemleri yürütür:

1. **Başlatma:** Renderer, InputEngine, AudioEngine, AssetEngine, EnemyEngine, GameplayEngine, MiniWarEngine, MobileControlsManager oluşturulur.
2. **Lexer/Parser:** `.ss` dosyası satır satır okunur, yorumlar (`#`) atılır.
3. **Komut Dağıtımı:** Her satır `commands_hub.execute()` ile işletilir.
4. **Akış Kontrolü:** `LABEL`, `GOTO`, `CALL`, `RETURN`, `IF <koşul> GOTO <etiket>`, `SLEEP <ms>`, `EXIT` desteklenir.
5. **60 FPS Döngüsü:** Gerçek zamanlı oyun döngüsü, frame limiter ile çalışır.

### Değişken Sistemi

```
VAR $isim = değer        # Tanımlama
$isim = değer            # Atama
$isim                    # Kullanım (komut argümanında)
```

### Etiketler ve Zıplama

```
LABEL başlangıç          # Etiket tanımla
başlangıç:               # Kısa biçim (alternatif)
GOTO başlangıç           # Zıpla
CALL alt_rutin           # Alt rotinu çağır
RETURN                   # Geri dön
IF $can <= 0 GOTO ölüm   # Koşullu zıplama
SLEEP 500                # 500 ms bekle
EXIT                     # Programı sonlandır
```

---

## 4. Render Sistemi (`renderer.py`)

`ANSIRenderer` sınıfı, çift arabelleklı (double-buffering) ANSI/ASCII terminal rendereri sağlar.

### Özellikler

- **Flicker-free rendering:** 60 FPS terminalde titreşimsiz çizim
- **24-bit TrueColor:** RGB renk desteği
- **Multi-layer drawing:** Katmanlı çizim
- **Camera viewport:** Kamera viewport kaydırma
- **Windows VT100:** Windows konsolu ANSI desteği (`enable_windows_vt_mode`)

### Renk Paleti (`Color`)

Standart 16 ANSI rengi ve 256-color paleti (ör: `orange = \x1b[38;5;208m`, `gold = \x1b[93m`).

### Temel Metodlar

| Metod | Açıklama |
|-------|----------|
| `set_world_cell(x, y, char, fg, bg)` | Dünya hücresine karakter yerleştir |
| `draw_text(x, y, text, fg)` | Metin çiz |
| `draw_box(x, y, w, h, title, fg, double)` | Kutu çiz (tek/çift çizgili) |
| `draw_bar(x, y, w, h, value, fg)` | Can/xp çubuğu çiz |
| `render(force_full)` | Arabelleği ekrana aktar |
| `clear_screen()` | Ekranı temizle |

---

## 5. 2D Motoru (`engine_2d.py`)

`Engine2D` sınıfı, 2D oyun dünyasını yönetir.

### Bileşenler

- **Sprite Yönetimi:** Sprite yükleme, çizme, animasyon (`sprite.anim`, `sprite.sheet`, `sprite.tint`)
- **Tilemap:** Harita oluşturma, karışık harita (`tilemap.create`, `tilemap.from_ascii`, `tilemap.set_tile`)
- **Kamera:** Kamera takip, sallama, zoom (`camera2d.follow`, `camera2d.shake`, `camera2d.zoom`)
- **Fizik:** Ağırlık, çarpışma, rigidbody (`physics.gravity`, `physics.enable.collision`, `physics.hitbox.box`)
- **Partikül:** Parçacık emisörü (`particle.create.emitter`, `particle.emit`, `particle.burst`)

---

## 6. Engine2D Pro (`engine2d_pro/`)

İleri seviye 2D motor modülü. İçerisinde şunlar vardır:

| Dosya | İşlev |
|-------|-------|
| `animation_core.py` | Animasyon çekirdeği |
| `asset_core.py` | Varlık çekirdeği |
| `benchmark_core.py` | Karşılaştırma/performans testi |
| `diagnostic_core.py` | Tanılama ve denetim |
| `hot_reload.py` | Sıfırdan yeniden yükleme |
| `input_core.py` | Girdi çekirdeği |
| `inspector_core.py` | İnceleyici/pano |
| `opt_core.py` | Optimizasyon |
| `physics_core.py` | 2D fizik çekirdeği |
| `render_core.py` | 2D render çekirdeği |
| `scene_core.py` | Sahne yönetimi |
| `world_core.py` | Dünya çekirdeği |

---

## 7. Güvenlik ve Gölge Bellek (`security.py`)

| Sınıf | İşlev |
|-------|-------|
| `ShadowMemory` | Gizli değer saklama (hp, xp, coin vb.) |
| `ProjectSecurity` | Proje güvenlik ayarları |
| `SecuritySandbox` | Güvenli kod yürütme kotası |
| `safe_eval_math` | Güvenli matematik değerlendirme |
| `resolve_safe_path` | Güvenli dosya yolu çözümleme |
| `validate_safe_url` | Güvenli URL doğrulama |

---

## 8. Davranış Ağacı ve NPC (`sart.py`, `npc3d/`)

| Modül | İşlev |
|-------|-------|
| `sart.py` | SuraScript Davranış Ağacı Derleyicisi (SART) |
| `npc3d/behavior_tree.py` | Davranış ağacı (selector, sequence, leaf) |
| `npc3d/npc_character.py` | NPC karakter sınıfı |
| `npc3d/npc_ai.py` / `npc_personality.py` | NPC AI ve kişilik |
| `npc3d/npc_perception.py` | Algılama (mesafe, görüş açısı) |
| `npc3d/npc_navigation.py` | Navigasyon (navmesh, waypoint) |
| `npc3d/npc_dialogue.py` | Söyleşi sistemi |
| `npc3d/npc_inventory.py` | NPC envanteri |
| `npc3d/npc_faction.py` | Grubun faction'ı |

---

## 9. Hata ve Bug Motoru (`bug_engine.py`)

Hata simülasyonu, tespiti ve düzeltme motoru. AI'nin kendi hatalarını bulabilmesi için kullanılır.

---

## 10. Özet — AI İçin Hızlı Rehber

```
# Komut yazarken unutulmaması gerekenler:
# 1. Komut her zaman .kategori.eylem şeklinde başlar (modern)
# 2. Argümanlar / ile ayrılır veya virgülle yazılır
# 3. Kategori hiyerarşisine uygun sıralama izlenir (data → ... → runtime)
# 4. Değişkenler $ ile başlar, VAR ile tanımlanır
# 5. Akış kontrolü: LABEL, GOTO, IF/GOTO, SLEEP, EXIT
# 6. Context içinde shadow_memory ve security_sandbox hazır gelir
# 7. Tüm komutlar commands_hub registry'sinde bulunur
```
