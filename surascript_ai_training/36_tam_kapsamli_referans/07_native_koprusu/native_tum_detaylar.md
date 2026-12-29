# Native Köprüsü — Tam Referans

**Modül:** `surascript/native/`  
**Kategori:** 4 (Engine / 3D)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** SuraScript native köprüsünün tüm dosyalarını ve çalışma mantığını öğrenmek.

---

## 1. Dosya Listesi

| Dosya | Açıklama |
|-------|----------|
| `suranative.h` | C başlık dosyası |
| `suranative.zig` | Zig kaynak dosyası |
| `suranative_main.c` | C ana kaynak dosyası |
| `suranative_vm.c` | C sanal makine kaynak dosyası |
| `surascript_core.dll` | Windows dinamik kitaplık |
| `surascript_native.exe` | Windows native çalıştırılabilir |
| `surascript_zig.exe` | Zig native çalıştırılabilir |
| `surascript_zig.pdb` | Zig hata ayıklama dosyası |

---

## 2. SuraNative VM — Sanal Makine

SuraNative VM, SuraScript kodunu derlenen bir sanal makinedir. C ve Zig dillerinde yazılmıştır.

### Mimari

```
SuraScript (.ss) → Lexer/Parser → Bytecode → SuraNative VM → Makine Kodu
```

### Temel İşlemler

| İşlem | Açıklama |
|-------|----------|
| Bytecode yorumlama | SuraScript bytecode'unu yorumlar |
| Bellek yönetimi | Bellek tahsisi ve serbest bırakma |
| Çağrı yığını | Fonksiyon çağrı yığını yönetimi |
| Çöp toplayıcı | Bellek temizleme |

---

## 3. C ABI Köprüsü

SuraNative, C ABI (Application Binary Interface) üzerinden diğer dillerle iletişim kurar.

### Fonksiyon İmzaları

```c
// SuraNative başlatma
void suranative_init();

// SuraScript kodu çalıştırma
int suranative_run(const char* script_path);

// Değişken okuma
double suranative_get_var(const char* name);

// Değişken yazma
void suranative_set_var(const char* name, double value);

// Komut çalıştırma
int suranative_execute_cmd(const char* cmd);
```

---

## 4. Zig Entegrasyonu

Zig dili ile SuraNative entegrasyonu sağlanır. Zig'in C ile uyumluluğu sayesinde doğrudan C fonksiyonları çağrılabilir.

### Zig Örnek Kullanım

```zig
const suranative = @cImport({
    @cInclude("suranative.h");
});

pub fn main() !void {
    suranative.suranative_init();
    suranative.suranative_run("oyun.ss");
}
```

---

## 5. Native Komut Referansı

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.native.init` | Native motoru başlat | `.native.init` |
| `.native.run/<dosya>` | Native kod çalıştır | `.native.run/oyun.ss` |
| `.native.stop` | Native durdur | `.native.stop` |
| `.native.status` | Native durumu | `.native.status` |
| `.native.bridge.load/<kutu>` | C ABI köprüsü yükle | `.native.bridge.load/libsuranative.so` |
