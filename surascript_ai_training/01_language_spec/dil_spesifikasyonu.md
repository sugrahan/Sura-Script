# Sura Script Dil Spesifikasyonu — Sözdizimi ve Kategori Hiyerarşisi

**Motor:** SuraScript 2027.01 (Genesis Edition)  
**Yaratıcı:** Supra  
**Uzantı:** `.ss` (kaynak), ayrıca `.txt`, `.md`, `.py`, `.json`, `.sart`, `.sproj`, vb. desteklenir.

---

## 1. Genel Bakış

Sura Script, 2D/3D hibrit oyun motoru ve geliştirme ekosistemi için özel olarak tasarlanmış, nokta-noktalı komut tabanlı bir betik dilidir. Komutlar şu iki biçimde yazılabilir:

- **Modern (önerilen):** `.kategori.eylem/arg1/arg2/...` veya `.kategori.eylem arg1, arg2`
- **Legacy (eski):** `KATEGORI:EYLEM arg1, arg2`

Örnekler:
```
.gameplay.set_hp/100
.gameplay.set_hp 100
GAMEPLAY:SET_HP 100
```

---

## 2. Komut Biçimi ve Söz Dizimi

### 2.1 Komut Satırı

```
<komut> [/arg1/arg2/...]   (modern, çift nokta ile ayrılmış)
<komut> arg1, arg2, ...     (modern, virgülle ayrılmış)
KATEGORI:EYLEM arg1, arg2   (legacy, büyük harf)
```

- Komut her zaman bir nokta (`.`) ile başlar (modern formda).
- Kategori ve eylem nokta ile birleştirilir: `.gameplay.set_hp`
- Argümanlar `/` ile ayrılarak veya virgülle birlikte yazılır.

### 2.2 Değişkenler

```
VAR $isim = değer        # Yeni değişken tanımla
$isim = değer            # Değişken ata / güncelle
$isim                    # Değişkenin değerini kullan
```

Örnek:
```
VAR $hp = 100
VAR $gold = 50
.gameplay.set_hp/$hp
```

### 2.3 Etiketler ve Akış Kontrolü

```
LABEL <isim>              # Etiket tanımla
<isim>:                   # Kısa etiket biçimi ( alternatif )
GOTO <isim>               # Etikete zıpla
CALL <isim>               # Alt rotinu çağır
RETURN                    # Çağıran yere geri dön
IF <koşul> GOTO <isim>    # Koşullu zıplama
SLEEP <ms>                # Belirtilen milisaniye bekle
EXIT                      # Programı sonlandır
```

Örnek:
```
LABEL başlangıç
VAR $can = 100
IF $can <= 0 GOTO oyun_bitti
.gameplay.set_hp/$can
GOTO başlangıç
LABEL oyun_bitti
.ui.show_message/Can bitti!
EXIT
```

---

## 3. 10 Kademe Kategori Hiyerarşisi

Sura Script'te komutlar 10 kademealtı sıraya göre düzenlenmiştir. Bir komut çalıştırılmadan önce, önceki komutun kategorisi bu hiyerarşide uygun bir sırada olmalıdır. Hiyerarşiyi ihlal eden kod, `SuraCategoryOrderError` hatasıyla karşılaşır.

| Kademe | Kategori | İçerik |
|--------|----------|--------|
| 1 | `data` | Veri, bellek güvenliği, şifreleme (en üstte) |
| 1 | `gameplaydata`, `imagedata`, `inputdata`, `musicdata`, `networkdata`, `physicsdata`, `suragldata`, `worlddata`, `enemydata`, `assetdata` | Veri alt-kategorileri |
| 1 | `encrypt`, `decrypt`, `json`, `security` | Güvenlik |
| 2 | `gameplay` | Karakter, can, para, envanter, görevler |
| 2 | `quest`, `needs`, `alchemy` | Oyun veri alt-kategorileri |
| 3 | `assets` | Sprite, harita |
| 3 | `imagelayer`, `tileset`, `animation` | Varlık alt-kategorileri |
| 4 | `world` | Dünya, oda, harita, ızgara |
| 4 | `chunk`, `sector`, `biome`, `dungeon` | Dünya alt-kategorileri |
| 5 | `audio` | Ses, müzik, 효과 |
| 5 | `music`, `sfx`, `ambient` | Ses alt-kategorileri |
| 6 | `input` | Klavye, fare, dokunmatik, oyun kolu |
| 6 | `keyboard`, `mouse`, `touch`, `gamepad` | Girdi alt-kategorileri |
| 7 | `physics` | Fizik, çarpışma, ağırlık |
| 7 | `collider`, `rigidbody`, `gravity` | Fizik alt-kategorileri |
| 8 | `ai` | Yapay zeka, NPC, davranış ağacı |
| 8 | `npc`, `behavior`, `perception`, `faction` | AI alt-kategorileri |
| 9 | `ui` | Kullanıcı arayüzü, menü, HUD |
| 9 | `window`, `button`, `text`, `panel` | UI alt-kategorileri |
| 10 | `runtime` | Çalışma zamanı, döngü, kare, çıkış (en altında) |
| 10 | `loop`, `frame`, `tick`, `exit` | Çalışma zamanı alt-kategorileri |

**Kural:** Daha yüksek kademeden (küçük numara) daha düşük kademeye (büyük numara) geçiş serbesttir; tersi (düşükten yükseğe) sadece özel izinle veya sıfırlama sonrası geçilir.

Örnek (geçerli sıralama):
```
.data.coin/50          # Kademe 1 (veri)
.gameplay.set_hp/100   # Kademe 2 (oyun)
.world.load/maze_01    # Kademe 4 (dünya)
.ui.show_message/Hoş geldiniz  # Kademe 9 (UI)
.runtime.exit          # Kademe 10 (çıkış)
```

---

## 4. Yorum Satırları

`#` ile başlayan satırlar yorum satırıdır ve çalıştırılmaz.

```
# Bu bir yorum satırıdır
.gameplay.set_hp/100   # Canı 100 yap
```

---

## 5. Örnek Bir Tam Program

```
# === Sura Script Örnek Programı ===
LABEL başlat

# 1. Kademe: Veri
.data.coin/50
.data.item/kılıç
.data.player/hp,100,level,1

# 2. Kademe: Oyun
.gameplay.set_hp/100
.gameplay.set_gold/50
.quest.start/başlangıç_görevi

# 3. Kademe: Varlık
.assets.load_sprite/kahraman,karakter.png
.tileset.load/dungeon_tiles

# 4. Kademe: Dünya
.world.load/maze_01
.chunk.generate/0,0

# 5. Kademe: Ses
.audio.play.bgm/ana_tezahürat

# 6. Kademe: Girdi
.input.enable/keyboard

# 7. Kademe: Fizik
.physics.enable_gravity/9.8

# 8. Kademe: AI
.ai.npc.spawn/goblin,10,20

# 9. Kademe: UI
.ui.show_panel/hud
.ui.set_text/can_label,$hp

# 10. Kademe: Çalışma zamanı
.runtime.loop/60
```

---

## 6. Hata Türleri

| Hata | Anlamı |
|------|--------|
| `SuraCategoryOrderError` | Kategori hiyerarşisi ihlali |
| `SyntaxError` | Geçersiz sözdizimi |
| `NameError` | Tanımlanmamış değişken/etiket |
| `TypeError` | Yanlış argüman türü |
| `ValueError` | Geçersiz argüman değeri |
| `SecurityError` | Güvenlik kısıtlaması ihlali |
