# Sura Script Komut Referansı — `.kategori.eylem`

**Motor:** SuraScript 2027.01 (Genesis Edition)  
**Biçim:** `.kategori.eylem/arg1/arg2/...` (modern) veya `KATEGORI:EYLEM arg1, arg2` (legacy)  
**Toplam komut:** ~300 (31+ motor alanı)

Bu dosya, bir AI'nin Sura Script araçlarını ezberlemesi ve akıcı kod yazabilmesi için tasarlanmıştır. Her komut altında **açıklama**, **kullanım biçimi** ve **örnek** bulunmaktadır.

---

## 1. Veri ve Bellek (`.data.*`, Kademe 1)

Veri katmanı en üst katta yer alır. Oyun durumu, eşya, para, bayrak ve güvenli bellek işlemleri burada yapılır.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.data.coin` | Oyuncu parası (güvenli bellek) | `.data.coin/50` |
| `.data.item` | Envanter eşyası | `.data.item/kılıç` |
| `.data.player` | Oyuncu temel istatistikleri (hp, level) | `.data.player/hp,100` |
| `.data.quest` | Görev durumu | `.data.quest/görev_1,başladı` |
| `.data.xp` | Deneyim puanı | `.data.xp/100` |
| `.data.flag` | Kontrol noktası / olay tetikleyici | `.data.flag/kapı_açık` |
| `.data.flag.check` | Bayrak durumunu sorgula | `.data.flag.check/kapı_açık` |
| `.data.flag.set` | Bayrağı ayarla | `.data.flag.set/kapı_açık` |
| `.data.memory.secure` | Güvenli bellek işlemi | `.data.memory.secure/anahtar,değer` |
| `.data.encrypt.write` | Şifreli veri yaz | `.data.encrypt.write/dosya,içerik` |
| `.data.decrypt.read` | Şifreli veriyi oku | `.data.decrypt.read/dosya` |
| `.data.json.parse` | JSON dizisini çözümle | `.data.json.parse/$json_dizesi` |
| `.data.array.create` | Dizi oluştur | `.data.array.create/$liste` |
| `.data.array.push` | Dizine eleman ekle | `.data.array.push/$liste,eleman` |
| `.data.array.remove` | Diziden eleman çıkar | `.data.array.remove/$liste,0` |
| `.data.save_physics_state` | Fizik durumunu kaydet | `.data.save_physics_state/yonetim` |
| `.data.clear_physics_state` | Fizik durumunu temizle | `.data.clear_physics_state` |

**Kalıtım adları (alias):** `.surascript.data.*`, `.gameplaydata.*` aynı işlevi görür.

---

## 2. Oyun Mekaniği (`.gameplay.*`, Kademe 2)

Karakter canı, para, envanter, görev, XP, büf ve zaman işlemleri.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.gameplay.set.hp` | Canı ayarla | `.gameplay.set.hp/100` |
| `.gameplay.set.max.hp` / `.gameplay.set.max_hp` | Maks canı ayarla | `.gameplay.set.max.hp/200` |
| `.gameplay.heal` | Canı iyileştir | `.gameplay.heal/25` |
| `.gameplay.take.damage` | Hasar al | `.gameplay.take.damage/15` |
| `.gameplay.add.coin` | Para ekle | `.gameplay.add.coin/50` |
| `.gameplay.add.item` | Eşya ekle | `.gameplay.add.item/potion` |
| `.gameplay.add.xp` | XP ekle | `.gameplay.add.xp/100` |
| `.gameplay.add.buff` | Büf ekle | `.gameplay.add.buff/güç,60` |
| `.gameplay.remove.item` | Eşya çıkar | `.gameplay.remove.item/potion` |
| `.gameplay.remove.buff` | Büf çıkar | `.gameplay.remove.buff/güç` |
| `.gameplay.start.quest` / `.gameplay.complete.quest` | Görev başlat/tamamla | `.gameplay.start.quest/maze_01` |
| `.gameplay.set.flag` | Bayrak ayarla | `.gameplay.set.flag/kapı_açık` |
| `.gameplay.set.time` | Oyun zamanını ayarla | `.gameplay.set.time/12` |
| `.gameplay.log` | Mesaj günlüğüne yaz | `.gameplay.log/Düşman görüldü` |
| `.gameplay.save` / `.gameplay.load.save` | Kaydı kaydet/yükle | `.gameplay.save/slot1` |
| `.gameplay.teleport` | Teleport et | `.gameplay.teleport/oda_02` |
| `.gameplay.use.item` | Eşya kullan | `.gameplay.use.item/potion` |

