// ============================================================================

//  SURA YARIŞ - KEMER SPRİNTİ                     (2D araba oyunu, SuraScript)

// ============================================================================

//  AMAÇ    : Yolun sonundaki mor kemere sarı rakipten ÖNCE ulaş.

//  KONTROL : W gaz | S fren-geri | A D direksiyon | N nitro

//

//  DOSYA DÜZENİ:

//    araba_oyunu.ss

//    assets/sprites/map.png        -> pist (192x192, 3 kat büyütülür = 576x576)

//    assets/sprites/car.png        -> SENİN araban (mavi)

//    assets/sprites/car_rakip.png  -> RAKİP araba (sarı)

//    assets/sprites/bos.png        -> 4x4 şeffaf PNG (görünmez duvar/bitiş sensörü)

//

//  ÇALIŞTIR: python surascript/main.py araba_oyunu.ss

//

//  KOORDİNATLAR: piksel; sol-üst köşe (0,0); y aşağı doğru artar.

//  Duvarlar ve bitiş şeridi, map.png'deki sarı kenar çizgileri ve mor kemerin

//  kirişi ölçülerek (3 kat ölçekte) yerleştirildi.

// ============================================================================



.bugengine.autoheal/true



// ------------------------------ AYARLAR -------------------------------------

// Ekranda "yukarı" yönü. Motorunda y yukarı doğru artıyorsa bu ikisini takas et.

$yukari = -1

$asagi = 1



// Güçler: motorunun fizik ölçeğine göre ayarla.

// $rakip_gucu büyüdükçe rakip hızlanır (zorluk ayarı).

$gaz_gucu = 3

$fren_gucu = 2

$direksiyon_gucu = 3

$nitro_gucu = 14

$rakip_gucu = 2

$sekme_gucu = 10

$carpma_gucu = 8



// ------------------------- 1. KURULUM (bir kez) -----------------------------

.app.window.title/SURA YARIŞ - Kemer Sprinti

.surascriptengine.init.screen/576/576

.physics.set.gravity/0/0/0



// Görselleri motora tanıt

.assets.register.sprite/harita/assets/sprites/map.png

.assets.register.sprite/araba/assets/sprites/car.png

.assets.register.sprite/rakip/assets/sprites/car_rakip.png

.assets.register.sprite/duvar_sol/assets/sprites/bos.png

.assets.register.sprite/duvar_sag/assets/sprites/bos.png

.assets.register.sprite/duvar_alt/assets/sprites/bos.png

.assets.register.sprite/bitis/assets/sprites/bos.png



// Pist: map.png 192x192 -> 3 kat = 576x576

.image.add.assets/harita/0/0/0

.image.set.scale/harita/3



// Görünmez sensörler

// Sol duvar  : x 25-105  (iç kenar = sol sarı çizgi)

// Sağ duvar  : x 468-548 (iç kenar = sağ sarı çizgi)

// Alt duvar  : ekranın altı

// Bitiş şeridi: kemerin kirişi hizasında (y 100-140), yolun tüm genişliği

.image.add.assets/duvar_sol/25/140/0

.physics.hitbox.box/duvar_sol/80/436

.image.add.assets/duvar_sag/468/140/0

.physics.hitbox.box/duvar_sag/80/436

.image.add.assets/duvar_alt/0/560/0

.physics.hitbox.box/duvar_alt/576/40

.image.add.assets/bitis/105/100/0

.physics.hitbox.box/bitis/363/40



// Arabalar: sprite 96x96, gövde 96x48

// araba = sen (mavi, sol şerit) | rakip = sarı araba (sağ şerit)

.image.add.assets/araba/170/470/0

.image.add.assets/rakip/310/470/0

.physics.hitbox.box/araba/96/48

.physics.hitbox.box/rakip/96/48



// Çarpışmalar

.physics.enable.collision/araba/duvar_sol

.physics.enable.collision/araba/duvar_sag

.physics.enable.collision/araba/duvar_alt

.physics.enable.collision/rakip/duvar_sol

.physics.enable.collision/rakip/duvar_sag

.physics.enable.collision/araba/rakip

.physics.enable.collision/araba/bitis

.physics.enable.collision/rakip/bitis



// Çarpışma olayları -> aşağıdaki etiketlere atlar

.physics.on.hit/araba/duvar_sol/sol_duvar

.physics.on.hit/araba/duvar_sag/sag_duvar

.physics.on.hit/araba/duvar_alt/alt_duvar

