# === SuraScript — SuraGL 3D Tam Örnek ===
# Bu dosya, SuraGL 3D motorunun tüm özelliklerini gösterir.
# Sürüm: SuraScript 2027.01 (Genesis Edition)

LABEL suragl_3d_ornek

# ==============================================================================
# 1. MOTOR BAŞLATMA
# ==============================================================================
.suragl.init
.suragl.set.quality/ultra
.suragl.set.render_scale/1.0

# ==============================================================================
# 2. KAMERA AYARLARI
# ==============================================================================
.suragl.set.camera/ana_kamera
.surascript.3d.camera.pos/0/12/30
.surascript.3d.camera.look/0/0/0
.camera2d.follow/oyuncu,5,8
.camera2d.zoom/1.2

# ==============================================================================
# 3. IŞIKLANDIRMA
# ==============================================================================
# Güneş ışığı
.surascript.3d.light.sun/1/1/0

# Nokta ışıkları
.suragl.add.light/mum_01/0/3/0
.suragl.light.set.color/mum_01/255/200/150
.suragl.add.light/mum_02/10/3/10
.suragl.light.set.color/mum_02/255/180/120
.suragl.add.light/kırmızı_lamba/5/5/5
.suragl.light.set.color/kırmızı_lamba/255/100/50

# ==============================================================================
# 4. ÇEVRE VE GÖKYÜZÜ
# ==============================================================================
.suragl.set.skybox/gecelik
.suragl.set.scene_mode/dungeon
.suragl.set.fog/5/100
.suragl.shadow.softness/0.6
.suragl.set.ssao/true

# ==============================================================================
# 5. POST-İŞLEME EFEKTLERİ
# ==============================================================================
.suragl.set.bloom/0.7
.suragl.set.godrays/true
.suragl.set.lut/dungeon_amber
.suragl.set.post/cinematik
.suragl.post.depth_of_field/true
.suragl.post.lens_flare/true
.suragl.post.vhs_glitch/0.2

# ==============================================================================
# 6. MODELLER VE NESNELER
# ==============================================================================
# Küp oluştur
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01/0/0/0
.surascript.3d.rotate/kutu_01/0/45/0
.surascript.3d.scale/kutu_01/2/2/2

# Model yükle
.model.import/assets/models/karakter.obj
.model.spawn/karakter_01
.model.position/karakter_01/0/0/0
.model.rotate/karakter_01/0/90/0
.model.scale/karakter_01/1.5/1.5/1.5

# Malzeme ve renk
.suragl.material.pbr/kutu_01/0.0/1.0
.suragl.material.emission/kutu_01/0.3
.suragl.material.tessellation/kutu_01/8
.model.set.material/karakter_01/metalik
.model.set.color/karakter_01/gri

# Animasyon
.model.anim.play/karakter_01/koşu
.model.anim.speed/karakter_01/1.2
.model.anim.crossfade/0.3

# ==============================================================================
# 7. VOLUMETRIK EFEKTLER
# ==============================================================================
.suragl.volumetric.fog/true
.suragl.volumetric.light/true
.suragl.fluid.blood_pool/0/0

# ==============================================================================
# 8. SHADER VE İLERİ EFEKTLER
# ==============================================================================
.suragl.shader.inject/cell_shading
.suragl.shader.ascii_mode/false
.suragl.gi.enable/true
.suragl.ssr.enable/true

# ==============================================================================
# 9. RENDER DÖNGÜSÜ
# ==============================================================================
.suragl.render.frame
.suragl.run.loop/60

EXIT