---

## 3. Dünya ve Harita (`.world.*`, `.chunk.*`, Kademe 4)

Dünya yükleme, parça (chunk) oluşturma, ızgara ve biome işlemleri.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.load.2d` | 2D dünyayı yükle | `.world.load.2d/maze_01` |
| `.world.load.3d` | 3D dünyayı yükle | `.world.load.3d/dungeon` |
| `.world.procgen.island` | Prosedürel adalar oluştur | `.world.procgen.island` |
| `.chunk.create` | Parça oluştur | `.chunk.create/0,0` |
| `.chunk.generate.features` | Özellikler üret | `.chunk.generate.features/0,0` |
| `.chunk.info` | Parça bilgisi | `.chunk.info/0,0` |
| `.chunk.optimize.fps` | FPS optimizasyonu | `.chunk.optimize.fps/60` |
| `.chunk.set.biome` | Biyom ayarla | `.chunk.set.biome/0,0,orlando` |
| `.chunk.set.render_distance` | Görüş mesafesi | `.chunk.set.render_distance/16` |
| `.chunk.set.water_level` | Su seviyesi | `.chunk.set.water_level/10` |

---

## 4. Varlıklar ve Sprite (`.assets.*`, `.image.*`, `.sprite.*`, Kademe 3)

Sprite, harita, animasyon ve görsel varlık yönetimi.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.assets.load.map` | Harita yükle | `.assets.load.map/dungeon.tmx` |
| `.assets.load.sprite` | Sprite yükle | `.assets.load.sprite/kahraman.png` |
| `.assets.register.sprite` | Sprite kaydet | `.assets.register.sprite/kahraman,karakter.png` |
| `.assets.register.animation` | Animasyon kaydet | `.assets.register.animation/koşu,kahraman` |
| `.assets.register.map` | Harita kaydet | `.assets.register.map/maze_01,dungeon.tmx` |
| `.assets.create.map` | Harita oluştur | `.assets.create.map/yeni_harita` |
| `.sprite.create` | Sprite oluştur | `.sprite.create/kahraman,10,20` |
| `.sprite.load` | Sprite yükle | `.sprite.load/kahraman,karakter.png` |
| `.sprite.draw` | Sprite çiz | `.sprite.draw/kahraman` |
| `.sprite.draw_world` | Dünya koordinatında çiz | `.sprite.draw_world/kahraman,100,200` |
| `.sprite.anim` | Animasyon oynat | `.sprite.anim/kahraman,koşu` |
| `.sprite.sheet` | Sprite sheet | `.sprite.sheet/kahraman,8,8` |
| `.sprite.tint` | Renk tonu | `.sprite.tint/kahraman,kırmızı` |
| `.sprite.anchor` | Ön nokta | `.sprite.anchor/kahraman,merkez` |
| `.image.draw.text` | Metin çiz | `.image.draw.text/10,10,Merhaba` |
| `.image.draw.box` | Kutu çiz | `.image.draw.box/10,10,50,50` |
| `.image.draw.bar` | Çubuk çiz (can barı vb.) | `.image.draw.bar/10,10,100,20,$hp` |
| `.image.play.anim` | Görsel animasyon | `.image.play.anim/kahraman` |
| `.image.set.opacity` | Opaklık | `.image.set.opacity/kahraman,50` |
| `.image.set.scale` | Ölçek | `.image.set.scale/kahraman,2` |
| `.image.add.assets` | Varlık ekle | `.image.add.assets/kahraman` |

