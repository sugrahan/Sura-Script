# Güvenlik Kilidi — Tam Referans

**Modül:** `surascript/security_shield/`  
**Kategori:** 1 (DATA / Güvenlik)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraScript güvenlik mimarisinin tüm katmanlarını, komutlarını ve kurallarını derinlemesine öğrenmek.

---

## 1. Genel Mimari

SuraScript güvenlik katmanı 9 modül ve 6 ana güvenlik katmanından oluşur. Varsayılan olarak **fail-closed** (güvenli kapanma) politica sahiptir.

### Modül Listesi

| Dosya | Bileşen | Açıklama |
|-------|---------|----------|
| `core.py` | Security Core | Merkezi güvenlik politikası, default-deny, audit log |
| `hardware_bridge.py` | HW Security Bridge | Platform güvenlik yetenekleri (DPAPI, CNG, TPM, Keychain, AndroidKeyStore) |
| `file_guard.py` | File Guard | Dosya format versiyonlama, şema integrite, AEAD zorunluluğu |
| `runtime_guard.py` | Runtime Guard | Plugin imza doğrulama, sandboxed çalıştırma |
| `ai_gate.py` | AI Gate | AI-proje veri sınırı, read-only varsayılan, secret redaction |
| `ide_guard.py` | IDE Guard | Harici IDE kilidi, foreign workspace tespiti |
| `security_lab.py` | Security Lab | Kriptografik, dosya, AI gate, runtime guard doğrulama |
| `trust_manager.py` | Trust Manager | Ed25519 imza, publisher kimliği, iptal listesi |
| `vault.py` | Vault | AES-256-GCM, Argon2id, HKDF, Ed25519, anahtar yaşam döngüsü |

---

## 2. Güvenlik Katmanları

| Katman | Bileşen | İşlev |
|--------|---------|-------|
| 1 | `ShadowMemory` | XOR-obfuscated RAM koruması (Cheat Engine karşıtı) |
| 2 | `ProjectSecurity` | PBKDF2/HMAC DRM şifreleme |
| 3 | `SafeMathEvaluator` | AST-tabanlı güvenli matematik (eval karşıtı) |
| 4 | `PathSanitizer` | Dosya yolu traversal koruması |
| 5 | `NetworkGuard` | SSRF / file:// koruması |
| 6 | `SecuritySandbox` | Merkezi güvenlik politikası denetleyici |

---

## 3. Dosya Formatları — `.sart`, `.sproj`, `.sreplay`, vb.

Desteklenen 10 native format:

| Uzantı | İsim | Kategori | Binary |
|--------|------|----------|--------|
| `.ss` | SuraScript Source | Geliştirme | Hayır |
| `.sart` | Sura Artificial Runtime Tree | Geliştirme | Hayır |
| `.sproj` | Sura Project | Geliştirme | Hayır |
| `.sreplay` | Sura Replay | Debugging & Analiz | Evet |
| `.sprof` | Sura Profiler | Debugging & Analiz | Evet |
| `.strace` | Sura Trace | Debugging & Analiz | Hayır |
| `.sdiag` | Sura Diagnostics | Debugging & Analiz | Hayır |
| `.sbench` | Sura Benchmark | Debugging & Analiz | Hayır |
| `.sassert` | Sura Assertions | Debugging & Analiz | Hayır |
| `.ssnap` | Sura Snapshot | Debugging & Analiz | Evet |

---

## 4. AI Gate — AI ile Veri Sınırı

AI sistemleri proje verilerine kısıtlı erişim kazanır:

| Kural | Açıklama |
|-------|----------|
| Default-deny | Projeye geniş AI erişimi varsayılan olarak yoktur |
| Explicit file selection | `allow_file` / `set_allowed_files` ile dosya seçilmeli |
| Read-only default | Yazma işlemleri insan onayı ile aşamalıdır |
| Secret isolation | Vault anahtarları, şifreleme anahtarları, credential'lara erişim yok |
| Secret redaction | API anahtarları, private key'ler AI gönderiminden önce kaldırılır |
| Transmission approval | Dış aktarım için açık onay gerekir |
| OS isolation | AI çalışanları izole subprocess'te çalıştırılır |
| Output validation | AI ürettiği çıktı güvenilmez olarak değerlendirilir |

### Yasaklı Dosya Kalıpları

