# SuraScript — Tüm Komutların Tam Dizini

**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Toplam Komut:** ~300+

---

## 1. Komut Biçimi

### Modern Biçim (Önerilen)
```
.kategori.eylem/arg1/arg2/arg3...
.kategori.eylem arg1, arg2, arg3
```

### Legacy Biçim
```
KATEGORI:EYLEM arg1, arg2
```

---

## 2. Kategori Bazlı Komut Dizini

### Kademe 1 — DATA (Veri, Bellek, Güvenlik)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.data.coin` | Oyuncu parası | `.data.coin/50` |
| `.data.item` | Envanter eşyası | `.data.item/kılıç` |
| `.data.player` | Oyuncu istatistikleri | `.data.player/hp,100,level,1` |
| `.data.quest` | Görev durumu | `.data.quest/görev_1,başladı` |
| `.data.xp` | Deneyim puanı | `.data.xp/100` |
| `.data.flag` | Bayrak | `.data.flag/kapı_açık` |
| `.data.flag.check` | Bayrak sorgula | `.data.flag.check/kapı_açık` |
| `.data.flag.set` | Bayrak ayarla | `.data.flag.set/kapı_açık` |
| `.data.memory.secure` | Güvenli bellek | `.data.memory.secure/anahtar,değer` |
| `.data.encrypt.write` | Şifreli yaz | `.data.encrypt.write/dosya,veri` |
| `.data.decrypt.read` | Şifreli oku | `.data.decrypt.read/dosya` |
| `.data.json.parse` | JSON çözümle | `.data.json.parse/$json` |
| `.data.array.create` | Dizi oluştur | `.data.array.create/$liste` |
| `.data.array.push` | Dizine ekle | `.data.array.push/$liste,eleman` |
| `.data.array.remove` | Diziden çıkar | `.data.array.remove/$liste,0` |

### Kademe 2 — GAMEPLAY (Oyun Mekaniği)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.gameplay.set.hp` | Canı ayarla | `.gameplay.set.hp/100` |
| `.gameplay.set.max.hp` | Maks canı ayarla | `.gameplay.set.max.hp/200` |
| `.gameplay.heal` | İyileştir | `.gameplay.heal/25` |
| `.gameplay.take.damage` | Hasar al | `.gameplay.take.damage/15` |
| `.gameplay.add.coin` | Para ekle | `.gameplay.add.coin/50` |
| `.gameplay.add.item` | Eşya ekle | `.gameplay.add.item/potion` |
| `.gameplay.add.xp` | XP ekle | `.gameplay.add.xp/75` |
| `.gameplay.add.buff` | Büf ekle | `.gameplay.add.buff/güç,60` |
| `.gameplay.remove.item` | Eşya çıkar | `.gameplay.remove.item/potion` |
| `.gameplay.remove.buff` | Büf çıkar | `.gameplay.remove.buff/güç` |
| `.gameplay.start.quest` | Görev başlat | `.gameplay.start.quest/maze_01` |
| `.gameplay.complete.quest` | Görev tamamla | `.gameplay.complete.quest/maze_01` |
| `.gameplay.set.flag` | Bayrak ayarla | `.gameplay.set.flag/kapı_açık` |
| `.gameplay.set.time` | Zaman ayarla | `.gameplay.set.time/12` |
| `.gameplay.log` | Günlüğe yaz | `.gameplay.log/Düşman görüldü` |
| `.gameplay.save` | Kaydı kaydet | `.gameplay.save/slot1` |
| `.gameplay.load.save` | Kaydı yükle | `.gameplay.load.save/slot1` |
| `.gameplay.teleport` | Teleport et | `.gameplay.teleport/oda_02` |
| `.gameplay.use.item` | Eşya kullan | `.gameplay.use.item/potion` |

### Kademe 3 — ASSETS (Varlıklar)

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
| `.sprite.draw_world` | Dünyada çiz | `.sprite.draw_world/kahraman,100,200` |
| `.sprite.anim` | Animasyon | `.sprite.anim/kahraman,koşu` |
| `.sprite.sheet` | Sprite sheet | `.sprite.sheet/kahraman,8,8` |
| `.sprite.tint` | Renk tonu | `.sprite.tint/kahraman,kırmızı` |
| `.sprite.anchor` | Ön nokta | `.sprite.anchor/kahraman,merkez` |

