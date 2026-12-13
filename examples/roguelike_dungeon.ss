// ==============================================================================
// SURASCRIPT ÖRNEK 2: ANCIENT CATACOMBS - PROCEDURAL ROGUELIKE DUNGEON CRAWLER
// Tür: Prosedürel Zindan Keşfi, Bulmaca & Derin Roguelike RPG
// Özellikler: BSP Algoritmalı Prosedürel Harita, Etkileşimli Şalterler,
//             Simya & İksir Üretimi, Çok Fazlı Elebaşı (Boss) ve Shadow Memory
// ==============================================================================

// 1. GÜVENLİ OYUNCU VE KAHRAMAN HAFIZASI (SHADOW MEMORY DRM)
.surascript.gameplaydata.coin/350
.surascript.gameplaydata.player/120/120/3
.data.memory.secure/coin
.data.memory.secure/player_hp

// 2. PROSEDÜREL BSP ZİNDAN HARİTASI ÜRETİMİ
// 40x20 boyutunda minimum 5 birimlik odalar ve birbirine bağlı koridorlar oluştur
.procgen.dungeon.bsp/ancient_catacombs/40/20/5
.surascriptengine.spawn.moveable.player2d/6/4/@/bright_yellow

// 3. ZİNDAN ATMOSFERİ VE IŞIKLANDIRMA (SURAGL 2.0 PBR)
// SuraGL Kehribar (Amber) Zindan Paleti ve Meşale Işıkları
.suragl.set.scene_mode/dungeon
.suragl.set.skybox/night
.suragl.set.quality/high
.suragl.set.lut/dungeon_amber
.suragl.add.light/torch_entrance/6.0/2.0/4.0/1.0/0.75/0.25/4.5/12.0
.suragl.add.light/torch_sanctum/25.0/2.0/12.0/0.85/0.45/0.1/6.0/15.0

// 4. BULMACA MEKANİĞİ: GİZLİ KAPI VE ANTİK ŞALTER
// Zindanın derinliklerindeki demir kapıyı açmak için şalteri kur ve tetikle
.puzzle.lever.create/catacomb_lever/14/6/gate_of_shadows
.puzzle.lever.toggle/catacomb_lever

// 5. SİMYA VE EŞYA ÜRETİM SİSTEMİ (ALCHEMY & CRAFTING)
// Kırmızı Şifalı Ot + Büyülü Kristal = Kadim İksir
.gameplay.add.item/red_herb/"Kırmızı Şifalı Ot"/ingredient/3
.gameplay.add.item/mana_crystal/"Büyülü Mana Kristali"/ingredient/2
.alchemy.brew/elixir_of_vitality/red_herb/mana_crystal/ANCIENT_ELIXIR
.gameplay.use.item/ANCIENT_ELIXIR

// 6. DEVRİYE GEZEN ZİNDAN YARATIKLARI (A* PATHFINDING)
.enemy.spawn/skeleton_guard/"İskelet Muhafız"/18/5/45/12/10/PATROL
.enemy.set.patrol/skeleton_guard/18/5/24/5
.enemy.spawn/undead_mage/"Hortlak Büyücü"/28/8/60/18/12/CHASE

// 7. ÇOK FAZLI ELEBAŞI SAVAŞI (MULTI-PHASE BOSS)
// Faz 1: Kılıç Darbeleri, Faz 2: Karanlık Alevler ve Öfke Modu
.boss.spawn/catacomb_lord/"Zindan Lordu Malakor"/32/12/350/2
.camera.focus/catacomb_lord/2.0
.camera.shake/2.0/0.4
.music.play.sfx/HIT

// 8. HİKAYE VE DİYALOG GELİŞİMİ
.quest.start/quest_slay_lord/"Zindan Lordu Malakor'u Mağlup Et"/1
.dialogue.show/zindan_ruhu/"[Kadim Ruh] Yabancı, Malakor'un mührünü kırdın. Hazırlan, zindan sarsılıyor!"

// 9. ELEBAŞI YENİLGİSİ VE GANİMET DAĞITIMI
.gameplay.take.damage/15
.gameplay.heal/50
.gameplay.add.xp/1200
.gameplay.add.coin/800
.quest.complete/quest_slay_lord

// 10. GÖREV VE ZAFER BİLDİRİMİ
.gameplay.log/"Zindan Lordu Malakor alt edildi! 800 Altın ve 1200 XP kazanıldı."
.ui.show.notification/"ZİNDAN TEMİZLENDİ! Kadim Hazine Senin!"/4
.music.play.sfx/POWERUP
