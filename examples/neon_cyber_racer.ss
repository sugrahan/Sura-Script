// ==============================================================================
// SURASCRIPT ÖRNEK 5: NEON CYBER RACER - HIGH-SPEED ARCADE NITRO DRIFT
// Tür: Fütüristik Gece Yarışı, Nitro Drift, Hızlı Araç Fiziği ve Parçacık Efektleri
// Özellikler: Neon Renk Paleti (LUT), HDR Bloom, Anamorfik Lens Flare, Nitro Egzoz
//             Kıvılcımları, Kamera Sarsıntısı, Tur Kontrol Noktaları ve JSON Rekor Kaydı
// ==============================================================================

// 1. PİLOT STATÜLERİ VE GÜVENLİ SHADOW MEMORY (KREDİ VE SEVİYE)
.surascript.gameplaydata.player/100/100/3
.surascript.gameplaydata.coin/1200
.surascript.gameplaydata.flag/checkpoint_lap1/0
.data.memory.secure/player_hp

// 2. SİNEMATİK GÖRSEL ATMOSFER: CYBERPUNK PALETİ, HDR BLOOM VE ANAMORFİK FLARE
.suragl.set.scene_mode/cyberpunk
.suragl.set.skybox/cyberpunk
.suragl.set.lut/cyberpunk
.suragl.set.quality/high
.suragl.set.bloom/true
.suragl.post.lens_flare/sun/anamorphic/0.85
.surascript.3d.light.sun/0.2/0.8/1.0/1.8

// 3. ARAÇ FİZİĞİ, YERÇEKİMİ VE NİTRO İTİŞİ
.physics.set.gravity/9.81
.physics.push/vehicle_interceptor/0/85
.gameplay.log/"Sura-X Interceptor motoru çalıştırıldı. Çift turbo devrede (850 HP)!"

// 4. NİTRO EGZOZ PLAZMA PARÇACIKLARI VE KIVILCIM PATLAMASI
.particle.create.emitter/nitro_exhaust/plasma/80
.particle.burst/nitro_exhaust/150
.music.play.sfx/POWERUP

// 5. YÜKSEK HIZ KAMERASI, ZOOM VE SARSINTI (CAMERA SHAKE)
.camera.zoom/1.2
.camera.shake/5.5/0.45

// 6. PİT EKİBİ TELSİZ İLETİŞİMİ VE İNTERAKTİF VİRAJ STRATEJİSİ
.dialogue.show/pit_crew/"[Telsiz - Pit Ekibi] Mühendis Jax: Son turdasın pilot! Nitro tüpleri tam dolu, virajda apexi kaçırma!"
.ui.dialogue.choice/choice_racing/"Son Viraj Taktiği Ne Olacak?"/"Aşırı Hızla Apex Kes (Riskli)"/"Kontrollü Drift Yap (Güvenli)"/"Nitro Bas ve Düzlüğe Fırla"

// 7. YARIŞ MÜZİĞİ VE SES EFEKTLERİ
.music.set.volume/0.85
.music.play.sfx/HIT

// 8. TUR REKORU, TECRÜBE VE ÖDÜL KAZANIMI
.gameplay.add.xp/500
.gameplay.add.coin/350
.gameplay.set.flag/checkpoint_lap1/1
.gameplay.log/"🏁 1. SIRA! Tur Süresi: 01:12.85 - Pist Rekoru Kırıldı!"
.ui.show.notification/"ŞAMPİYONLUK! +350 Kredi ve Altın Kupa Kazanıldı!"/4

// 9. LİDERLİK TABLOSU VE YEREL VERİ KAYDI (JSON & PREFS)
.file.write.json/highscores.json/{"fastest_lap": 72.85, "driver": "SURA_CYBER_1", "car": "Interceptor_GT"}
.appdata.save_prefs/cyber_racer_best_lap/72.85
.gameplay.log/"Tur rekorları 'highscores.json' ve sistem tercihlerine başarıyla kaydedildi."

