# === Sura Script — Merhaba Dünya (Temel) ===
# Öğrenme hedefi: değişken, etiket, basit akış kontrolü ve çıkış.

LABEL başlat

# 1. Kademe: Veri
VAR $oyuncu_adi = "Kahraman"
VAR $can = 100
.data.player/$oyuncu_adi,$can,1

# 9. Kademe: UI
.ui.show_panel/hoş_geldiniz_paneli
.ui.show_message/Merhaba, $oyuncu_adi! Canın: $can

# 10. Kademe: Çalışma zamanı — kısa bir bekleme ve çıkış
SLEEP 2000
EXIT
