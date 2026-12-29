# === ALIŞTIRMA 1 (BAŞLANGIÇ): Değişken ve Temel Can ===
# Görev: Bir oyuncu değişkeni tanımlayın, canı 100 yapın ve ekrana yazdırın.
# Beklenen çıktı: .gameplay.set.hp/100 ve .ui.show_message ile can mesajı.

LABEL başla
VAR $can = 100
.gameplay.set.hp/$can
.ui.show_message/Can: $can
EXIT