.physics.on.hit/araba/rakip/arac_carpisma

.physics.on.hit/araba/bitis/oyuncu_kazandi

.physics.on.hit/rakip/bitis/rakip_kazandi



GOTO geri_sayim



// --------------------- 2. YARIŞ BAŞLANGICI (her yarış) ----------------------

// "Tekrar oyna" buraya döner: arabaları başlangıç çizgisine koyar.

LABEL baslat

.image.add.assets/araba/170/470/0

.image.add.assets/rakip/310/470/0



LABEL geri_sayim

.surascript.data.flag.set/yaris_bitti/false

.ui.show.notification/Hazır ol

SLEEP 1000

.ui.show.notification/3

SLEEP 1000

.ui.show.notification/2

SLEEP 1000

.ui.show.notification/1

SLEEP 1000

.ui.show.notification/BAŞLA!



// Kontroller geri sayımdan sonra açılır (erken kalkış yok)

.input.clear.keys

.input.bind.key/[w]/[.physics.push/araba/0/$yukari/$gaz_gucu]

.input.bind.key/[s]/[.physics.push/araba/0/$asagi/$fren_gucu]

.input.bind.key/[a]/[.physics.push/araba/-1/0/$direksiyon_gucu]

.input.bind.key/[d]/[.physics.push/araba/1/0/$direksiyon_gucu]

.input.bind.key/[n]/[.physics.push/araba/0/$yukari/$nitro_gucu]



// ------------------------- 3. OYUN DÖNGÜSÜ ----------------------------------

LABEL oyun_dongusu

.surascriptengine.clear.screen

// Rakip her karede gaza basar

.physics.push/rakip/0/$yukari/$rakip_gucu

.image.draw.text/12/10/SURA YARIŞ - Kemere önce ulaşan kazanır/white

.image.draw.text/12/34/W gaz   S fren   A D direksiyon   N nitro/yellow

.surascriptengine.render

SLEEP 16

GOTO oyun_dongusu



// ------------------------- 4. OLAYLAR ---------------------------------------

// Yarış bittiyse (yaris_bitti = true) olaylar yok sayılır.



// Sol duvara sürtünce sağa it

LABEL sol_duvar

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.physics.push/araba/1/0/$sekme_gucu

.ui.shake.screen/3/0.15

GOTO oyun_dongusu



// Sağ duvara sürtünce sola it

LABEL sag_duvar

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.physics.push/araba/-1/0/$sekme_gucu

.ui.shake.screen/3/0.15

GOTO oyun_dongusu



// Ekranın altından çıkmaya çalışırsan yukarı it

LABEL alt_duvar

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.physics.push/araba/0/$yukari/$sekme_gucu

.ui.shake.screen/3/0.15

GOTO oyun_dongusu



// Rakiple çarpışınca geri tepersin

LABEL arac_carpisma

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.physics.push/araba/0/$asagi/$carpma_gucu

.ui.shake.screen/4/0.2

GOTO oyun_dongusu



// Kemere ilk sen ulaştın

LABEL oyuncu_kazandi

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.surascript.data.flag.set/yaris_bitti/true

.input.clear.keys

.ui.shake.screen/5/0.4

.ui.show.dialogue/YARIŞ/KAZANDIN! Kemere ilk sen ulaştın.

.ui.dialogue.choice/Tekrar oyna/baslat

.ui.dialogue.choice/Çıkış/cikis

GOTO son_bekle



// Rakip kemere önce ulaştı

LABEL rakip_kazandi

.surascript.data.flag.check/yaris_bitti/true/son_bekle

.surascript.data.flag.set/yaris_bitti/true

.input.clear.keys

.ui.shake.screen/3/0.3

.ui.show.dialogue/YARIŞ/Kaybettin! Sarı rakip kemere önce ulaştı.

.ui.dialogue.choice/Tekrar oyna/baslat

.ui.dialogue.choice/Çıkış/cikis

GOTO son_bekle



// ------------------------- 5. YARIŞ SONU ------------------------------------

// Diyalog seçimini beklerken ekranı canlı tutar.

LABEL son_bekle

.surascriptengine.render

SLEEP 16

GOTO son_bekle



LABEL cikis

EXIT











// SuraScript Otomatik Davranış Ağacı Bağlantısı (2026-11-22 22:10:30)
.behavior.tree.bind/rakip/RacerAggressiveAI



