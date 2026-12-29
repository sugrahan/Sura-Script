# === Sura Script — Düşman ve NPC Sistemi ===
# Öğrenme hedefi: NPC oluşturma, davranış, algılama, düşman AI, patrol.

LABEL başla

# 8. Kademe: AI / NPC
# Orc düşmanını oluştur
.ai.enemy.spawn/orc,30,40
.ai.enemy.set_behavior/orc,patrol
.ai.enemy.decide/orc

# Goblin NPC'si oluştur ve konuşturt
.ai.npc.spawn/goblin,10,20
.ai.npc.set_personality/goblin,macera_sever
.ai.npc.say/goblin,Merhaya hoş geldin!

# NPC hareket et ve patrol noktası ekle
.npc.move.to/goblin,100,200
.npc.patrol.add_waypoint/goblin,10,20
.npc.patrol.add_waypoint/goblin,100,20
.npc.patrol.add_waypoint/goblin,100,100

# Algılama ayarı (düşman oyuncuyu kaç birimden görür)
.npc.perception.set/goblin,120

# Karakterlik / siyah tahta
.npc.blackboard.set/goblin,hedef,oyuncu
.npc.personality.set/goblin,sessiz

# Davranış ağacı (SART)
.behavior.tree.run/goblin_ai_agaci
.sart.compile/düşman_patrol_agacı

# Navmesh
.ai.set.navmesh/dungeon_haritası

# 10. Kademe
.runtime.loop/60
EXIT
