# === SuraScript — NPC ve AI Örneği ===
# Bu dosya, NPC3D ve AI sisteminin tüm özelliklerini gösterir.
# Sürüm: SuraScript 2027.01 (Genesis Edition)

LABEL npc_ai_ornek

# ==============================================================================
# 1. NPC OLUŞTURMA
# ==============================================================================
.ai.npc.spawn/goblin_01,10,20
.ai.npc.spawn/goblin_02,30,40
.ai.npc.spawn/goblin_03,50,60

# ==============================================================================
# 2. KİŞİLIK AYARLARI
# ==============================================================================
.ai.npc.set_personality/goblin_01,macera_sever
.ai.npc.set_personality/goblin_02,agresif
.ai.npc.set_personality/goblin_03,sessiz

# ==============================================================================
# 3. KONUŞMA
# ==============================================================================
.ai.npc.say/goblin_01,Merhaba kahraman!
.ai.npc.say/goblin_02,Gidip gel, babam!
.ai.npc.say/goblin_03,...

# ==============================================================================
# 4. HAREKET VE PATROL
# ==============================================================================
.npc.move.to/goblin_01,100,200
.npc.patrol.add_waypoint/goblin_01,10,20
.npc.patrol.add_waypoint/goblin_01,100,20
.npc.patrol.add_waypoint/goblin_01,100,100
.npc.patrol.add_waypoint/goblin_01,10,100

# ==============================================================================
# 5. ALGILAMA
# ==============================================================================
.npc.perception.set/goblin_01,120
.npc.perception.set/goblin_02,100
.npc.perception.set/goblin_03,80

# ==============================================================================
# 6. DÜŞMAN AI
# ==============================================================================
.ai.enemy.spawn/orc_01,30,40
.ai.enemy.set_behavior/orc_01,patrol
.ai.enemy.decide/orc_01
.ai.enemy.set_behavior/orc_01,agresif

# ==============================================================================
# 7. DAVRANIŞ AĞACI (SART)
# ==============================================================================
.sart.compile/goblin_patrol_agaci
.sart.bind/goblin_01,goblin_patrol_agaci
.sart.bind/goblin_02,goblin_patrol_agaci
.sart.bind/goblin_03,goblin_patrol_agaci
.behavior.tree.run/goblin_patrol_agaci
.behavior.tree.tick_all

# ==============================================================================
# 8. SİYAH TAHTA (Blackboard)
# ==============================================================================
.npc.blackboard.set/goblin_01,hedef,oyuncu
.npc.blackboard.set/goblin_01,agro_mesafesi,120
.npc.blackboard.set/goblin_01,durum,patrol
.npc.blackboard.set/goblin_02,hedef,oyuncu
.npc.blackboard.set/goblin_02,agro_mesafesi,100

# ==============================================================================
# 9. NAVMESH
# ==============================================================================
.ai.set.navmesh/dungeon_haritası

# ==============================================================================
# 10. TEHDİT PAYLAŞIMI
# ==============================================================================
.npc.blackboard.set/goblin_01,tehdit_konumu,$oyuncu_x,$oyuncu_y
.npc.blackboard.set/goblin_02,tehdit_konumu,$oyuncu_x,$oyuncu_y
.npc.blackboard.set/goblin_03,tehdit_konumu,$oyuncu_x,$oyuncu_y

# ==============================================================================
# 11. DÖNGÜ
# ==============================================================================
LABEL ai_döngüsü
.ai.enemy.decide/orc_01
.behavior.tree.tick_all
SLEEP 100
GOTO ai_döngüsü

EXIT