---

## 5. Ses ve Müzik (`.audio.*`, `.music.*`, Kademe 5)

Ses efektleri, arka plan müziği, 3D ses ve ortam sesleri.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.audio.play.sfx` | Ses efekti oynat | `.audio.play.sfx/zil` |
| `.audio.play.bgm` | Arka plan müziği | `.audio.play.bgm/ana_tezahürat` |
| `.audio.play.3dsfx` | Uzaysal 3D ses | `.audio.play.3dsfx/ayak_basısı,x,y,z` |
| `.audio.play.birds` | Kuş sesleri (ortam) | `.audio.play.birds/döngü` |
| `.audio.set.volume` | Ses seviyesi | `.audio.set.volume/0.7` |
| `.audio.stop.bgm` | BGM durdur | `.audio.stop.bgm` |
| `.audio.fade.bgm` | BGM söndür | `.audio.fade.bgm/2` |
| `.music.play.sfx` / `.music.play.bgm` | Müzik alias'ları | `.music.play.sfx/zil` |
| `.music.set.volume` / `.music.stop.bgm` | Müzik ses/durdur | `.music.set.volume/0.5` |
| `.music.ambient.birds` / `.music.play.birds` | Kuş ortamı | `.music.ambient.birds` |
| `.music.beep` | Bip sesi | `.music.beep` |

---

## 6. Girdi ve Mobil (`.input.*`, `.mobile.*`, Kademe 6)

Klavye, fare, dokunmatik, oyun kolu ve mobil dokunmatik kontroller.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.input.bind.key` | Klavye tuşunu bağla | `.input.bind.key/w,ileri` |
| `.input.bind.mouse` | Fare tuşunu bağla | `.input.bind.mouse/sol,tıkla` |
| `.input.bind.gamepad` | Oyun kolu bağla | `.input.bind.gamepad/A,atla` |
| `.input.clear.keys` | Tuşları temizle | `.input.clear.keys` |
| `.input.prompt` | Kullanıcı istemi | `.input.prompt/İsminiz:` |
| `.input.question` | Soru sor | `.input.question/Devam etmek istiyor musunuz?` |
| `.input.answer` | Cevap al | `.input.answer/$cevap` |
| `.inputdata.answers` | Cevap verisi | `.inputdata.answers/$cevap` |
| `.inputdata.bindkeys` | Tuş bağlama verisi | `.inputdata.bindkeys` |
| `.inputdata.questions` | Soru verisi | `.inputdata.questions` |
| `.mobile.controls.enable` | Mobil kontrolleri etkinleştir | `.mobile.controls.enable` |
| `.mobile.controls.layout` | Düzen seç | `.mobile.controls.layout/dijoint` |
| `.mobile.controls.opacity` | Şeffaflık | `.mobile.controls.opacity/70` |
| `.mobile.touch.enable` | Dokunmatik etkinleştir | `.mobile.touch.enable` |
| `.mobile.touch.simulate` | Dokunmatik simülasyon | `.mobile.touch.simulate/x,y` |
| `.mobile.haptic` | Titreşim | `.mobile.haptic/hafif` |
| `.mobile.orientation` | Ekran yönü | `.mobile.orientation/dikey` |

---

## 7. Fizik ve Çarpışma (`.physics.*`, Kademe 7)