### Kademe 4 — DÜNYA, MOTOR, 3D & CHUNK

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.world.load.2d` | 2D dünya yükle | `.world.load.2d/maze_01` |
| `.world.load.3d` | 3D dünya yükle | `.world.load.3d/dungeon` |
| `.world.procgen.island` | Adalar üret | `.world.procgen.island` |
| `.chunk.create` | Parça oluştur | `.chunk.create/0,0` |
| `.chunk.generate.features` | Özellikler üret | `.chunk.generate.features/0,0` |
| `.chunk.info` | Parça bilgisi | `.chunk.info/0,0` |
| `.chunk.optimize.fps` | FPS optimizasyonu | `.chunk.optimize.fps/60` |
| `.chunk.set.biome` | Biyom ayarla | `.chunk.set.biome/0,0,orman` |
| `.chunk.set.render_distance` | Görüş mesafesi | `.chunk.set.render_distance/16` |
| `.chunk.set.water_level` | Su seviyesi | `.chunk.set.water_level/10` |

### SuraGL Komutları (Kademe 4)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.suragl.init` | Motor başlat | `.suragl.init` |
| `.suragl.set.camera` | Kamera seç | `.suragl.set.camera/ana_kamera` |
| `.suragl.render.frame` | Kare oluştur | `.suragl.render.frame` |
| `.suragl.run.loop` | Döngü başlat | `.suragl.run.loop/60` |
| `.suragl.add.light` | Işık ekle | `.suragl.add.light/gunes,10,20,30` |
| `.suragl.light.set.color` | Işık rengi | `.suragl.light.set.color/gunes,255,255,255` |
| `.suragl.material.pbr` | PBR malzeme | `.suragl.material.pbr/kutu,0.0,1.0` |
| `.suragl.material.emission` | Emissive | `.suragl.material.emission/neon,0.8` |
| `.suragl.set.bloom` | Bloom | `.suragl.set.bloom/0.8` |
| `.suragl.set.ssao` | SSAO | `.suragl.set.ssao/true` |
| `.suragl.set.quality` | Kalite | `.suragl.set.quality/ultra` |
| `.suragl.set.render_scale` | Render ölçek | `.suragl.set.render_scale/1.0` |

### 3D Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.surascript.3d.camera.pos` | Kamera pozisyonu | `.surascript.3d.camera.pos/0,10,25` |
| `.surascript.3d.camera.look` | Kamera yönü | `.surascript.3d.camera.look/0,0,0` |
| `.surascript.3d.light.sun` | Güneş ışığı | `.surascript.3d.light.sun/1,1,1` |
| `.surascript.3d.spawn.cube` | Küp oluştur | `.surascript.3d.spawn.cube/kutu_01` |
| `.surascript.3d.move` | Nesne hareket et | `.surascript.3d.move/kutu_01,0,0,0` |
| `.surascript.3d.rotate` | Nesne döndür | `.surascript.3d.rotate/kutu_01,0,45,0` |
| `.surascript.3d.scale` | Nesne ölçekle | `.surascript.3d.scale/kutu_01,2,2,2` |

### Model Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.model.import` | Model içe aktar | `.model.import/karakter.obj` |
| `.model.spawn` | Model oluştur | `.model.spawn/karakter_01` |
| `.model.set.material` | Malzeme | `.model.set.material/karakter_01,metalik` |
| `.model.set.color` | Renk | `.model.set.color/karakter_01,gri` |
| `.model.anim.play` | Animasyon oynat | `.model.anim.play/karakter_01,koşu` |
| `.model.anim.pause` | Durdur | `.model.anim.pause/karakter_01` |
| `.model.anim.stop` | Durdur | `.model.anim.stop/karakter_01` |
| `.model.anim.crossfade` | Geçiş süresi | `.model.anim.crossfade/0.3` |
| `.model.anim.speed` | Hız | `.model.anim.speed/karakter_01,1.2` |

### Kademe 5 — SES (AUDIO)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.audio.play.sfx` | Ses efekti | `.audio.play.sfx/zil` |
| `.audio.play.bgm` | Arka plan müziği | `.audio.play.bgm/ana_tezahürat` |
| `.audio.play.3dsfx` | 3D ses | `.audio.play.3dsfx/ayak_basısı,x,y,z` |
| `.audio.play.birds` | Kuş sesleri | `.audio.play.birds/döngü` |
| `.audio.set.volume` | Ses seviyesi | `.audio.set.volume/0.7` |
| `.audio.stop.bgm` | BGM durdur | `.audio.stop.bgm` |
| `.audio.fade.bgm` | BGM söndür | `.audio.fade.bgm/2` |

