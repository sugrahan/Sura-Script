# Değişkenler ve Akış Kontrolü — Ayrıntılı Rehber

## Değişken Kullanımı

Sura Script'te değişkenler `$` öneki ile başlar ve `VAR` anahtar kelimesi ile tanımlanır (isteğe bağlı).

### Tanımlama
```
VAR $can = 100
VAR $altin = 0
VAR $seviye = 1
VAR $adi = "Kahraman"
```

### Atama
```
$can = 80
$altin = $altin + 10
$seviye = 2
```

### Kullanım (komut argümanında)
```
.gameplay.set_hp/$can
.gameplay.add_gold/$altin
.ui.show_message/$adi
```

## Akış Kontrolü Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `LABEL <isim>` | Etiket (durak) tanımla | `LABEL ana_dongu` |
| `<isim>:` | Kısa etiket biçimi | `ana_dongu:` |
| `GOTO <isim>` | Belirtilen etikete zıpla | `GOTO ana_dongu` |
| `CALL <isim>` | Alt rutini çağır | `CLL düsman_hareket` |
| `RETURN` | Çağıran yere geri dön | `RETURN` |
| `IF <koşul> GOTO <isim>` | Koşullu zıplama | `IF $can <= 0 GOTO oyun_bitti` |
| `SLEEP <ms>` | Milisaniye cinsinden bekle | `SLEEP 500` |
| `EXIT` | Programı sonlandır | `EXIT` |

### Koşul Biçimi
Koşullar değişken karşılaştırmalarıdır:
- `$a == $b` (eşit)
- `$a != $b` (eşit değil)
- `$a > $b` (büyük)
- `$a < $b` (küçük)
- `$a >= $b` (büyük veya eşit)
- `$a <= $b` (küçük veya eşit)

### Örnek: Can Kontrolü Döngüsü

```
LABEL can_kontrol
VAR $can = 100

IF $can <= 0 GOTO ölüm
.gameplay.set_hp/$can
.ui.show_message/Can: $can
SLEEP 1000
$can = $can - 10
GOTO can_kontrol

LABEL ölüm
.ui.show_message/Öldünüz!
.audio.play.sfx/ölüm_sesi
EXIT
```

### Örnek: Görev Takip Sistemi

```
.data.quest/görev_1,başladı
.data.quest/görev_1,0

LABEL görev_döngü
.data.quest/görev_1,durum
IF $durum == tamamlandı GOTO görev_bitir
.gameplay.add_xp/10
.data.quest/görev_1,1
SLEEP 2000
GOTO görev_döngü

LABEL görev_bitir
.ui.show_message/Görev Tamamlandı!
.gameplay.add_gold/100
EXIT
```

## En İyi Uygulamalar

1. **Değişken isimleri açıklayıcı olsun:** `$can`, `$altin`, `$seviye` (kısaltmalarından kaçının)
2. **Etiketler büyük/küçük harf duyarlıdır:** `LABEL Başlat` ≠ `LABEL başlat`
3. **IF koşulları tek satırda yazılmalıdır:** `IF $can <= 0 GOTO ölüm`
4. **Sonsuz döngülerde SLEEP kullanın:** Aksi takdirde 60 FPS döngü donabilir.
5. **Her program EXIT ile bitmelidir:** Kaynakları serbest bırakır.
