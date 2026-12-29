# Engine2D Pro — Animation Core (Derin İnceleme)

**Modül:** `surascript/engine/engine2d_pro/animation_core.py`  
**Kategori:** 4 (Engine / 2D / Animation)  
**Amaç:** AI'nın Engine2D Pro animasyon sistemini derinlemesine öğrenebilmesi, akıcı kod yazabilmesi ve hata tespiti yapabilmesi.

---

## 1. Genel Mimari

`animation_core.py`, Engine2D Pro'nin animasyon sisteminin merkeziidir. Sprite sheet'lerden kare kare animasyon, kare arası geçiş (crossfade), animasyon hızı kontrolü, döngü (loop) ve tek seferlik (once) oynatma modlarını destekler.

### Temel Sınıflar

| Sınıf | Açıklama |
|-------|----------|
| `AnimationClip` | Tek bir animasyon clipsi: kareler, süre, döngü modu, ping-pong |
| `AnimationPlayer` | Bir veya daha fazla clip'i yöneten oynatıcı: crossfade, hız, duraklatma |
| `SpriteSheetAnimator` | Sprite sheet'ten kareleri ayıklayan ve animasyon'a dönüştüren sınıf |

---

## 2. AnimationClip — Animasyon Tanımı

```python
@dataclass
class AnimationClip:
    name: str
    frames: List[AnimationFrame]          # Kare listesi
    fps: float = 12.0                     # Saniyedeki kare sayısı
    loop: bool = True                     # Sonsuz döngü
    ping_pong: bool = False               # İleri-geri oynatma
    crossfade_duration: float = 0.15      # Geçiş süresi (saniye)
```

### Örnek: Koşu Animasyonu

```python
run_clip = AnimationClip(
    name="run",
    frames=[
        AnimationFrame(sprite_id="hero_run_01", duration=0.083),
        AnimationFrame(sprite_id="hero_run_02", duration=0.083),
        AnimationFrame(sprite_id="hero_run_03", duration=0.083),
        AnimationFrame(sprite_id="hero_run_04", duration=0.083),
    ],
    fps=12.0,
    loop=True,
    ping_pong=False,
    crossfade_duration=0.15,
)
```

---

## 3. AnimationPlayer — Oynatma ve Geçiş

### Temel Metodlar

| Metod | Açıklama |
|-------|----------|
| `play(clip_name, crossfade=False)` | Belirtilen clip'i oynatmaya başlar |
| `stop()` | Animasyonu durdurur |
| `pause()` / `resume()` | Duraklat / devam ettir |
| `set_speed(multiplier)` | Oynatma hızını değiştir (0.5 = yarı hız, 2.0 = iki kat hız) |
| `update(delta_time)` | Her karede çağrılmalı; kare ilerletme yapar |
| `current_frame()` | Şu anki kareyi döndürür |
| `is_finished()` | Tek seferlik clip bitti mi? |

### Örnek: Silah Saldırısı Animasyonu

```python
player = AnimationPlayer()
player.load_clip(attack_clip)

LABEL attack_loop
player.play("attack", crossfade=True)
SLEEP 16  # Yaklaşık 60 FPS
IF NOT player.is_finished() GOTO attack_loop
# Animasyon bitti, idle'e dön
player.play("idle", crossfade=True)
EXIT
```

---

## 4. Crossfade (Kare Arası Geçiş)

Crossfade, iki animasyon arasında yumuşak bir geçiş sağlar. Örneğin "idle" dan "run" a geçişte karakter aniden değişmez, yavaşça geçiş yapar.

### Crossfade Akışı

```
1. Mevcut clip'in opaklığı 1.0 → 0.0 (süreyi crossfade_duration ile böl)
2. Yeni clip'in opaklığı 0.0 → 1.0 (aynı süre)
3. Her iki clip de aynı karede çizilir, opaklıkları toplanır
4. crossfade_duration sonunda eski clip tamamen silinir
```

---

## 5. SpriteSheetAnimator — Sheet'ten Kare Ayıklama

Büyük bir resim dosyasından (sprite sheet) kare kare ayırıp animasyon oluşturur.

```python
sheet_animator = SpriteSheetAnimator(
    image_path="assets/sprites/hero_sheet.png",
    frame_width=32,
    frame_height=32,
    columns=8,
    rows=4,
)

run_frames = sheet_animator.extract_frames(
    start_row=0, end_row=0, columns=8, fps=12.0
)
```

---

## 6. Hata Tespiti — Animasyon

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Clip bulunamadı | `player.play()` önce `load_clip()` olmalı | Önce clip'i yükle |
| Crossfade süresi 0 | `crossfade_duration` negatif veya 0 | Pozitif değer ver (0.1-0.3) |
| FPS çok yüksek | `fps` 120'den büyük olabilir ama görselde artık yok | 12-60 arası kullan |
| Sonsuz döngüde donma | `update(delta_time)` çağrılmıyor | Her karede `update()` çağır |

---

## 7. AI İçin Hızlı Komut Rehberi (Animasyon)

```
# Animasyon sistemi başlatma (Sura Script komutları ile)
.engine2d.animation.load/hero_run,assets/sprites/hero_run.png
.engine2d.animation.set_fps/hero_run,12
.engine2d.animation.loop/hero_run,true
.engine2d.animation.play/hero_run
.engine2d.animation.crossfade/idle,hero_run,0.15
.engine2d.animation.speed/hero_run,1.5
.engine2d.animation.stop/hero_run
```