### Kademe 6 — GİRDİ (INPUT)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.input.bind.key` | Tuş bağla | `.input.bind.key/w,ileri` |
| `.input.bind.mouse` | Fare bağla | `.input.bind.mouse/sol,tıkla` |
| `.input.bind.gamepad` | Oyun kolu | `.input.bind.gamepad/A,atla` |
| `.input.clear.keys` | Temizle | `.input.clear.keys` |
| `.input.prompt` | İstem | `.input.prompt/İsminiz:` |
| `.input.question` | Soru | `.input.question/Devam ediyor musunuz?` |
| `.input.answer` | Cevap | `.input.answer/$cevap` |

### Mobil Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.mobile.controls.enable` | Etkinleştir | `.mobile.controls.enable` |
| `.mobile.controls.layout` | Düzen | `.mobile.controls.layout/dijoint` |
| `.mobile.controls.opacity` | Şeffaflık | `.mobile.controls.opacity/70` |
| `.mobile.touch.enable` | Dokunmatik | `.mobile.touch.enable` |
| `.mobile.touch.simulate` | Simülasyon | `.mobile.touch.simulate/x,y` |
| `.mobile.haptic` | Titreşim | `.mobile.haptic/hafif` |
| `.mobile.orientation` | Yön | `.mobile.orientation/dikey` |

### Kademe 7 — FİZİK (PHYSICS)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.physics.set.gravity` | Ağırlık | `.physics.set.gravity/9.8` |
| `.physics.set.mass` | Kütle | `.physics.set.mass/nesne,10` |
| `.physics.set.jump.force` | Zıplama gücü | `.physics.set.jump.force/15` |
| `.physics.enable.collision` | Çarpışma | `.physics.enable.collision/nesne` |
| `.physics.hitbox.box` | Hitbox kutu | `.physics.hitbox.box/nesne,0,0,50,50` |
| `.physics.hitbox.circle` | Hitbox daire | `.physics.hitbox.circle/nesne,0,0,25` |
| `.physics.on.hit` | Çarpışma olayı | `.physics.on.hit/nesne,olay` |
| `.physics.push` | İtme | `.physics.push/nesne,x,y` |
| `.physics.ragdoll` | Ragdoll | `.physics.ragdoll/nesne` |
| `.physics.clear_state` | Temizle | `.physics.clear_state` |
| `.physics.save_state` | Kaydet | `.physics.save_state` |

### Kademe 8 — YAPAY ZEKA (AI)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.spawn` | NPC oluştur | `.ai.npc.spawn/goblin,10,20` |
| `.ai.npc.say` | Konuş | `.ai.npc.say/goblin,Merhaba!` |
| `.ai.npc.ask` | Sor | `.ai.npc.ask/goblin,neredesin?` |
| `.ai.npc.set_personality` | Kişilik | `.ai.npc.set_personality/goblin,macera_sever` |
| `.ai.npc.reset` | Sıfırla | `.ai.npc.reset/goblin` |
| `.ai.enemy.spawn` | Düşman oluştur | `.ai.enemy.spawn/orc,30,40` |
| `.ai.enemy.decide` | Karar ver | `.ai.enemy.decide/orc` |
| `.ai.enemy.set_behavior` | Davranış | `.ai.enemy.set_behavior/orc,patrol` |
| `.ai.enemy.behavior` | Davranış sorgula | `.ai.enemy.behavior/orc` |
| `.ai.move_to` | Hareket ettir | `.ai.move_to/nesne,x,y` |
| `.ai.set.navmesh` | Navmesh | `.ai.set.navmesh/harita_01` |
| `.ai.status` | Durum | `.ai.status/nesne` |
| `.ai.ask` | AI'ye sor | `.ai.ask/nasıl gidilir?` |
| `.ai.chat` | Sohbet | `.ai.chat/merhaba` |

### Kademe 9 — ARAYÜZ (UI)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ui.show_panel` | Paneli göster | `.ui.show_panel/hud` |
| `.ui.set_text` | Metin ayarla | `.ui.set_text/can_label,$hp` |
| `.ui.show_message` | Mesaj göster | `.ui.show_message/Hoş geldiniz!` |
| `.ui.show.dialogue` | Söyleşi | `.ui.dialogue.show/npc_01,merhaba` |
| `.ui.dialogue.choice` | Seçenek | `.ui.dialogue.choice/Evet,Hayır` |
| `.ui.draw.hud` | HUD çiz | `.ui.draw.hud` |
| `.ui.typewriter.text` | Makine yazısı | `.ui.typewriter.text/Sistem hazır...` |
| `.ui.show.inventory` | Envanter | `.ui.show.inventory` |
| `.ui.shake.screen` | Sallama | `.ui.shake.screen/şiddet,5` |
| `.ui.show.notification` | Bildirim | `.ui.show.notification/Yeni eşya!` |

