# İleri Seviye — Çözümler

## Alıştırma 7: Tam Oyun Döngüsü
```ss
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
```

## Alıştırma 8: Sürekli Düşman Takibi
```ss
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
```

## Alıştırma 9: 3D Sahne
```ss
LABEL başla
.suragl.init
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0,10,0
.suragl.add.light/ana,10,20,30
.suragl.set.skybox/gecelik
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01,0,0,0
.suragl.render.frame
.suragl.run.loop/60
EXIT
```
