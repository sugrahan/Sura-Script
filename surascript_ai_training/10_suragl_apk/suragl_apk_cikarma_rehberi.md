# SuraGL 3D Motorundan Gerçek Android APK Çıkarma Rehberi

**Motor:** SuraScript 2027.01 (Genesis Edition)  
**Bileşen:** SuraGL (SuraScript 3D Render Motoru)  
**Yazar:** Supra  
**Amaç:** Bir AI'nin SuraGL tabanlı bir projeyi nasıl gerçek APK olarak paketleyip imzalayacağını öğrenebilmesi.

---

## 1. Genel Bakış

SuraScript, SuraGL 3D motoruyla birlikte **gerçek, yüklenebilir Android APK paketleri** üretebilir. Bu işlem `surascript/editor/apk_builder.py` modülü tarafından yürütülür.

APK çıkarma işlemi şu çıktıları üretir:

1. **Gerçek installable Android APK (`.apk`)** — Dalvik DEX, multi-density mipmap simgeleri, manifest ve debug imzası ile.
2. **Tam Android Studio / Gradle kaynak projesi** — Native derleme için hazır.
3. **Buildozer mobile specifikasyonu (`buildozer.spec`)** — Linux/WSL/CI yapıları için.

---

## 2. APK Oluşturma Akışı (`apk_builder.py`)

### Adım 1: Paket Adını Temizlemek

Oyun ismi, Android uyumlu paket ismine dönüştürülür (Türkçe karakterler temizlenir, boşluklar kaldırılır).

```python
sanitize_package_name(raw_name: str) -> str
```

### Adım 2: Klasör Yapısını Oluşturmak

Çıktı klasörü şu standart Android yapısına sahiptir:

```
output/
├── app/
│   ├── src/
│   │   └── main/
│   │       ├── AndroidManifest.xml
│   │       ├── java/com/supra/...
│   │       ├── res/
│   │       │   ├── values/
│   │       │   │   ├── strings.xml
│   │       │   │   └── styles.xml
│   │       │   └── mipmap-*/ic_launcher.png
│   │       └── assets/
│   │           └── surascript/...
│   └── build.gradle
├── build.gradle (proje kökü)
├── gradle.properties
└── settings.gradle
```

### Adım 3: Simgeleri Oluşturmak (Multi-DPI)

Android standart simge yoğunlukları oluşturulur:

| Yoğunluk | Boyut |
|----------|-------|
| mipmap-mdpi | 48×48 |
| mipmap-hdpi | 72×72 |
| mipmap-xhdpi | 96×96 |
| mipmap-xxhdpi | 144×144 |
| mipmap-xxxhdpi | 192×192 |

Her yoğunluk için iki simge üretilir:
- `ic_launcher.png` (kare)
- `ic_launcher_round.png` (daire/alpha maskeli)

SuraScript'in kendi retro oyuncu kalkan-kılıç ikonu kullanılır veya proje ikonu yüklenir.

### Adım 4: Android Manifest

`AndroidManifest.xml` şunları içerir:
- Paket adı (`com.supra.<proje_adi>`)
- Aktivite bildirimi
- İzinler (internet, depolama vb.)
- Uygulama simgesi ve teması

### Adım 5: Kaynak ve Varlık Kopyalama

SuraScript kaynak kodu (`surascript/` paketi), varlıklar (`assets/`) ve SuraGL shader'ları APK'ın `assets/` altına kopyalanır.

### Adım 6: Gradle ve Derleme

- `build.gradle`: Android eklentisi, SDK sürümü, dependencies.
- `gradle.properties`: JVM bellek ayarları.
- `settings.gradle`: Modül tanımı.

Gradle ile native derleme yapılarak `.apk` üretilir. İmzalama debug anahtarıyla yapılır (production için ayrı anahtar gerekir).

### Adım 7: Buildozer Spec (`buildozer.spec`)

Linux/WSL/CI ortamlarında derleme için Buildozer yapılandırması üretilir.

---

## 3. APK İçinde SuraGL Nasıl Çalışır?

APK içindeki SuraGL bileşenleri:

| Dosya/Klasör | İşlev |
|--------------|-------|
| `assets/surascript/engine/suragl/` | SuraGL motoru (kamera, gbuffer, shaders, ışıklandırma, model yükleyici) |
| `assets/surascript/engine/engine_2d.py` | 2D fallback render |
| `assets/surascript/engine/commands.py` | Komut hub'ı (Sura Script komutları) |
| `assets/surascript/engine/runner.py` | Interpreter ve oyun döngüsü |
| `assets/surascript/engine/renderer.py` | ANSI/2D render |

SuraGL 3D sahnesi, APK'nın `assets/` içinden yüklenir ve çalışır. `gl_shaders.py`, `model_loader.py`, `suragl_engine.py` gibi dosyalar APK içinde paketlenir.

---

## 4. AI İçin Hızlı Rehber

```
# APK çıkarma adımları (mantıksal sıralama):
1. Proje adı belirle → sanitize_package_name()
2. Klasör yapısını oluştur (app/src/main/...)
3. AndroidManifest.xml yaz
4. Multi-DPI simgeler üret (mipmap-mdpi → xxxhdpi)
5. SuraScript kaynak kodunu assets/ kopyala
6. build.gradle / gradle.properties / settings.gradle yaz
7. Gradle ile derle → .apk üret
8. Debug anahtarıyla imzala
9. (İsteğe bağlı) buildozer.spec üret
```

---

## 5. Dosya Referansı

- `surascript/editor/apk_builder.py` — APK export motoru (1128 satır)
- `surascript/editor/exe_builder.py` — Windows EXE export motoru
- `surascript/editor/swift_builder.py` — Apple/iOS export motoru
- `dist/com.supra.game_android_studio/` — Örnek Android Studio projesi (repo içinde)
