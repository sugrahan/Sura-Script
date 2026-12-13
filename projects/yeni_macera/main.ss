// SuraGL 3D Boş Şablon (Haritasız - Sadece 1 Skybox): Yeni Macera
.suragl.init/1280/720/Yeni Macera
.suragl.set.scene_mode/blank
.suragl.set.skybox/day
.suragl.set.camera/0.0/2.0/0.0/0.0/-90.0

// Doğal Gökyüzü Atmosferi (Harita Yok, Zemin/Duvar Yok, Yalnızca 360 Derece Skybox)
.suragl.set.lut/natural
.suragl.set.post/1/0/0/0

.gameplay.set.hp/100
.gameplay.log/"3D Boş Sahne Başlatıldı. Harita Yok, Sadece Skybox."

.suragl.run.loop


// ==============================================================================
// SuraScript 3D World Builder Çıktısı: Yeni 3D Dünya
// Biyom: meadow | Gökyüzü: day | Obje Sayısı: 0
// ==============================================================================

.suragl.init/1280/720/"Yeni 3D Dünya"
.suragl.set.scene_mode/infinite_world
.suragl.set.skybox/day
.suragl.set.lut/natural
.suragl.set.fog/0.45,0.58,0.72/0.015
.suragl.set.camera/0.00/7.41/12.00/-12.0/-90.0

// 1. Sınırsız Chunk & Biyom Dünyası
.chunk.create/yeni_3d_dünya/meadow/0/64
.chunk.set.biome/yeni_3d_dünya/meadow
.chunk.set.water_level/yeni_3d_dünya/0.00
.chunk.generate.features/yeni_3d_dünya/true/true/true

// 3. Sahne Işıkları, Nesneler, NPC & Düşmanlar
.suragl.add.light/sun_main/15.0/30.0/12.0/1.0/0.96/0.88/4.5/80.0

.gameplay.log/"3D Dünya hazır: Yeni 3D Dünya (meadow / day)"
.suragl.run.loop






