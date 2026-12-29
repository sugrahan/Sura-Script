# Gelişmiş Desenler — ARG/Breakwall, Gölge Bellek ve Güvenlik

**Motor:** SuraScript 2027.01 (Genesis Edition)  
**Amaç:** AI'nin Sura Script'in ileri seviye güvenlik, ARG ve gizli bellek mekanizmalarını öğrenebilmesi.

---

## 1. ARG / Breakwall (Alternatif Gerçeklik Duvarı)

Breakwall, oyun dışına çıkan (meta) oyun mechanics'lerini simüle eder. Oyuncuyu gerçek dünyadan oyun içine veya oyun içinden gerçek dünyaya yönlendiren etkiler içerir.

### Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.breakwall.fake.bsod` | Sahte Windows Mavi Ekran | `.breakwall.fake.bsod` |
| `.breakwall.mouse.hijack` | Fare imlecini ele geçir | `.breakwall.mouse.hijack` |
| `.breakwall.read.clipboard` | Panoya eriş | `.breakwall.read.clipboard` |
| `.breakwall.vhs.glitch` | VHS bozulma efekti | `.breakwall.vhs.glitch/1.0` |
| `.breakwall.window.shake` | Pencere sallama | `.breakwall.window.shake/şiddet,10` |

### Kullanım Amacı

- Psikolojik gerilim yaratmak
- Oyuncuyu şaşırtmak (fourth wall kırma)
- Gizli mesajlar bırakmak

---

## 2. Gölge Bellek (Shadow Memory) ve DRM

Gölge bellek, hassas oyun verilerini (can, para, envanter, görev durumu) şifrelenmiş/gizli bir katmanda saklar. Normal bellekten farklı olarak, doğrudan okunamaz ve değiştirilemez.

### Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.data.memory.secure` | Güvenli bellek işlemi | `.data.memory.secure/anahtar,değer` |
| `.data.encrypt.write` | Şifreli veri yaz | `.data.encrypt.write/kayıt.dat,veri` |
| `.data.decrypt.read` | Şifreli veriyi oku | `.data.decrypt.read/kayıt.dat` |
| `.data.coin` | Güvenli para belleği | `.data.coin/500` |
| `.data.item` | Güvenli eşya belleği | `.data.item/altın_kalkan` |

### DRM Akışı

1. Veri şifrelenerek yazılır: `.data.encrypt.write`
2. Okunmak istenildiğinde şifresi çözülür: `.data.decrypt.read`
3. Şifresi çözülmeden okunamaz (güvenlik kısıtlaması)

---

## 3. SART Davranış Ağacı Derleyicisi (`sart.py`)

SART (SuraScript Davranış Ağacı Derleyicisi), NPC davranışlarını derleme ve çalıştırma mantığını sağlar.

### Komutlar

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.sart.bind` | Davranış ağacını bağla | `.sart.bind/npc,agaci` |
| `.sart.compile` | Davranış ağacını derle | `.sart.compile/düşman_ai` |
| `.sart.load` | Davranış ağacını yükle | `.sart.load/düşman_ai` |
| `.sart.emit_event` | Olay yayınla | `.sart.emit_event/düşman_görüldü` |

### Davranış Ağacı Düğümleri

- **Selector:** İlk başarılı çocuğu çalıştırır
- **Sequence:** Tüm çocukları sırayla çalıştırır (herhangi biri başarısızsa durur)
- **Leaf:** Eylem yapar (ör: hareket et, saldırı yap)

---

## 4. Güvenlik Katmanı (`security.py`)

| Sınıf | İşlev |
|-------|-------|
| `ShadowMemory` | Gizli değer saklama (hp, xp, coin) |
| `ProjectSecurity` | Proje güvenlik ayarları |
| `SecuritySandbox` | Güvenli kod yürütme kotası |
| `safe_eval_math` | Güvenli matematik değerlendirme |
| `resolve_safe_path` | Güvenli dosya yolu çözümleme |
| `validate_safe_url` | Güvenli URL doğrulama |

### Güvenlik Kuralları

- Hassas veriler `ShadowMemory` içinde saklanır
- Dosya yolları `resolve_safe_path` ile doğrulanır
- URL'ler `validate_safe_url` ile filtrelenir
- Matematik ifadeleri `safe_eval_math` ile sınırlı çalıştırılır

---

## 5. NPC3D ve Gelişmiş AI

| Modül | İşlev |
|-------|-------|
| `npc3d/behavior_tree.py` | Davranış ağacı (selector, sequence, leaf) |
| `npc3d/npc_character.py` | NPC karakter sınıfı |
| `npc3d/npc_personality.py` | Kişilik profili |
| `npc3d/npc_perception.py` | Algılama (mesafe, görüş) |
| `npc3d/npc_navigation.py` | Navigasyon (navmesh, waypoint) |
| `npc3d/npc_dialogue.py` | Söyleşi |
| `npc3d/npc_inventory.py` | Envanter |
| `npc3d/npc_faction.py` | Grubun faction'ı |
| `npc3d/npc_blackboard.py` | Siyah tahta (paylaşılan bilgi) |

### Örnek: Akıllı Düşman

```
.ai.enemy.spawn/orc,30,40
.ai.enemy.set_behavior/orc,patrol
.npc.perception.set/orc,120
.npc.blackboard.set/orc,hedef,oyuncu
.behavior.tree.run/orc_ai
.sart.emit_event/düşman_patrol_basladi
```
