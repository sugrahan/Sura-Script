# === ALIŞTIRMA 8 (İLERİ): Sürekli Düşman Takibi ===
# Görev: Düşmanı sürekli takip eden bir döngü yazın; can 0'a düşerse bitirin.
# İpucu: .ai.move_to, IF $can <= 0 GOTO, SLEEP.

LABEL takip_dongusu
VAR $can = 100
IF $can <= 0 GOTO bitir
.ai.move_to/düşman_01,$oyuncu_x,$oyuncu_y
.gameplay.set.hp/$can
SLEEP 500
GOTO takip_dongusu
LABEL bitir
.ui.show_message/Düşman yendi!
EXIT
