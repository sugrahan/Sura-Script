# === ALIŞTIRMA 5 (ORTA): Görev ve Ödül ===
# Görev: Bir görevi başlatın, XP kazanın, 100 altın verin ve görev tamamlandı mesajı gösterin.
# İpucu: .data.quest, .gameplay.add.xp, .gameplay.add.coin, .gameplay.complete.quest.

LABEL başla
.data.quest/maze_01,başladı
.gameplay.add.xp/50
.gameplay.add.coin/100
.data.quest/maze_01,tamamlandı
.gameplay.complete.quest/maze_01
.ui.show_message/Görev Tamamlandı! +100 altın
EXIT
