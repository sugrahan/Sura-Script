# Orta Seviye — Çözümler

## Alıştırma 4: Can Döngüsü ve Ölüm
```ss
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
```

## Alıştırma 5: Görev ve Ödül
```ss
LABEL başla
.data.quest/maze_01,başladı
.gameplay.add.xp/50
.gameplay.add.coin/100
.data.quest/maze_01,tamamlandı
.gameplay.complete.quest/maze_01
.ui.show_message/Görev Tamamlandı! +100 altın
EXIT
```

## Alıştırma 6: Düşman Oluşturma
```ss
LABEL başla
.ai.enemy.spawn/orc,30,40
.ai.enemy.set_behavior/orc,patrol
.npc.patrol.add_waypoint/orc,10,20
.npc.patrol.add_waypoint/orc,100,20
.behavior.tree.run/orc_ai
EXIT
```
