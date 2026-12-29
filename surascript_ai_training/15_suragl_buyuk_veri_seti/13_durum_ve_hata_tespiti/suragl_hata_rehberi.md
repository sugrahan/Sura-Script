# SuraGL — Durum ve Hata Tespiti Rehberi

**Modül:** Tüm `.suragl.*`, `.surascript.3d.*`, `.model.*` komutları  
**Amaç:** SuraGL kodlarında hataları tespit etmek ve düzeltmek.

---

## 1. Yaygın SuraGL Hataları

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| `SuraGL motoru başlatılmadı` | `.suragl.init` çağrılmamış | Her SuraGL kodundan önce `.suragl.init` yazılmalı |
| `Kamera seçilmedi` | `.suragl.set.camera` eksik | Önce kamera seçilmeli, sonra konum/look ayarlanmalı |
| `Işık görünmüyor` | `.suragl.add.light` çağrılmamış | Önce ışık eklenmeli, sonra renk ayarlanmalı |
| `Model görünmüyor` | `.model.spawn` veya `.surascript.3d.spawn.cube` eksik | Model spawn edilmeli, sonra pozisyonlandırılmalı |
| `Render karesi çıkmuyor` | `.suragl.render.frame` yok | Her döngüde `.suragl.render.frame` çağrılmalı |
| `Döngü çalışmıyor` | `.suragl.run.loop` eksik | Program sonuna `.suragl.run.loop/60` eklenmeli |
| `Kategori hiyerarşisi ihlali` | SuraGL (kademe 4) önce UI (kademe 9) yazılmış | Önce Data → Gameplay → ... → SuraGL sırası izlenmeli |
| `Malzeme uygulanmıyor` | `.suragl.material.pbr` önce model spawn olmalı | Önce `.model.spawn`, sonra `.suragl.material.pbr` |

---

## 2. Hata Örnekleri ve Düzeltmeleri

### Hata 1: Init Eksikliği

**Yanlış:**
```
.suragl.set.camera/ana_kamera
.suragl.render.frame
```

**Doğru:**
```
.suragl.init
.suragl.set.camera/ana_kamera
.suragl.render.frame
```

### Hata 2: Işık Sıralaması

**Yanlış:**
```
.suragl.light.set.color/lamba/255/255/255
.suragl.add.light/lamba/0/0/0
```

**Doğru:**
```
.suragl.add.light/lamba/0/0/0
.suragl.light.set.color/lamba/255/255/255
```

### Hata 3: Model Pozisyonu Önce Spawn

**Yanlış:**
```
.surascript.3d.move/kutu_01/0/0/0
.surascript.3d.spawn.cube/kutu_01
```

**Doğru:**
```
.surascript.3d.spawn.cube/kutu_01
.surascript.3d.move/kutu_01/0/0/0
```

### Hata 4: Kategori Hiyerarşisi

**Yanlış:**
```
.ui.show_message/Merhaba
.suragl.init
.suragl.render.frame
```

**Doğru:**
```
.suragl.init
.suragl.render.frame
.ui.show_message/Merhaba
```

---

## 3. SuraGL Kontrol Listesi

Her SuraGL programı yazmadan önce şunları kontrol edin:

- [ ] `.suragl.init` ilk komut olarak yazıldı mı?
- [ ] `.suragl.set.camera` ile kamera seçildi mi?
- [ ] `.surascript.3d.camera.pos` ve `.look` ayarlandı mı?
- [ ] Işık eklendi mi (`.suragl.add.light`)?
- [ ] Render karesi çağrıldı mı (`.suragl.render.frame`)?
- [ ] Döngü başlatıldı mı (`.suragl.run.loop/60`)?
- [ ] Kategori hiyerarjisi takip edildi mi (veri → oyun → dünya → suragl → ui → runtime)?
- [ ] Malzeme ataması önce model spawn'dan sonra mı yapıldı?
