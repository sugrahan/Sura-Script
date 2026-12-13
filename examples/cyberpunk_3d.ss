// ==============================================================================
// SURASCRIPT 3D SURAGL ÖRNEK: CYBERPUNK 2099 (NEON UNDERWORLD)
// Tür: 3D Donanım Hızlandırmalı Sinematik Aksiyon & PBR Simülasyonu
// Motor: SuraGL OpenGL 3.3 Core Profile + Deferred PBR Lighting + HDR Bloom
// ==============================================================================

// 1. GÜVENLİK VE OYUNCU HAFIZASI (SHADOW MEMORY)
.surascript.gameplaydata.coin/1500
.surascript.gameplaydata.player/100/100/5
.data.memory.secure/coin
.data.memory.secure/player_hp

// 2. SURAGL 3D HİBRİT GPU MOTORUNU BAŞLAT
.suragl.init/1280/720/"Cyberpunk 2099: Neon Yeraltı"
.suragl.set.scene_mode/cyberpunk
.suragl.set.skybox/cyberpunk
.suragl.set.quality/high

// 3. SİNEMATİK KAMERA KURULUMU
// Kamera Koordinatları: X=0, Y=1.8 (göz hizası), Z=6.5, Pitch=-4.0, Yaw=-90.0
.suragl.set.camera/0.0/1.8/6.5/-4.0/-90.0
.camera.zoom/65.0/0.1

// 4. SİNEMATİK POST-PROCESSING VE RENK DERECELENDİRME (LUT)
// Temalar: natural, cyberpunk, matrix, noir, dungeon_amber, blood_boss
.suragl.set.lut/cyberpunk
.suragl.set.bloom/true
.suragl.set.ssao/true
.suragl.set.godrays/true

// 5. ATMOSFERİK SİBER SİS VE IŞIK SAÇILIMI
.suragl.set.fog/0.05,0.08,0.18/0.05

// 6. PBR NEON DİNAMİK IŞIKLANDIRMA SİSTEMİ
// Işık 1: Neon Cyan Güç Reaktörü (Merkezde)
.suragl.add.light/reactor_core/0.0/1.8/0.0/0.15/0.85/1.0/6.0/16.0

// Işık 2: Neon Magenta / Pembe Reklam Panosu Işığı (Sol Duvar)
.suragl.add.light/neon_magenta/-6.0/3.0/-1.0/1.0/0.1/0.85/4.5/14.0

// Işık 3: Altın Sarısı / Turuncu Sokak Lambası (Sağ Giriş)
.suragl.add.light/street_amber/5.5/2.5/2.0/1.0/0.65/0.15/3.5/12.0

// 7. PBR MATERYAL VE YÜZEY AYARLARI
// Krom / Islak Asfalt Zemin: Metalik=0.9, Pürüzlülük=0.15
.surascript.3d.material.pbr/metal_floor/0.92/0.18/0.0/1.0
// Neon Işıma Paneli: Metalik=0.1, Pürüzlülük=0.05, Emisyon=3.5
.surascript.3d.material.pbr/neon_sign/0.1/0.05/3.5/1.0

// 8. SİBER DONANIM VE SİLAH RAYCASTİNG
.fps.weapon.crosshair/DOT/"#00FFFF"
.fps.weapon.recoil/0.12/0.04/3.2
.weapon.attach.scope/holographic_sight/2.0/true

// 9. DİYALOG VE GÖREV BİLGİLENDİRMESİ
.quest.start/quest_cyber_heist/"MegaCorp Veri Çekirdeğini Ele Geçir"/1
.dialogue.show/fixer_vance/"[Bağlantı Kuruldu] Vance: Ajan, reaktör odasına ulaştın. Veri çekirdeğini al ve alarmı çalmadan çık."

.music.play.sfx/POWERUP
.gameplay.log/"Cyberpunk 2099 3D sahnesi hazırlandı. W/A/S/D ile dolaşın, Fare ile bakın!"

// 10. İNTERAKTİF 60+ FPS GPU RENDER DÖNGÜSÜ
.suragl.run.loop
