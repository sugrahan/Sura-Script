# === ALIŞTIRMA 9 (İLERİ): 3D Sahne ===
# Görev: SuraGL 3D sahnesini başlatın, kamerayı konumlandırın, ışık ekleyin ve bir küp spawn edin.
# İpucu: .suragl.init, .suragl.set.camera, .suragl.add.light, .surascript.3d.spawn.cube.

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