Ağırlık, çarpışma, rigidbody, ispatlama.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.physics.set.gravity` | Ağırlık | `.physics.set.gravity/9.8` |
| `.physics.set.mass` | Kütle | `.physics.set.mass/nesne,10` |
| `.physics.set.jump.force` | Zıplama gücü | `.physics.set.jump.force/15` |
| `.physics.enable.collision` | Çarpışmayı etkinleştir | `.physics.enable.collision/nesne` |
| `.physics.hitbox.box` / `.physics.hitbox.circle` | Hitbox tanımlama | `.physics.hitbox.box/nesne,0,0,50,50` |
| `.physics.on.hit` | Çarpışma olayı | `.physics.on.hit/nesne,olay` |
| `.physics.push` | İtme kuvveti | `.physics.push/nesne,x,y` |
| `.physics.ragdoll` | Ragdoll | `.physics.ragdoll/nesne` |
| `.physics.clear_state` | Durumu temizle | `.physics.clear_state` |
| `.physics.save_state` | Durumu kaydet | `.physics.save_state` |
| `.physics.world` | Fizik dünyası | `.physics.world/ayarla` |
| `.engine2d.physics.body.add` | Fizik gövdesi ekle | `.engine2d.physics.body.add/nesne` |
| `.engine2d.physics.circle.add` | Daire fizik | `.engine2d.physics.circle.add/nesne,25` |
| `.engine2d.physics.gravity` | 2D ağırlık | `.engine2d.physics.gravity/9.8` |
| `.engine2d.physics.impulse` | İmpuls | `.engine2d.physics.impulse/nesne,x,y` |
| `.engine2d.physics.raycast` | Işın oluşturma | `.engine2d.physics.raycast/x1,y1,x2,y2` |
| `.engine2d.physics.debug` | Fizik hata ayıklama | `.engine2d.physics.debug` |

---

## 8. Yapay Zeka ve NPC (`.ai.*`, `.npc.*`, Kademe 8)

NPC davranışı, perception, faction, personality, SART behavior tree.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.spawn` | NPC oluştur | `.ai.npc.spawn/goblin,10,20` |
| `.ai.npc.say` | NPC konuştu | `.ai.npc.spawn/goblin,Merhaba` |
| `.ai.npc.ask` | NPC'ye sor | `.ai.npc.ask/goblin,neredesin?` |
| `.ai.npc.personality` / `.ai.npc.set_personality` | Kişlik | `.ai.npc.set_personality/goblin,agresif` |
| `.ai.npc.reset` | NPC'yi sıfırla | `.ai.npc.reset/goblin` |
| `.ai.enemy.spawn` | Düşman oluştur | `.ai.enemy.spawn/orc,30,40` |
| `.ai.enemy.decide` | Düşman karar ver | `.ai.enemy.decide/orc` |
| `.ai.enemy.set_behavior` | Davranış ata | `.ai.enemy.set_behavior/orc,patrol` |
| `.ai.enemy.behavior` | Davranış sorgula | `.ai.enemy.behavior/orc` |
| `.ai.move_to` | Hareket ettir | `.ai.move_to/nesne,x,y` |
| `.ai.set.navmesh` | Navmesh ayarla | `.ai.set.navmesh/harita_01` |
| `.ai.status` | AI durumu | `.ai.status/nesne` |
| `.ai.ask` | AI'ye sor | `.ai.ask/nasıl gidilir?` |
| `.ai.chat` / `.ai.chat.interactive` | AI sohbeti | `.ai.chat/merhaba` |
| `.ai.cache.clear` | Önbelleği temizle | `.ai.cache.clear` |
| `.npc.create` | NPC oluştur | `.npc.create/kurt,50,60` |
| `.npc.move.to` | NPC hareket et | `.npc.move.to/kurt,100,200` |
| `.npc.patrol.add_waypoint` | Görev noktası ekle | `.npc.patrol.add_waypoint/kurt,10,20` |
| `.npc.perception.set` | Algılama ayarla | `.npc.perception.set/kurt,100` |
| `.npc.personality.set` | Kişlik ata | `.npc.personality.set/kurt,çetin` |
| `.npc.blackboard.get` / `.npc.blackboard.set` | Siyah tahta | `.npc.blackboard.set/kurt,hedef,oyuncu` |
| `.npc.behavior.assign` | Davranış ata | `.npc.behavior.assign/kurt, aggressive` |
| `.npc.group.create` / `.npc.group.add_member` | Grup | `.npc.group.create/goblin_ordu` |
| `.npc.group.broadcast_threat` | Tehdit yayınla | `.npc.group.broadcast_threat/goblin_ordu,oyuncu` |
| `.npc.appearance.randomize` / `.set_hair` / `.set_outfit` | Görünüm | `.npc.appearance.randomize/kurt` |
| `.npc.appearance.export_vroid` | Vroid dışa aktar | `.npc.appearance.export_vroid/kurt` |
| `.npc.studio.open` | NPC stüdyosu | `.npc.studio.open` |
| `.behavior.tree.run` / `.behavior.tree.tick` | Behavior tree | `.behavior.tree.run/düşman_ai` |
| `.behavior.tree.bind` | Bağla | `.behavior.tree.bind/npc,agaci` |
| `.behavior.tree.set_blackboard` / `.get_blackboard` | Siyah tahta | `.behavior.tree.set_blackboard/agac,anahtar,değer` |
| `.behavior.tree.status` / `.tick_all` | Durum | `.behavior.tree.status/agac` |
| `.sart.bind` / `.sart.compile` / `.sart.load` | SART | `.sart.compile/davranis_agaci` |
| `.sart.emit_event` | Olay yay | `.sart.emit_event/düşman_görüldü` |

