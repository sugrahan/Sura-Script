# SuraScript 2027.01 (Genesis Edition) - Resmi Komut Öğretici Kılavuzu
> **Yalnızca Komutları, Sözdizimini, Parametreleri ve Kullanımlarını Öğretir**  
> **Mimari & Tasarım:** Supra

---

## 📑 İçindekiler
- [1. Temel Sözdizimi (Syntax) ve Çalışma Kuralları](#1-temel-sözdizimi-syntax-ve-çalışma-kuralları)
  - [1.1. Nokta Notasyonu (.category.action)](#11-nokta-notasyonu-categoryaction)
  - [1.2. Değişkenler ve Matematiksel Hesaplamalar](#12-değişkenler-ve-matematiksel-hesaplamalar)
  - [1.3. Etiketler (Labels) ve Akış Kontrolü](#13-etiketler-labels-ve-akış-kontrolü)
  - [1.4. Açıklama Satırları](#14-açıklama-satırları)
  - [1.5. Kategori Hiyerarşisi ve Sıralama Kuralı (Zorunlu Kural)](#15-kategori-hiyerarşisi-ve-sıralama-kuralı-zorunlu-kural)
- [2. Kategori Kategori Komut Kütüphanesi](#2-kategori-kategori-komut-kütüphanesi)
  - [2.1. Oyun İçi ve Karakter Mekanikleri (.gameplay.* & .quest.*)](#21-oyun-içi-ve-karakter-mekanikleri-gameplay--quest)
  - [2.2. 3D Dünya, Kamera ve Nesneler (.surascript.3d.*)](#22-3d-dünya-kamera-ve-nesneler-surascript3d)
  - [2.3. 3D Model ve İskelet Animasyonu (.model.*)](#23-3d-model-ve-iskelet-animasyonu-model)
  - [2.4. SuraGL Yeni Nesil Grafik & Shading Motoru (.suragl.*)](#24-suragl-yeni-nesil-grafik--shading-motoru-suragl)
  - [2.5. 2D Motor, Piksel ve Ekran (.engine2d.* & .surascriptengine.*)](#25-2d-motor-piksel-ve-ekran-engine2d--surascriptengine)
  - [2.6. Varlık (Asset) ve Görsel Çizimi (.assets.* & .image.*)](#26-varlık-asset-ve-görsel-çizimi-assets--image)
  - [2.7. Ses ve 3D Spatial Audio (.audio.* & .music.*)](#27-ses-ve-3d-spatial-audio-audio--music)
  - [2.8. Düşman, Yapay Zeka ve Birimler (.enemy.*, .ai.*, .boss.*, .unit.*)](#28-düşman-yapay-zeka-ve-birimler-enemy-ai-boss-unit)
  - [2.9. Girdi ve Klavye/Fare/Gamepad (.input.*)](#29-girdi-ve-klavyefaregamepad-input)
  - [2.10. Mobil ve Dokunmatik Kontroller (.mobile.*)](#210-mobil-ve-dokunmatik-kontroller-mobile)
  - [2.11. Fizik, Çarpışma ve Hareket (.physics.* & .move.*)](#211-fizik-çarpışma-ve-hareket-physics--move)
  - [2.12. Vuruş Hissi, FPS ve Silah Balistiği (.fps.* & .weapon.*)](#212-vuruş-hissi-fps-ve-silah-balistiği-fps--weapon)
  - [2.13. Sınırsız Voksel Dünyası ve Chunk (.chunk.*)](#213-sınırsız-voksel-dünyası-ve-chunk-chunk)
  - [2.14. Güvenlik, Veri ve Shadow Memory (.data.*, .array.*, .var.*)](#214-güvenlik-veri-ve-shadow-memory-data-array-var)
  - [2.15. Kullanıcı Arayüzü (UI) ve Uygulama (.ui.* & .app.*)](#215-kullanıcı-arayüzü-ui-ve-uygulama-ui--app)
  - [2.16. Zaman, Ağır Çekim ve Rewind (.time.* & .sleep)](#216-zaman-ağır-çekim-ve-rewind-time--sleep)
  - [2.17. Ağ ve Çok Oyunculu Sistemler (.network.*)](#217-ağ-ve-çok-oyunculu-sistemler-network)
  - [2.18. Dördüncü Duvar ARG ve Donanım (.breakwall.* & .hardware.*)](#218-dördüncü-duvar-arg-ve-donanım-breakwall--hardware)
  - [2.19. BugEngine Kendi Kendini Onaran Motor (.bugengine.*)](#219-bugengine-kendi-kendini-onaran-motor-bugengine)
  - [2.20. Hava Durumu, Simya, İhtiyaçlar ve Diğerleri](#220-hava-durumu-simya-ihtiyaçlar-ve-diğerleri)
  - [2.21. Engine2D Pro Donanım Fizik, Işık & Post-Process (.engine2d.*)](#221-engine2d-pro-donanım-fizik-ışık--post-process-engine2d)
  - [2.22. SART Davranış Ağaçları (.sart.* & .behavior.*)](#222-sart-davranış-ağaçları-sart--behavior)
  - [2.23. World Building & SUPER Game Altyapısı (.world.* & .super.*)](#223-world-building--super-game-altyapısı-world--super)
  - [2.24. Gelişmiş 3D Animasyon & VRoid/Blender Ek Komutları (.anim.*)](#224-gelişmiş-3d-animasyon--ek-komutlar-anim)
  - [2.25. Legacy (`KATEGORI:KOMUT`) Geriye Dönük Uyumluluk Matrisi (Tüm 80 Eşleme)](#225-legacy-kategorikomut-geriye-dönük-uyumluluk-matrisi-tüm-80-eşleme)
- [3. Tam Çalışır Eğitici Örnek Betikler](#3-tam-çalışır-eğitici-örnek-betikler)
  - [Örnek 1: RPG Karakter & Görev Döngüsü](#örnek-1-rpg-karakter--görev-döngüsü)
  - [Örnek 2: 3D SuraGL Sinematik Sahne Kurulumu](#örnek-2-3d-suragl-sinematik-sahne-kurulumu)
  - [Örnek 3: FPS Recoil ve Balistik Atış Mekaniği](#örnek-3-fps-recoil-ve-balistik-atış-mekaniği)
  - [Örnek 4: Mobil Dokunmatik Kontroller](#örnek-4-mobil-dokunmatik-kontroller)
  - [Örnek 5: Shadow Memory & Şifreli Kayıt](#örnek-5-shadow-memory--şifreli-kayıt)
  - [Örnek 6: Legacy ve Modern Karışık Uyumluluk Betiği](#örnek-6-legacy-ve-modern-karışık-uyumluluk-betiği)

---

## 1. Temel Sözdizimi (Syntax) ve Çalışma Kuralları

### 1.1. Nokta Notasyonu (.category.action)
SuraScript 2027.01'de tüm modern komutlar nokta (`.`) ile başlar. Komut adı ile parametreler arasına bölü (`/`) işareti konulur:

```sura
.kategori.eylem/parametre1/parametre2/parametre3
```

> [!TIP]
> Motor aynı zamanda isteğe bağlı köşeli parantezleri (`.kategori.eylem/[p1]/[p2]`), boşluklu sözdizimini (`.kategori.eylem p1, p2`) ve geriye dönük büyük harfli sözdizimini (`KATEGORI:EYLEM p1, p2`) destekler. Ancak en temiz ve tavsiye edilen standart **bölü çizgili nokta notasyonudur**.

### 1.2. Değişkenler ve Matematiksel Hesaplamalar
Değişken tanımlamak veya değer değiştirmek için başında `$` kullanılır:
```sura
$can = 100
$oyuncu_adi = "Gölge Savaşçısı"
$altin = 50
```

Güvenli AST matematik motoru sayesinde değişkenler üzerinde cebirsel ifadeler çalıştırabilirsiniz:
```sura
$taban_hasar = 40
$kritik_carpan = 1.5
$toplam_hasar = $taban_hasar * $kritik_carpan
$kalan_can = $can - $toplam_hasar
```

Tüm değişkenler komut parametreleri içerisine doğrudan yerleştirilebilir:
```sura
.gameplay.set.hp/$kalan_can
.gameplay.add.coin/$altin
.ui.show.notification/Seviye/$oyuncu_adi Seviye Atladi!/3
```

### 1.3. Etiketler (Labels) ve Akış Kontrolü
Kod içinde dallanma ve döngüler etiketlerle sağlanır:

* **Etiket Tanımı:**
  ```sura
  :savas_alani
  // veya
  .label/savas_alani
  ```
* **Koşulsuz Atlama:**
  ```sura
  GOTO :savas_alani
  ```
* **Koşullu Atlama (IF Mantığı):**
  ```sura
  IF $can <= 0 GOTO :oyun_bitti
  IF $anahtar == 1 GOTO :sandik_acildi
  IF $seviye >= 10 GOTO :usta_gorevi
  ```
* **Alt Yordam Çağrısı (CALL / RETURN):**
  ```sura
  CALL :iksir_ic
  // Geri dönüşte buradan devam eder...
  GOTO :ana_dongu

  :iksir_ic
  .gameplay.heal/50
  .music.play.sfx/heal_pop/80
  RETURN
  ```

### 1.4. Açıklama Satırları
```sura
// Çift bölü ile başlayan satırlar yorum satırıdır
# Diyez işaretiyle başlayan satırlar da yorumdur
```

### 1.5. Kategori Hiyerarşisi ve Sıralama Kuralı (Zorunlu Kural)

> [!CAUTION]
> **Zorunlu Sözdizimi Kuralı:** SuraScript 2027.01'de komutlar rastgele sıralarla yazılamaz!  
> En üstte mutlaka **`.data.*`** komutları yazılmalı, `.data.*` komutlarının altına **`.gameplay.*`** komutları yerleştirilmeli ve boru hattı sırasıyla aşağıya doğru inmelidir. Sıralama ihlali yapıldığı takdirde motor anında `SuraCategoryOrderError` hatası fırlatarak programı durdurur!

#### Resmi 10 Kademeli Kategori Boru Hattı Sıralaması:
| Kademe | Kategori | Kapsanan Komutlar | Kural & Açıklama |
| :---: | :--- | :--- | :--- |
| **1** | **DATA** | `.data.*`, `.encrypt.*`, `.decrypt.*`, `.json.*` | **En Üstte Olmak Zorundadır!** Bellek güvenliği, Shadow Memory ve şifreleme. |
| **2** | **GAMEPLAY** | `.gameplay.*`, `.quest.*`, `.needs.*`, `.alchemy.*` | **Data'nın Altında Yer Alır!** Can, para, envanter, buff ve görevler. |
| **3** | **ASSETS** | `.assets.*` | Sprite ve harita varlık kayıtları. |
| **4** | **WORLD & 3D** | `.suragl.*`, `.engine2d.*`, `.surascriptengine.*`, `.3d.*`, `.model.*`, `.chunk.*`, `.weather.*` | Ekran, 3D/2D motoru, voksel arazi ve modeller. |
| **5** | **AUDIO** | `.audio.*`, `.music.*` | SFX ses efektleri, BGM müzikleri ve 3D uzaysal ses. |
| **6** | **INPUT** | `.input.*`, `.mobile.*` | Tuş bağlamaları, fare, gamepad ve sanal mobil kontroller. |
| **7** | **PHYSICS & WEAPONS** | `.physics.*`, `.move.*`, `.weapon.*`, `.fps.*` | Hitbox, yerçekimi, silahlar, geri tepme ve balistik. |
| **8** | **AI & ENEMIES** | `.enemy.*`, `.ai.*`, `.boss.*`, `.unit.*` | Düşman doğurma, A* yol bulma ve boss fazları. |
| **9** | **UI** | `.ui.*`, `.dialogue.*`, `.app.*`, `.image.*` | Ekran HUD çizimi, bildirimler, diyaloglar ve pencereler. |
| **10** | **RUNTIME & SYSTEM** | `.time.*`, `.sleep`, `.network.*`, `.breakwall.*`, `.hardware.*`, `.bugengine.*` | Zaman ölçeği, çok oyunculu ağ, ARG efektleri ve döngü. |

#### Hatalı Kod Örneği (Motor Error Verir ve Durdurur):
```sura
// YANLIŞ: .gameplay altına .data yazılmış!
.gameplay.set.hp/100
.data.memory.secure/player_hp
```
**Konsol Çıktısı:**
```text
SuraCategoryOrderError: [SuraScript Kategori Sıralama Hatası] Satır 2: '.data.memory.secure'
Hata Detayı: 'data' kategorisindeki komut (Kademe 1: DATA), daha önce yazılmış olan 'gameplay' 
kategorisindeki komuttan (Kademe 2: GAMEPLAY) sonra gelemez!
```

#### Doğru Kod Örneği (Eksiksiz Çalışır):
```sura
// 1. DATA (En Üstte)
.data.memory.secure/player_hp

// 2. GAMEPLAY (Data'nın Altında)
.gameplay.set.hp/100
.gameplay.add.coin/50

// 3. WORLD & SURAGL (Gameplay'in Altında)
.suragl.init/1280/720/Macera

// 4. AUDIO
.music.play.bgm/forest_theme/true

// 5. INPUT
.input.bind.key/SPACE/:zipla

// 6. UI
.ui.show.inventory
```

> [!NOTE]
> Etiketler (`:etiket` veya `.label/etiket`) alt yordam (subroutine) blok sınırıdır. Her blok kendi içerisinde bu hiyerarşi kurallarına göre denetlenir. Değişken atamaları (`$x = 10`) ve mantıksal koşullar (`IF`) kod akışının her yerinde serbestçe kullanılabilir.

---

## 2. Kategori Kategori Komut Kütüphanesi

---

### 2.1. Oyun İçi ve Karakter Mekanikleri (.gameplay.* & .quest.*)
Karakterin canı, envanteri, para birimleri, durum etkileri ve görevler.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.gameplay.set.hp` | `miktar` (Int) | Mevcut canı doğrudan belirtilen değere eşitler. | `.gameplay.set.hp/100` |
| `.gameplay.set.max_hp` | `miktar` (Int) | Maksimum can sınırını belirler. | `.gameplay.set.max_hp/250` |
| `.gameplay.heal` | `miktar` (Int) | Canı artırır (Maksimum sınırı aşmaz). | `.gameplay.heal/35` |
| `.gameplay.take.damage` | `miktar` (Int) | Hasar uygular, kalkan/zırhtan otomatik düşer. | `.gameplay.take.damage/20` |
| `.gameplay.add.coin` | `miktar` (Int) | Cüzdana altın/para ekler (Eksi değer para düşer). | `.gameplay.add.coin/150` |
| `.gameplay.add.currency` | `para_adi`, `miktar` | Çoklu para sisteminde (Elmas vb.) bakiye artırır. | `.gameplay.add.currency/Elmas/10` |
| `.gameplay.add.xp` | `miktar` (Int) | Tecrübe puanı ekler; bar dolunca seviye atlatır. | `.gameplay.add.xp/500` |
| `.gameplay.add.item` | `id`, `ad`, `tur`, `adet` | Envantere belirtilen eşyadan ekler. | `.gameplay.add.item/d_kilic/Demir Kilic/weapon/1` |
| `.gameplay.remove.item` | `id`, `adet` | Envanterden eşyayı eksiltir. | `.gameplay.remove.item/saglik_iksiri/1` |
| `.gameplay.use.item` | `id` | Envanterdeki eşyayı kullanır ve etkisini tetikler. | `.gameplay.use.item/saglik_iksiri` |
| `.gameplay.set.flag` | `bayrak_adi`, `deger` | Oyun hafızasında bir mantıksal bayrak ayarlar. | `.gameplay.set.flag/boss_yenildi/1` |
| `.gameplay.teleport` | `x`, `y` | Karakteri anında (X, Y) koordinatına ışınlar. | `.gameplay.teleport/450/300` |
| `.gameplay.add.buff` | `buff_adi`, `sure` | Geçici güçlendirme/zayıflatma uygular. | `.gameplay.add.buff/Hizlanma/10s` |
| `.gameplay.remove.buff` | `buff_adi` | Aktif güçlendirmeyi vaktinden önce kaldırır. | `.gameplay.remove.buff/Hizlanma` |
| `.gameplay.save` | `slot_adi` | Mevcut oyun durumunu kaydeder. | `.gameplay.save/slot1` |
| `.gameplay.load_save` | `slot_adi` | Kaydedilmiş oyunu yükler. | `.gameplay.load_save/slot1` |
| `.gameplay.log` | `mesaj` | Konsola veya geliştirici günlüğüne yazar. | `.gameplay.log/Zindan acildi.` |
| `.quest.start` | `gorev_id` | Görevi aktif görevler listesine alır. | `.quest.start/kurt_avi` |
| `.quest.complete` | `gorev_id` | Görevi tamamlar ve ödülleri dağıtır. | `.quest.complete/kurt_avi` |

---

### 2.2. 3D Dünya, Kamera ve Nesneler (.surascript.3d.*)
Üç boyutlu koordinatlar, kamera açıları ve temel 3D geometri.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.surascript.3d.camera.pos` | `x`, `y`, `z` | 3D kameranın dünyadaki konumunu ayarlar. | `.surascript.3d.camera.pos/0/5/-12` |
| `.surascript.3d.camera.look` | `hedef_adi` | Kameranın bakış yönünü nesneye kilitler. | `.surascript.3d.camera.look/oyuncu_modeli` |
| `.surascript.3d.spawn.cube` | `ad`, `x`, `y`, `z`, `boyut`, `renk` | Renkli 3D küp geometrisi oluşturur. | `.surascript.3d.spawn.cube/kutu1/0/0/0/2/#3498db` |
| `.surascript.3d.spawn.model`| `ad`, `yol`, `x`, `y`, `z`, `olcek` | Gerçek .OBJ 3D model dosyasını sahneye yükler. | `.surascript.3d.spawn.model/ejder/assets/dragon.obj/10/0/5/1.0` |
| `.surascript.3d.light.sun` | `x`, `y`, `z`, `siddet` | Sahneye yönsel güneş ışığı ekler. | `.surascript.3d.light.sun/1.0/-1.0/0.5/3.0` |
| `.surascript.3d.move` | `nesne`, `ileri`, `yana`, `yukari` | 3D nesneyi eksenlerinde yerel hareket ettirir. | `.surascript.3d.move/kutu1/5/0/0` |
| `.surascript.3d.rotate` | `nesne`, `yaw`, `pitch` | 3D nesneyi yatay ve dikey açılarda döndürür. | `.surascript.3d.rotate/kutu1/45/0` |
| `.surascript.3d.physics.gravity` | `nesne`, `aktif_mi` | Nesneye yerçekimi fiziği bağlar. | `.surascript.3d.physics.gravity/kutu1/true` |

---

### 2.3. 3D Model ve İskelet Animasyonu (.model.*)
Harici 3D modellerin (.obj/.gltf) kaplamaları, dönüşümleri ve iskelet animasyonları.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.model.import` | `model_id`, `dosya_yolu` | Modeli belleğe önbellekler. | `.model.import/hero/assets/hero.obj` |
| `.model.spawn` | `model_id`, `x`, `y`, `z` | Önbellekteki modeli sahnede üretir. | `.model.spawn/hero/0/0/0` |
| `.model.scale` | `model_id`, `sx`, `sy`, `sz` | Modelin X, Y, Z boyutlarını çarpar. | `.model.scale/hero/1.2/1.2/1.2` |
| `.model.position` | `model_id`, `x`, `y`, `z` | Modelin konumunu günceller. | `.model.position/hero/15/2/-5` |
| `.model.set.color` | `model_id`, `renk_hex` | Modelin albedo temel rengini ayarlar. | `.model.set.color/hero/#e74c3c` |
| `.model.set.material` | `model_id`, `materyal_id` | Modele tanımlı PBR materyali atar. | `.model.set.material/hero/krom_metal` |
| `.model.anim.play` | `model_id`, `anim_adi`, `dongu` | İskelet animasyonunu oynatır. | `.model.anim.play/hero/run/true` |
| `.model.anim.stop` | `model_id` | Oynatılan animasyonu durdurur. | `.model.anim.stop/hero` |
| `.model.anim.speed` | `model_id`, `hiz_carpani` | Animasyon hızını çarpar (0.5x, 2.0x vb.). | `.model.anim.speed/hero/1.5` |
| `.model.anim.crossfade` | `model_id`, `yeni_anim`, `sure` | İki animasyon arasında yumuşak geçiş yapar. | `.model.anim.crossfade/hero/attack/0.25` |
| `.model.texture.set` | `model_id`, `doku_yolu` | Modelin doku (texture) haritasını değiştirir. | `.model.texture.set/hero/assets/hero_gold.png` |
| `.model.destroy` | `model_id` | Modeli sahneden ve bellekten siler. | `.model.destroy/hero` |

---

### 2.4. SuraGL Yeni Nesil Grafik & Shading Motoru (.suragl.*)
Işın izleme (Ray-tracing), PBR gölgelendirici, SSAO, Godrays, Bloom, SSR ve Post-FX.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.suragl.init` | `genislik`, `yukseklik`, `baslik` | Donanım hızlandırmalı 3D pencereyi başlatır. | `.suragl.init/1920/1080/SuraGL 3D` |
| `.suragl.set.scene_mode` | `mod` (`pbr`, `cyberpunk`, `retro_crt`, `lowpoly`, `ascii`, `cel_shading`) | Sahne render profilini değiştirir. | `.suragl.set.scene_mode/pbr` |
| `.suragl.set.skybox` | `preset` (`day`, `night`, `sunset`, `scifi`, `void`, `overcast`) | Arka plan gökyüzü küresini ayarlar. | `.suragl.set.skybox/sunset` |
| `.suragl.material.pbr` | `id`, `roughness`, `metallic`, `hex` | Gerçekçi PBR materyali tanımlar. | `.suragl.material.pbr/altin/0.2/0.95/#ffd700` |
| `.suragl.material.emission` | `nesne`, `hex`, `siddet` | Parlayan neon (emissive) ışık atar. | `.suragl.material.emission/neon_tabela/#00e5ff/5.0` |
| `.suragl.material.tessellation` | `nesne`, `seviye` | Yüzeyi donanımsal mozaiklemeyle detaylandırır. | `.suragl.material.tessellation/zemin/4` |
| `.suragl.add.light` | `id`, `x`, `y`, `z`, `r`, `g`, `b`, `siddet`, `yaricap` | Dinamik noktasal ışık kaynağı ekler. | `.suragl.add.light/mesale/10/3/5/1.0/0.6/0.2/4.0/15.0` |
| `.suragl.light.set.color` | `id`, `r`, `g`, `b` | Mevcut ışığın RGB rengini günceller. | `.suragl.light.set.color/mesale/0.2/0.8/1.0` |
| `.suragl.set.bloom` | `esik`, `yogunluk`, `yaricap` | Parlak alanlarda ışık yayılması (Glow) açar. | `.suragl.set.bloom/0.8/1.5/4.0` |
| `.suragl.set.ssao` | `ornekler`, `yaricap`, `guc` | Ortam örtmesiyle köşe gölgeleri ekler. | `.suragl.set.ssao/16/0.5/2.0` |
| `.suragl.set.godrays` | `yogunluk`, `bozulma` | Güneş ışık huzmeleri (Crepuscular rays) açar. | `.suragl.set.godrays/1.2/0.4` |
| `.suragl.set.fog` | `yogunluk`, `baslangic`, `bitis`, `hex` | Atmosferik derinlik sisi uygular. | `.suragl.set.fog/0.03/10/80/#34495e` |
| `.suragl.volumetric.fog` | `yogunluk`, `sacilma`, `yukseklik` | 3D hacimsel ışık kıran sis simülasyonu. | `.suragl.volumetric.fog/0.5/0.8/12.0` |
| `.suragl.volumetric.light` | `isik_id`, `yogunluk`, `adimlar` | Işık kaynağına konik hacimsel demet verir. | `.suragl.volumetric.light/mesale/1.0/32` |
| `.suragl.ssr.enable` | `adim_sayisi`, `maks_mesafe` | Islak yüzeylerde gerçek zamanlı ekran yansıması. | `.suragl.ssr.enable/64/50.0` |
| `.suragl.gi.enable` | `sektirme_sayisi`, `kalite` | Dolaylı küresel aydınlatma (Global Illumination). | `.suragl.gi.enable/2/high` |
| `.suragl.shadow.softness` | `yumusaklik` (0.0 - 5.0) | PCSS yumuşak gölge filtresini ayarlar. | `.suragl.shadow.softness/2.5` |
| `.suragl.post.vhs_glitch` | `yogunluk`, `cizgi_hizi` | 90'lar VHS kaset bozulması efekti uygular. | `.suragl.post.vhs_glitch/0.4/1.2` |
| `.suragl.post.lens_flare` | `parlama_boyutu` | Lense doğrudan ışık vurduğundaki parlamayı yönetir. | `.suragl.post.lens_flare/1.0` |
| `.suragl.post.depth_of_field`| `odak_mesafesi`, `fluluk` | Sinematik alan derinliği (Bokeh) uygular. | `.suragl.post.depth_of_field/15.0/0.8` |
| `.suragl.set.lut` | `profil` (`cinematic_teal_orange`, `horror_cold`, `retro_warm`, `noir_bw`) | Renk derecelendirme profili uygular. | `.suragl.set.lut/cinematic_teal_orange` |
| `.suragl.fluid.blood_pool` | `x`, `y`, `z`, `yayilma`, `kuruma` | Fiziksel olarak yayılan sıvı/kan gölü oluşturur. | `.suragl.fluid.blood_pool/5/0/2/1.2/45.0` |
| `.suragl.shader.ascii_mode` | `karakter_seti`, `font_boyutu` | Tüm sahneyi gerçek zamanlı dinamik ASCII yapar. | `.suragl.shader.ascii_mode/@%#*+=-:. /12` |
| `.suragl.shader.inject` | `glsl_kodu` | Render hattına doğrudan GLSL gölgelendirici ekler. | `.suragl.shader.inject/fragColor.rgb *= 1.2;` |
| `.suragl.set.render_scale` | `olcek` (0.5 - 2.0) | Dahili ekran ölçeğini ayarlar (Upscale/Downscale). | `.suragl.set.render_scale/1.0` |
| `.suragl.set.quality` | `kalite` (`low`, `medium`, `high`, `ultra`) | Tüm grafik ayarlarını tek tıkla optimize eder. | `.suragl.set.quality/high` |
| `.suragl.render_frame` | *(Parametresiz)* | Tek bir SuraGL karesi çizer. | `.suragl.render_frame` |
| `.suragl.run_loop` | `fps` (Varsayılan: 60) | SuraGL döngüsünü hedef FPS ile başlatır. | `.suragl.run_loop/60` |

---

### 2.5. 2D Donanım Hızlandırmalı Grafik Motoru (.engine2d.*, .camera2d.*, .sprite.*, .tilemap.*, .particle.*, .draw2d.*, .light2d.*)
Hardware-accelerated 60/120 FPS GPU penceresi, akıcı kamera takibi, çok katmanlı karo haritalar (tilemap), sprite animasyonları, gelişmiş parçacık motoru, vektörel çizimler ve dinamik 2D ışıklandırma.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.engine2d.init` | `genislik`, `yukseklik`, `baslik` | Donanım hızlandırmalı 2D pencere açar. | `.engine2d.init/1280/720/SuraScript 2D` |
| `.engine2d.clear` | `renk_hex` | 2D çizim tuvalini belirtilen renkle temizler. | `.engine2d.clear/#10141e` |
| `.engine2d.render` | *(Parametresiz)* | Çizimleri ölçekleyip VSync ile ekrana yansıtır. | `.engine2d.render` |
| `.engine2d.poll` | *(Parametresiz)* | Pencere ve girdi olaylarını (tuş, fare) günceller. | `.engine2d.poll` |
| `.engine2d.target_fps` | `fps` | Hedef kare hızını ayarlar (30, 60, 120, 144). | `.engine2d.target_fps/60` |
| `.engine2d.screenshot` | `dosya_yolu` | Sahnenin anlık ekran görüntüsünü PNG olarak kaydeder. | `.engine2d.screenshot/ekran.png` |
| `.camera2d.pos` | `x`, `y` | 2D kamerayı anında hedef koordinata odaklar. | `.camera2d.pos/640/360` |
| `.camera2d.follow` | `hedef_x`, `hedef_y`, `lerp` | Kamerayı hedefe doğru yumuşak (lerp) takip ettirir. | `.camera2d.follow/400/300/0.15` |
| `.camera2d.zoom` | `oran`, `anlik` | Kamerayı yakınlaştırır/uzaklaştırır (1.0 = normal). | `.camera2d.zoom/1.5/true` |
| `.camera2d.shake` | `siddet`, `sure` | Sarsıntı/darbe sarsıntısı uygular (Trauma shake). | `.camera2d.shake/8.0/0.3` |
| `.camera2d.bounds` | `min_x`, `min_y`, `max_x`, `max_y` | Kameranın harita dışına çıkmasını engeller. | `.camera2d.bounds/0/0/2000/1200` |
| `.sprite.create` | `id`, `gen`, `yuk`, `renk` | Düz renkli dikdörtgen sprite üretir. | `.sprite.create/kutu/32/32/#ffe600` |
| `.sprite.load` | `id`, `dosya_yolu` | PNG/JPG görsel dosyasını sprite olarak yükler. | `.sprite.load/kahraman/assets/hero.png` |
| `.sprite.sheet` | `id`, `dosya_yolu`, `kare_w`, `kare_h` | Spritesheet görselini karelere dilimler. | `.sprite.sheet/hero_sheet/assets/hero.png/32/32` |
| `.sprite.anim` | `sheet_id`, `anim_adi`, `kareler`, `fps` | Animasyon dizilimi kaydeder. | `.sprite.anim/hero_sheet/kos/0,1,2,3/12/true` |
| `.sprite.draw` | `id`, `x`, `y`, `olcek`, `rot`, `alpha` | Ekran koordinatında (UI) sprite çizer. | `.sprite.draw/logo/100/50/1.0/0/1.0` |
| `.sprite.draw_world` | `id`, `x`, `y`, `olcek`, `rot`, `alpha` | Kamera projeksiyonuyla dünya koordinatında çizer. | `.sprite.draw_world/kahraman/400/300/1.0/0/1.0` |
| `.tilemap.create` | `id`, `kolon`, `satir`, `karo_boyutu` | Çok katmanlı karo haritası oluşturur. | `.tilemap.create/dungeon/60/40/32` |
| `.tilemap.from_ascii` | `id`, `ascii_metni`, `karo_boyutu` | ASCII zindan metnini grafiksel tilemap'e dönüştürür. | `.tilemap.from_ascii/dungeon/#####\n#...#\n#####/32` |
| `.tilemap.draw` | `id` | Görüş alanında olan karoları (frustum culling) çizer. | `.tilemap.draw/dungeon` |
| `.tilemap.check_collision` | `id`, `x`, `y`, `w`, `h`, `degisken` | Katı karolarla çarpışma kontrolü yapar. | `.tilemap.check_collision/dungeon/100/100/32/32/carpti` |
| `.particle.emit` | `on_ayar`, `x`, `y`, `adet` | Hazır partikül patlatır (`fire`, `smoke`, `explosion`, `sparks`, `blood`, `magic`, `rain`, `snow`). | `.particle.emit/explosion/400/300/35` |
| `.particle.update` | *(Parametresiz)* | Tüm partiküllerin hız, yerçekimi ve ömrünü günceller. | `.particle.update` |
| `.particle.draw` | *(Parametresiz)* | Canlı partikülleri sahneye çizer. | `.particle.draw` |
| `.draw2d.rect` | `x`, `y`, `w`, `h`, `renk`, `dolu`, `yuvarlama` | Vektörel dikdörtgen veya yuvarlak köşe çizer. | `.draw2d.rect/50/50/200/40/#00e5ff/true/6` |
| `.draw2d.circle` | `x`, `y`, `yaricap`, `renk`, `dolu` | Pürüzsüz daire çizer. | `.draw2d.circle/300/200/25/#ff3366/true` |
| `.draw2d.line` | `x1`, `y1`, `x2`, `y2`, `renk`, `kalinlik` | Çizgi çizer. | `.draw2d.line/0/0/200/200/#ffffff/2` |
| `.draw2d.text` | `x`, `y`, `metin`, `boyut`, `renk`, `golge` | Donanımsal anti-aliased yazı yazar. | `.draw2d.text/50/20/"CAN: 100"/18/"white"/black` |
| `.light2d.ambient` | `renk`, `karanlik_orani` | Ortam karanlık sisini ayarlar (0.0 - 1.0). | `.light2d.ambient/#090d16/0.82` |
| `.light2d.point` | `x`, `y`, `yaricap`, `renk`, `guc`, `titreme` | Karanlığı aydınlatan radyal noktasal meşale ışığı açar. | `.light2d.point/400/300/220/#ffd27f/1.0/true` |
| `.light2d.clear` | *(Parametresiz)* | Tüm dinamik ışıkları sıfırlar. | `.light2d.clear` |

---

### 2.6. Varlık (Asset) ve Görsel Çizimi (.assets.* & .image.*)
Sprite tanımlama, sprite animasyonu, harita yükleme ve arayüz çizimi.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.assets.register.sprite` | `ad`, `dosya_yolu`, `renk` | Sprite görselini sisteme kaydeder. | `.assets.register.sprite/hero/assets/hero.png/white` |
| `.assets.register.animation` | `ad`, `kareler_json`, `fps`, `renk` | Çok kareli sprite animasyonunu kaydeder. | `.assets.register.animation/run/["f1","f2"]/8/white` |
| `.assets.create.map` | `harita_adi`, `genislik`, `yukseklik` | Boş bir harita matrisi oluşturur. | `.assets.create.map/zindan_1/60/30` |
| `.assets.register.map` | `ad`, `harita_metni` | Metin tabanlı karo harita şablonunu kaydeder. | `.assets.register.map/oda1/###\n#.#\n###` |
| `.assets.load.map` | `harita_adi` | Haritayı aktif sahneye yükler. | `.assets.load.map/zindan_1` |
| `.image.play.anim` | `anim_adi`, `x`, `y`, `dongu` | Koordinatta sprite animasyonu oynatır. | `.image.play.anim/run/20/15/true` |
| `.image.draw.text` | `x`, `y`, `metin`, `renk` | Ekrana renkli metin yazar. | `.image.draw.text/5/2/SKOR: 1500/yellow` |
| `.image.draw.box` | `x`, `y`, `w`, `h`, `dolgu`, `renk` | Çerçeveli arayüz kutusu çizer. | `.image.draw.box/10/5/30/10/ /cyan` |
| `.image.draw.bar` | `x`, `y`, `su_an`, `maks`, `gen`, `dolu_renk`, `bos_renk` | Can/mana ilerleme çubuğu çizer. | `.image.draw.bar/2/1/75/100/20/green/red` |
| `.image.set.scale` | `nesne_adi`, `olcek` | Görselin ölçeğini çarpar. | `.image.set.scale/logo/1.5` |
| `.image.set.opacity` | `nesne_adi`, `saydamlik` | Görselin şeffaflığını ayarlar (0.0 - 1.0). | `.image.set.opacity/hayalet/0.6` |

---

### 2.7. Ses ve 3D Spatial Audio (.audio.* & .music.*)
SFX, BGM, 3D konumsal ses, ses solması ve donanımsal sesler.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.music.play.sfx` | `ses_adi`, `seviye` (0-100) | Anlık ses efekti çalar. | `.music.play.sfx/sword_slash/85` |
| `.music.play.bgm` | `muzik_adi`, `dongu_mu` | Arka plan müziği başlatır. | `.music.play.bgm/epic_battle/true` |
| `.music.stop.bgm` | *(Parametresiz)* | Çalan arka plan müziğini durdurur. | `.music.stop.bgm` |
| `.music.fade.bgm` | `hedef_seviye`, `sure_saniye` | Müziği yavaşça kısar/açar (Fade). | `.music.fade.bgm/0/3.0` |
| `.music.set.volume` | `seviye` (0-100) | Genel müzik ses düzeyini ayarlar. | `.music.set.volume/70` |
| `.audio.play.3dsfx` | `ses_adi`, `x`, `y`, `z`, `maks_mesafe` | 3D uzayda konumsal (Spatial) ses çalar. | `.audio.play.3dsfx/waterfall/15/0/20/35.0` |
| `.audio.birds` | `dongu_mu` (true/false) | Doğa/kuş atmosfer sesini başlatır. | `.audio.birds/true` |
| `.music.beep` | `frekans_hz`, `sure_ms` | Donanımsal retro bip sesi üretir. | `.music.beep/440/200` |

---

### 2.8. Düşman, Yapay Zeka ve Birimler (.enemy.*, .ai.*, .boss.*, .unit.*)
A* yol bulma, FOV görüş açısı, devriye yolları, çok fazlı bosslar ve takım birimleri.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.enemy.spawn` | `tur`, `x`, `y`, `can`, `hiz`, `saldiri` | Yeni düşman birimi oluşturur. | `.enemy.spawn/ork/50/20/120/3/15` |
| `.enemy.set.fov` | `dusman_id`, `aci_derece`, `mesafe` | Düşmanın görüş konisini ayarlar. | `.enemy.set.fov/ork_1/75/18.0` |
| `.enemy.set.patrol`| `dusman_id`, `x1`, `y1`, `x2`, `y2` | Düşmana devriye gezeceği rotayı verir. | `.enemy.set.patrol/ork_1/20/10/40/10` |
| `.enemy.set.aggro` | `dusman_id`, `hedef_id` | Düşmanın öfkesini hedefe kilitler. | `.enemy.set.aggro/ork_1/player` |
| `.enemy.remove` | `dusman_id` | Düşmanı oyundan kaldırır. | `.enemy.remove/ork_1` |
| `.ai.set.navmesh` | `izgara_genisligi`, `izgara_yuksekligi` | A* navigasyon ızgarası (NavMesh) kurar. | `.ai.set.navmesh/100/100` |
| `.ai.move_to` | `ajan_id`, `hedef_x`, `hedef_y` | Yapay zeka ajanını engellerden kaçırıp yürütür. | `.ai.move_to/yoldas/35/60` |
| `.ai.status` | `hedef_degisken` | Yapay zeka motorunun aktiflik ve sağlayıcı durumunu değişkene yazar. | `.ai.status/ai_durum` |
| `.ai.npc.set_personality` | `npc_id`, `kisilik_metni` | NPC için özel yapay zeka kişiliği / sistem talimatı tanımlar. | `.ai.npc.set_personality/asistan/"Sen bilge bir büyücüsün"` |
| `.ai.npc.say` | `npc_id`, `mesaj`, `hedef_degisken` | NPC'ye mesaj iletip hafızalı yanıtını değişkene yazar. | `.ai.npc.say/asistan/"Selam!"/yanit` |
| `.ai.chatbot` | *(Opsiyonel `kisilik`, `npc_adi`)* | Canlı terminal sohbet robotunu (Chatbot) başlatır. | `.ai.chatbot` |
| `.system.input` | `mesaj_istemi`, `hedef_degisken` | Kullanıcıdan konsol girdisi alır ve değişkene yazar. | `.system.input/"Adınız: "/kullanici` |
| `.boss.spawn` | `boss_id`, `tur`, `x`, `y`, `can`, `faz` | Çok fazlı (multi-phase) boss başlatır. | `.boss.spawn/lord/demon/50/50/2500/3` |
| `.unit.spawn` | `tur`, `x`, `y`, `takim` | Müttefik veya düşman strateji birimi üretir. | `.unit.spawn/okcu/25/15/player` |
| `.unit.set.behavior`| `birim_id`, `mod` (`aggressive`, `defensive`, `guard`) | Birimin yapay zeka tutumunu belirler. | `.unit.set.behavior/okcu_1/defensive` |

---

### 2.9. Girdi ve Klavye/Fare/Gamepad (.input.*)
Tuş atamaları, fare tıklamaları, oyun kolları ve soru-cevap kartları.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.input.bind.key` | `tus`, `hedef_etiket` | Klavyede bir tuşa basıldığında etikete atlar. | `.input.bind.key/SPACE/:zipla` |
| `.input.bind.mouse` | `buton` (`left`, `right`, `middle`), `etiket` | Fare butonunu etikete bağlar. | `.input.bind.mouse/left/:ates_et` |
| `.input.bind.gamepad` | `buton` (`A`, `B`, `X`, `Y`, `RB`), `etiket` | Gamepad tuşunu etikete bağlar. | `.input.bind.gamepad/A/:zipla` |
| `.input.clear.keys` | *(Parametresiz)* | Tüm tuş bağlamalarını sıfırlar. | `.input.clear.keys` |
| `.input.question` | `soru_id`, `soru_metni` | Ekrana seçimli soru kartı çıkarır. | `.input.question/kapi/Hangi kapiyi sececeksin?` |
| `.input.answer` | `cevap_id`, `soru_id`, `metin`, `etiket` | Soru kartına bir yanıt seçeneği ekler. | `.input.answer/c1/kapi/Demir Kapi/:demir_rotasi` |

---

### 2.10. Mobil ve Dokunmatik Kontroller (.mobile.*)
Sanal dokunmatik kontroller, D-Pad, joystick, ekran yönü ve haptik titreşim.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.mobile.controls.enable` | `aktif_mi` (true/false) | Sanal mobil kontrolleri gösterir/gizler. | `.mobile.controls.enable/true` |
| `.mobile.controls.layout` | `mod` (`dpad_actions`, `dual_stick`, `platformer`, `simple_tap`) | Kontrol şablonunu seçer. | `.mobile.controls.layout/dpad_actions` |
| `.mobile.controls.opacity` | `saydamlik` (0.1 - 1.0) | Sanal butonların şeffaflığını ayarlar. | `.mobile.controls.opacity/0.75` |
| `.mobile.orientation` | `yon` (`landscape`, `portrait`, `auto`) | Ekran yönünü kilitler. | `.mobile.orientation/landscape` |
| `.mobile.vibrate` | `sure_ms` | Mobil haptik titreşim motorunu çalıştırır. | `.mobile.vibrate/50` |
| `.mobile.touch.simulate` | `x`, `y`, `aksiyon` (`down`, `up`, `move`) | Dokunmatik ekran girdisini simüle eder. | `.mobile.touch.simulate/150/400/down` |

---

### 2.11. Fizik, Çarpışma ve Hareket (.physics.* & .move.*)
Hitbox sınırları, çarpışma algılama, darbe kuvveti, kütle, yerçekimi, ragdoll ve akrobatik hareket.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.physics.hitbox.box` | `nesne_id`, `genislik`, `yukseklik` | Nesneye dikdörtgen (AABB) çarpışma kutusu atar. | `.physics.hitbox.box/player/32/64` |
| `.physics.hitbox.circle` | `nesne_id`, `yaricap` | Nesneye dairesel (Radius) çarpışma alanı atar. | `.physics.hitbox.circle/ates_topu/16` |
| `.physics.enable.collision` | `nesne1`, `nesne2` | İki grup arasında katı çarpışmayı açar. | `.physics.enable.collision/player/duvarlar` |
| `.physics.on_hit` | `nesne1`, `nesne2`, `etiket` | İki nesne birbirine değdiğinde etiketi tetikler. | `.physics.on_hit/mermi/dusman/:vuruldu` |
| `.physics.push` | `nesne_id`, `kuvvet_x`, `kuvvet_y`, `siddet` | Nesneye anlık darbe itme kuvveti uygular. | `.physics.push/dusman/-1/0/75.0` |
| `.physics.set.gravity` | `yercekimi_degeri` | Dünyanın yerçekimini ayarlar (9.8 standart). | `.physics.set.gravity/9.8` |
| `.physics.set.mass` | `nesne_id`, `kutle` | Nesnenin kütlesini ayarlar. | `.physics.set.mass/sandik/150` |
| `.physics.set.jump_force` | `nesne_id`, `ziplama_gucu` | Karakterin yukarı sıçrama kuvvetini ayarlar. | `.physics.set.jump_force/player/14.0` |
| `.physics.ragdoll` | `nesne_id` | Karakter öldüğünde kemik fiziğini serbest bırakır. | `.physics.ragdoll/dusman_1` |
| `.move.dash` | `mesafe`, `yon` (`forward`, `backward`, `left`, `right`) | Aniden belirtilen yöne ileri atılır (Dash). | `.move.dash/12/forward` |
| `.move.slide` | `sure`, `hiz_kaybi` | Karakterin kayma (Slide) mekaniğini başlatır. | `.move.slide/1.2/0.1` |
| `.move.wall_jump` | `kuvvet_x`, `kuvvet_y` | Duvardan sekerek zıplama kuvveti uygular. | `.move.wall_jump/8.0/12.0` |
| `.move.grapple` | `hedef_x`, `hedef_y`, `cekme_hizi` | Kanca atarak belirtilen noktaya hızla çeker. | `.move.grapple/150/80/25.0` |

---

### 2.12. Vuruş Hissi, FPS ve Silah Balistiği (.fps.* & .weapon.*)
Silah üretimi, şarjör, ADS nişan, geri tepme profili, mermi düşüşü, zırh delme ve vuruş göstergeleri.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.weapon.create` | `id`, `hasar`, `menzil`, `ates_orani`, `tur` | Yeni silah tanımlar (hitscan/projectile/melee). | `.weapon.create/m4/35/150/0.1/hitscan` |
| `.weapon.set.type` | `id`, `tur` (`hitscan`, `projectile`, `melee`, `laser`) | Silahın mermi tipini günceller. | `.weapon.set.type/m4/hitscan` |
| `.weapon.set.ammo` | `id`, `sarjor`, `yedek` | Şarjör ve yedek cephaneyi ayarlar. | `.weapon.set.ammo/m4/30/120` |
| `.weapon.reload` | `id`, `sure_saniye` | Silahı yeniden doldurur (Reload). | `.weapon.reload/m4/2.2` |
| `.weapon.scope` | `id`, `buyutme_orani` | Optik dürbün takar veya büyütme oranını ayarlar. | `.weapon.scope/sniper/4.0` |
| `.fps.aim.ads` | `id`, `zoom`, `gecis_suresi` | Dürbün açma (Aim Down Sights - ADS) moduna geçer. | `.fps.aim.ads/m4/1.3/0.2` |
| `.fps.recoil.set` | `id`, `dikey`, `yatay`, `toparlanma` | Namlu sekme ve toparlanma profilini ayarlar. | `.fps.recoil.set/m4/2.4/0.8/5.0` |
| `.fps.spread.set` | `id`, `taban_dagilma`, `harekette_artis` | Mermi dağılım konisi açısını belirler. | `.fps.spread.set/m4/1.2/3.0` |
| `.fps.ballistics.drop` | `id`, `yercekimi_dusme_katsayisi` | Mesafeye bağlı mermi düşüşünü (Drop) ayarlar. | `.fps.ballistics.drop/sniper/0.05` |
| `.fps.ballistics.penetration` | `id`, `delme_kalinligi_cm` | Merminin nesneleri delip geçme kalınlığı. | `.fps.ballistics.penetration/sniper/30.0` |
| `.fps.crosshair.style` | `stil` (`cross`, `dot`, `circle`), `renk`, `dinamik_mi` | Nişangah şeklini ve rengini ayarlar. | `.fps.crosshair.style/cross/green/true` |
| `.fps.camera.bobbing` | `siddet`, `hiz` | Yürürken kafa sallama (Head Bobbing) efekti. | `.fps.camera.bobbing/1.0/1.2` |
| `.fps.damage.indicator` | `aktif_mi`, `sure_saniye` | Hasar alındığında kırmızı yön oku çıkarır. | `.fps.damage.indicator/true/0.8` |
| `.fps.hitbox.multiplier` | `bolge` (`head`, `torso`, `limbs`), `carpan` | Vücut bölgesine göre hasar çarpanını ayarlar. | `.fps.hitbox.multiplier/head/2.5` |

---

### 2.13. Sınırsız Voksel Dünyası ve Chunk (.chunk.*)
Chunk üretimi, biyomlar, su seviyesi, görüş mesafesi ve 60+ FPS Frustum Culling.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.chunk.create` | `chunk_id`, `x`, `y`, `z` | 3D koordinatta yeni voksel chunk oluşturur. | `.chunk.create/c_0_0/0/0/0` |
| `.chunk.set.biome` | `id`, `biyom` (`meadow`, `desert`, `snow`, `volcanic`, `ocean`) | Chunk'ın iklim ve zemin türünü belirler. | `.chunk.set.biome/c_0_0/desert` |
| `.chunk.set.water_level` | `id`, `su_seviyesi` | Su tablası yüksekliğini ayarlar. | `.chunk.set.water_level/c_0_0/12.0` |
| `.chunk.set.render_distance` | `id`, `mesafe` | Chunk görünürlük mesafesini sınırlandırır. | `.chunk.set.render_distance/c_0_0/64` |
| `.chunk.generate.features` | `id`, `agaclar`, `cicekler`, `nehirler` | Otomatik bitki örtüsü ve nehir üretir. | `.chunk.generate.features/c_0_0/true/true/true` |
| `.chunk.optimize.fps` | `id`, `mesafe`, `agresiflik` (`normal`, `aggressive`) | Görüş dışı blokları GPU'dan atıp FPS korur. | `.chunk.optimize.fps/c_0_0/32/aggressive` |
| `.chunk.info` | `id` | Bellek boyutu ve poligon sayısı hakkında bilgi döner. | `.chunk.info/c_0_0` |

---

### 2.14. Güvenlik, Veri ve Shadow Memory (.data.*, .array.*, .var.*)
XOR bellek şifrelemesi, hile koruması, şifreli dosya kaydı, JSON ayrıştırma ve diziler.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.data.memory.secure` | `anahtar`, `deger`, `parola` | RAM üzerinde XOR + Shadow Memory hile koruması. | `.data.memory.secure/score/99999/Pass2027` |
| `.data.encrypt.write` | `dosya_yolu`, `icerik`, `parola` | Veriyi güçlü şifreleme ile dosyaya kaydeder. | `.data.encrypt.write/save.sav/$veri/Pass2027` |
| `.data.decrypt.read` | `dosya_yolu`, `hedef_degisken`, `parola` | Şifreli dosyayı çözer ve değişkene yazar. | `.data.decrypt.read/save.sav/okunan/Pass2027` |
| `.data.json.parse` | `json_metni`, `hedef_anahtar` | JSON nesnesini değişken alanlarına böler. | `.data.json.parse/{"can":100}/oyuncu` |
| `.data.flag.set` | `bayrak_adi`, `deger` | Global sistem bayrağını ayarlar. | `.data.flag.set/kapi_acik/1` |
| `.data.flag.check` | `bayrak_adi`, `beklenen`, `etiket` | Değer eşleşirse belirtilen etikete atlar. | `.data.flag.check/kapi_acik/1/:giris` |
| `.array.create` | `dizi_adi` | Boş bir dinamik liste/dizi oluşturur. | `.array.create/envanter` |
| `.array.push` | `dizi_adi`, `eleman` | Diziye yeni bir eleman ekler. | `.array.push/envanter/Demir_Kalkan` |
| `.array.remove` | `dizi_adi`, `eleman` | Belirtilen elemanı diziden siler. | `.array.remove/envanter/Demir_Kalkan` |
| `.var.set` | `degisken_adi`, `deger` | Değişkene doğrudan değer atar (Alternatif: `$x = 5`). | `.var.set/seviye/5` |
| `.var.get` | `degisken_adi` | Değişkenin değerini okur ve konsola basar. | `.var.get/seviye` |
| `.var.add` | `degisken_adi`, `artis_miktari` | Sayısal değişkenin değerini artırır. | `.var.add/seviye/1` |

---

### 2.15. Kullanıcı Arayüzü (UI) ve Uygulama (.ui.* & .app.*)
Daktilo diyalogları, bildirim pencereleri, envanter ızgarası, pencereli/tam ekran ve masaüstü GUI kontrolleri.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.ui.typewriter.text` | `metin`, `hiz_ms`, `renk` | Daktilo efektiyle harf harf ekrana yazar. | `.ui.typewriter.text/Hos geldin maceraci.../40/yellow` |
| `.ui.dialogue.show` | `konusan`, `mesaj` | Karakter portresi ve diyalog kutusu açar. | `.ui.dialogue.show/Bilge/Karanlik yayiliyor.` |
| `.ui.dialogue.choice` | `secenek1`, `etiket1`, `secenek2`, `etiket2` | Oyuncuya seçenekli diyalog sunar. | `.ui.dialogue.choice/Kabul Et/:gorev/Reddet/:kac` |
| `.ui.show.notification`| `baslik`, `mesaj`, `sure_saniye` | Sağ üst köşede bildirim rozeti gösterir. | `.ui.show.notification/Basarim/Zindan Bitti/4` |
| `.ui.show.inventory` | *(Parametresiz)* | Görsel envanter ızgara arayüzünü açar. | `.ui.show.inventory` |
| `.ui.draw.hud` | *(Parametresiz)* | Can, mermi ve mini harita HUD katmanını çizer. | `.ui.draw.hud` |
| `.ui.shake.screen` | `siddet`, `sure` | Tüm kullanıcı arayüzünü sarsar. | `.ui.shake.screen/10/0.5` |
| `.app.window.title` | `baslik` | İşletim sistemi pencere başlığını değiştirir. | `.app.window.title/Destansi Sura Oyunu` |
| `.app.window.mode` | `mod` (`windowed`, `fullscreen`, `borderless`) | Pencere ekran modunu değiştirir. | `.app.window.mode/fullscreen` |
| `.app.window.opacity` | `saydamlik` (0.1 - 1.0) | Pencerenin şeffaflığını ayarlar. | `.app.window.opacity/0.9` |
| `.app.ui.button` | `id`, `metin`, `x`, `y`, `tiklama_etiketi` | Ekrana GUI butonu yerleştirir. | `.app.ui.button/btn1/Basla/300/200/:oyun_baslasin` |
| `.app.ui.input_box` | `id`, `x`, `y`, `genislik`, `varsayilan` | Kullanıcıdan metin girdisi alan kutu açar. | `.app.ui.input_box/inp1/300/250/200/Kahraman` |
| `.app.ui.checkbox` | `id`, `metin`, `x`, `y`, `secili_mi` | İşaretlenebilir onay kutusu açar. | `.app.ui.checkbox/chk1/Muzik Acik/300/300/true` |
| `.app.dialog.open_file`| `filtre`, `hedef_degisken` | İşletim sistemi dosya seçme penceresi açar. | `.app.dialog.open_file/*.png/secilen_resim` |
| `.app.clipboard.copy` | `metin` | Metni panoya kopyalar. | `.app.clipboard.copy/https://surascript.org` |

---

### 2.16. Zaman, Ağır Çekim ve Rewind (.time.* & .sleep)
Ağır çekim (Bullet-Time), zamanı geriye sarma (Rewind) ve hayalet kayıt.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.time.scale` | `carpan` (0.1 = Ağır çekim, 1.0 = Normal, 2.0 = Hızlı) | Oyunun genel hızını çarpar. | `.time.scale/0.25` |
| `.time.rewind` | `saniye` | Durumları geriye sarar (Braid mekaniği). | `.time.rewind/3.0` |
| `.time.ghost.record` | `kayit_adi`, `sure_saniye` | Karakter hareketlerini hayalet olarak kaydeder. | `.time.ghost.record/rekor_turu/60` |
| `.time.ghost.play` | `kayit_adi` | Kaydedilen hayalet hareketini şeffaf oynatır. | `.time.ghost.play/rekor_turu` |
| `.time.sleep` / `SLEEP` | `milisaniye` | Betik yürütümünü bekletir. | `.time.sleep/500` |

---

### 2.17. Ağ ve Çok Oyunculu Sistemler (.network.*)
Sunucu kurma, bağlanma, transform senkronizasyonu, RPC çağrıları ve lobiler.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.network.host` | `port` (Varsayılan: 7777) | Çok oyunculu sunucu başlatır. | `.network.host/7777` |
| `.network.join` | `ip_adresi`, `port` | Belirtilen sunucuya katılır. | `.network.join/127.0.0.1/7777` |
| `.network.sync.transform` | `obje_id`, `frekans_hz` | Pozisyon ve rotasyonu ağa senkronize eder. | `.network.sync.transform/player/20` |
| `.network.rpc.send` | `oyuncu_id`, `fonksiyon`, `argumanlar` | Belirli bir oyuncuya uzaktan RPC çağrısı atar. | `.network.rpc.send/p2/hasar_al/25` |
| `.network.rpc.broadcast`| `fonksiyon`, `argumanlar` | Tüm bağlı oyunculara RPC yollar. | `.network.rpc.broadcast/duyuru/Basladi` |
| `.network.lobby.create`| `lobi_adi`, `maks_oyuncu`, `port` | Çok oyunculu bekleme odası oluşturur. | `.network.lobby.create/Arena/8/7777` |
| `.network.lobby.start_draft`| `sure_saniye` | Karakter/harita seçim aşamasını başlatır. | `.network.lobby.start_draft/30` |
| `.network.authority_transfer`| `nesne_id`, `yeni_sahip_id` | Nesnenin ağ sahipliğini devreder. | `.network.authority_transfer/top/p2` |

---

### 2.18. Dördüncü Duvar ARG ve Donanım (.breakwall.* & .hardware.*)
Masaüstü pencere sallama, korku glitch efektleri, sahte mavi ekran ve gerçek mikrofon dinleme.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.breakwall.window.shake` | `siddet`, `sure` | İşletim sistemindeki oyun penceresini fiziksel sarsar. | `.breakwall.window.shake/15/0.8` |
| `.breakwall.vhs_glitch` | `yogunluk` (0.1 - 1.0) | Korku oyunu bozulması ve parazit glitch tetikler. | `.breakwall.vhs_glitch/0.7` |
| `.breakwall.fake.bsod` | `sure_saniye` | Korku oyunları için geçici ve güvenli sahte BSOD açar. | `.breakwall.fake.bsod/2.5` |
| `.breakwall.read.clipboard`| `hedef_degisken` | Oyuncunun panodaki metnini okur (ARG bulmacaları). | `.breakwall.read.clipboard/pano_verisi` |
| `.breakwall.mouse.hijack` | `mod`, `sure` | Fare imlecini korku atmosferi için hafifçe titretir. | `.breakwall.mouse.hijack/drift/1.0` |
| `.hardware.mic.listen` | `esik_seviyesi` (0-100), `etiket` | Mikrofonu dinler; oyuncu çığlık atarsa etikete zıplar! | `.hardware.mic.listen/75/:ciglik_oldu` |
| `.hardware.desktop.widget`| `aktif_mi` (true/false) | Oyunu masaüstünde serbest gezen karaktere çevirir. | `.hardware.desktop.widget/true` |

---

### 2.19. BugEngine Kendi Kendini Onaran Motor (.bugengine.*)
Hatalı betikleri tarama, yazım hatalarını otomatik düzeltme ve çalışma zamanı güvenlik denetimi.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.bugengine.scan` | `dosya_yolu` | Betiği eksik etiket ve sözdizimi hatalarına karşı tarar. | `.bugengine.scan/level1.sura` |
| `.bugengine.heal` | `dosya_yolu` | Dosyadaki hataları otomatik onarır. | `.bugengine.heal/level1.sura` |
| `.bugengine.audit` | *(Parametresiz)* | Çalışma zamanı bellek ve motor sağlığı raporu çıkarır. | `.bugengine.audit` |
| `.bugengine.autoheal` | `aktif_mi` (true/false) | Hatalı komut yazıldığında otomatik onarımı açar/kapatır. | `.bugengine.autoheal/true` |

---

### 2.20. Hava Durumu, Simya, İhtiyaçlar ve Diğerleri

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.weather.set` | `hava` (`clear`, `rain`, `storm`, `snow`, `fog`, `acid_rain`) | Dinamik hava durumunu ayarlar. | `.weather.set/rain` |
| `.alchemy.brew` | `iksir_adi`, `malzeme1`, `malzeme2` | Malzemeleri karıştırıp iksir üretir. | `.alchemy.brew/ates_iksiri/cicek/pul` |
| `.needs.set` | `ihtiyac` (`hunger`, `thirst`, `sleep`, `sanity`), `deger` | Açlık/susuzluk ihtiyacını ayarlar. | `.needs.set/hunger/80` |
| `.needs.check_penalty` | `ihtiyac`, `ceza_etiketi` | İhtiyaç kritik seviyeye inince etikete zıplar. | `.needs.check_penalty/hunger/:bayilma` |
| `.procgen.dungeon.bsp` | `genislik`, `yukseklik`, `oda_sayisi`, `tohum` | BSP algoritmasıyla rastgele zindan üretir. | `.procgen.dungeon.bsp/80/40/12/12345` |
| `.room.claim` | `oda_id`, `sahip_id` | Zindan odasının sahipliğini belirler. | `.room.claim/oda_1/player` |
| `.room.set_heat` | `oda_id`, `sicaklik` | Odanın sıcaklık değerini ayarlar. | `.room.set_heat/oda_1/45.0` |
| `.web.api.get` | `url`, `hedef_degisken` | REST API'ye GET isteği atıp cevabı değişkene yazar. | `.web.api.get/https://api.oyun.com/lider/skorlar` |
| `.web.download` | `url`, `hedef_dosya` | İnternetten dosya/yama indirir. | `.web.download/https://oyun.com/p1.pak/assets/p1.pak` |
| `.os.run_cmd` | `komut` | Güvenli kum havuzunda (Sandbox) sistem komutu çalıştırır. | `.os.run_cmd/echo SuraScript Hazir` |
| `.os.get_sysinfo` | `hedef_degisken` | Donanım (CPU/RAM/GPU) bilgisini değişkene kaydeder. | `.os.get_sysinfo/sistem_raporu` |

---

### 2.21. Engine2D Pro Donanım Fizik, Işık & Post-Process (.engine2d.*)
Gelişmiş 2D fizik eklemleri, ışın atışı (raycast), gölge engelleyiciler, tween animasyonları, hitstop ve GPU ekran sonrası efektleri.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.engine2d.physics.gravity` | `gx`, `gy` | 2D fizik dünyası yerçekimi vektörünü ayarlar. | `.engine2d.physics.gravity/0/980` |
| `.engine2d.physics.body.add` | `id`, `x`, `y`, `w`, `h`, `kutle`, `statik` | Dikdörtgen fizik gövdesi ekler. | `.engine2d.physics.body.add/kutu/200/100/40/40/1.0/false` |
| `.engine2d.physics.circle.add` | `id`, `x`, `y`, `yaricap`, `kutle` | Dairesel fizik gövdesi ekler. | `.engine2d.physics.circle.add/top/300/120/16/1.0` |
| `.engine2d.physics.pin_joint` | `id`, `body_a`, `body_b`, `x`, `y` | İki 2D fizik gövdesini menteşe eklemiyle bağlar. | `.engine2d.physics.pin_joint/ek1/k1/k2/200/150` |
| `.engine2d.physics.spring_joint` | `id`, `body_a`, `body_b`, `uzunluk`, `sertlik` | Yay bağlantısı oluşturur. | `.engine2d.physics.spring_joint/yay1/k1/k2/80/0.6` |
| `.engine2d.physics.impulse` | `body_id`, `ix`, `iy` | Fizik gövdesine anlık itki uygular. | `.engine2d.physics.impulse/kutu/150/-300` |
| `.engine2d.physics.raycast` | `x1`, `y1`, `x2`, `y2`, `hedef_var` | 2D ışın atıp çarpan ilk nesne bilgisini döndürür. | `.engine2d.physics.raycast/0/0/400/200/hit` |
| `.engine2d.light.ambient` | `renk`, `alfa` | Ortam aydınlatma düzeyini ayarlar. | `.engine2d.light.ambient/#0a0e18/0.78` |
| `.engine2d.light.add` | `id`, `x`, `y`, `yaricap`, `renk`, `guc` | Dinamik 2D ışık kaynağı ekler. | `.engine2d.light.add/fener/400/300/220/#ffd27f/1.0` |
| `.engine2d.light.occluder` | `id`, `x`, `y`, `w`, `h` | Gerçekçi gölge kesen engel kutusu ekler. | `.engine2d.light.occluder/duvar1/300/200/60/120` |
| `.engine2d.postprocess.bloom` | `aktif`, `esik`, `guc` | 2D parlama (Bloom) efektini açar/ayarlar. | `.engine2d.postprocess.bloom/true/0.65/1.2` |
| `.engine2d.postprocess.vignette` | `aktif`, `guc` | Kenar karartma (Vignette) efekti ekler. | `.engine2d.postprocess.vignette/true/0.35` |
| `.engine2d.postprocess.crt` | `aktif`, `tarama_cizgisi` | Retro CRT tarama çizgisi filtresi uygular. | `.engine2d.postprocess.crt/true/0.4` |
| `.engine2d.postprocess.chromatic` | `aktif`, `kayma` | Renk sapması (Chromatic Aberration) uygular. | `.engine2d.postprocess.chromatic/true/2.0` |
| `.engine2d.tween.to` | `hedef`, `ozellik`, `deger`, `sure_sn` | Özellikler arasında akıcı eğri geçişi başlatır. | `.engine2d.tween.to/kutu/x/500/0.6` |
| `.engine2d.hitstop` | `sure_sn` | Darbe anı dondurma (Hitstop) uygular. | `.engine2d.hitstop/0.06` |
| `.engine2d.world.generate.dungeon` | `id`, `kolon`, `satir`, `tohum` | Prosedürel 2D zindan katmanı oluşturur. | `.engine2d.world.generate.dungeon/d1/48/32/42` |
| `.engine2d.benchmark.run` | *(Opsiyonel)* | 10 testlik 2D Engine Benchmark Center'ı çalıştırır. | `.engine2d.benchmark.run` |
| `.engine2d.diagnostic.audit` | *(Opsiyonel)* | 2D Diagnostic Center sağlık raporunu çıkarır. | `.engine2d.diagnostic.audit` |

---

### 2.22. SART Davranış Ağaçları (.sart.* & .behavior.*)
Sura Artificial Runtime Tree (`.sart`) dosyalarını yükleme, derleme, varlıklara bağlama, kara tahta (Blackboard) okuma/yazma ve çalışma zamanında tick etme.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.sart.load` | `dosya_yolu`, `[takma_ad]` | `.sart` belgesini yükler ve derlenmiş ağacı önbelleğe alır. | `.sart.load/behaviors/muhafiz.sart/muhafiz` |
| `.sart.compile` | `kaynak_sart`, `[hedef_sartc_json]` | `.sart` dosyasını çalışma zamanı `.sartc.json` biçimine derler. | `.sart.compile/behaviors/muhafiz.sart` |
| `.sart.bind` | `varlik_id`, `agac_veya_yol` | NPC/düşmana davranış ağacını bağlar. | `.sart.bind/npc_1/muhafiz` |
| `.sart.emit_event` | `olay_adi` | SART olay kancasını tetikler. | `.sart.emit_event/player_spotted` |
| `.behavior.tree.bind` | `varlik_id`, `agac_yolu` | Varlığa davranış ağacı bağlar. | `.behavior.tree.bind/enemy_1/behaviors/patrol.sart` |
| `.behavior.tree.tick` | `varlik_id` | Bağlı davranış ağacını bir adım yürütür. | `.behavior.tree.tick/enemy_1` |
| `.behavior.tree.tick_all` | *(Parametresiz)* | Sahnede bağlı tüm davranış ağaçlarını günceller. | `.behavior.tree.tick_all` |
| `.behavior.tree.set_blackboard` | `varlik_id`, `anahtar`, `deger` | Davranış ağacı kara tahtasına değer yazar. | `.behavior.tree.set_blackboard/enemy_1/alert/true` |
| `.behavior.tree.get_blackboard` | `varlik_id`, `anahtar`, `hedef_var` | Kara tahta anahtarını değişkene okur. | `.behavior.tree.get_blackboard/enemy_1/alert/alarm_var` |

---

### 2.23. World Building & SUPER Game Altyapısı (.world.* & .super.*)
Gerçek dünya şehir/harita içe aktarma, metrik GeoOrigin koordinatları, araç fiziği, dinamik hava-zaman döngüsü ve performans profili.

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.world.import.city` | `sehir_adi`, `yaricap_km`, `mod` (`2d`/`3d`) | Gerçek şehir haritasını 2D karo veya 3D sahne olarak yükler. | `.world.import.city/Karacabey/1.2/3d` |
| `.world.load.2d` | `harita_yolu` | World Building 2D proje dosyasını sahneye yükler. | `.world.load.2d/maps/sehir_2d.json` |
| `.world.load.3d` | `harita_yolu` | World Building 3D proje dosyasını sahneye yükler. | `.world.load.3d/maps/sehir_3d.json` |
| `.world.procgen.island` | `tohum`, `boyut` | Prosedürel ada arazisi oluşturur. | `.world.procgen.island/777/128` |
| `.super.world.set_origin` | `enlem`, `boylam`, `rakim_m` | Metrik UTM/GeoOrigin dünya çapası kurar. | `.super.world.set_origin/40.2159/28.3590/38.0` |
| `.super.vehicle.spawn` | `arac_id`, `x`, `y`, `z` | Fizik tabanlı araç nesnesi doğurur. | `.super.vehicle.spawn/car1/0/0/0` |
| `.super.env.set_weather` | `hava`, `saat` | Dinamik atmosfer + gün ışığı saatini SuraGL ile eşitler. | `.super.env.set_weather/rain/14.5` |
| `.super.perf.report` | `hedef_var` | FPS ve kare süresi özetini değişkene yazar. | `.super.perf.report/perf_rapor` |
| `.suragl.world.set_terrain` | `kolon`, `satir`, `gen`, `der`, `su`, `b64` | Heykel/şehir özel arazi yüksekliğini SuraGL GPU shader'ına yükler. | *(World Builder otomatik üretir)* |

---

### 2.24. Gelişmiş 3D Animasyon & Ek Komutlar (.anim.*)

| Komut | Parametreler | Açıklama | Örnek |
| :--- | :--- | :--- | :--- |
| `.anim.model.play` | `ornek_id`, `anim`, `dongu`, `hiz` | 3D model animasyonunu oynatır (`.model.anim.play` eşleniği). | `.anim.model.play/hero/walk/true/1.0` |
| `.anim.model.crossfade` | `ornek_id`, `hedef_anim`, `sure` | İki animasyon arasında yumuşak geçiş yapar. | `.anim.model.crossfade/hero/run/0.25` |
| `.anim.model.speed` | `ornek_id`, `hiz` | Animasyon oynatma hızını değiştirir. | `.anim.model.speed/hero/1.5` |
| `.anim.model.pause` / `resume` / `stop` | `ornek_id` | Animasyonu duraklatır, devam ettirir veya sıfırlar. | `.anim.model.pause/hero` |
| `.anim.model.list` | `ornek_id`, `hedef_var` | Modeldeki tüm animasyon kliplerini değişkene yazar. | `.anim.model.list/hero/klipler` |
| `.anim.model.get.current` | `ornek_id`, `hedef_var` | Etkin animasyon adını okur. | `.anim.model.get.current/hero/aktif_anim` |

---

### 2.25. Legacy (`KATEGORI:KOMUT`) Geriye Dönük Uyumluluk Matrisi (Tüm 80 Eşleme)

SuraScript 2027.01, v1.x dönemindeki `KATEGORI:EYLEM arg1, arg2` biçimini **hem doğrudan çalışma zamanında** (`SuraScriptRunner`, `commands_hub`, `LivePreview`, `Swift SuraScriptRuntime`) **hem de BugEngine 2.0 otomatik modernizasyonunda** eksiksiz destekler:
- **Büyük/küçük harf duyarsızlığı:** `GAMEPLAY:SET_HP 100` veya `gameplay:set_hp 100` aynı şekilde çalışır.
- **Tırnak koruması:** `"• W / A / S / D"` veya `"Merhaba, dünya"` gibi metin içindeki `/` ve `,` karakterleri argüman ayracına dönüşmez; tırnaklar ve değişkenler (`$skor`) korunur.
- **İki Yönlü Yürütme:** Eski projeleri değiştirmeden doğrudan çalıştırabilir veya `BugEngine` (`python surascript/main.py fix <dosya>`) ile tek komutta modern `.kategori.eylem/...` sözdizimine yükseltebilirsiniz.

| Legacy Komut | Modern Dot-Notation Karşılığı | Parametre İmzası |
| :--- | :--- | :--- |
| `ASSETS:LOAD_MAP` | `.assets.load.map` | `name` |
| `ASSETS:REGISTER_ANIMATION` | `.assets.register.animation` | `name, frames_data, fps_ticks=10, color='white'` |
| `ASSETS:REGISTER_MAP` | `.assets.register.map` | `name, map_text` |
| `ASSETS:REGISTER_SPRITE` | `.assets.register.sprite` | `name, path_or_lines, *args, color='white'` |
| `CAMERA2D:FOLLOW` | `.camera2d.follow` | `target_x, target_y, lerp=0.1` |
| `CAMERA2D:POS` | `.camera2d.pos` | `x, y` |
| `CAMERA2D:SHAKE` | `.camera2d.shake` | `intensity=8.0, duration=0.3` |
| `CAMERA2D:ZOOM` | `.camera2d.zoom` | `factor=1.0, immediate=False` |
| `DRAW2D:CIRCLE` | `.draw2d.circle` | `x, y, r, color='white', fill=True` |
| `DRAW2D:LINE` | `.draw2d.line` | `x1, y1, x2, y2, color='white', width=1` |
| `DRAW2D:RECT` | `.draw2d.rect` | `x, y, w, h, color='white', fill=True, radius=0` |
| `DRAW2D:TEXT` | `.draw2d.text` | `x, y, text, size=18, color='white', shadow=None` |
| `ENEMY:REMOVE` | `.enemy.remove` | `e_id` |
| `ENEMY:SPAWN` | `.enemy.spawn` | `*args` |
| `ENEMY:UPDATE_AI` | `.enemy.update.ai` | *(parametresiz)* |
| `ENGINE2D:CLEAR` | `.engine2d.clear` | `color='#10141e'` |
| `ENGINE2D:CLEAR_SCREEN` | `.surascriptengine.clear.screen` | *(parametresiz)* |
| `ENGINE2D:INIT` | `.engine2d.init` | `width=1280, height=720, title='SuraScript 2D Studio'` |
| `ENGINE2D:INIT_SCREEN` | `.surascriptengine.init.screen` | `width=80, height=24` |
| `ENGINE2D:MOVE_PLAYER` | `.surascriptengine.move.player` | `dx, dy` |
| `ENGINE2D:RENDER` | `.surascriptengine.render` | *(parametresiz)* |
| `ENGINE2D:SET_CAMERA` | `.surascriptengine.set.camera` | `x, y, z=None` |
| `ENGINE2D:SPAWN_TILE` | `.surascriptengine.spawn.tile` | `x, y, char, color='white', solid=False` |
| `GAMEPLAY:ADD_COIN` | `.gameplay.add.coin` | `amount` |
| `GAMEPLAY:ADD_GOLD` | `.gameplay.add.coin` | `amount` |
| `GAMEPLAY:ADD_ITEM` | `.gameplay.add.item` | `item_id, name='', item_type='misc', qty=1` |
| `GAMEPLAY:ADD_XP` | `.gameplay.add.xp` | `amount` |
| `GAMEPLAY:COMPLETE_QUEST` | `.gameplay.complete.quest` | `q_id` |
| `GAMEPLAY:HEAL` | `.gameplay.heal` | `amount` |
| `GAMEPLAY:LOAD_STATE` | `.gameplay.load.save` | `filepath='savegame.json'` |
| `GAMEPLAY:LOG` | `.gameplay.log` | `msg` |
| `GAMEPLAY:REMOVE_ITEM` | `.gameplay.remove.item` | `item_id, qty=1` |
| `GAMEPLAY:SAVE_STATE` | `.gameplay.save` | `filepath='savegame.json'` |
| `GAMEPLAY:SET_FLAG` | `.gameplay.set.flag` | `key, value` |
| `GAMEPLAY:SET_HP` | `.gameplay.set.hp` | `value` |
| `GAMEPLAY:SET_MAX_HP` | `.gameplay.set.max.hp` | `value` |
| `GAMEPLAY:START_QUEST` | `.gameplay.start.quest` | `q_id, title='', target=1` |
| `GAMEPLAY:TAKE_DAMAGE` | `.gameplay.take.damage` | `amount` |
| `GAMEPLAY:USE_ITEM` | `.gameplay.use.item` | `item_id` |
| `IMAGE:DRAW_BAR` | `.image.draw.bar` | `x, y, width, current, maximum, color='bright_green', label=''` |
| `IMAGE:DRAW_BOX` | `.image.draw.box` | `x, y, w, h, title='', fg='white'` |
| `IMAGE:DRAW_TEXT` | `.image.draw.text` | `x, y, text, fg='white'` |
| `INPUT:BIND_KEY` | `.input.bind.key` | `key, action` |
| `INPUT:CLEAR_KEYS` | `.input.clear.keys` | *(parametresiz)* |
| `LIGHT2D:AMBIENT` | `.light2d.ambient` | `color='#0e111a', alpha=0.85` |
| `LIGHT2D:CLEAR` | `.light2d.clear` | *(parametresiz)* |
| `LIGHT2D:POINT` | `.light2d.point` | `x, y, radius=140, color='#ffd27f', intensity=1.0, flicker=False` |
| `MUSIC:BEEP` | `.music.beep` | `freq=440, duration_ms=100` |
| `MUSIC:PLAY_BGM` | `.music.play.bgm` | `bgm_name` |
| `MUSIC:PLAY_SFX` | `.music.play.sfx` | `sfx_name` |
| `MUSIC:SET_VOLUME` | `.music.set.volume` | `volume` |
| `MUSIC:STOP_BGM` | `.music.stop.bgm` | *(parametresiz)* |
| `PARTICLE:CLEAR` | `.particle.clear` | *(parametresiz)* |
| `PARTICLE:DRAW` | `.particle.draw` | *(parametresiz)* |
| `PARTICLE:EMIT` | `.particle.emit` | `preset, x, y, count=25` |
| `PARTICLE:UPDATE` | `.particle.update` | `dt=0.016` |
| `SPRITE:ANIM` | `.sprite.anim` | `sheet_id, anim_name, frames_str, fps=10, loop=True` |
| `SPRITE:CREATE` | `.sprite.create` | `sprite_id, width, height, color='white'` |
| `SPRITE:DRAW` | `.sprite.draw` | `sprite_id, x, y, scale=1.0, rot=0.0, alpha=1.0, flip_x=False, flip_y=False` |
| `SPRITE:DRAW_WORLD` | `.sprite.draw_world` | `sprite_id, x, y, scale=1.0, rot=0.0, alpha=1.0, flip_x=False, flip_y=False` |
| `SPRITE:LOAD` | `.sprite.load` | `sprite_id, file_path` |
| `SPRITE:SHEET` | `.sprite.sheet` | `sheet_id, file_path, frame_w, frame_h, spacing=0, margin=0` |
| `SURAGL:ADD_LIGHT` | `.suragl.add.light` | `l_id, x, y, z, r=1.0, g=0.7, b=0.3, intensity=3.5, radius=12.0` |
| `SURAGL:INIT` | `.suragl.init` | `width=1280, height=720, title='SuraGL 3D Hybrid Engine'` |
| `SURAGL:RENDER_FRAME` | `.suragl.render.frame` | *(parametresiz)* |
| `SURAGL:RUN_LOOP` | `.suragl.run.loop` | *(parametresiz)* |
| `SURAGL:SET_CAMERA` | `.suragl.set.camera` | `x, y, z, pitch=-5.0, yaw=-90.0` |
| `SURAGL:SET_LUT` | `.suragl.set.lut` | `theme` |
| `SURAGL:SET_POST` | `.suragl.set.post` | `bloom=1, godrays=1, ssao=1, ascii_hybrid=1` |
| `SURAGL:SET_SKYBOX` | `.suragl.set.skybox` | `theme='day'` |
| `TILEMAP:CREATE` | `.tilemap.create` | `tilemap_id, cols=60, rows=40, tile_size=32` |
| `TILEMAP:DRAW` | `.tilemap.draw` | `tilemap_id` |
| `TILEMAP:FROM_ASCII` | `.tilemap.from_ascii` | `tilemap_id, ascii_str, tile_size=32` |
| `TILEMAP:SET_SOLID` | `.tilemap.set_solid` | `tilemap_id, tile_id, is_solid=True` |
| `TILEMAP:SET_TILE` | `.tilemap.set_tile` | `tilemap_id, layer_name, col, row, tile_id` |
| `TIME:SLEEP` | `.time.sleep` | `ms=100` |
| `UI:DRAW_HUD` | `.ui.draw.hud` | *(parametresiz)* |
| `UI:SHOW_DIALOGUE` | `.ui.show.dialogue` | `speaker, message` |
| `UI:TYPEWRITER` | `.ui.typewriter.text` | `x, y, text, fg='white', delay_ms=25` |
| `UI:TYPEWRITER_TEXT` | `.ui.typewriter.text` | `x, y, text, fg='white', delay_ms=25` |

---

## 3. Tam Çalışır Eğitici Örnek Betikler

### Örnek 1: RPG Karakter & Görev Döngüsü
```sura
// 1. Oyuncu Başlangıç Durumu
.gameplay.set.max_hp/100
.gameplay.set.hp/100
.gameplay.add.coin/50
.gameplay.add.item/saglik_iksiri/Kucuk Can Iksiri/potion/3
.quest.start/kurt_avi

$avlanan_kurt = 0
$hedef_kurt = 3
.ui.show.notification/Gorev/3 Adet Kurt Avla/3

:savas_dongusu
IF $avlanan_kurt >= $hedef_kurt GOTO :gorev_bitti

.ui.typewriter.text/Vahsi bir kurt saldirdi!/30/red
.gameplay.take.damage/15
.music.play.sfx/hit_sound/80

// Sağlık Kritik mi?
IF $hp <= 30 GOTO :acil_iksir_ic
GOTO :kurdu_etkisiz_hale_getir

:acil_iksir_ic
.ui.show.notification/Iksir/Can azaldi, iksir kullaniliyor/2
.gameplay.use.item/saglik_iksiri
.gameplay.heal/40

:kurdu_etkisiz_hale_getir
.music.play.sfx/sword_slash/90
$avlanan_kurt = $avlanan_kurt + 1
.gameplay.add.xp/150
.gameplay.add.coin/20
GOTO :savas_dongusu

:gorev_bitti
.quest.complete/kurt_avi
.ui.show.notification/Tebrikler/Kurt Avi Tamamlandi! 500 Altin Kazandin/5
.gameplay.add.coin/500
EXIT
```

---

### Örnek 2: 3D SuraGL Sinematik Sahne Kurulumu
```sura
// SuraGL Grafik Penceresini 1080p Başlat
.suragl.init/1920/1080/SuraGL 2027 Sinematik Dunya
.suragl.set.scene_mode/pbr
.suragl.set.skybox/sunset

// PBR Materyaller
.suragl.material.pbr/altin_tapinak/0.15/0.95/#ffd700
.suragl.material.pbr/zemin_mermer/0.40/0.10/#ecf0f1

// Dinamik Işıklandırma ve Post-FX
.suragl.add.light/gunes_isigi/20/35/10/1.0/0.85/0.6/4.5/50.0
.suragl.set.bloom/0.7/1.4/3.5
.suragl.set.ssao/24/0.6/2.2
.suragl.set.godrays/1.5/0.3
.suragl.ssr.enable/64/60.0
.suragl.volumetric.fog/0.3/0.7/15.0

// 3D Model ve Kamera
.surascript.3d.spawn.model/tapinak/assets/models/temple.obj/0/0/0/1.0
.surascript.3d.camera.pos/0/8/-20
.surascript.3d.camera.look/tapinak

// 60 FPS Render Döngüsü
.suragl.run_loop/60
```

---

### Örnek 3: FPS Recoil ve Balistik Atış Mekaniği
```sura
// Saldırı Tüfeği Tanımla
.weapon.create/m4a1/32/200/0.09/hitscan
.weapon.set.ammo/m4a1/30/150
.weapon.scope/m4a1/1.5

// Balistik ve Sekme Dinamikleri
.fps.recoil.set/m4a1/2.0/0.5/6.0
.fps.spread.set/m4a1/1.0/2.5
.fps.ballistics.drop/m4a1/0.03
.fps.ballistics.penetration/m4a1/25.0
.fps.crosshair.style/cross/cyan/true
.fps.hitbox.multiplier/head/2.5

// Tuş Atamaları
.input.bind.mouse/left/:ates_et
.input.bind.mouse/right/:ads_ac
.input.bind.key/R/:sarjor_degistir

:ates_et
.music.play.sfx/gun_fire_m4/100
.camera.shake/3.0/0.1
RETURN

:ads_ac
.fps.aim.ads/m4a1/2.0/0.18
RETURN

:sarjor_degistir
.weapon.reload/m4a1/2.0
.music.play.sfx/reload_click/80
RETURN
```

---

### Örnek 4: Mobil Dokunmatik Kontroller
```sura
// Mobil Kontrolleri Etkinleştir
.mobile.orientation/landscape
.mobile.controls.enable/true
.mobile.controls.layout/dpad_actions
.mobile.controls.opacity/0.8

// Dokunmatik Butonlara Eylemleri Bağla
.input.bind.key/BUTTON_A/:mobil_zipla
.input.bind.key/BUTTON_B/:mobil_saldir

:mobil_zipla
.mobile.vibrate/40
.physics.push/player/0/-1/60.0
RETURN

:mobil_saldir
.mobile.vibrate/80
.music.play.sfx/slash/85
RETURN
```

---

### Örnek 5: Shadow Memory & Şifreli Kayıt
```sura
// Hile Korumalı (Anti-Cheat) Değişken Tanımla
.data.memory.secure/kullanici_altin/50000/GizliAnahtar2027

// Oyun Durumunu Şifreleyerek Dosyaya Yaz
$kayit_metni = "SEVIYE:45|ALTIN:50000|ZIRH:EFSANEVI"
.data.encrypt.write/saves/slot_pro.sav/$kayit_metni/SupraSecureKey2027
.ui.show.notification/Kaydedildi/Oyun guvenle sifrelendi/3

// İlerlemeyi Güvenle Geri Çöz ve Oku
.data.decrypt.read/saves/slot_pro.sav/okunan_veri/SupraSecureKey2027
.ui.typewriter.text/Karakter bilgileri basariyla dogrulandi./20/green
```

---

### Örnek 6: Legacy ve Modern Karışık Uyumluluk Betiği
```sura
// Kademe 1 & 2: Legacy ve Modern komutlar aynı projede güvenle bir arada çalışır
$baslangic_altin = 120
GAMEPLAY:SET_HP 100
GAMEPLAY:ADD_GOLD $baslangic_altin
.gameplay.add.xp/250

// Harita ve görseller (tırnak içindeki '/' ayracı korunur)
ASSETS:REGISTER_MAP mini_oda, "#####\n#@.$#\n#####"
ASSETS:LOAD_MAP mini_oda
IMAGE:DRAW_BOX 4, 2, 46, 8, "SURASCRIPT LEGACY OK", "bright_cyan"
IMAGE:DRAW_TEXT 6, 5, "Kontroller: W / A / S / D | H: Iksir", "bright_yellow"
ENGINE2D:RENDER
```

---

> [!NOTE]
> **Mimari Güvence:** SuraScript 2027.01 betik motorunun tüm mimari ve derleyici tasarımı **Supra** tarafından geliştirilmiştir.