```
.keystore, .store_kek, .shsb_soft, credentials.enc.json,
vault_registry.json, keys_store.json, shield_policy.json,
sura_shield_audit.jsonl, trusted_publishers.json,
component_pins.json, .sura_exclusive.lock, id_rsa, id_ed25519
```

### Yasaklı Uzantılar

`.pem, .key, .p12, .pfx, .jks, .keystore, .env`

---

## 5. Vault — Şifreleme ve Anahtar Yönetimi

### Kriptografik Primitivler

| Primitive | Açıklama |
|-----------|----------|
| AES-256-GCM | Kimliklendirilmiş şifreleme |
| Argon2id | Anahtar türetme (KDF) |
| HKDF-SHA-256 | Alt anahtar türetme |
| SHA-256 | Hash |
| Ed25519 | Dijital imza |
| CSPRNG | Kriptografik rastgelelik |

### SURAVAULT1 Format

| Özellik | Değer |
|---------|-------|
| Magic | `SURAVAULT` |
| Format Version | 1 |
| Cipher | AES-256-GCM |
| KDF | Argon2id |
| Chunk Size | 1 MiB (varsayılan) |

---

## 6. Security Lab — Doğrulama Suite'i

5 kategori, çoklu doğrulama kontrolü:

| Kategori | Kontrol Sayısı |
|----------|---------------|
| Kriptografi | AES-256-GCM KAT, HKDF KAT, Argon2id, Ed25519, rotasyon, kurtarma |
| Dosya Güvenliği | Bozuk etiket, sürüm, düşürme, malformed schema reddi |
| AI Gate | Yetkisiz read reddi, keystore izolasyonu, secret redaction, human write gate, OS izolasyonu, egress SSRF bloğu |
| Runtime Guard | İmzasız plugin reddi, iptal edilmiş publisher reddi, manifest izni kontrolü, izole çalıştırma |
| Güvenilirlik | Yedekleme/kurtarma doğrulama, redacted audit log |

---

## 7. Trust Manager — Ed25519 İmza ve Publisher Kimliği

| İşlem | Açıklama |
|-------|----------|
| Publisher kaydı | `PublisherRecord` (id, isim, public_key, trusted, revoked) |
| İmza doğrulama | Ed25519 public key ile doğrulama |
| İptal listesi | `revoked_hashes` listesi |
| Bileşen pinleme | SHA-256 component integrity pins |

---

## 8. Runtime Guard — Plugin Sandbox

| İzin | Açıklama |
|------|----------|
| `fs_read_plugin_dir` | Eklenti dizini okuma |
| `fs_write_plugin_temp` | Eklenti geçici yazma |
| `net_egress_allowlist` | Ağ çıkışına izin verilenler listesi |
| `compute_only` | Sadece hesaplama |

---

## 9. IDE Guard — Harici IDE Kilidi

| Özellik | Açıklama |
|---------|----------|
| Host tespiti | VS Code, Cursor, Windsurf, PyCharm, Visual Studio, Zed, Sublime, Notepad++ engeli |
| Foreign workspace tespiti | `.code-workspace`, `.vs/`, foreign `.vscode/launch.json` tespiti |
| Pencere denetimi | Win32 `EnumWindows` ile harici IDE pencere denetimi |
| Hata kullanımı | `.vscode/settings.json`, `.vscode/tasks.json` ile otomatik hata uyarısı |
| Dosya ilişkilendirmesi | `.sproj`, `.sreplay`, `.sprof`, `.strace`, `.sdiag`, `.sbench`, `.sassert`, `.ssnap`, `.sart`, `.ss` |

---

## 10. Güvenlik Komut Özeti

| Komut | Açıklama |
|-------|----------|
| `.data.memory.secure/<anahtar>/<deger>` | Güvenli bellek yazma |
| `.data.memory.secure/get/<anahtar>` | Güvenli bellek okuma |
| `.data.encrypt.write/<dosya>/<icerik>` | Şifreli yazma |
| `.data.decrypt.read/<dosya>` | Şifresi çözülmüş okuma |
| `.safe_eval_math/<ifade>` | Güvenli matematik |
| `.resolve_safe_path/<yol>` | Güvenli yol çözümü |
| `.validate_safe_url/<url>` | Güvenli URL doğrulama |
| `.security.sandbox.status` | Sandbox durumu |