---

## 9. Kullanıcı Arayüzü (`.ui.*`, Kademe 9)

Pencere, düğme, metin, panel, HUD, envanter, bildirim.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ui.show_panel` | Paneli göster | `.ui.show_panel/hud` |
| `.ui.set_text` | Metin ayarla | `.ui.set_text/can_label,$hp` |
| `.ui.show_message` / `.ui.show.notification` | Mesaj göster | `.ui.show_message/Hoş geldiniz` |
| `.ui.show.dialogue` / `.ui.dialogue.show` | Söyleşi | `.ui.dialogue.show/npc_01,merhaba` |
| `.ui.dialogue.choice` | Seçenek | `.ui.dialogue.choice/Evet,Hayır` |
| `.ui.draw.hud` | HUD çiz | `.ui.draw.hud` |
| `.ui.typewriter.text` | Makine yazısı efekti | `.ui.typewriter.text/Merhaba` |
| `.ui.show.inventory` | Envanter | `.ui.show.inventory` |
| `.ui.shake.screen` | Ekran sallama | `.ui.shake.screen/şiddet,5` |
| `.app.ui.button` / `.app.ui.checkbox` / `.app.ui.input_box` / `.app.ui.scrollbar` | UI widget'ları | `.app.ui.button/düğme,10,10` |
| `.app.window.title` / `.app.window.mode` / `.app.window.opacity` | Pencere | `.app.window.title/Oyunum` |

---

## 10. SuraGL — 3D Motoru (`.suragl.*`, `.surascript.3d.*`, `.model.*`, Kademe 4/10)

3D sahneler, ışıklandırma, malzeme, PBR, post-processing, SSR, volumetric fog.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.suragl.init` | SuraGL'i başlat | `.suragl.init` |
| `.suragl.run.loop` | 3D döngü | `.suragl.run.loop/60` |
| `.suragl.render.frame` | Kare oluştur | `.suragl.render.frame` |
| `.suragl.set.camera` | Kamera ayarla | `.suragl.set.camera/ana_kamera` |
| `.suragl.set.fog` | Sis | `.suragl.set.fog/0.1,100` |
| `.suragl.set.bloom` | Bloom | `.suragl.set.bloom/1.0` |
| `.suragl.set.ssao` | SSAO | `.suragl.set.ssao/true` |
| `.suragl.set.godrays` | ışın ışığı | `.suragl.set.godrays/true` |
| `.suragl.set.lut` | LUT | `.suragl.set.lut/dungeon_amber` |
| `.suragl.set.post` | Post işleme | `.suragl.set.post/vhs_glitch` |
| `.suragl.set.quality` | Kalite | `.suragl.set.quality/ultra` |
| `.suragl.set.render_scale` | Render ölçeği | `.suragl.set.render_scale/1.5` |
| `.suragl.set.scene_mode` | Sahne modu | `.suragl.set.scene_mode/dungeon` |
| `.suragl.set.skybox` | Gökyüzü | `.suragl.set.skybox/gecelik` |
| `.suragl.add.light` / `.suragl.light.set.color` | Işık | `.suragl.add.light/ana,10,20,30` |
| `.suragl.material.pbr` / `.suragl.material.emission` | Malzeme | `.suragl.material.pbr/nesne,metalik` |
| `.suragl.material.tessellation` | Tesselasyon | `.suragl.material.tessellation/nesne,4` |
| `.suragl.post.depth_of_field` / `.suragl.post.lens_flare` | Post effect | `.suragl.post.depth_of_field/true` |
| `.suragl.post.vhs_glitch` | VHS glitch | `.suragl.post.vhs_glitch/1.0` |
| `.suragl.shadow.softness` | Gölge yumuşaklığı | `.suragl.shadow.softness/0.5` |
| `.suragl.ssr.enable` | Screen space reflections | `.suragl.ssr.enable/true` |
| `.suragl.volumetric.fog` / `.suragl.volumetric.light` | Volumetrik | `.suragl.volumetric.fog/true` |
| `.suragl.shader.inject` | Shader enjekte et | `.suragl.shader.inject/özel_shader` |
| `.suragl.shader.ascii_mode` | ASCII modu | `.suragl.shader.ascii_mode/true` |
| `.suragl.gi.enable` | Global illumination | `.suragl.gi.enable/true` |
| `.suragl.fluid.blood_pool` | Sıvı (kan havzası) | `.suragl.fluid.blood_pool/x,y` |
| `.surascript.3d.camera.pos` / `.look` | 3D kamera | `.surascript.3d.camera.pos/0,10,0` |
| `.surascript.3d.light.sun` | Güneş ışığı | `.surascript.3d.light.sun/1,1,1` |
| `.surascript.3d.material.pbr` | 3D malzeme | `.surascript.3d.material.pbr/nesne` |
| `.surascript.3d.move` / `.rotate` | Hareket/dönüş | `.surascript.3d.move/nesne,x,y,z` |
| `.surascript.3d.spawn.cube` / `.spawn.model` | 3D nesne oluştur | `.surascript.3d.spawn.cube/kutu` |
| `.surascript.3d.physics.gravity` | 3D ağırlık | `.surascript.3d.physics.gravity/9.8` |
| `.surascript.3d.scene_mode` / `.skybox` | 3D sahne | `.surascript.3d.scene_mode/dungeon` |
| `.model.import` / `.model.spawn` | Model içe aktar/oluştur | `.model.import/karakter.obj` |
| `.model.anim.play` / `.model.anim.pause` / `.model.anim.stop` | Animasyon | `.model.anim.play/karakter,koşu` |
| `.model.anim.crossfade` / `.model.anim.speed` | Geçiş/hız | `.model.anim.crossfade/0.5` |
| `.model.set.material` / `.model.set.color` | Malzeme/renk | `.model.set.color/nesne,kırmızı` |
| `.model.position` / `.model.rotate` / `.model.scale` | Dönüşüm | `.model.position/nesne,0,0,0` |

