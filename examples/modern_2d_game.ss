// ==============================================================================
// SuraScript: Modern 2D Donanım Hızlandırmalı Grafik Motoru Örneği
// Lead Architect & Creator: Supra | © 2026 Sura Project
// ==============================================================================

// 1. DATA KADEMESİ (SHADOW MEMORY & VERİLER)
.data.memory.secure/hp
.data.memory.secure/gold

// 2. GAMEPLAY KADEMESİ (KARAKTER İSTATİSTİKLERİ VE ENVANTER)
.gameplay.set.hp/100
.gameplay.set.max_hp/100
.gameplay.add.gold/75
.gameplay.add.item/potion_hp/"Kutsal Şifa İksiri"/potion/3
.gameplay.start.quest/[quest_dungeon]/[Kadim Zindan Muhafızları]/[3]
.gameplay.log/"SuraScript 2D Donanım Hızlandırmalı Grafik Motoru Başlatıldı!"

// 3. ASSETS KADEMESİ (SPRITE & TİLEMAP TANIMLARI)
.assets.register.map/pro_dungeon/"############################################################\n#·············#·······························#···········#\n#··@··········#·············g·················#·····$·····#\n#·············#·······························#···········#\n#······H······+·······························+···········#\n#·············#·······························#···········#\n###############·······························#############\n#···························S·····························#\n#·························································#\n#·········########################################········#\n#·········#······································#········#\n#·········#··················$···················#········#\n#·········#······································#········#\n#·········+··················g···················+········#\n#·········#······································#········#\n#·········#······································#········#\n############################################################"

.assets.load.map/pro_dungeon

// 4. MOTOR, PENCERE VE KAMERA (ENGINE2D & CAMERA2D)
.engine2d.init/1280/720/"SuraScript Pro 2D Graphic Engine"
.camera2d.pos/300/200
.camera2d.zoom/1.2
.camera2d.shake/6.0/0.3

// 5. SES EFEKTİ
.music.play.sfx/LEVEL_UP

// 6. GİRDİ
.input.bind/w/move_up
.input.bind/s/move_down
.input.bind/a/move_left
.input.bind/d/move_right

// 7. PARÇACIK EFEKTLERİ (PARTICLES)
.particle.emit/magic/300/200/30
.particle.emit/fire/180/160/25

// 8. DİNAMİK 2D IŞIKLANDIRMA (LIGHTING2D)
.light2d.ambient/#090d16/0.82
.light2d.point/300/200/240/#ffd27f/1.0/true

// 9. VEKTÖREL ARAYÜZ (DRAW2D)
.draw2d.rect/20/20/320/30/#141824/true/6
.draw2d.text/35/26/"SURASCRIPT 2D GRAPHIC ENGINE v2027"/16/"#00e5ff"

.engine2d.render
