# === SuraGL — Sinematik Kamera Örneği ===
# Kamera, farklı noktalar arasında hareket ederek sinematik bir geçiş oluşturur.

LABEL sinematik_baslat

.suragl.init
.suragl.set.camera/sinematic_kamera

# Nokta 1
.surascript.3d.camera.pos/-20/15/30
.surascript.3d.camera.look/0/5/0
SLEEP 2000

# Nokta 2
.surascript.3d.camera.pos/0/25/10
.surascript.3d.camera.look/0/5/0
SLEEP 2000

# Nokta 3
.surascript.3d.camera.pos/20/15/30
.surascript.3d.camera.look/0/5/0
SLEEP 2000

.suragl.render.frame
.suragl.run.loop/60
EXIT
