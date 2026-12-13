// ==============================================================================
// SURASCRIPT ÖRNEK 4: LOST ISLAND - OPEN WORLD SURVIVAL & CRAFTING PROTOCOL
// Tür: Açık Dünya Hayatta Kalma, Zanaat (Crafting), Balistik Avcılık ve Vahşi Doğa AI
// Özellikler: Sınırsız Chunk Dünyası, Dinamik Hava & Sis, Gelişmiş Balistik Mermi Düşüşü,
//             A* Kurt Sürüsü Yapay Zekası, Simya & Kamp Zanaatı, Şifreli Kayıt
// ==============================================================================

// 1. OYUNCU STATÜLERİ VE GÜVENLİ SHADOW MEMORY (HP, AÇLIK, CEPHANE)
// Can: 100/100, Seviye: 1, Başlangıç Parası: 45
.surascript.gameplaydata.player/100/100/1
.surascript.gameplaydata.coin/45
.surascript.gameplaydata.item/HUNTING_RIFLE/1
.data.memory.secure/player_hp

// 2. SINIRSIZ CHUNK ADASI VE AGGRESSIVE FPS HÜCRE AYIKLAMA (CULLING)
// 1000x200x1000 devasa açık ada arazisi oluştur ve 48 birim görüş mesafesiyle optimize et
.chunk.create/island_sector_alpha/1000/200/1000
.chunk.optimize.fps/island_sector_alpha/48/aggressive

// 3. DOĞAL ÇEVRE: SURAGL 2.0 ADA ATMOSFERİ, FIRTINA VE DİNAMİK GÜNEŞ IŞIĞI
.suragl.set.scene_mode/island
.suragl.set.skybox/sunset
.suragl.set.quality/high
.audio.play.birds/true
.worlddata.weather/STORM/0.85
.suragl.set.fog/0.04,0.06,0.09/0.06
.surascript.3d.light.sun/0.65/0.55/0.45/1.2

// 4. BALİSTİK SİLAH SİSTEMİ: AVCI TÜFEĞİ, MERMİ DÜŞÜŞÜ VE DÜRBÜN
.weapon.create/hunting_rifle/rifle/120
.weapon.set.ammo/hunting_rifle/5/25
.fps.ballistics.drop/hunting_rifle/0.08
.fps.ballistics.penetration/hunting_rifle/15.0
.fps.weapon.recoil/0.22/0.08/2.4
.weapon.attach.scope/hunting_rifle/hunting_scope/4.0/false
.fps.weapon.crosshair/CROSS/#FFFF00

// 5. DOĞADAN KAYNAK TOPLAMA (ENVAHTER VE ZANAAT MATERYALLERİ)
.gameplay.add.item/WOOD/16
.gameplay.add.item/STONE/10
.gameplay.add.item/IRON_ORE/4
.gameplay.log/"Odun (x16), Taş (x10) ve Demir Cevheri (x4) toplandı."

// 6. SİMYA VE ZANAAT (KAMP ATEŞİ VE GÜÇLENDİRİLMİŞ BALTA ÜRETİMİ)
.alchemy.brew/campfire/WOOD/STONE/CAMPFIRE_KIT
.alchemy.brew/iron_axe/WOOD/IRON_ORE/REINFORCED_AXE
.gameplay.log/"Zanaat Başarılı: [CAMPFIRE_KIT] ve [REINFORCED_AXE] envantere eklendi!"

// 7. VAHŞİ DOĞA AI: ALFA KURT SÜRÜSÜ VE A* HEDEF TAKİBİ
// Alfa Kurt (HP: 85, Saldırı: 16)
.enemy.spawn/alpha_wolf/"Alfa Kurt"/18/14/85/16
.enemy.set.fov/alpha_wolf/110/16.0
.enemy.set.patrol/alpha_wolf/12/10/24/22
.enemy.set.aggro/alpha_wolf/true
.ai.move_to/alpha_wolf/14/12

// 8. TELSİZ YAYINI VE KRİTİK SEÇİM
.dialogue.show/telsiz_kurtarma/"[Cızırtılı Telsiz] İstasyon Şefi: Sinyalinizi aldık kazazede! Gece fırtınası bastırıyor, ateşi sönük bırakmayın!"
.ui.dialogue.choice/choice_survival/"Ne yapacaksın?"/"Kamp Ateşini Yak ve Sığınak Kur"/"Ormanda Alfa Kurt İle Yüzleş"/"Telsizle Koordinat Gönder"

// 9. HAYATTA KALMA SAVAŞI, SEVİYE VE GÖREV TAMAMLAMA
.quest.start/quest_first_night/"İlk Fırtınayı Atlat ve Sığınak İnşa Et"/1
.gameplay.take.damage/18
.gameplay.heal/25
.gameplay.add.xp/350
.gameplay.add.coin/75
.quest.complete/quest_first_night
.ui.show.notification/"BAŞARILI: İlk Gece Atlatıldı! Sığınak Güvenli."/4

// 10. ŞİFRELİ BLOK ZİNCİR KAYDI (DATA ENCRYPT WRITE)
.data.encrypt.write/save_island_slot1/AES256_SECRET_ISLAND_KEY/player_safe_checkpoint
.gameplay.log/"Ada ilerlemesi başarıyla şifrelendi ve kaydedildi. Simülasyon aktif!"