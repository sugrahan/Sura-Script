# === Sura Script — Görev (Quest) Sistemi ===
# Öğrenme hedefi: veri bayrakları, görev başlatma/tamamlama, ödül.

LABEL başla

# Görevi başlat
.data.quest/maze_01,başladı
.data.quest/maze_01,0
.gameplay.start.quest/maze_01

LABEL görev_döngü

# Görev durumunu kontrol et
.data.quest/maze_01,durum
IF $durum == tamamlandı GOTO görev_bitir

# Görev sırasında XP kazan
.gameplay.add.xp/10
SLEEP 1000
GOTO görev_döngü

LABEL görev_bitir

# Ödül ver
.gameplay.add.coin/100
.gameplay.add.item/altın_kalkan
.data.quest/maze_01,tamamlandı
.gameplay.complete.quest/maze_01

.ui.show_message/Görev Tamamlandı! +100 altın
EXIT
