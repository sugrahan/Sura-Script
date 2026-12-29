# SART — Davranış Ağacı Derin İnceleme (Derin Öğrenme)

**Modül:** `surascript/engine/sart.py` ve `surascript/engine/npc3d/behavior_tree.py`  
**Kategori:** 8 (AI / NPC / Davranış Ağacı)  
**Amaç:** AI'nın SART (Sura Artificial Runtime Tree) davranış ağacı sistemini derinlemesine öğrenebilmesi, NPC davranışları tasarlayabilmesi.

---

## 1. SART Nedir?

SART, SuraScript'in davranış ağacı (Behavior Tree) derleyicisi ve çalışma zamanıdır. NPC ve düşmanların karar mekanizmalarını hiyerarşik bir ağaç yapısıyla tanımlar.

### Davranış Ağacı Düğüm Türleri

| Düğüm | Açıklama | Çalışma Mantığı |
|-------|----------|-----------------|
| `Selector` | İlk başarılı çocuğu çalıştırır | OR mantığı |
| `Sequence` | Tüm çocukları sırayla çalıştırır | AND mantığı |
| `Leaf` | Eylem yapar (hareket, saldırı, bekle) | Aksiyon |
| `Condition` | Koşul kontrol eder (true/false) | Koşul |
| `Decorator` | Çocuğu sarmalar, değiştirir | Özel mantık |

---

## 2. SART Belge Yapısı (.sart)

Her `.sart` dosyası 8 bölümden oluşur:

| Bölüm | İçerik |
|-------|--------|
| `visual_tree` | Node konumları, ebeveyn-çocuk grafiği |
| `npc_behaviors` | NPC davranış rolleri ve profilleri |
| `map_interactions` | Dünya tetikleyicileri, waypoint'ler |
| `conditions_and_events` | Koşullar ve olay dinleyicileri |
| `animation_movement` | Animasyon ve navigasyon parametreleri |
| `variables_and_params` | Siyah tahta (blackboard) şeması |
| `compatibility` | Engine versiyon uyumluluğu |
| `version_info` | Format versiyonu, UUID, yazar |

---

## 3. Örnek: Düşman Davranış Ağacı

```
LABEL sart_ornek

# SART dosyası oluştur
.sart.compile/dusman_patrol

# Davranış ağacı yapısı:
# Root: Selector
#   - Condition: Görür mü oyuncuyu? → Evet: Chase
#   - Condition: Sağlıklı mı? → Hayır: Flee
#   - Default: Patrol

.sart.bind/dusman_01,dusman_patrol
.sart.emit_event/dusman_patrol_basladi

# NPC siyah tahtası (paylaşılan bilgi)
.npc.blackboard.set/dusman_01,hedef,oyuncu
.npc.blackboard.set/dusman_01,agro_mesafesi,120

# Davranışı başlat
.behavior.tree.run/dusman_patrol_agaci

EXIT
```

---

## 4. Siyah Tahta (Blackboard)

NPC'ler arasında paylaşılan bilgi deposudur. `key-value` çiftleriyle çalışır.

| Komut | Açıklama |
|-------|----------|
| `.npc.blackboard.set/<npc>/<anahtar>/<değer>` | Bilgi yaz |
| `.npc.blackboard.get/<npc>/<anahtar>` | Bilgi oku |
| `.npc.blackboard.delete/<npc>/<anahtar>` | Bilgi sil |

### Örnek: Tehdit Paylaşımı

Bir düşman oyuncuyu gördüğünde diğer düşmanları da uyarabilir:

```
.npc.blackboard.set/goblin_01,tehdit_konumu,$oyuncu_x,$oyuncu_y
.npc.blackboard.set/goblin_02,tehdit_konumu,$oyuncu_x,$oyuncu_y
```

---

## 5. Algılama ve Perception

NPC'nin oyuncuyu kaç birimden gördüğü ve duyduğu burada ayarlanır.

```
.npc.perception.set/<npc>/<mesafe>
.npc.perception.set/goblin,120
```

---

## 6. Hata Tespiti — SART

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Ağaç döngüsü | Ebeveyn-çocuk döngüsü var | Ağaç yapısını düzelt (DAG olmalı) |
| Leaf yok | Eylem düğümü eksik | En az bir Leaf ekle |
| Koşul yok | Selector'da koşul yok | Condition düğümü ekle |
| Bağlantı yok | `.sart.bind` çağrılmamış | Önce bağla, sonra çalıştır |

---

## 7. AI İçin Hızlı Komut Rehberi (SART)

```
.sart.compile/<agac_adi>
.sart.bind/<npc>/<agac_adi>
.sart.load/<agac_adi>
.sart.emit_event/<olay_adi>
.behavior.tree.run/<agac_adi>
.behavior.tree.tick/<agac_adi>
.behavior.tree.tick_all
.behavior.tree.set_blackboard/<agac>/<anahtar>/<değer>
.behavior.tree.get_blackboard/<agac>/<anahtar>
.behavior.tree.status/<agac>
.npc.blackboard.set/<npc>/<anahtar>/<değer>
.npc.perception.set/<npc>/<mesafe>
```
