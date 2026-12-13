# SuraScript: Pure Python 2D/3D Text-Based Game Engine & Scripting Language

Metin tabanlı 2D/3D oyun geliştirmede kullanılan mevcut dillerin (Twine, Inform 7, ChoiceScript veya curses/rich) kronik eksikliklerini (ekran titremesi, bloke eden girdi, ses eksikliği, zor yol bulma) gideren, **tamamen saf Python** tabanlı modüler oyun motoru ve script dilidir.

---

## 🚀 Temel Yenilikler ve Mimari Avantajlar

| Özellik | Geleneksel Diller (Curses, Twine vb.) | SuraScript Çözümü |
| --- | --- | --- |
| **Görüntüleme** | `cls`/`clear` kaynaklı ekran titremesi (flicker) ve düşük FPS | **Double-Buffering ANSI Renderer:** Bellekte iki tampon (ön ve arka) tutulur, yalnızca değişen hücreler basılır. **60 FPS** pürüzsüz çizim. |
| **Giriş Yönetimi** | `input()` veya `read()` ile bloke olan oyun döngüsü | **Asenkron Non-Blocking Input:** Klavye ve eylem olayları arka plan iş parçacığı üzerinden gerçek zamanlı kuyruğa alınır. |
| **Ses & Müzik** | Harici araç bağımlılığı veya ses olmaması | **Entegre 8-Bit Sentezleyici:** Windows `winsound.Beep` ile retro ses efektleri ve `pygame.mixer` ile BGM desteği. |
| **Yapay Zeka** | Karmaşık kodlanan ızgara düşman devriyeleri | **A* Pathfinding & FSM:** Düşmanlar engellerin etrafından dolanır; `IDLE`, `PATROL`, `CHASE`, `ATTACK`, `FLEE` durum makinelerine sahiptir. |
| **Grafik & Asset** | Zor karakter renklendirme ve katmanlama | **ANSI Renk Paleti, Şeffaflık Maskeleme ve Katman Desteği.** |

---

## 📁 Proje Dizin Yapısı

```text
surascript_project/
│
├── surascript/
│   ├── __init__.py
│   ├── editor/
│   │   ├── __init__.py
│   │   └── code_editor.py        # SuraScript Studio (Tkinter GUI Editör)
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── commands.py           # 8 Motor Başlığında Modüler Komut Kayıt Merkezi
│   │   ├── runner.py             # Lexer, Parser, Yorumlayıcı & 60 FPS Game Loop
│   │   ├── renderer.py           # Çift Tamponlu ANSI / ASCII Render Motoru
│   │   ├── input_engine.py       # Asenkron Non-Blocking Tuş Dinleyicisi
│   │   ├── audio_engine.py       # 8-Bit Sentezleyici & Ses Motoru
│   │   ├── asset_engine.py       # ASCII Sprite & Tilemap Yöneticisi
│   │   ├── enemy_engine.py       # A* Pathfinding & FSM Düşman YZ Motoru
│   │   └── gameplay_engine.py    # Envanter, RPG İstatistik & Kayıt Motoru
│   └── main.py                   # CLI Çalıştırma Giriş Noktası
├── examples/
│   └── game.ss                   # Oynanabilir Zindan RPG Demosu
├── tests/
│   └── test_engines.py           # Birim ve Entegrasyon Testleri
├── requirements.txt              # Proje Bağımlılıkları
└── README.md                     # Dokümantasyon
```

---

## 🎮 Nasıl Çalıştırılır?

### 1. SuraScript Game Studio (GUI Editör)
Sözdizimi renklendirmeli, satır numaralı ve F5 ile çalıştırma özellikli stüdyo editörünü açmak için:
```bash
python surascript/main.py editor
```

### 2. Oynanabilir Zindan Demosu (Interactive RPG)
Dahili harita, canavarlar, A* takip YZ'si ve 60 FPS terminal çizimi ile demoyu başlatmak için:
```bash
python surascript/main.py demo
```

**Kontroller:**
- `W / A / S / D` veya `Ok Tuşları`: Oyuncu hareketi ve düşmana doğru yürüyerek saldırı
- `H` veya `1`: Şifa iksiri içme
- `Q` veya `ESC`: Oyundan çıkış

### 3. Özel Bir Script Çalıştırma
```bash
python surascript/main.py run examples/game.ss
```

### 4. Testleri Koşturma
```bash
python surascript/main.py test
```

---

## 📜 SuraScript Komut Mimarisi (Örnekler)

SuraScript komutları `CATEGORY:COMMAND arg1, arg2...` formatındadır:

```text
// 1. GAMEPLAY
GAMEPLAY:SET_HP 100
GAMEPLAY:ADD_GOLD 50
GAMEPLAY:ADD_ITEM potion_hp, "Şifa İksiri", potion, 2
GAMEPLAY:START_QUEST quest_1, "Zindan Muhafızı", 1

// 2. ASSETS
ASSETS:REGISTER_MAP zindan, "###\n#@#\n###"
ASSETS:LOAD_MAP zindan

// 3. MUSIC
MUSIC:PLAY_SFX COIN
MUSIC:PLAY_SFX LEVEL_UP
MUSIC:BEEP 440, 200

// 4. IMAGE
IMAGE:DRAW_BOX 5, 2, 40, 10, "BAŞLIK", "bright_cyan"
IMAGE:DRAW_TEXT 8, 4, "Metin mesajı", "yellow"
IMAGE:DRAW_BAR 8, 6, 20, 75, 100, "bright_green"

// 5. ENGINE2D
ENGINE2D:INIT_SCREEN 80, 24
ENGINE2D:RENDER

// 6. ENEMY
ENEMY:SPAWN goblin_1, "Goblin", 15, 8, "g", "bright_green", 25, 5

// 7. UI
UI:SHOW_DIALOGUE "Muhafız", "Geçemezsin yabancı!"
UI:TYPEWRITER_TEXT 5, 5, "Kadim rüzgar uğulduyor...", "white", 25
UI:DRAW_HUD
```
