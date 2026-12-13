// ==============================================================================
// SuraScript: Modern 2D / 3D Hibrit Zindan RPG
// Modern Dot-Notation & Shadow Memory Anti-Cheat Mimarisi
// ==============================================================================

// 1. GÜVENLİ HAFIZA (SHADOW MEMORY ANTI-CHEAT)
.data.memory.secure/coin
.data.memory.secure/hp

// 2. OYUNCU İSTATİSTİKLERİ VE ENVANTER
.gameplay.set.hp/100
.gameplay.set.max_hp/100
.gameplay.add.coin/25
.gameplay.add.item/potion_hp/"Şifa İksiri"/potion/3
.gameplay.start.quest/[quest_dungeon]/[Zindan Muhafızları]/[2]
.gameplay.log/"Modern SuraScript Zindanı Hazırlandı!"

// 3. RETRO SES EFEKTİ
.music.play.sfx/LEVEL_UP

// 4. BAŞLANGIÇ ARAYÜZÜ (DOUBLE-BUFFERED ANSI 60 FPS)
.image.draw.box/6/2/68/16/"SURASCRIPT YENİ NESİL 2D HİBRİT RPG"/"bright_cyan"
.image.draw.text/10/4/"SuraScript v2.0 - Dot-Notation Motoru"/"bright_yellow"
.image.draw.text/10/6/"Kontroller: W, A, S, D (Hareket) | H (İksir) | Q (Çıkış)"/"white"
.image.draw.text/10/8/"Özellikler: Shadow Memory, A* Zekası, 60 FPS Çift Tampon"/"bright_green"
.image.draw.text/10/11/"Zindan haritası yükleniyor..."/"bright_magenta"

.surascriptengine.render
.time.sleep/1500

// 5. HARİTA YÜKLEME VE DÜŞMANLARI A* İLE CANLANDIRMA
.assets.register.map/modern_dungeon/"############################################################\n#·············#·······························#···········#\n#··@··········#·············g·················#·····$·····#\n#·············#·······························#···········#\n#······H······+·······························+···········#\n#·············#·······························#···········#\n###############·······························#############\n#···························S·····························#\n#·························································#\n############################################################"

.assets.load.map/modern_dungeon
.music.play.sfx/DOOR
.gameplay.log/"Kadim Zindan Haritası Başarıyla Açıldı. Düşmanlar A* ile takibe başladı!"