---

## 11. Engine2D — 2D Motoru (`.engine2d.*`, Kademe 3/4)

2D render, ışık, parçacık, tween, Trail, ekran yakalama.

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.engine2d.init` | 2D motoru başlat | `.engine2d.init` |
| `.engine2d.render` / `.engine2d.update` | Render/güncelle | `.engine2d.render` |
| `.engine2d.clear` | Ekranı temizle | `.engine2d.clear` |
| `.engine2d.set.framerate` | FPS | `.engine2d.set.framerate/60` |
| `.engine2d.set.resolution` | Çözünürlük | `.engine2d.set.resolution/1920,1080` |
| `.engine2d.set.timescale` | Zaman ölçeği | `.engine2d.set.timescale/1.0` |
| `.engine2d.bg_color` | Arka plan rengi | `.engine2d.bg_color/siyah` |
| `.engine2d.light.add` / `.light2d.point` / `.light2d.ambient` | Işık | `.engine2d.light.add/ana,100,100` |
| `.engine2d.postprocess.bloom` / `.crt` / `.vignette` | Post işleme | `.engine2d.postprocess.bloom/1.0` |
| `.engine2d.tween.to` | Tween animasyon | `.engine2d.tween.to/nesne,x,100,1` |
| `.engine2d.trail.add` / `.engine2d.trail.emit` | Sıçrama izi | `.engine2d.trail.add/nesne` |
| `.engine2d.screenshot` | Ekran görüntüsü | `.engine2d.screenshot/kayit.png` |
| `.engine2d.inspector.show` / `.toggle` | İnceleyici | `.engine2d.inspector.show` |
| `.engine2d.diagnostic.audit` | Tanılama denetim | `.engine2d.diagnostic.audit` |
| `.engine2d.benchmark.run` | Karşılaştırma | `.engine2d.benchmark.run` |

---

## 12. Akış Kontrolü ve Değişken (`.var.*`, `.if.*`, `.label`, `.goto`)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.var.set` / `.var.get` / `.var.add` | Değişken işlemleri | `.var.set/$hp,100` |
| `.if.eq` / `.if.neq` / `.if.gt` / `.if.gte` / `.if.lt` / `.if.lte` | Koşullu | `.if.eq/$hp,0` |
| `.label` | Etiket | `.label/ana_dongu` |
| `.goto` | Zıplama | `.goto/ana_dongu` |
| `SLEEP <ms>` | Bekle | `SLEEP 1000` |
| `EXIT` | Çıkış | `EXIT` |