// ==============================================================================
// SuraScript 3D World Builder Çıktısı: Karacabey, Bursa
// Biyom: meadow | Gökyüzü: day | Obje Sayısı: 122
// ==============================================================================

.suragl.init/1280/720/"Karacabey, Bursa"
.suragl.set.scene_mode/infinite_world
.suragl.set.skybox/day
.suragl.set.lut/natural
.suragl.set.fog/0.45,0.58,0.72/0.015
.suragl.set.camera/0.00/10.94/8.00/-12.0/-90.0

// 1. Sınırsız Chunk & Biyom Dünyası
.chunk.create/karacabey__bursa/meadow/0/64
.chunk.set.biome/karacabey__bursa/meadow
.chunk.set.water_level/karacabey__bursa/-0.50
.chunk.generate.features/karacabey__bursa/true/true/true

// 3. Sahne Işıkları, Nesneler, NPC & Düşmanlar
.suragl.add.light/sun_main/15.0/30.0/12.0/1.0/0.96/0.88/4.5/80.0
.model.spawn/house_1/house/-16.00/2.28/-8.00
.model.scale/house_1/1.50
.model.spawn/house_2/house/4.00/7.01/4.00
.model.scale/house_2/1.50
.model.spawn/house_3/house/-30.00/4.15/18.00
.model.scale/house_3/1.50
.model.spawn/house_4/house/-28.00/0.81/2.00
.model.scale/house_4/1.50
.model.spawn/house_5/house/-10.00/2.89/-16.00
.model.scale/house_5/1.50
.model.spawn/house_6/house/30.00/4.87/24.00
.model.scale/house_6/1.50
.model.spawn/house_7/house/14.00/4.90/22.00
.model.scale/house_7/1.50
.model.spawn/house_8/house/2.00/7.20/4.00
.model.scale/house_8/1.50
.model.spawn/house_9/house/12.00/5.41/18.00
.model.scale/house_9/1.50
.model.spawn/house_10/house/2.00/6.85/-28.00
.model.scale/house_10/1.50
.model.spawn/house_11/house/28.00/7.74/-38.00
.model.scale/house_11/1.50
.model.spawn/house_12/house/-8.00/7.46/16.00
.model.scale/house_12/1.50
.model.spawn/house_13/house/4.00/7.01/4.00
.model.scale/house_13/1.50
.model.spawn/tower_14/tower/2.00/7.45/-4.00
.model.scale/tower_14/2.00
.model.spawn/house_15/house/10.00/7.50/-12.00
.model.scale/house_15/1.50
.model.spawn/house_16/house/22.00/5.05/-10.00
.model.scale/house_16/1.50
.model.spawn/house_17/house/28.00/4.12/12.00
.model.scale/house_17/1.50
.model.spawn/tree_oak_18/tree_oak/27.00/4.05/10.73
.model.spawn/house_19/house/16.00/6.03/-8.00
.model.scale/house_19/1.50
.model.spawn/house_20/house/-2.00/7.57/2.00
.model.scale/house_20/1.50
.model.spawn/house_21/house/-6.00/7.41/0.00
.model.scale/house_21/1.50
.model.spawn/house_22/house/10.00/5.98/12.00
.model.scale/house_22/1.50
.model.spawn/house_23/house/-4.00/6.89/-8.00
.model.scale/house_23/1.50
.model.spawn/house_24/house/0.00/7.42/2.00
.model.scale/house_24/1.50
.model.spawn/house_25/house/0.00/7.39/4.00
.model.scale/house_25/1.50
.model.spawn/house_26/house/-2.00/7.58/4.00
.model.scale/house_26/1.50
.model.spawn/house_27/house/-4.00/7.82/6.00
.model.scale/house_27/1.50
.model.spawn/tower_28/tower/0.00/7.38/6.00
.model.scale/tower_28/2.00
.model.spawn/house_29/house/-2.00/7.60/8.00
.model.scale/house_29/1.50
.model.spawn/house_30/house/-6.00/6.46/-8.00
.model.scale/house_30/1.50
.model.spawn/house_31/house/-4.00/5.89/-12.00
.model.scale/house_31/1.50
.model.spawn/house_32/house/-6.00/4.71/-14.00
.model.scale/house_32/1.50
.model.spawn/house_33/house/-4.00/1.92/-34.00
.model.scale/house_33/1.50
.model.spawn/house_34/house/-2.00/5.73/-16.00
.model.scale/house_34/1.50
.model.spawn/house_35/house/-2.00/5.41/-18.00
.model.scale/house_35/1.50
.model.spawn/house_36/house/0.00/6.17/-20.00
.model.scale/house_36/1.50
.model.spawn/house_37/house/0.00/5.97/-22.00
.model.scale/house_37/1.50
.model.spawn/house_38/house/2.00/7.04/-24.00
.model.scale/house_38/1.50
.model.spawn/house_39/house/0.00/6.56/-16.00
.model.scale/house_39/1.50
.model.spawn/house_40/house/0.00/6.37/-18.00
.model.scale/house_40/1.50
.model.spawn/house_41/house/2.00/7.46/-10.00
.model.scale/house_41/1.50
.model.spawn/house_42/house/2.00/7.48/-6.00
.model.scale/house_42/1.50
.model.spawn/house_43/house/14.00/5.49/8.00
.model.scale/house_43/1.50
.model.spawn/house_44/house/14.00/5.39/10.00
.model.scale/house_44/1.50
.model.spawn/house_45/house/12.00/5.63/12.00
.model.scale/house_45/1.50
.model.spawn/house_46/house/20.00/4.50/30.00
.model.scale/house_46/1.50
.model.spawn/house_47/house/-36.00/2.09/26.00
.model.scale/house_47/1.50
.model.spawn/house_48/house/-28.00/4.50/16.00
.model.scale/house_48/1.50
.model.spawn/house_49/house/-32.00/3.19/16.00
.model.scale/house_49/1.50
.model.spawn/tower_50/tower/-26.00/5.08/18.00
.model.scale/tower_50/2.00
.model.spawn/house_51/house/38.00/5.62/36.00
.model.scale/house_51/1.50
.model.spawn/house_52/house/40.00/5.73/38.00
.model.scale/house_52/1.50
.model.spawn/house_53/house/32.00/5.17/28.00
.model.scale/house_53/1.50
.model.spawn/house_54/house/28.00/4.39/18.00
.model.scale/house_54/1.50
.model.spawn/house_55/house/10.00/6.60/-2.00
.model.scale/house_55/1.50
.model.spawn/house_56/house/8.00/7.19/-6.00
.model.scale/house_56/1.50
.model.spawn/house_57/house/-2.00/6.41/-12.00
.model.scale/house_57/1.50
.model.spawn/house_58/house/-14.00/4.28/4.00
.model.scale/house_58/1.50
.model.spawn/house_59/house/6.00/8.96/-22.00
.model.scale/house_59/1.50
.model.spawn/house_60/house/2.00/7.45/-4.00
.model.scale/house_60/1.50
.model.spawn/house_61/house/4.00/7.54/-6.00
.model.scale/house_61/1.50
.model.spawn/tower_62/tower/6.00/7.46/-6.00
.model.scale/tower_62/2.00
.model.spawn/house_63/house/8.00/7.02/-4.00
.model.scale/house_63/1.50
.model.spawn/house_64/house/16.00/5.32/6.00
.model.scale/house_64/1.50
.model.spawn/house_65/house/12.00/5.41/18.00
.model.scale/house_65/1.50
.model.spawn/house_66/house/8.00/8.56/-18.00
.model.scale/house_66/1.50
.model.spawn/house_67/house/24.00/4.77/32.00
.model.scale/house_67/1.50
.model.spawn/house_68/house/26.00/4.89/32.00
.model.scale/house_68/1.50
.model.spawn/house_69/house/28.00/5.01/34.00
.model.scale/house_69/1.50
.model.spawn/house_70/house/-4.00/7.69/18.00
.model.scale/house_70/1.50
.model.spawn/house_71/house/36.00/5.08/-40.00
.model.scale/house_71/1.50
.model.spawn/house_72/house/24.00/8.52/-40.00
.model.scale/house_72/1.50
.model.spawn/house_73/house/38.00/4.36/-40.00
.model.scale/house_73/1.50
.model.spawn/house_74/house/14.00/9.44/-40.00
.model.scale/house_74/1.50
.model.spawn/house_75/house/38.00/4.36/-40.00
.model.scale/house_75/1.50
.model.spawn/house_76/house/2.00/6.37/-40.00
.model.scale/house_76/1.50
.model.spawn/house_77/house/12.00/9.39/-40.00
.model.scale/house_77/1.50
.model.spawn/house_78/house/30.00/7.23/-40.00
.model.scale/house_78/1.50
.model.spawn/house_79/house/26.00/8.25/-40.00
.model.scale/house_79/1.50
.model.spawn/house_80/house/32.00/6.51/-40.00
.model.scale/house_80/1.50
.model.spawn/house_81/house/4.00/7.98/-40.00
.model.scale/house_81/1.50
.model.spawn/house_82/house/36.00/5.08/-40.00
.model.scale/house_82/1.50
.model.spawn/house_83/house/10.00/9.35/-40.00
.model.scale/house_83/1.50
.model.spawn/house_84/house/0.00/4.81/-38.00
.model.scale/house_84/1.50
.model.spawn/house_85/house/18.00/9.33/-40.00
.model.scale/house_85/1.50
.model.spawn/house_86/house/38.00/4.27/-38.00
.model.scale/house_86/1.50
.model.spawn/house_87/house/30.00/7.12/-38.00
.model.scale/house_87/1.50
.model.spawn/house_88/house/20.00/9.06/-40.00
.model.scale/house_88/1.50
.model.spawn/house_89/house/8.00/9.31/-38.00
.model.scale/house_89/1.50
.model.spawn/house_90/house/34.00/5.70/-38.00
.model.scale/house_90/1.50
.model.spawn/house_91/house/2.00/6.37/-40.00
.model.scale/house_91/1.50
.model.spawn/house_92/house/34.00/5.70/-38.00
.model.scale/house_92/1.50
.model.spawn/house_93/house/16.00/9.40/-38.00
.model.scale/house_93/1.50
.model.spawn/house_94/house/32.00/6.41/-38.00
.model.scale/house_94/1.50
.model.spawn/house_95/house/26.00/8.14/-38.00
.model.scale/house_95/1.50
.model.spawn/house_96/house/32.00/6.41/-38.00
.model.scale/house_96/1.50
.model.spawn/house_97/house/18.00/9.26/-38.00
.model.scale/house_97/1.50
.model.spawn/house_98/house/12.00/9.37/-38.00
.model.scale/house_98/1.50
.model.spawn/house_99/house/34.00/5.70/-38.00
.model.scale/house_99/1.50
.model.spawn/house_100/house/2.00/6.41/-38.00
.model.scale/house_100/1.50
.model.spawn/house_101/house/8.00/9.31/-38.00
.model.scale/house_101/1.50
.model.spawn/house_102/house/38.00/4.27/-38.00
.model.scale/house_102/1.50
.model.spawn/house_103/house/32.00/6.41/-38.00
.model.scale/house_103/1.50
.model.spawn/house_104/house/32.00/6.41/-38.00
.model.scale/house_104/1.50
.model.spawn/house_105/house/30.00/7.12/-38.00
.model.scale/house_105/1.50
.model.spawn/house_106/house/22.00/8.70/-38.00
.model.scale/house_106/1.50
.model.spawn/house_107/house/24.00/8.42/-38.00
.model.scale/house_107/1.50
.model.spawn/house_108/house/40.00/3.91/-38.00
.model.scale/house_108/1.50
.model.spawn/house_109/house/34.00/5.70/-38.00
.model.scale/house_109/1.50
.model.spawn/house_110/house/-4.00/1.60/-38.00
.model.scale/house_110/1.50
.model.spawn/house_111/house/-2.00/3.20/-38.00
.model.scale/house_111/1.50
.model.spawn/house_112/house/26.00/8.14/-38.00
.model.scale/house_112/1.50
.model.spawn/house_113/house/14.00/9.39/-38.00
.model.scale/house_113/1.50
.model.spawn/house_114/house/16.00/9.40/-38.00
.model.scale/house_114/1.50
.model.spawn/house_115/house/30.00/7.12/-38.00
.model.scale/house_115/1.50
.model.spawn/house_116/house/32.00/6.41/-38.00
.model.scale/house_116/1.50
.model.spawn/house_117/house/36.00/4.98/-38.00
.model.scale/house_117/1.50
.model.spawn/house_118/house/12.00/9.37/-38.00
.model.scale/house_118/1.50
.model.spawn/house_119/house/34.00/5.70/-38.00
.model.scale/house_119/1.50
.model.spawn/house_120/house/4.00/8.01/-38.00
.model.scale/house_120/1.50
.model.spawn/house_121/house/24.00/8.42/-38.00
.model.scale/house_121/1.50
.surascriptengine.spawn.moveable.player3d/0.00/9.24/0.00

.gameplay.log/"3D Dünya hazır: Karacabey, Bursa (meadow / day)"
.suragl.run.loop










