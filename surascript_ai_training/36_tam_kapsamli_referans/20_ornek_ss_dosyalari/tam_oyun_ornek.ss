# === SuraScript — Tam Oyun Örneği ===
# Bu dosya, SuraScript'in tüm temel bileşenlerini içeren
# kapsamlı bir oyun örneğidir.
# Sürüm: SuraScript 2027.01 (Genesis Edition)
# Yazar: Supra

LABEL başlangıç

# ==============================================================================
# KADEME 1: VERİ (Data)
# ==============================================================================
.data.coin/100
.data.item/kılıç
.data.item/potion
.data.player/kahraman,100,1
.data.quest/maze_01,başladı
.data.quest/maze_01,0
.data.memory.secure/kayıt_anahtar,şifreli_değer

# ==============================================================================
# KADEME 2: OYUN MEKANİĞİ (Gameplay)
# ==============================================================================
.gameplay.set.hp/100
.gameplay.set.max.hp/100
.gameplay.add.coin/50
.gameplay.add.xp/50
.gameplay.add.item/kalkan
.gameplay.start.quest/maze_01
.gameplay.set.flag/kapı_açık

# ==============================================================================
# KADEME 3: VARLIKLAR (Assets)
# ==============================================================================
.assets.load.sprite/kahraman,karakter.png
.assets.load.sprite/goblin,goblin.png
.assets.load.map/maze_01,dungeon.tmx
.assets.register.sprite/kahraman,karakter.png,32,32
.assets.register.sprite/goblin,goblin.png,32,32
.tileset.load/dungeon_kareler

# ==============================================================================
# KADEME 4: DÜNYA VE MOTOR (World & Engine & 3D)
# ==============================================================================
.world.load.2d/maze_01
.chunk.create/0,0
.chunk.create/1,0
.chunk.generate.features/0,0
.chunk.set.biome/0,0,karınca_köyü
.chunk.set.render_distance/16

# SuraGL 3D Başlatma (isteğe bağlı)
.suragl.init
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/12/30
.surascript.3d.camera.look/0/0/0
.suragl.add.light/gunes/10/20/30
.suragl.light.set.color/gunes/255/255/255
.suragl.set.skybox/gecelik
.suragl.set.scene_mode/dungeon
.suragl.set.fog/5/100
.suragl.set.bloom/0.7
.suragl.set.ssao/true
.suragl.set.quality/high

# ==============================================================================
# KADEME 5: SES (Audio)
# ==============================================================================
.audio.play.bgm/ana_tezahürat
.audio.set.volume/0.6
.audio.play.sfx/zil

# ==============================================================================
# KADEME 6: GİRDİ (Input)
# ==============================================================================
.input.enable/keyboard
.input.bind.key/w,ileri
.input.bind.key/a,sol
.input.bind.key/s,geri
.input.bind.key/d,sağ
.mobile.controls.enable
.mobile.touch.enable

# ==============================================================================
# KADEME 7: FİZİK (Physics)
# ==============================================================================
.physics.set.gravity/9.8
.physics.enable.collision/kahraman
.physics.hitbox.box/kahraman,0,0,32,32

# ==============================================================================
# KADEME 8: YAPAY ZEKA VE NPC (AI)
# ==============================================================================
.ai.npc.spawn/goblin,10,20
.ai.npc.set_personality/goblin,macera_sever
.ai.npc.say/goblin,Merhaba kahraman!
.ai.enemy.spawn/orc,30,40
.ai.enemy.set_behavior/orc,patrol
.ai.enemy.decide/orc
.npc.patrol.add_waypoint/goblin,10,20
.npc.patrol.add_waypoint/goblin,100,20
.npc.perception.set/goblin,120
.npc.blackboard.set/goblin,hedef,oyuncu
.behavior.tree.run/goblin_ai
.sart.compile/dusman_patrol
.sart.bind/goblin,dusman_patrol
.ai.set.navmesh/dungeon_haritası

# ==============================================================================
# KADEME 9: ARAYÜZ (UI)
# ==============================================================================
.ui.show_panel/hud
.ui.show_panel/envanter_paneli
.ui.set_text/can_label,$hp
.ui.set_text/altin_label,$altin
.ui.show_message/Hoş geldiniz, kahraman!
.ui.show.notification/Yeni eşya elde edildi: kalkan
.ui.show.inventory
.ui.dialogue.show/köylü_01,Merhaba! Yardıma ihtiyacım var.
.ui.dialogue.choice/Evet,Hayır
.ui.typewriter.text/Sistem hazır...
.ui.draw.hud

# ==============================================================================
# KADEME 10: ÇALIŞMA ZAMANI (Runtime)
# ==============================================================================
.runtime.loop/60

# ==============================================================================
# AKIŞ KONTROLÜ DÖNGÜSÜ
# ==============================================================================
LABEL ana_döngü

# Can kontrolü
IF $can <= 0 GOTO oyun_bitti

# Oyun mantığı burada çalışır
.gameplay.set.hp/$can
.ui.set_text/can_label,$can

# Kare bekle (yaklaşık 60 FPS)
SLEEP 16

# Döngüye devam et
GOTO ana_döngü

LABEL oyun_bitti
.audio.play.sfx/ölüm_sesi
.ui.show_message/Oyun Bitti!
.ui.show_message/Toplam Altın: $altin
.ui.show_message/Toplam XP: $xp
SLEEP 3000
EXIT

# ==============================================================================
# SON
# ==============================================================================
