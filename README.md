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

