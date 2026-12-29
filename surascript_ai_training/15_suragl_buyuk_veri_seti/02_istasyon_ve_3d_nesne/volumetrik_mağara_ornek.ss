# === SuraGL — Volumetrik Mağara Sahnesi ===
# Hacimsel sis, ışın ışığı ve gece gökyüzü ile atmosferik bir mağara sahnesi.

LABEL magara_sahnesi

.suragl.init
.suragl.set.camera/mağara_kamerası
.surascript.3d.camera.pos/0/5/15
.surascript.3d.camera.look/0/0/0

# Gökyüzü ve tema
.suragl.set.skybox/mağara
.suragl.set.scene_mode/dungeon

# Volumetrik efektler
.suragl.volumetric.fog/true
.suragl.volumetric.light/true

# Sis ve gölge
.suragl.set.fog/2/50
.suragl.shadow.softness/0.8
.suragl.set.ssao/true

# Işık
.suragl.add.light/mum_01/0/3/0
.suragl.light.set.color/mum_01/255/200/150
.suragl.add.light/mum_02/10/3/10
.suragl.light.set.color/mum_02/255/180/120

# Model
.surascript.3d.spawn.cube/taş_01
.surascript.3d.move/taş_01/5/0/5
.suragl.material.pbr/taş_01/0.0/0.8

# Post işleme
.suragl.set.bloom/0.4
.suragl.set.lut/noir
.suragl.set.post/sinema

# Kalite
.suragl.set.quality/ultra

.suragl.render.frame
.suragl.run.loop/60
EXIT
