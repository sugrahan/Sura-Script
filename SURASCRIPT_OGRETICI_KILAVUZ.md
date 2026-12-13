# SuraScript & SuraGL Master Öğretici Kılavuz
> **Yeni Nesil 2D / 3D Hibrit Oyun Motoru & Dot-Notation Script Dili v2.0**

---

## 📑 İçindekiler
1. [SuraScript & SuraGL Mimarisi ve Yeni Nesil Felsefe](#1-surascript--suragl-mimarisi-ve-yeni-nesil-felsefe)
2. [Yeni Sözdizimi (Dot-Notation & Slash/Bracket Syntax)](#2-yeni-sözdizimi-dot-notation--slashbracket-syntax)
3. [Güvenlik ve Hile Koruma Sistemi (Shadow Memory & Passcode DRM)](#3-güvenlik-ve-hile-koruma-sistemi-shadow-memory--passcode-drm)
4. [Proje Yönetim Sistemi: 2D ve 3D SuraGL Seçenekleri](#4-proje-yönetim-sistemi-2d-ve-3d-suragl-seçenekleri)
5. [Assets Sekmesi: Gerçek Piksel ve 3D Varlık Aktarımı (ANSI Dönüşümsüz!)](#5-assets-sekmesi-gerçek-piksel-ve-3d-varlık-aktarımı-ansi-dönüşümsüz)
6. [Tüm Komutların Kapsamlı Kataloğu (34 Kategori & 366 Komut)](#6-tüm-komutların-kapsamlı-kataloğu-34-kategori--366-komut)
   - 6.1. [SuraScript Data (Bellek, Global Veri & Shadow Memory)](#61-surascript-data-bellek-global-veri--shadow-memory)
   - 6.2. [Oyun İçi Mekanikler (Gameplay, Buff, Işınlanma, Kayma/Dash)](#62-oyun-içi-mekanikler-gameplay)
   - 6.3. [Motor, Render ve Kamera (2D/3D Ekran, Partiküller & SuraGL)](#63-motor-render-ve-kamera)
   - 6.4. [Görsel ve Varlık Yönetimi (Assets, Image & Sprite)](#64-görsel-ve-varlık-yönetimi)
   - 6.5. [Ses ve Müzik (SFX, BGM & 3D Spatial Audio)](#65-ses-ve-müzik)
   - 6.6. [Girdi ve Etkileşim (Klavye, Fare, Gamepad & Soru-Cevap)](#66-girdi-ve-etkileşim)
   - 6.7. [Yapay Zeka ve Düşmanlar (A*, FOV, Devriye, Navmesh & LLM)](#67-yapay-zeka-ve-düşmanlar)
   - 6.8. [Kullanıcı Arayüzü (UI, Typewriter, HUD & Screen Shake)](#68-kullanıcı-arayüzü)
   - 6.9. [Fizik ve Yerçekimi (Kütle, Hitbox, Çarpışma, Ragdoll & İtme)](#69-fizik-ve-yerçekimi)
   - 6.10. [Akıllı Matematik (.math.calc İfade Çözücü)](#610-akıllı-matematik)
   - 6.11. [Sinematografi (Camera Focus, Zoom & Shake)](#611-sinematografi)
   - 6.12. [Multiplayer ve Ağ (Host, Join & Entity Sync)](#612-multiplayer-ve-ağ)
   - 6.13. [Pencere ve İşletim Sistemi (Frameless, Şeffaflık & Sistem Monitörü)](#613-pencere-ve-işletim-sistemi)
   - 6.14. [Dosya ve Veri Yönetimi (JSON, Metin & Dosya Seçimi)](#614-dosya-ve-veri-yönetimi)
   - 6.15. [İnternet ve API Bağlantıları (Web API Get & İndirme)](#615-internet-ve-api-bağlantıları)
   - 6.16. [Gelişmiş Uygulama Arayüzü (Input Box, Buton, Checkbox, Scrollbar)](#616-gelişmiş-uygulama-arayüzü)
   - 6.17. [Zaman ve Zaman Yolculuğu (Rewind, Ghost Record/Play & Bullet-Time)](#617-zaman-ve-zaman-yolculuğu)
   - 6.18. [Dördüncü Duvarı Kıran ARG / Korku (.breakwall Masaüstü Efektleri)](#618-dördüncü-duvarı-kıran-arg--korku)
   - 6.19. [Gerçek Dünya ve Donanım (.hardware Çığlık Algılama & Şeffaf Widget)](#619-gerçek-dünya-ve-donanım)
   - 6.20. [3D Dünya ve Kamera (Küp, Model OBJ, Hareket & Güneş)](#620-3d-dünya-ve-kamera)
   - 6.21. [Silah ve Cephane (.weapon Hitscan/Projectile & Şarjör)](#621-silah-ve-cephane)
   - 6.22. [Vuruş Hissi ve Recoil (.fps Geri Tepme, Bobbing & Crosshair)](#622-vuruş-hissi-ve-recoil)
   - 6.23. [Sınırsız Chunk ve FPS Optimizasyonu (.chunk 60+ FPS Culling)](#623-sınırsız-chunk-ve-fps-optimizasyonu)
   - 6.24. [SuraGL Gelişmiş AAA Modülleri (PBR, GI, SSR, Sis, Kan, VHS, DoF)](#624-suragl-gelişmiş-aaa-modülleri)
   - 6.25. [Zindan, Bulmaca ve Simya (.procgen BSP, .puzzle Şalter, .alchemy Zanaat, .boss Çok Fazlı Elebaşı)](#625-zindan-bulmaca-ve-simya)
   - 6.26. [Esnek Sözdizimi, Çok Biçimli (Overloaded) Argümanlar ve Uyum](#626-esnek-sözdizimi-ve-uyum)
   - 6.27. [Deterministik Bug Engine (.bugengine Sıfır Yapay Zeka - Kendi Kendini ve Projeleri Onaran Motor)](#627-deterministik-bug-engine)
7. [6 Farklı Türde Amiral Gemisi Oyun Örnekleri Koleksiyonu](#7-6-farklı-türde-amiral-gemisi-oyun-örnekleri-koleksiyonu)
8. [Komut Satırı (CLI), Bug Engine Doktoru, Test Doğrulama ve EXE Paketleme Rehberi](#8-komut-satırı-cli-test-doğrulama-ve-standalone-exe-paketleme-rehberi)

---

## 1. SuraScript & SuraGL Mimarisi ve Yeni Nesil Felsefe

SuraScript, saf Python ve OpenGL 3.3 Core Profile üzerinde çalışan donanım hızlandırmalı hibrit bir oyun motorudur.

- **2D Çift Tamponlu (Double-Buffering) ANSI & Piksel Motoru:** Terminal ve pencerelerde sıfır titreme (flicker) ile 60 FPS akıcı çizim.
- **3D Donanım Hızlandırmalı SuraGL:** 6-pass deferred rendering, PBR Cook-Torrance GGX, SSAO, Hacimsel Sis/Işık (God rays), Çok geçişli HDR Bloom, ACES Filmic ton eşleme ve dinamik LUT renk derecelendirme.
- **Asenkron Girdi & Akıllı A\* Yol Bulma:** Oyun döngüsünü dondurmayan girdi dinleyicisi ve engellerin etrafından dolaşan canavar yapay zekası.

---

## 2. Yeni Sözdizimi (Dot-Notation & Slash/Bracket Syntax)

Komutlar nokta (`.`) ile başlar; parametreler eğik çizgi (`/`) veya köşeli parantez (`[...]`) ile ayrılır:

```surascript
.gameplay.set.hp/100
.gameplay.add.coin/50
.gameplay.start.quest/[kurt_avi]/[Ormandaki Kurtlar]/[5]
.suragl.init/1280/720/Karanlık Zindan
.suragl.material.pbr/kristal/albedo.png/normal.png/0.2/0.9
.chunk.create/dev_zindan/500/100/500
```

- **Yorum Satırları:** `// Açıklama` veya `# Açıklama`
- **Değişkenler:** `$hasar = 25` veya `.var.set/hasar/25`
- **Aritmetik İfadeler:** `$hasar = $hasar + 10`

---

## 3. Güvenlik ve Hile Koruma Sistemi (Shadow Memory & Passcode DRM)

1. **Shadow Memory (Gölge Hafıza):**
   Değişkenler bellekte açık olarak tutulmaz. Değer her yazıldığında dinamik XOR anahtarıyla şifrelenir (`enc = val ^ key`). Cheat Engine gibi hafıza tarayıcıları gerçek sayıyı asla bulamaz:
   ```surascript
   .data.memory.secure/coin
   .data.memory.secure/player_hp
   ```
2. **Proje Passcode (DRM Şifreleme):**
   Proje kodları (`.ss`), dokuları ve verileri SHA-256 keystream ve VFS (Virtual File System) ile şifrelenir. Doğru parola girilmeden dosyalar açılamaz.

---

## 4. Proje Yönetim Sistemi: 2D ve 3D SuraGL Seçenekleri

`start_project_manager.bat` veya Studio üzerinden açılır:
- **2D Motor:** ANSI / Piksel Retro
- **3D SuraGL Motoru:** Donanım Hızlandırmalı PBR & Işıklandırma
- **Şablonlar:** Zindan RPG, Cyberpunk Oda, Açık Dünya Chunk, Hikaye Diyalog
- **▶ Projeyi Başlat:** Tek tıkla ilgili motorda oyunu anında başlatır.

---

## 5. Assets Sekmesi: Gerçek Piksel ve 3D Varlık Aktarımı (ANSI Dönüşümsüz!)

Assets paneline eklenen PNG, OBJ ve WAV dosyaları **asla ANSI metne dönüştürülmez**. Orijinal ikili dosya olarak korunur ve motora aktarılır.
- **Gerçek PNG:** Pixel Studio'dan çizilen sanatı doğrudan 4x şeffaf RGBA PNG olarak kaydeder.
- **Çift Tıklama ile Koda Ekleme:**
  - `.assets.register.sprite/kahraman/assets/sprites/kahraman.png`
  - `.surascript.3d.spawn.model/araba/assets/models/araba.obj/0/0/0`
  - `.music.play.sfx/patlama`

---

## 6. Tüm Komutların Kapsamlı Kataloğu (34 Kategori & 366 Komut)

### 6.1. SuraScript Data (Bellek, Global Veri & Shadow Memory)
- `.surascript.gameplaydata.coin/miktar`: Para miktarını güvenli belleğe yazar.
- `.surascript.gameplaydata.item/id/isim/adet`: Envanter eşyalarını sahneler arası korur.
- `.surascript.gameplaydata.player/hp/max_hp/lvl`: Temel oyuncu statülerini taşır.
- `.surascript.gameplaydata.quest/id/başlık/hedef`: Görev durumunu saklar.
- `.surascript.gameplaydata.xp/miktar`: XP puanlarını güvenceye alır.
- `.surascript.gameplaydata.flag/anahtar/değer`: Checkpoint ve olayları hafızada tutar.
- `.surascript.assetdata.map/harita_adi`: Harita yapısını bellekte tutar.
- `.surascript.enemydata.enemy/id/x/y/hp`: Düşmanların varlığını kaydeder.
- `.surascript.data.encrypt.write/dosya/veri/passcode`: Veriyi diske AES/XOR şifreli yazar.
- `.surascript.data.decrypt.read/dosya/hedef_var/passcode`: Şifreli veriyi çözer.
- `.data.memory.secure/değişken_adı`: Değişkeni XOR gölge hafızaya alır.

### 6.2. Oyun İçi Mekanikler (Gameplay)
- `.gameplay.set.hp/değer`, `.gameplay.set.max.hp/değer`
- `.gameplay.heal/miktar`, `.gameplay.take.damage/miktar`
- `.gameplay.add.coin/miktar`, `.gameplay.add.xp/miktar`
- `.gameplay.add.item/id/isim/tip/adet`, `.gameplay.use.item/id`
- `.gameplay.start.quest/id/başlık/hedef`, `.gameplay.complete.quest/id`
- `.move.slide/yön/mesafe`, `.move.wall.jump/kuvvet`, `.move.dash/hız`, `.move.grapple/x/y`

### 6.23. Sınırsız Chunk ve FPS Optimizasyonu (.chunk)
- `.chunk.create/chunk_id/x/y/z`: Sınırsız veya devasa harita bloğu tanımlar (0/0/0 = sınırsız).
- `.chunk.optimize.fps/chunk_id/görüş_mesafesi/mod`: Frustum/Occlusion culling ile görüş dışı hücreleri ayıklar (60+ FPS).

### 6.24. SuraGL Gelişmiş AAA Modülleri (PBR, GI, SSR, Sis, Kan, VHS, DoF, Sahne Modları & Skybox)
- `.suragl.material.pbr/nesne/albedo/normal/roughness/metallic`
- `.suragl.gi.enable/sekme/kalite`, `.suragl.ssr.enable/kalite/keskinlik`
- `.suragl.volumetric.fog/renk/yoğunluk/interaktif`, `.suragl.volumetric.light/ışık/toz/uzunluk`
- `.suragl.fluid.blood_pool/x/y/z/yayılma/kuruma`
- `.suragl.shader.ascii_mode/aktif/karakter_seti/renk`
- `.suragl.post.vhs_glitch/şiddet/rgb_kayması/çizikler`
- `.suragl.post.lens_flare/ışık/tip/şiddet`
- `.suragl.post.depth_of_field/odak_mesafesi/bulanıklık/hız`
- `.suragl.set.scene_mode/mod`: 3D sahne geometrisini ayarlar (`blank`, `infinite_world`, `cyberpunk`, `dungeon`).
  - `blank`: Haritasız, zemin ve duvar yok, yalnızca 360 derece Skybox.
  - `infinite_world`: Sınırsız chunk dünyası, prosedürel dağlar, vadiler ve çam ağaçları.
  - `cyberpunk`: Yansımalı metalik zemin, siber sütunlar ve holografik çekirdek.
  - `dungeon`: Taş zemin, antik sütunlar, meşaleler ve sihirli kristal sunak.
- `.suragl.set.skybox/tema`: 360 derece prosedürel gökyüzünü ayarlar (`day`, `sunset`, `night`, `cyberpunk`).

### 6.25. Zindan, Bulmaca ve Simya (.procgen, .puzzle, .alchemy, .boss)
- `.procgen.dungeon.bsp/harita_adi/genislik/yukseklik/min_oda`: İkili Alan Bölme (BSP) ile otomatik zindan ve koridorlar üretir.
- `.puzzle.lever.create/kol_id/x/y/bagli_kapi_id`: Çekilebilir bulmaca kolu veya şalter yerleştirir.
- `.puzzle.lever.toggle/kol_id`: Şalteri açar/kapatır ve bağlı kapıyı tetikler.
- `.alchemy.brew/tarif_id/malzeme1/malzeme2/uretilen_esya`: İki eşyayı birleştirerek üst seviye eşya/iksir zanaat eder (Crafting).
- `.boss.spawn/boss_id/isim/x/y/can/faz_sayisi`: Çok fazlı ve can barlı zindan bossu yaratır.

### 6.26. Esnek Sözdizimi ve Uyum
- **Nokta / Alt Çizgi Eşdeğerliği:** `.appdata.save_prefs` ile `.appdata.save.prefs`, `.suragl.fluid.blood_pool` ile `.suragl.fluid.blood.pool` tamamen eşdeğerdir.
- **Çok Biçimli (Overloaded) Parametreler:**
  - Silahlar: `.weapon.create/AK47/35/30` veya `.weapon.create/AK47/rifle/35/30`
  - Düşmanlar: `.enemy.spawn/10/20` veya `.enemy.spawn/kurt/"Alfa Kurt"/10/20/80/15`
  - Görüş Alanı: `.enemy.set.fov/kurt/110/16.0` (açı ve menzil)
  - Güneş Işığı: `.surascript.3d.light.sun/1.5` veya `.surascript.3d.light.sun/0.65/0.55/0.45/1.2`
  - Ayarlar & JSON: `.appdata.save_prefs/karanlik/true` ve `.file.write.json/skor.json/{"en_iyi": 100}`

### 6.27. Deterministik Bug Engine (.bugengine Sıfır Yapay Zeka - Kendi Kendini ve Projeleri Onaran Motor)
SuraScript, içinde **hiçbir yapay zeka (LLM, sinir ağı, harici API) barındırmayan**, tamamen matematiksel algoritmalar ve kural tabanlı onarım mekanizmalarıyla çalışan yerleşik bir **Bug Engine** modülü içerir:
- **Levenshtein Mesafe Algoritması:** `.gamplay.set.hp` -> `.gameplay.set.hp`, `.weapn.creat` -> `.weapon.create`, `.suragl.int` -> `.suragl.init` gibi yazım hatalarını motordaki geçerli 366 komutla kıyaslayarak anında onarır.
- **Sözdizimi Onarımı:** Kapatılmamış tırnakları, köşeli parantezleri (`[...]`), çift bölü işaretlerini (`//`), eksik değişken `$` işaretlerini otomatik düzeltir.
- **Mantık ve Atlama Onarımı:** Tanımsız `.goto` hedeflerine betik sonuna güvenli stub `.label/<hedef>` ekleyerek oyunun çökmesini engeller.
- **Eksik Varlık Kurtarma:** Betikte referans verilen ancak klasörde olmayan PNG görselleri, 3D OBJ modelleri ve WAV seslerini otomatik oluşturur.
- **Canlı Çalışma Zamanı Hot-Patching:** Oyun çalışırken bilinmeyen bir komut çağrıldığında en yakın komutu bulup dinamik takma ad (alias) olarak ekler ve oyunu duraksamadan sürdürür.
- **Komutlar:**
### 6.28. 3D Gerçekçi Işıklandırma, Düzey Gölgeler, Hareket Eden Yapraklar ve Kuş Sesleri
SuraGL 3.3 Deferred Rendering motoru ve Ses Motoru son teknoloji gerçekçilik modülleriyle donatılmıştır:
- **Düzey Yumuşak Gölgeler (`calcSoftShadow` - Raymarched Penumbra Shadows):** Güneş kaynağından araziye, dağlara ve çam ağaçlarına düşen yumuşak kenarlı fiziksel gölgeler. Ek bellek harcamadan G-Buffer Normal alpha kanalında (`gNormal.a`) raymarching ile gerçek zamanlı hesaplanır.
- **Rüzgarda Salınan Ağaçlar ve Titreşen Yapraklar (`windSway`, `leafFlutter`):** Ağaç gövdeleri rüzgarla esnerken, iğne yaprak ve taç kısımları yüksek frekanslı rüzgar osilasyonuyla titreşerek güneş altında ışıldayan canlı bir orman görüntüsü oluşturur.
- **Yaprak Işık Geçirgenliği (`leafSSS` - Subsurface Scattering):** Güneşe doğru bakıldığında çam ağaçlarının yaprakları arasından sıcak altın-zümrüt renginde ışık sızması efekti.
- **Gökkubbe Çift Renkli Ortam Işığı (`hemiAmbient`):** Gökyüzünden mavi, yerden ise sıcak toprak yansımalı iki yönlü fiziksel ortam ışığı.
- **Atmosferik Ufuk Haze (`aerialHaze`):** Uzak dağ zirvelerini atmosferik gök rengiyle harmanlayan doğal hava perspektifi.
- **Döngüsel Kuş Sesleri (.audio.play.birds):** Saf matematiksel frekans modülasyonuyla sentezlenen, 44.1kHz 16-bit stereo kalitesinde kesintisiz çalan orman kuş cıvıltıları ve hafif rüzgar ambiyansı.
  - Komut: `.audio.play.birds/true` (veya `.music.ambient.birds/true`)

### 6.29. 3D Model ve İskelet/Keyframe Animasyonlu Modeller (.model, .model.anim)
SuraScript, popüler 3D model formatlarını (Wavefront OBJ, MTL, glTF 2.0 JSON ve tek dosya binary GLB) ve çoklu animasyon kanallarını doğrudan dil seviyesinde destekler:
- **Model Yükleme ve Konumlandırma:**
  - `.model.import/model_id/dosya_yolu`: Modeli diske yükler ve şablon olarak önbelleğe alır (örn: `.model.import/hero/assets/models/hero.glb`).
  - `.model.spawn/örnek_id/şablon_veya_yol/x/y/z`: Dünyada 3D model örneği oluşturur (örn: `.model.spawn/oyuncu/hero/0/1/0`).
  - `.model.position/örnek_id/x/y/z`: Modelin dünya koordinatlarını günceller.
  - `.model.move/örnek_id/dx/dy/dz`: Modeli göreceli öteler (ileri, sağa, yukarı).
  - `.model.rotate/örnek_id/yaw/pitch/roll`: Modeli açısal döndürür.
  - `.model.scale/örnek_id/sx/sy/sz`: Modeli tek veya 3 eksende ölçekler (örn: `.model.scale/oyuncu/1.5`).
  - `.model.set.color/örnek_id/renk`: Model rengini değiştirir (örn: `.model.set.color/oyuncu/yellow` veya `#FF5500`).
  - `.model.set.material/örnek_id/metalik/pürüzlülük/ışıma`: PBR materyal niteliklerini ayarlar.
  - `.model.destroy/örnek_id`: Modeli dünyadan siler.
  - `.model.info/örnek_id/hedef_degisken`: Tepe sayısı, üçgen sayısı ve sınır kutusunu değişkene aktarır.
- **İskelet ve Keyframe Animasyon Yürütücüsü:**
  - `.model.anim.play/örnek_id/animasyon_adı/döngü/hız`: Belirtilen animasyonu oynatır (örn: `.model.anim.play/oyuncu/walk/true/1.2`).
  - `.model.anim.stop/örnek_id`: Animasyonu durdurur ve başa sarar.
  - `.model.anim.pause/örnek_id` ve `.model.anim.resume/örnek_id`: Duraklatma ve devam ettirme.
  - `.model.anim.speed/örnek_id/hız`: Oynatma hızını dinamik ayarlar (örn: `0.5` ağır çekim, `2.0` hızlı).
  - `.model.anim.crossfade/örnek_id/hedef_anim/süre`: Animasyonlar arası yumuşak harmanlama (blend) yapar.
  - `.model.anim.list/örnek_id/hedef_degisken`: Modeldeki animasyon listesini (`idle`, `walk`, `run`, `attack`, `jump`) değişkene yazar.
  - `.model.anim.get.current/örnek_id/hedef_degisken`: Çalan animasyonun adını alır.
- **Hazır Prosedürel Karakter Desteği:** Harici model dosyası olmasa bile `.model.spawn/hero1/hero/0/1/0` komutuyla 5 farklı hazır animasyonu (`idle`, `walk`, `run`, `attack`, `jump`) olan tam teşekküllü karakter anında sahneye gelir!

---

## 7. 6 Farklı Türde Amiral Gemisi Oyun Örnekleri Koleksiyonu

| Örnek | Tür | Çalıştırma Komutu |
| --- | --- | --- |
| **cyberpunk_3d.ss** | 3D Sinematik FPS / Siberpunk PBR | `python surascript/main.py examples/cyberpunk_3d.ss` |
| **space_invaders.ss** | Retro 2D Arcade Space Shooter | `python surascript/main.py examples/space_invaders.ss` |
| **roguelike_dungeon.ss** | Prosedürel BSP Roguelike Zindan | `python surascript/main.py examples/roguelike_dungeon.ss` |
| **horror_arg.ss** | Psikolojik Korku & Dördüncü Duvar ARG | `python surascript/main.py examples/horror_arg.ss` |
| **survival_island.ss** | Açık Dünya Ada Hayatta Kalma & Zanaat | `python surascript/main.py examples/survival_island.ss` |
| **neon_cyber_racer.ss** | Arcade Neon Hız & Nitro Drift | `python surascript/main.py examples/neon_cyber_racer.ss` |
| **ai_chatbot.ss** | Canlı Yapay Zeka Chatbot (Sohbet & Rol Değiştirme) | `python surascript/main.py ai` |

---

## 8. Komut Satırı (CLI), Test Doğrulama ve Standalone EXE Paketleme Rehberi

### 1. Komut Satırından Çalıştırma
```powershell
# İstenen scripti doğrudan çalıştırın:
python surascript/main.py examples/survival_island.ss
python surascript/main.py examples/neon_cyber_racer.ss

# Canlı Yapay Zeka Chatbot modunu başlatın:
python surascript/main.py ai
python surascript/main.py chatbot

# C23 / Zig Ultra Yüksek Hızlı Yerel Motor (Native Execution):
python surascript/main.py native examples/modern_game.ss
python surascript/main.py bench 5000000

# Bağımsız Yerel Binary Çalıştırıcı:
surascript\native\surascript_native.exe examples\modern_game.ss
surascript\native\surascript_native.exe bench 10000000
surascript\native\surascript_zig.exe
```

### 2. BugEngine Sağlık Doktoru ve Otomatik Onarıcı (CLI)
```powershell
# Motor ve kayıt havuzu sağlık denetimi (audit):
python surascript/main.py doctor

# Bozuk bir betiği veya projeyi otomatik onarma (fix):
python surascript/main.py fix examples/bozuk_oyun.ss
python surascript/main.py fix projeler/benim_oyunum
```

### 3. Kapsamlı Test Paketini Koşturma
```powershell
python -m unittest -v tests/test_engines.py
# Çıktı: Ran 54 tests in 3.5s -> OK (Tüm 54 test %100 başarılı)
```

### 4. Windows Kısayolları (.bat)
- `start_project_manager.bat`: Proje Yöneticisi (Project Hub)
- `start_suragl_demo.bat`: SuraGL 3D Donanım Hızlandırmalı Sahne
- `start_editor.bat`: SuraScript Studio Kod Editörü
- `start_pixel_editor.bat`: Piksel & Animasyon Çizim Editörü
- `start_export_exe.bat`: Bağımsız Windows EXE Derleyici
- `start_game.bat`: Oynanabilir Zindan RPG Demosu
- `start_ai_demo.bat`: Canlı Yapay Zeka Chatbot (Sohbet & Rol Değiştirme)
- `start_native_engine.bat`: Ultra Hızlı Yerel Motor (C23 / Zig Native Runner)
- `build_native.bat`: Yerel Çekirdek ve İkilileri Yeniden Derleyici

### 5. Grafik Arayüzden (GUI) Tek Tıkla Hata Onarma
- **SuraScript Studio Kod Editöründe:** Araç çubuğundaki **🛠 Hata Onar** butonuna veya üst menüden **Araçlar -> 🛠 Bug Engine (Hata Onarıcı)** seçeneğine tıklayın.
- **Proje Yöneticisinde (Project Hub):** Listeden istediğiniz projeyi seçip sağ paneldeki **🛠 Projeyi Onar (Bug Engine)** butonuna basarak tüm projeyi tek hamlede onarın.

### 6. Bağımsız EXE Paketleme (Standalone Distribution)
- Stüdyo veya Proje Yöneticisinden "📦 EXE Olarak Dışa Aktar" butonuna basın.
- Oyun adı, sürüm, geliştirici ve isteğe bağlı `.ico` simgenizi belirleyin.
- DRM Passcode şifresiyle koruma altına alın.
- "🚀 EXE Olarak Derle" butonuna tıklayarak tek parçalı `dist/<oyun_adi>.exe` oluşturun!

