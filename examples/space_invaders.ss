// ==============================================================================
// SURASCRIPT ÖRNEK 1: GALACTIC DEFENDER - RETRO ARCADE SPACE SHOOTER
// Tür: 2D Hızlı Aksiyon & Uzay Savaşı (Retro Arcade Shooter)
// Özellikler: Bullet-Time (Zaman Yavaşlatma), Parçacık Patlamaları, Ekran Sarsıntısı,
//             Silah Yükseltmeleri ve Korumalı Skor Hafızası (Shadow Memory)
// ==============================================================================

// 1. GÜVENLİK VE SKOR SİSTEMİ (SHADOW MEMORY DRM)
.surascript.gameplaydata.coin/0
.surascript.gameplaydata.player/100/100/1
.data.memory.secure/coin
.data.memory.secure/player_hp

// 2. RETRO ARCADE ARAYÜZ VE BAŞLIK
.ui.show.notification/"GALACTIC DEFENDER: SuraScript Arcade Başlatıldı!"/3
.music.play.bgm/"arcade_retro_theme"
.music.set.volume/0.8

// 3. UZAY GEMİSİ SİLAH SİSTEMİ VE LAZER YAPILANDIRMASI
// Plazma Topu ve Çift Lazer Donanımı
.weapon.create/plasma_cannon/45/100
.weapon.set.type/plasma_cannon/projectile
.weapon.set.ammo/plasma_cannon/100/500
.fps.weapon.crosshair/CROSS/"#00FF88"
.fps.weapon.recoil/0.05/0.02/4.0

// 4. BULLET-TIME VE ZAMAN KONTROLÜ
// Kritik durumlarda zamanı %30 hızına yavaşlatma mekaniği
.time.scale/1.0
.camera.zoom/1.0/0.1

// 5. UZAY HARİTASI VE ÇİFT TAMPONLU EKRAN
.assets.create.map/space_sector_7/40/20
.engine.set.resolution/80/24
.surascriptengine.set.framerate/60

// 6. DÜŞMAN DALGASI (ALIEN INVADERS) VE YOL PLANLAMASI
// Dalga 1: İzci Gemileri (Scout UFO)
.enemy.spawn/scout_1/"Gözcü UFO Alpha"/10/3/30/10/12/PATROL
.enemy.set.patrol/scout_1/10/3/25/3
.enemy.spawn/scout_2/"Gözcü UFO Beta"/30/3/30/10/12/PATROL
.enemy.set.patrol/scout_2/30/3/15/3

// Dalga 2: Zırhlı İstilacı (Alien Dreadnought)
.enemy.spawn/alien_cruiser/"Uzay Kruvazörü"/20/6/120/25/16/CHASE

// 7. GÖREV VE OYUN BAŞLANGIÇ LOGLARI
.quest.start/quest_defend_earth/"Sektör 7'deki İstilacı Filoyu Yok Et"/3
.dialogue.show/filo_komutani/"[Telsiz Yayını] Komutan: Pilot! Sektör 7 saldırı altında. Plazma toplarını hazırla!"

// 8. ÇARPIŞMA VE EFEKT SİSTEMİ (PARTİKÜL + SARSINTI)
.particle.create.emitter/thruster_particles/star_dust/50
.particle.burst/40/12/CYAN/35
.camera.shake/1.5/0.3
.ui.shake.screen/2

// 9. SKOR VE ÖDÜL KAZANIMI
.gameplay.add.coin/250
.gameplay.add.xp/500
.music.play.sfx/POWERUP

// 10. OYUN BİLGİLENDİRMESİ VE GÖREV TAMAMLAMA
.gameplay.log/"Sektör 7 temizlendi. 250 Kredi ve 500 XP kazanıldı!"
.quest.complete/quest_defend_earth
.ui.show.notification/"DALGA 1 TAMAMLANDI! Zafer İnsanlığın!"/4
