# Güvenlik Mimarisi — Shadow Memory, ProjectSecurity, SecuritySandbox (Derin İnceleme)

**Modül:** `surascript/engine/security.py`  
**Kategori:** 1 (Güvenlik / Veri)  
**Amaç:** AI'nın SuraScript güvenlik katmanını öğrenebilmesi, hassas veriyi koruyabilmesi ve güvenli kod yürütme yapabilmesi.

---

## 1. Genel Güvenlik Katmanları

SuraScript 6 ana güvenlik katmanına sahiptir:

| Katman | Sınıf | İşlev |
|--------|-------|-------|
| 1 | `ShadowMemory` | XOR-obfuscated RAM koruması (Cheat Engine karşıtı) |
| 2 | `ProjectSecurity` | PBKDF2/HMAC DRM şifreleme |
| 3 | `SafeMathEvaluator` | AST-tabanlı güvenli matematik (eval karşıtı) |
| 4 | `PathSanitizer` | Dosya yolu traversal koruması |
| 5 | `NetworkGuard` | SSRF / file:// koruması |
| 6 | `SecuritySandbox` | Merkezi güvenlik politikası denetleyici |

---

## 2. ShadowMemory — XOR Obfuscated RAM

Hassas değerler (can, para, envanter) plain text olarak bellekte tutulmaz. XOR ile şifrelenir.

### Çalışma Mantığı

```
Değer = 100 (can)
Anahtar = rastgele 30-bit sayı (örnek: 54321)
Şifrelenmiş = 100 XOR 54321 = 54321 ^ 100
Bellekte = (şifrelenmiş_değer, anahtar, veri_tipi) çifti saklanır
```

Okunurken tekrar XOR ile şifre çözülür.

### Örnek Kullanım

```
LABEL security_setup

# Canı güvenli belleğe yaz
.data.memory.secure/hp,100
.data.memory.secure/gold,500

# Güvenli bellekten oku
.data.memory.secure/get/hp
.data.memory.secure/get/gold

# Cheat Engine karşıtı: değer bellekte plain text olarak görünmez
EXIT
```

---

## 3. SafeMathEvaluator — Güvenli Matematik

`eval()` yerine AST (Abstract Syntax Tree) tabanlı bir çözücü kullanılır. Kod enjeksiyonu (code injection) imkansızdır.

### Desteklenen İşlemler

| İşlem | Sembol |
|-------|--------|
| Toplama | `+` |
| Çıkarma | `-` |
| Çarpma | `*` |
| Bölme | `/` |
| Kuvvet | `^` |
| Parantez | `()` |

### Örnek

```
.safe_eval_math/(100 + 50) * 2 - 10
# Dönüş: 290
```

---

## 4. PathSanitizer — Güvenli Dosya Yolu

`../` (directory traversal) saldırılarını engeller. Tüm dosya işlemleri proje köküne sınırlıdır.

### Örnek

```
.resolve_safe_path/../../etc/passwd
# Hata: Güvenlik ihlali, erişim engellendi

.resolve_safe_path/saves/slot1.json
# Başarılı: Proje içindeki dosya
```

---

## 5. SecuritySandbox — Merkezi Denetleyici

OS komutları, panoya erişim ve ağ işlemleri burada denetlenir.

| İşlem | İzin Durumu | Komut |
|-------|-------------|-------|
| OS komutu çalıştır | Kısıtlı (sadece beyaz liste) | `.os.run.cmd` |
| Panoya yazma | İzinli | `.app.clipboard.copy` |
| Ağ isteği | İzinli (HTTPS) | `.web.api.get` |
| Dosya silme | Kısıtlı | `.file.delete` |

---

## 6. Hata Tespiti — Güvenlik

| Hata | Nedeni | Çözüm |
|------|--------|-------|
| Güvenlik ihlali | Yalıtılmış dosya erişimi | `resolve_safe_path` kullan |
| Sandbox kısıtlaması | Yasaklı komut | Beyaz listedeki komutu kullan |
| XOR anahtar çakışması | Aynı değişken iki kez yazıldı | Önce sil, sonra yaz |

---

## 7. AI İçin Hızlı Komut Rehberi (Güvenlik)

```
.data.memory.secure/<anahtar>/<değer>
.data.memory.secure/get/<anahtar>
.data.memory.secure/delete/<anahtar>
.data.encrypt.write/<dosya>/<içerik>
.data.decrypt.read/<dosya>
.safe_eval_math/<ifade>
.resolve_safe_path/<yol>
.validate_safe_url/<url>
.security.sandbox.status
.os.run.cmd/<komut>  # Kısıtlı
```
