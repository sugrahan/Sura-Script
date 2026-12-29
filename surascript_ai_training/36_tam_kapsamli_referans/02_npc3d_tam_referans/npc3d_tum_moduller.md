# NPC3D — Tam Davranış ve NPC Sistemi Referansı

**Modül:** `surascript/engine/npc3d/`  
**Kategori:** 8 (AI & ENEMIES)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** NPC3D sisteminin tüm modüllerini, komutlarını ve davranış ağacı mantığını derinlemesine öğrenmek.

---

## 1. Genel Mimari

NPC3D, SuraScript'in 3D NPC sistemiidir. Davranış ağacı, kişilik, algılama, navigasyon, animasyon, diyalog, envanter, gruplama, siyah tahta, görünüm ve zamanlayıcı sistemlerini içerir.

### Modül Listesi

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `behavior_tree.py` | Davranış Ağacı | Selector, Sequence, Leaf, Condition, Decorator düğümleri |
| `npc_character.py` | NPC Karakter | Master NPC entity: transform, fizik, vital, cognitive subsystems |
| `npc_personality.py` | Kişilik | 12 temel karakter özelliği, duygusal durum makinesi |
| `npc_perception.py` | Algılama | 3D görüş konisi, işitme, occlusion raycasting, awareness state |
| `npc_navigation.py` | Navigasyon | Steering, waypoint patrol, obstacle avoidance, group formations |
| `npc_dialogue.py` | Söyleşi | Dialogue tree, wybor seçenekleri, response sistemi |
| `npc_inventory.py` | Envanter | NPC envanter yönetimi, item ekleme/çıkarma |
| `npc_faction.py` | Faction | Grubun faction'ı, ilişkiler, çıkarma |
| `npc_blackboard.py` | Siyah Tahta | Paylaşılan bilgi deposu, key-value |
| `npc_schedule.py` | Zamanlayıcı | Görev planlama, saat bazlı davranışlar |
| `npc_appearance.py` | Görünüm | Karakter görünümü, model, texture, Ausstattung |
| `utility_ai.py` | Utility AI | Utilite tabanlı karar verme sistemi |

---

## 2. Davranış Ağacı — `.sart.*` ve `.behavior.tree.*`

### 2.1 Düğüm Türleri

| Düğüm | Açıklama | Mantık |
|-------|----------|--------|
| `Selector` | İlk başarılı çocuğu çalıştırır | OR |
| `Sequence` | Tüm çocukları sırayla çalıştırır | AND |
| `Leaf` | Eylem yapar | Aksiyon |
| `Condition` | Koşul kontrol eder | True/False |
| `Decorator` | Çocuğu sarmalar, değiştirir | Özel mantık |

### 2.2 Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.sart.compile/<agac_adi>` | Davranış ağacını derle | `.sart.compile/dusman_ai` |
| `.sart.bind/<npc>/<agac>` | Ağacı NPC'ye bağla | `.sart.bind/goblin,dusman_ai` |
| `.sart.load/<agac_adi>` | Ağacı yükle | `.sart.load/dusman_ai` |
| `.sart.emit_event/<olay>` | Olay yay | `.sart.emit_event/dusman_gordu` |
| `.behavior.tree.run/<agac>` | Ağacı çalıştır | `.behavior.tree.run/goblin_ai` |
| `.behavior.tree.tick/<agac>` | Tek tik at | `.behavior.tree.tick/goblin_ai` |
| `.behavior.tree.tick_all` | Tüm ağaçları tik at | `.behavior.tree.tick_all` |
| `.behavior.tree.status/<agac>` | Durumu sorgula | `.behavior.tree.status/goblin_ai` |
| `.behavior.tree.set_blackboard/<agac>/<anahtar>/<deger>` | Siyah tahta değer ayarla | `.behavior.tree.set_blackboard/agac,hedef,oyuncu` |
| `.behavior.tree.get_blackboard/<agac>/<anahtar>` | Siyah tahta değer oku | `.behavior.tree.get_blackboard/agac,hedef` |

---

## 3. NPC Karakter — `.ai.npc.*` ve `.npc.*`

### 3.1 Oluşturma

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.spawn/<adi>/<x>/<y>` | NPC oluştur | `.ai.npc.spawn/goblin,10,20` |
| `.npc.create/<adi>/<x>/<y>` | NPC oluştur (alias) | `.npc.create/kurt,50,60` |

### 3.2 Hareket

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.npc.move.to/<adi>/<x>/<y>` | NPC'yi hareket ettir | `.npc.move.to/goblin,100,200` |
| `.ai.move_to/<adi>/<x>/<y>` | Hareket ettir (alias) | `.ai.move_to/nesne,x,y` |

### 3.3 Konuşma

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.say/<adi>/<metin>` | NPC'yi konuştur | `.ai.npc.say/goblin,Merhaba!` |
| `.ai.npc.ask/<adi>/<soru>` | NPC'ye sor | `.ai.npc.ask/goblin,neredesin?` |

### 3.4 Kişilik

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.set_personality/<adi>/<tip>` | Kişilik ata | `.ai.npc.set_personality/goblin,macera_sever` |
| `.ai.npc.personality/<adi>` | Kişiliği sorgula | `.ai.npc.personality/goblin` |
| `.npc.personality.set/<adi>/<tip>` | Kişilik ata | `.npc.personality.set/kurt,agresif` |

