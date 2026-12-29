# === Sura Script — SuraGL İlk 3D Sahne ===
# Öğrenme hedefi: 3D başlatma, kamera, ışık, malzeme, render döngüsü.

LABEL başla

# SuraGL 3D motoru başlat
.suragl.init
.suragl.set.quality/ultra
.suragl.set.scene_mode/dungeon

# Kamera ayarla
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0,10,0
.surascript.3d.camera.look/0,0,0

# Güneş ışığı
.surascript.3d.light.sun/1,1,1
.suragl.add.light/ana,10,20,30
.suragl.light.set.color/ana,255,255,255

# Gökyüzü ve sis
.suragl.set.skybox/gecelik
.suragl.set.fog/0.1,100

# Bloom ve post-processing
.suragl.set.bloom/1.0
.suragl.post.vhs_glitch/0.3

# 3D nesne oluştur (küp ve model)
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01,0,0,0
.surascript.3d.rotate/kutu_01,0,45,0
.surascript.3d.scale/kutu_01,2,2,2

# Malzeme (PBR)
.suragl.material.pbr/kutu_01,metalik
.suragl.material.emission/kutu_01,0.2

# Render döngüsü
.suragl.render.frame
.suragl.run.loop/60

# 10. Kademe
.runtime.loop/60
EXIT
