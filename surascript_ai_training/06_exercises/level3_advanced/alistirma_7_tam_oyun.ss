# === ALIŞTIRMA 7 (İLERİ): Tam Oyun Döngüsü ===
# Görev: Veri → Oyun → Dünya → Ses → AI → UI → Çalışma zamanı sırasıyla bir oyun başlatın.
# İpucu: Kategori hiyerarşisine uygun sıralamaya dikkat edin.

LABEL başla
# Kademe 1: Veri
.data.coin/50
.data.item/kılıç
.data.player/kahraman,100,1
# Kademe 2: Oyun
.gameplay.set.hp/100
.gameplay.add.xp/10
# Kademe 3: Varlık
.assets.load.sprite/kahraman,karakter.png
# Kademe 4: Dünya
.world.load.2d/maze_01
.chunk.create/0,0
# Kademe 5: Ses
.audio.play.bgm/ana_tezahürat
# Kademe 6: Girdi
.input.enable/keyboard
# Kademe 7: Fizik
.physics.enable_gravity/9.8
# Kademe 8: AI
.ai.npc.spawn/goblin,10,20
# Kademe 9: UI
.ui.show_panel/hud
.ui.show_message/Hoş geldiniz, kahraman!
# Kademe 10: Çalışma zamanı
.runtime.loop/60
EXIT
