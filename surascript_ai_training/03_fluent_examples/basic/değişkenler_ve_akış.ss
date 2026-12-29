# === Sura Script — Değişkenler ve Akış Kontrolü ===
# Öğrenme hedefi: VAR atama, IF/GOTO döngüsü, SLEEP, EXIT.

LABEL can_döngüsü

VAR $can = 100

# Ölüm kontrolü
IF $can <= 0 GOTO ölüm

# Canı göster ve azalt
.gameplay.set.hp/$can
.ui.show_message/Can: $can
SLEEP 800

# Canı 10 azalt ve döngüye devam et
$can = $can - 10
GOTO can_döngüsü

LABEL ölüm
.audio.play.sfx/ölüm_sesi
.ui.show_message/Oyun Bitti!
EXIT