---

## 13. Diğer Önemli Alanlar

### Kamera (`.camera.*`, `.camera2d.*`)
`.camera.focus`, `.camera.shake`, `.camera.zoom`, `.camera2d.follow`, `.camera2d.pos`, `.camera2d.shake`, `.camera2d.zoom`

### Zaman (`.time.*`)
`.time.rewind`, `.time.scale`, `.time.sleep`, `.time.ghost.record`, `.time.ghost.play`

### Fizik 3D (`.surascript.3d.physics.gravity`)

### Ağ (`.network.*`)
`.network.host`, `.network.join`, `.network.lobby.create`, `.network.rpc.send`, `.network.sync.transform`

### Web (`.web.*`)
`.web.api.get`, `.web.download`

### Dosya (`.file.*`)
`.file.create.folder`, `.file.read.text`, `.file.write.json`

### OS (`.os.*`)
`.os.get.sysinfo`, `.os.run.cmd`

### Hava (`.weather.*`)
`.weather.set`

### Silah (`.weapon.*`)
`.weapon.create`, `.weapon.set.ammo`, `.weapon.reload`, `.weapon.attach.scope`

### Parçacık (`.particle.*`)
`.particle.create.emitter`, `.particle.emit`, `.particle.burst`, `.particle.clear`

### Tilemap (`.tilemap.*`, `.tilemap2d.*`)
`.tilemap.create`, `.tilemap.from_ascii`, `.tilemap.set_tile`, `.tilemap.set_solid`

### Breakwall / ARG (`.breakwall.*`)
`.breakwall.fake.bsod`, `.breakwall.vhs.glitch`, `.breakwall.window.shake`

---

## 14. Komut Kullanım Özeti (AI İçin Hızlı Rehber)

```
# Veri örneği
.data.coin/100
.data.item/kılıç
.data.player/hp,100,level,1

# Oyun örneği
.gameplay.set.hp/100
.gameplay.add.xp/50
.gameplay.take.damage/10

# Dünya örneği
.world.load.2d/maze_01
.chunk.create/0,0

# Ses örneği
.audio.play.bgm/ana_tezahürat
.audio.play.sfx/zil

# AI örneği
.ai.npc.spawn/goblin,10,20
.ai.enemy.decide/orc

# UI örneği
.ui.show_panel/hud
.ui.show_message/Hoş geldiniz

# 3D örneği
.suragl.init
.suragl.add.light/ana,10,20,30
.suragl.render.frame

# Akış örneği
LABEL başlat
VAR $hp = 100
IF $hp <= 0 GOTO bitir
GOTO başlat
LABEL bitir
EXIT
```
