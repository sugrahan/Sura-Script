# HoloBench — SuraScript Kıyaslama (Benchmark) Çalışma Mantığı

**Araç:** HoloBench — SuraScript Studio Grafiksel Kıyaslama Arayüzü  
**Yazar:** Supra  
**Amaç:** Bir AI'nin HoloBench'in nasıl çalıştığını, arkasında neler döndüğünü ve nasıl sonuç ürettiğini anlayabilmesi.

---

## 1. Genel Mimari

HoloBench, SuraScript ve SuraNative'in karşılaştırıldığı, Rust, C23, C++, Go, C#, Java, JS, Python, Lua, LuaJIT gibi dillerle kıyaslandığı bir kıyaslama stüdyosudur.

### Klasör Yapısı

```
surascript/holobench/
├── gui.py                    # Grafiksel arayüz (tkinter)
├── runner/
│   ├── holobench.py          # Ana kıyaslama koşucusu
│   └── hardware_info.py      # Donanım ve derleyici algılama
├── benchmarks/
│   ├── BenchAll.java
│   ├── bench_all.js
│   ├── bench_all.py
│   └── csharp/               # C# projesi (BenchCSharp.csproj)
├── results/
│   └── holobench_results.json
├── test_holobench.py
└── holobench_results.json
```

---

## 2. Kıyaslama Kategorileri

HoloBench şu 18 kategoride test yapar:

| No | Kategori | Açıklama |
|----|----------|----------|
| 01 | `01_cpu_primes` | CPU Asal Sayı Hesaplama |
| 02 | `02_math_mandelbrot` | Mandelbrot kümesi (hesap yoğun matematik) |
| 03 | `03_opcode_vm` | Opcode Sanal Makine |
| 04 | `04_tight_loop` | Sıkı döngü performansı |
| 05 | `05_memory_alloc` | Bellek tahsisi testi |
| 06 | `06_ram_footprint` | RAM ayak izi |
| 07 | `07_file_io` | Dosya giriş/çıkış |
| 08 | `08_simd_vector` | SIMD vektör işlemleri |
| 09 | `09_astar_pathfinding` | A* yol bulma algoritması |
| 10 | `10_entity_physics` | Varlık ve fizik simülasyonu |
| 11 | `11_multithreading` | Çoklu iş parçacığı |
| 12 | `12_ecs_performance` | ECS (10K/50K/100K varlık) |
| 13 | `13_collision_detection` | Çarpışma algılama (AABB / Spatial) |
| 14 | `14_skeletal_animation` | İskelet animasyonu |
| 15 | `15_draw_call_prep` | Draw call hazırlama ve culling |
| 16 | `16_scene_graph` | Sahne grafiği |
| 17 | `17_asset_memory` | Asset & Bellek LRU önbelleği |
| 18 | `18_game_frametime` | Oyun sahnesi FPS / P99 |

---

## 3. Çalışma Mantığı (Arkasındaki Döngü)

### Adım 1: Donanım ve Derleyici Algılama (`hardware_info.py`)

Kıyaslamadan önce sistem bilgileri toplanır:

- İşletim sistemi, mimari (arm64-v8a, x86_64 vb.)
- Python sürümü
- İşlemci ismi, fiziksel/mantıkalı çekirdek sayısı
- RAM miktarı (GB)
- Kurulu derleyiciler (JDK, Go, Zig, Rust/Cargo, C++, C# vb.)

Windows üzerinde PowerShell ile WMI sorgusu yapılarak detaylı CPU/RAM bilgisi alınır.

### Adım 2: Kategori Seçimi (`gui.py`)

Kullanıcı (veya AI) hangi kategorilerin çalıştırılacağını seçer. Varsayılan olarak hepsi etkindir.

`CATEGORIES` listesi, her kategori için bir kimlik ve görsel ad tanımlar.

### Adım 3: Kıyaslama Koşucusu (`runner/holobench.py`)

Seçilen her kategori için:
1. Benim dili ile (SuraScript/SuraNative) kod çalıştırılır.
2. Rakip diller (Rust, C++, Go, C#, Java, JS, Python, Lua, LuaJIT) ile aynı test çalıştırılır.
3. Süre, bellek kullanımı, CPU oranı ölçülür.
4. Sonuçlar `holobench_results.json` dosyasına kaydedilir.

### Adım 4: Sonuç Raporlama

Sonuçlar JSON formatında `results/holobench_results.json` ve `holobench_results.json` dosyalarına yazılır. GUI üzerinden görselleştirilir.

---

## 4. AI İçin Hızlı Rehber

```
# HoloBench nasıl çalıştırılır (mantıksal sıralama):
1. hardware_info.py → sistem ve derleyici bilgilerini topla
2. gui.py → kategori seç (veya hepsini seç)
3. runner/holobench.py → her kategori için SuraScript ve rakip dilleri koş
4. Sonuçları results/holobench_results.json'a kaydet
5. Performans karşılaştırması yap (FPS, süre, RAM, CPU)
```

---

## 5. Örnek Sonuç Biçimi

```json
{
  "category": "09_astar_pathfinding",
  "surascript_ms": 12.4,
  "rust_ms": 8.1,
  "cpp_ms": 7.9,
  "python_ms": 45.2,
  "ram_mb": 48.5,
  "fps": 58.3,
  "p99_ms": 18.7
}
```
