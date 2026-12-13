// ==============================================================================
// SuraScript: Kadim Zindan RPG Örneği (Ancient Dungeon RPG)
// Modüler 8-Motor Mimarisi: Gameplay, Assets, Music, Image, Engine2D, Input, Enemy, UI
// ==============================================================================

// 1. OYUNCU İSTATİSTİKLERİ VE ENVANTER (GAMEPLAY ENGINE)
GAMEPLAY:SET_HP 100
GAMEPLAY:SET_MAX_HP 100
GAMEPLAY:ADD_GOLD 15
GAMEPLAY:ADD_ITEM potion_hp, "Şifa İksiri", potion, 2
GAMEPLAY:START_QUEST quest_goblin, "Karanlık Zindan Muhafızları", 3
GAMEPLAY:LOG "Zindana adım attın. Canavarları alt et ve hazineyi bul!"

// 2. SES EFEKTLERİ (MUSIC ENGINE)
MUSIC:PLAY_SFX LEVEL_UP
MUSIC:SET_VOLUME 0.8

// 3. ARAYÜZ VE GİRİŞ BİLGİSİ (UI & IMAGE ENGINE)
IMAGE:DRAW_BOX 8, 2, 64, 18, "SURASCRIPT 2D ZİNDAN RPG", "bright_cyan"
IMAGE:DRAW_TEXT 12, 5, "Kadim Zindan'a Hoş Geldiniz!", "bright_yellow"
IMAGE:DRAW_TEXT 12, 7, "Kontroller:", "bright_white"
IMAGE:DRAW_TEXT 14, 8, "• W / A / S / D veya Ok Tuşları : Hareket ve Saldırı", "white"
IMAGE:DRAW_TEXT 14, 9, "• H veya 1 Tuşu                 : Şifa İksiri Kullan", "white"
IMAGE:DRAW_TEXT 14, 10, "• Q veya ESC                     : Çıkış", "white"
IMAGE:DRAW_TEXT 12, 12, "Özellikler:", "bright_white"
IMAGE:DRAW_TEXT 14, 13, "• Double-Buffering ANSI Renderer (Flicker-Free 60 FPS)", "bright_green"
IMAGE:DRAW_TEXT 14, 14, "• A* Algoritmasıyla Gerçek Zamanlı Kovalayan Düşmanlar", "bright_green"
IMAGE:DRAW_TEXT 14, 15, "• Non-blocking Asenkron Tuş Dinleyici", "bright_green"
IMAGE:DRAW_TEXT 12, 17, "Başlamak için bir tuşa basınız veya bekleyiniz...", "bright_magenta"

ENGINE2D:RENDER
SLEEP 2500

// 4. HARİTA TANIMI VE YÜKLEME (ASSETS ENGINE)
// Harita simgeleri:
//   # : Taş Duvar (Geçilemez)
//   · : Zemin
//   @ : Oyuncu Başlangıç Konumu
//   g : Goblin (A* Takip YZ)
//   S : İskelet Muhafız (A* Devriye YZ)
//   $ : Altın Sandığı
//   H : Şifa İksiri
//   + : Zindan Kapısı
ASSETS:REGISTER_MAP dungeon_level1, "############################################################\n#·············#·······························#···········#\n#··@··········#·············g·················#·····$·····#\n#·············#·······························#···········#\n#······H······+·······························+···········#\n#·············#·······························#···········#\n###############·······························#############\n#···························S·····························#\n#·························································#\n#·························································#\n#·········########################################········#\n#·········#······································#········#\n#·········#··················$···················#········#\n#·········#······································#········#\n#·········+··················g···················+········#\n#·········#······································#········#\n#·········#······································#········#\n############################################################"

ASSETS:LOAD_MAP dungeon_level1
MUSIC:PLAY_SFX DOOR
GAMEPLAY:LOG "Kadim Zindan Haritası Başarıyla Yüklendi."