### 3.5 Sıfırlama

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.ai.npc.reset/<adi>` | NPC'yi sıfırla | `.ai.npc.reset/goblin` |

---

## 4. Kişilik Sistemi — 12 Özellik

Her NPC'nin şu 12 kişilik özelliği vardır (0.0 ile 1.0 arası):

| Özellik | Açıklama | Varsayılan |
|---------|----------|------------|
| `aggression` | Saldırganlık | 0.2 |
| `confidence` | Güven | 0.5 |
| `intelligence` | Zeka | 0.5 |
| `curiosity` | Merak | 0.4 |
| `friendliness` | Dostcanlılık | 0.6 |
| `fear` | Korku | 0.3 |
| `patience` | Sabır | 0.6 |
| `loyalty` | Sadakat | 0.7 |
| `sociability` | Sosyabilite | 0.5 |
| `caution` | Dikkat | 0.5 |
| `trust` | Güven | 0.5 |
| `hostility` | Dostsuzluk | 0.1 |

### Duygular

| Duygu | Alias |
|-------|-------|
| `neutral` | calm |
| `happy` | - |
| `sad` | pained |
| `angry` | aggressive |
| `afraid` | scared |
| `surprised` | - |
| `curious` | - |
| `confused` | - |
| `suspicious` | alert |

---

## 5. Algılama Sistemi — `.npc.perception.*`

### 5.1 Algılama Ayarı

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.npc.perception.set/<adi>/<mesafe>` | Algılama mesafesi | `.npc.perception.set/goblin,120` |

### 5.2 Awareness States

| Durum | Açıklama |
|-------|----------|
| `unaware` | Farkında değil |
| `suspicious` | Şüpheli |
| `alert` | Uyarıda |
| `combat` | Savaşta |

---

## 6. Navigasyon — `.npc.navigation.*`

### 6.1 Waypoint Patrol

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.npc.patrol.add_waypoint/<adi>/<x>/<y>` | Waypoint ekle | `.npc.patrol.add_waypoint/goblin,10,20` |
| `.npc.patrol.add_waypoint/<adi>/<x>/<y>` | Waypoint ekle (tekrar) | `.npc.patrol.add_waypoint/goblin,100,20` |

### 6.2 Steering

Steering davranışları: Seek, Arrive, Flee, Wander, Pursue, Evade.

---

## 7. Siyah Tahta — `.npc.blackboard.*`

Paylaşılan bilgi deposu:

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.npc.blackboard.set/<adi>/<anahtar>/<deger>` | Bilgi ayarla | `.npc.blackboard.set/goblin,hedef,oyuncu` |
| `.npc.blackboard.get/<adi>/<anahtar>` | Bilgi oku | `.npc.blackboard.get/goblin,hedef` |

### Örnek: Tehdit Paylaşımı

```
.npc.blackboard.set/goblin_01,tehdit_konumu,$oyuncu_x,$oyuncu_y
.npc.blackboard.set/goblin_02,tehdit_konumu,$oyuncu_x,$oyuncu_y
```

---

## 8. Diğer NPC Modülleri

| Modül | Komut Örnekleri |
|-------|----------------|
| `npc_inventory` | `.npc.inventory.add/<adi>/<esya>`, `.npc.inventory.remove/<adi>/<esya>` |
| `npc_faction` | `.npc.faction.set/<adi>/<faction>`, `.npc.faction.relation/<f1>/<f2>/<deger>` |
| `npc_dialogue` | `.npc.dialogue.start/<adi>/<konu>`, `.npc.dialogue.choice/<secenek1>/<secenek2>` |
| `npc_schedule` | `.npc.schedule.add/<adi>/<saat>/<gorev>` |
| `npc_appearance` | `.npc.appearance.randomize/<adi>`, `.npc.appearance.export_vroid/<adi>` |
| `utility_ai` | `.utility.ai.decide/<adi>/<hedef>` |

---

## 9. Tam NPC Örnek Programı

```
LABEL npc_tam_ornek

# 1. NPC oluştur
.ai.npc.spawn/goblin,10,20
.ai.npc.set_personality/goblin,macera_sever

# 2. Konuşturt
.ai.npc.say/goblin,Merhaba kahraman!

# 3. Hareket ettir
.npc.move.to/goblin,100,200

# 4. Waypoint ekle
.npc.patrol.add_waypoint/goblin,10,20
.npc.patrol.add_waypoint/goblin,100,20
.npc.patrol.add_waypoint/goblin,100,100

# 5. Algılama ayarla
.npc.perception.set/goblin,120

# 6. Siyah tahta
.npc.blackboard.set/goblin,hedef,oyuncu
.npc.blackboard.set/goblin,agro_mesafesi,120

# 7. Davranış ağacı
.behavior.tree.run/goblin_ai_agaci
.sart.compile/dusman_patrol_agaci
.sart.bind/goblin,dusman_patrol_agaci

# 8. Navmesh
.ai.set.navmesh/dungeon_haritasi

EXIT
```
