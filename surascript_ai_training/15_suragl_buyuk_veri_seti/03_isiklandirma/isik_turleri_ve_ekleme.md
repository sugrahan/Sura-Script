# SuraGL — Işıklandırma: Işık Türleri ve Ekleme

**Modül:** `.suragl.add.light`, `.suragl.light.set.color`, `.surascript.3d.light.*`  
**Kategori:** 4  
**Amaç:** 3D sahneye ışık kaynakları eklemek, renk, şiddet ve konumunu ayarlamak.

---

## 1. Işık Kaynağı Ekleme — `.suragl.add.light`

Yeni bir ışık kaynağı oluşturur ve sahneye ekler.

```
.suragl.add.light/<isik_adi>/<x>/<y>/<z>
```

**Örnekler:**
```
.suragl.add.light/ana_gunes/10/20/30
.suragl.add.light/odA_isfigi/5/5/5
.suragl.add.light/mum/masada_x/masada_y/masada_z
```

**Parametreler:**
- `isik_adi`: Benzersiz tanımlayıcı (ör: `ana_gunes`, `mum_01`)
- `x, y, z`: Işığın 3D uzaydaki konumu

**Açıklama:** Komut çalıştırıldığında, belirtilen konumda bir ışık kaynağı oluşturulur. Varsayılan olarak beyaz ışık verir.

---

## 2. Işık Rengi Ayarlama — `.suragl.light.set.color`

Mevcut bir ışık kaynağının rengini değiştirir.

```
.suragl.light.set.color/<isik_adi>/<r>/<g>/<b>
```

**Örnekler:**
```
.suragl.light.set.color/ana_gunes/255/255/255   # Beyaz gün ışığı
.suragl.light.set.color/odA_isfigi/255/100/50   # Sıcak sarı-kırmızı
.suragl.light.set.color/mavi_lambayi/0/0/255     # Mavi lambay
.suragl.light.set.color/yesil_mum/0/255/0        # Yeşil mum
```

**Parametreler:**
- `r`: Kırmızı (0-255)
- `g`: Yeşil (0-255)
- `b`: Mavi (0-255)

---

## 3. 3D Güneş Işığı — `.surascript.3d.light.sun`

Yönlü güneş ışığı ekler (tüm sahneyi eşit şekilde aydınlatır, gölge oluşturur).

```
.surascript.3d.light.sun/<x>/<y>/<z>
```

**Örnekler:**
```
.surascript.3d.light.sun/1/1/1
.surascript.3d.light.sun/-1/0.5/-1
.surascript.3d.light.sun/0/1/0
```

**Açıklama:** Bu komut, bir yönlü ışık (directional light) oluşturur. `x, y, z` ışığın yön vektörüdür. Örnekte `1/1/1`, ışığın sağa, yukarı ve öne doğru geldiğini gösterir.

---

## 4. Işık Türleri Karşılaştırması

| Tür | Komut | Kullanım Alanı | Gölge | Renk Ayarlı |
|-----|-------|----------------|-------|-------------|
| Nokta ışığı | `.suragl.add.light` | Lamba, mum, diversion | Evet | `.suragl.light.set.color` |
| Yönlü güneş | `.surascript.3d.light.sun` | Gök studyosu, dış mekan | Evet | Hayır (beyaz) |
| Ortam ışığı | `.suragl.set.fog` + renk | Genel ortam | Hayır | Fog ile |

---

## 5. Tam Örnek: Odalar Işıklandırması

```
LABEL odal_isigi

# Tavan lambası (sıcak beyaz)
.suragl.add.light/tavan_lambasi/0/4/0
.suragl.light.set.color/tavan_lambasi/255/240/200

# Kenar lambası (serin mavi)
.suragl.add.light/kenar_lambasi/3/2/3
.suragl.light.set.color/kenar_lambasi/200/220/255

# Masa mumu (kırmızı-sarı)
.suragl.add.light/masa_mumu/1/1/1
.suragl.light.set.color/masa_mumu/255/150/50

# Dışarıdan gelen güneş ışığı
.surascript.3d.light.sun/1/1/0

# Render et
.suragl.render.frame
.suragl.run.loop/60

EXIT
```

---

## 6. Hata Tespiti — Işıklandırma

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Işık görünmüyor | `.suragl.add.light` çağrılmamış | Önce ışık eklenmeli |
| Rengi değişmiyor | `.suragl.light.set.color` önce `.suragl.add.light` olmalı | Sıralama kontrol et |
| Sahne çok karanlık | Işık yok veya şiddet düşük | `.suragl.add.light` ekle, güneş ışığı ekle |