### Kademe 10 — ÇALIŞMA ZAMANI (RUNTIME)

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.runtime.loop` | Döngü başlat | `.runtime.loop/60` |
| `.runtime.exit` | Çıkış | `.runtime.exit` |
| `.time.rewind` | Zaman geri sar | `.time.rewind/3` |
| `.time.scale` | Zaman ölçeği | `.time.scale/0.5` |
| `.time.sleep` | Bekle | `.time.sleep/1000` |

### Akış Kontrolü Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `LABEL <isim>` | Etiket tanımla | `LABEL başlat` |
| `<isim>:` | Kısa etiket | `başlat:` |
| `GOTO <isim>` | Zıpla | `GOTO başlat` |
| `CALL <isim>` | Alt rutin | `CALL dusman_hareket` |
| `RETURN` | Geri dön | `RETURN` |
| `IF <koşul> GOTO <isim>` | Koşullu zıpla | `IF $can <= 0 GOTO ölüm` |
| `SLEEP <ms>` | Bekle | `SLEEP 1000` |
| `EXIT` | Çıkış | `EXIT` |

### Değişken Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `VAR $isim = değer` | Tanımla | `VAR $can = 100` |
| `$isim = değer` | Ata | `$can = 80` |
| `$isim` | Kullan | `.gameplay.set.hp/$can` |

---

## 3. Tam Komut Sayısı

Tahmini toplam komut sayısı: **~300+**

Komutlar 31+ motor alanını kapsar:
1. Data & ShadowMemory
2. Gameplay & Quests
3. Assets & Sprites
4. World & SuraGL & 3D
5. Audio & Music
6. Input & Mobile
7. Physics & Weapons
8. AI & NPC & Behavior Trees
9. UI & HUD
10. Runtime & System & OS

---

## 4. Komut Önceliği (Kategori Hiyerarjisi)

Komutlar şu sıraya göre çalıştırılmalıdır:

**Kademe 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10**

Örnek doğru sıralama:
```
.data.coin/50          # Kademe 1
.gameplay.set.hp/100   # Kademe 2
.assets.load.sprite/kahraman,karakter.png  # Kademe 3
.world.load.2d/maze_01 # Kademe 4
.suragl.init           # Kademe 4 (SuraGL)
.audio.play.bgm/ana_tezahürat  # Kademe 5
.input.enable/keyboard # Kademe 6
.physics.enable_gravity/9.8    # Kademe 7
.ai.npc.spawn/goblin,10,20     # Kademe 8
.ui.show_panel/hud     # Kademe 9
.runtime.loop/60       # Kademe 10
```

**Hiyerarjiyi ihlal etmek `SuraCategoryOrderError` hatası yaratır.**

---

## 5. Hata Türleri

| Hata | Anlamı |
|------|--------|
| `SuraCategoryOrderError` | Kategori hiyerarjisi ihlali |
| `SyntaxError` | Geçersiz sözdizimi |
| `NameError` | Tanımlanmamış değişken/etiket |
| `TypeError` | Yanlış argüman türü |
| `ValueError` | Geçersiz argüman değeri |
| `SecurityError` | Güvenlik kısıtlaması ihlali |
| `KeyError` | Bilinmeyen komut |

---

## 6. En İyi Uygulamalar

1. **Değişken isimleri açıklayıcı olsun:** `$can`, `$altin`, `$seviye`
2. **Etiketler büyük/küçük harf duyarlıdır:** `LABEL Başlat` ≠ `LABEL başlat`
3. **IF koşulları tek satırda yazılmalıdır:** `IF $can <= 0 GOTO ölüm`
4. **Sonsuz döngülerde SLEEP kullanın:** Aksi takdirde 60 FPS döngü donabilir.
5. **Her program EXIT ile bitmelidir:** Kaynakları serbest bırakır.
6. **Kategori hiyerarjisine uyun:** Veri → Oyun → Varlık → Dünya → Ses → Girdi → Fizik → AI → UI → Çalışma Zamanı
7. **Modern notasyon kullanın:** `.kategori.eylem/arg1/arg2` (legacy yerine)
