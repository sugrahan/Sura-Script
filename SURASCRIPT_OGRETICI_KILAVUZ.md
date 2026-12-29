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
   - 6.28. [3D Gerçekçi Işıklandırma, Gölgeler & Kuş Sesleri](#628-3d-gerçekçi-ışıklandırma-düzey-gölgeler-hareket-eden-yapraklar-ve-kuş-sesleri)
   - 6.29. [3D Model ve İskelet/Keyframe Animasyonlu Modeller](#629-3d-model-ve-iskeletkeyframe-animasyonlu-modeller-model-modelanim)
   - 6.30. [Sura File Format Registry & Sura File Studio (8+2 Resmî Format)](#630-sura-file-format-registry--sura-file-studio-82-resmî-format)
   - 6.31. [Sura Shield Kurumsal Güvenlik Çerçevesi (SSA v1.0 & Harici IDE Engeli)](#631-sura-shield-kurumsal-güvenlik-çerçevesi-ssa-v10--harici-ide-engeli)
   - 6.32. [Custom Tema, Yumuşatma (Smoothing) ve Canlı 2D/3D Mod Yalıtımı](#632-custom-tema-yumuşatma-smoothing-ve-canlı-2d3d-mod-yalıtımı)
   - 6.33. [Swift 6.x ve Apple / Çapraz Platform SwiftPM Uyumluluğu](#633-swift-6x-ve-apple--çapraz-platform-swiftpm-uyumluluğu)
   - 6.34. [Legacy (`KATEGORI:KOMUT`) Uyumluluk Güvencesi](#634-legacy-kategorikomut-uyumluluk-güvencesi)
7. [6 Farklı Türde Amiral Gemisi Oyun Örnekleri Koleksiyonu](#7-6-farklı-türde-amiral-gemisi-oyun-örnekleri-koleksiyonu)
8. [Komut Satırı (CLI), Bug Engine Doktoru, Test Doğrulama ve Çoklu Platform Paketleme Rehberi](#8-komut-satırı-cli-test-doğrulama-ve-standalone-exe-paketleme-rehberi)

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

### 6.30. Sura File Format Registry & Sura File Studio (8+2 Resmî Format)
SuraScript 2027.01, her 2D ve 3D projenin kendi yerel geliştirme ve analiz dosya ailesine sahip olması için **`surascript/engine/file_registry.py`** çekirdeği üzerinde 10 formatlık standart kayıt defteri kullanır:
- **Geliştirme Formatları:** `.ss` (Kaynak Kod), `.sart` (Sura Artificial Runtime Tree davranış ağacı), `.sproj` (Sura Project — proje merkezi).
- **Hata Ayıklama, Profil & Analiz Formatları (Proje Bütünlüğü İçin 8/8 Zorunlu):**
  - `.sproj` (Sura Project) — ana yapılandırma ve bağımlılık manifestosu
  - `.sreplay` (Sura Replay) — oturum kayıt/tekrar oynatma *(SURABIN1 ikili blok destekli)*
  - `.sprof` (Sura Profiler) — performans örneklemeleri *(SURABIN1 ikili blok destekli)*
  - `.strace` (Sura Trace) — komut ve sistem izleme günlükleri
  - `.sdiag` (Sura Diagnostics) — teşhis ve güvenlik/sağlık raporları
  - `.sbench` (Sura Benchmark) — sürüm/motor performans kıyaslamaları
  - `.sassert` (Sura Assertions) — otomatik proje doğrulama kuralları
  - `.ssnap` (Sura Snapshot) — proje ve çalışma zamanı anlık görüntüleri *(SURABIN1 ikili blok destekli)*
- **Ortak Başlık & Ekosistem Kilidi:** Tüm formatlar ortak Sura başlığı (`"format"`, `"extension"`, `"format_version": "1.0"`, `"engine": "Sura Script"`, `"engine_version": "1.0.0"`), özel `SURAEXCL1:` ikili kilidi (harici IDE'lerin projeyi açmasını engeller) ve çalışma zamanı öncesinde eksik dosya olursa hata fırlatan **8/8 bütünlük denetimi** (`verify_project_ecosystem_integrity`) içerir.
- **Sura File Studio (`file_studio.py`):** Tüm bu dosyaları tek pencereden açma, şema doğrulama, düzenleme, JSON ↔ `SURABIN1` dönüştürme ve analiz etme arayüzüdür (`python surascript/main.py filestudio`).

### 6.31. Sura Shield Kurumsal Güvenlik Çerçevesi (SSA v1.0 & Harici IDE Engeli)
`surascript/security_shield/` altında 9 bağımsız modül ile koruma sağlar:
- **Sura Security Core (`core.py`):** Default-deny güvenlik politikası, rol/izin denetimi ve denetim günlüğü.
- **Sura Vault (`vault.py`):** `AES-256-GCM` kimlik doğrulamalı şifreleme, `Argon2id` parola türetme, `HKDF-SHA-256` anahtar ayrıştırma ve `Ed25519` dijital imzalar (`SURAVAULT1` bloklu kapsayıcı, anahtar rotasyonu ve yedek kurtarma).
- **Sura Hardware Security Bridge (`hardware_bridge.py`):** Windows (DPAPI, CNG, TPM 2.0 yoklaması), macOS (Keychain, `codesign`), Android (Keystore/TEE/StrongBox) ve Linux (`secret-tool`) yeteneklerini **gerçek zamanlı** algılar; simülasyonu donanım güvenliği olarak göstermez.
- **Sura File Guard (`file_guard.py`), Trust Manager (`trust_manager.py`), Runtime Guard (`runtime_guard.py`) & AI Gate (`ai_gate.py`):** 10 Sura formatında AEAD bütünlük koruması, Ed25519 yayıncı doğrulama, yalıtılmış alt süreç eklenti sandbox'ı ve AI ajanları için en az ayrıcalık + sır maskeleme (redaction) katmanı.
- **Harici IDE Koruyucu (`ide_guard.py`):** `SURAEXCL1:` kilidi ve `verify_project_ecosystem_integrity` ile VS Code / harici IDE açma girişimlerini reddeder; yalnızca SuraScript Studio içinde şifre/yetki doğrulamasıyla açar.
- **Sura Security Center (`security_center.py`) & Security Lab (`security_lab.py`):** Tüm korumaların canlı yönetim arayüzü (`python surascript/main.py shield`) ve kriptografik regresyon sınama paketi (`python surascript/main.py security-lab`).

### 6.32. Custom Tema, Yumuşatma (Smoothing) ve Canlı 2D/3D Mod Yalıtımı
- **Temalar ve Custom Tema Stüdyosu (`apple_theme.py` & `settings_dialog.py`):**
  - Desteklenen modlar: `Sura Frost`, `Light`, `Dark`, `System`, `Custom` (ayrıca `Dark Studio`, `Midnight Obsidian`, `Classic Slate`).
  - **Custom Tema & Yumuşatma (`custom_smoothing` `0.0–1.0`):** `Velvet Dusk`, `Nordic Frost`, `Emerald Midnight`, `Sakura Silk`, `Cyber Amber` hazır şablonları veya 8 bağımsız renk seçicisiyle kendi temanızı tasarlarken, yumuşatma kaydırıcısı keskin kenarlıkları/cam yüzeyleri harmanlar ve `_contrast_ratio >= 4.5` WCAG okunabilirlik korumasını garanti eder.
  - **Akıcı Geçiş (`smooth_transition_ms` `0–500 ms`):** `animate_palette_transition()` tema değişimlerini kübik easing ile yumuşak crossfade olarak uygular.
- **Katı 2D / 3D Mod Yalıtımı & Canlı Ön İzleme (`code_editor.py` & `live_preview.py`):**
  - Her projede aktif moda (`2D` veya `3D`) göre yalnızca ilgili araçlar ve canlı ön izleme görünür; 2D modunda 3D SuraGL/SuraMesh kalıntıları, 3D modunda 2D araç kalıntıları gizlenir.
  - Kod yazdığınız anda **Canlı Ekran Ön İzleme Paneli** hem `.dot-notation` hem de `KATEGORI:KOMUT` satırlarını anında ayrıştırıp sahneyi günceller.

### 6.33. Swift 6.x ve Apple / Çapraz Platform SwiftPM Uyumluluğu
`surascript/platform_swift.py` ve `surascript/editor/swift_builder.py`:
- **Araç Zinciri Denetimi (`get_swift_support_report`):** Yerel `swift` / `swiftc` (ör. Swift `6.4.x`), Windows SDK (`ucrt/stdlib.h`), `Android.platform` ve macOS `xcodebuild` durumunu dürüstçe raporlar.
- **SwiftPM 6.0 Paket Üretimi (`package_swift_project`):**
  - `// swift-tools-version:6.0` uyumlu `Package.swift` (`.macOS(.v13)`, `.iOS(.v16)`)
  - Çapraz platform saf Swift `SuraRuntimeCore` yorumlayıcısı + `@_cdecl` C ABI + `SuraNativeC` (`suranative.h` + `module.modulemap`)
  - Otomatik `XCTest` birim testi (`SuraRuntimeCoreTests`) ve CLI `--json` raporu
  - Apple uygulamaları için 2D modda **`SwiftUI` + `SpriteKit` (`Metal`)**, 3D modda kullanımdan kaldırılmış SceneKit yerine modern **`RealityKit` + `Metal`** kaynak kodları ve `Info.plist`.
- **Doğrulama:** `swiftc -parse` sözdizimi doğrulaması (`verify_swift_syntax`) ve destekleyen sistemlerde doğrudan `swift build` / `swift test` çalıştırma desteği.

### 6.34. Legacy (`KATEGORI:KOMUT`) Uyumluluk Güvencesi
Eski SuraScript v1.x sözdizimi (`GAMEPLAY:SET_HP 100`, `GAMEPLAY:ADD_GOLD 50`, `ASSETS:REGISTER_MAP`, `IMAGE:DRAW_TEXT`, `ENGINE2D:RENDER`, `SURAGL:INIT` vb.) motorun 4 katmanında da tam korumalıdır:
1. **`commands_hub` (80 Resmî Legacy Alias):** `GAMEPLAY:ADD_COIN`, `GAMEPLAY:ADD_GOLD`, `SURAGL:SET_SKYBOX`, `UI:TYPEWRITER`, `UI:TYPEWRITER_TEXT` dahil tüm 80 eşleme kayıtlıdır ve büyük/küçük harf duyarsız çözülür.
2. **`SuraScriptRunner`:** `IF <koşul> GOTO <etiket>`, `CALL`/`RETURN`, `:etiket`, `LABEL` ve `CATEGORY:COMMAND` satırlarını sorunsuz yürütür.
3. **`BugEngine 2.0`:** Alıntı-farkındalıklı (`_split_slash_outside_quotes` / `_has_unquoted_slash`) ayrıştırma sayesinde `"W / A / S / D"` gibi tırnak içi bölü işaretlerini bozmaz ve legacy komutları `.kategori.eylem/...` standardına kayıpsız yükseltebilir.
4. **Canlı Ön İzleme & Swift Runtime:** Hem IDE canlı ön izleme paneli hem de üretilen Swift `SuraScriptRuntime` sınıfı legacy komutları doğrudan tanır.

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

### 6. Çoklu Platform Paketleme (Windows EXE, Android APK, Linux AppDir & Swift 6.x)
- **Windows EXE:** Stüdyo veya Proje Yöneticisinden **"📦 EXE Olarak Dışa Aktar"** (`python surascript/main.py export`) — oyun adı, sürüm, geliştirici, `.ico` simgesi ve DRM Passcode desteğiyle tek dosya `.exe` üretir.
- **Android APK:** **"📱 Mobil APK Olarak Aktar"** (`python surascript/main.py apk`) — Android Studio / Gradle kaynak projesi, çok yoğunluklu mipmap ikonlar ve imzalı `.apk` oluşturur.
- **Linux AppDir & XDG:** `python surascript/main.py linux-check`, `linux-desktop` ve `build-linux <proje>` ile taşınabilir Linux paketi ve `.desktop` başlatıcısı üretir.
- **Swift 6.x / Apple SwiftPM:** **"🕊 Swift 6.x / Apple Paketle"** (`python surascript/main.py swift-check`, `swift-builder`, `build-swift <proje> [--compile] [--test]`) ile SwiftPM 6.0 + Apple SwiftUI (`SpriteKit` 2D / `RealityKit` 3D) paketi oluşturur.

### 7. Sura File Studio & Sura Security Center
- `python surascript/main.py filestudio` — Tüm 10 Sura formatını açar, şemayı doğrular ve JSON ↔ `SURABIN1` dönüştürmesi yapar.
- `python surascript/main.py shield` & `python surascript/main.py security-lab` — Sura Vault, Hardware Security Bridge, AI Gate ve eklenti sandbox'ını yönetir ve test eder.
- `python surascript/main.py ide-check <proje>` — 8/8 ekosistem bütünlüğü ve yetkili IDE denetimi yapar.

