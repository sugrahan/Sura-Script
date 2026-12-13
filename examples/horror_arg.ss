// ==============================================================================
// SURASCRIPT ÖRNEK 3: WHISPERS IN THE DARK - PSYCHOLOGICAL HORROR & ARG
// Tür: Psikolojik Korku, Dördüncü Duvar Kırma (ARG) & Zaman Bükülmesi
// Özellikler: Analog VHS Glitch, Masaüstü Pencere Titremesi, Sıvı Kan Simülasyonu,
//             Zamanı Geri Sarma (Rewind), Hayalet Kaydı ve Güvenli Hafıza
// ==============================================================================

// 1. OYUNCU AKIL SAĞLIĞI VE GÜVENLİK (SHADOW MEMORY DRM)
// Akıl Sağlığı (Sanity): 100/100, Seviye: 1
.surascript.gameplaydata.player/100/100/1
.data.memory.secure/player_hp

// 2. KORKU ATMOSFERİ: SURAGL 2.0 NOIR SİYAH-BEYAZ RENK PALETİ VE YOĞUN SİS
.suragl.set.scene_mode/dungeon
.suragl.set.skybox/night
.suragl.set.quality/high
.suragl.set.lut/noir
.suragl.set.fog/0.02,0.02,0.04/0.12
.suragl.set.bloom/true

// 3. TEK MEŞALE IŞIĞI (TITREŞİMLİ VE KISIK)
.suragl.add.light/flickering_candle/0.0/1.5/2.0/0.75/0.35/0.1/3.0/8.0

// 4. PSİKOLOJİK DİYALOG VE İNTERAKTİF SEÇİM
.dialogue.show/bilinmeyen_varlik/"[Bozuk Ses] Geri dönmelisin... Bu dosya asla açılmamalıydı."
.ui.dialogue.choice/choice_arg/"Ne yapacaksın?"/"Feneri Yak"/"Gözlerini Kapat"/"Kaç"

// 5. ARG VE DÖRDÜNCÜ DUVAR EFEKTİ (ANALOG VHS GLITCH)
// Kaset bozulması, renk kayması ve çizikler
.breakwall.vhs.glitch/0.95/2.2/0.65
.music.play.sfx/HIT
.breakwall.window.shake/12.0/0.6

// 6. SIVI SİMÜLASYONU: YERDE YAYILAN DİNAMİK KAN GÖLÜ
// X=0, Y=0, Z=1.5 noktasında yayılan ve kuruyan kan birikintisi
.suragl.fluid.blood_pool/0.0/0.0/1.5/1.2/45.0

// 7. ZAMAN BÜKÜLMESİ VE GERİ SARMA (TIME REWIND)
// Zamanı 3 saniye öncesine geri sar ve hayalet hareket kaydı başlat
.time.scale/0.3
.time.ghost.record/start
.time.rewind/3.0
.time.scale/1.0

// 8. KORKU GÖREVİ VE BİLGİ GÜNCELLEMESİ
.quest.start/quest_escape_void/"Kabustan Uyan ve Kaseti Durdur"/1
.gameplay.take.damage/25
.gameplay.log/"Akıl sağlığın zedelendi (-25 Sanity). Kapı kilitlendi!"

// 9. ARG İPUCU VE MASAÜSTÜ ETKİLEŞİMİ
.ui.show.notification/"DİKKAT: Gerçeklik katmanı delindi. Arkana bakma."/4
.music.play.sfx/POWERUP

// 10. HAYATTA KALMA VE SAHNE SONU
.gameplay.log/"Kaset durduruldu. SuraScript ARG simülasyonu güvenle askıya alındı."
