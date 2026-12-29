# === ALIŞTIRMA 4 (ORTA): Can Döngüsü ve Ölüm ===
# Görev: Canı 100'dan başlat, her saniye 10 azalt, 0'a indiğinde "Oyun Bitti!" yaz ve çık.
# İpucu: LABEL, IF/GOTO, SLEEP, .gameplay.set.hp, .ui.show_message.

LABEL can_dongusu
VAR $can = 100
IF $can <= 0 GOTO bitir
.gameplay.set.hp/$can
.ui.show_message/Can: $can
SLEEP 1000
$can = $can - 10
GOTO can_dongusu
LABEL bitir
.ui.show_message/Oyun Bitti!
EXIT
