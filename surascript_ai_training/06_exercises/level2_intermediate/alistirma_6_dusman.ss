# === ALIŞTIRMA 6 (ORTA): Düşman Oluşturma ===
# Görev: Bir orc düşmanını (30,40) oluşturun, patrol davranışını ayarlayın ve 2 waypoint ekleyin.
# İpucu: .ai.enemy.spawn, .ai.enemy.set_behavior, .npc.patrol.add_waypoint.

LABEL başla
.ai.enemy.spawn/orc,30,40
.ai.enemy.set_behavior/orc,patrol
.npc.patrol.add_waypoint/orc,10,20
.npc.patrol.add_waypoint/orc,100,20
.behavior.tree.run/orc_ai
EXIT
