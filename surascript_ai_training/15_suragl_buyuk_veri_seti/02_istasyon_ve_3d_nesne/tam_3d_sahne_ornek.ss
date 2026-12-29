# === SuraGL — Tam 3D Sahne Örneği ===
# Bu dosya, SuraGL'in temel bileşenlerinin bir arada nasıl kullanıldığını gösterir.
# Sıralama: Veri → Oyun → Dünya → SuraGL → UI → Runtime

LABEL baslat

# --- Kademe 1: Veri ---
.data.coin/100
.data.item/kalkan
.data.player/kahraman,100,1

# --- Kademe 2: Oyun ---
.gameplay.set.hp/100
.gameplay.add.xp/50

# --- Kademe 3: Varlık ---
.assets.load.model/karakter,karakter.obj
.assets.load.texture/dugevar,duvar.png

# --- Kademe 4: SuraGL 3D ---
.suragl.init
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/12/30
.surascript.3d.camera.look/0/0/0

# Işıklandırma
.suragl.add.light/gunes/10/20/30
.suragl.light.set.color/gunes/255/255/255
.suragl.add.light/mum/5/5/5
.suragl.light.set.color/mum/255/200/150

# Model ve nesneler
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01/0/0/0
.surascript.3d.rotate/kutu_01/0/45/0
.surascript.3d.scale/kutu_01/2/2/2

.model.import/karakter.obj
.model.spawn/karakter_01
.model.position/karakter_01/0/0/0
.model.rotate/karakter_01/0/90/0
.model.set.material/karakter_01/metalik
.model.set.color/karakter_01/gri

# Çevre
.suragl.set.skybox/gecelik
.suragl.set.scene_mode/dungeon
.suragl.set.fog/5/100
.suragl.shadow.softness/0.6
.suragl.set.ssao/true

# Post işleme
.suragl.set.bloom/0.7
.suragl.set.godrays/true
.suragl.set.lut/dungeon_amber
.suragl.set.post/cinematik

# Kalite
.suragl.set.quality/high
.suragl.set.render_scale/1.0

# --- Kademe 5: Ses ---
.audio.play.bgm/ana_tezahürat
.audio.set.volume/0.6

# --- Kademe 6: Girdi ---
.input.enable/keyboard

# --- Kademe 7: Fizik ---
.physics.enable_gravity/9.8

# --- Kademe 8: AI ---
.ai.npc.spawn/goblin,10,20

# --- Kademe 9: UI ---
.ui.show_panel/hud
.ui.show_message/3D Sahne Yüklendi!

# --- Kademe 10: Çalışma Zamanı ---
.suragl.render.frame
.suragl.run.loop/60
.runtime.loop/60
EXIT
