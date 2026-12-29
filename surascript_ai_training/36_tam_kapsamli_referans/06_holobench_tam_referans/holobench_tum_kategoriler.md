# Holobench — Tam Kıyaslama Referansı

**Modül:** `surascript/holobench/`  
**Kategori:** 10 (Runtime & System)  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** HoloBench kıyaslama sisteminin tüm kategorilerini, komutlarını ve çalışma mantığını öğrenmek.

---

## 1. Genel Bakış

HoloBench, SuraScript ve SuraNative'in karşılaştırıldığı, Rust, C23, C++, Go, C#, Java, JS, Python, Lua, LuaJIT gibi dillerle kıyaslandığı bir kıyaslama stüdyosudur.

### Klasör Yapısı

```
surascript/holobench/
├── gui.py                    # Grafiksel arayüz
├── runner/
│   ├── holobench.py          # Ana kıyaslama koşucusu
│   └── hardware_info.py      # Donanım ve derleyici algılama
├── benchmarks/
│   ├── BenchAll.java
│   ├── bench_all.js
│   ├── bench_all.py
│   └── csharp/               # C# projesi
├── results/
│   └── holobench_results.json
├── test_holobench.py
└── holobench_results.json
```

---

## 2. Kıyaslama Kategorileri (18 Adet)

| No | Kategori Kimliği | Açıklama |
|----|-----------------|----------|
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

## 3. Çalışma Mantığı

### 3.1 Adım 1: Donanım Algılama

`hardware_info.py` ile sistem bilgileri toplanır:
- İşletim sistemi, mimari
- Python sürümü
- İşlemci ismi, çekirdek sayısı
- RAM miktarı
- Kurulu derleyiciler

### 3.2 Adım 2: Kategori Seçimi

`gui.py` ile hangi kategorilerin çalıştırılacağı seçilir.

### 3.3 Adım 3: Kıyaslama Koşumu

`runner/holobench.py` ile her kategori için SuraScript ve rakip dilleri koşulur.

### 3.4 Adım 4: Sonuç Raporlama

Sonuçlar `results/holobench_results.json` dosyasına kaydedilir.

---

## 4. Komut Referansı

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.holobench.run/<kategori>` | Belirli kategoriyi çalıştır | `.holobench.run/09_astar_pathfinding` |
| `.holobench.run.all` | Tüm kategorileri çalıştır | `.holobench.run.all` |
| `.holobench.report/<dosya>` | Rapor oluştur | `.holobench.report/sonuc.json` |
| `.holobench.compare/<dil1>/<dil2>` | İki dili karşılaştır | `.holobench.compare/surascript,rust` |
| `.holobench.hardware.info` | Donanım bilgisi | `.holobench.hardware.info` |

---

## 5. Örnek Sonuç Formatı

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

---

## 6. Rakip Diller

| Dil | Kullanım Alanı |
|-----|---------------|
| Rust | Sistem programlama, yüksek performans |
| C23 | Modern C, düşük seviye |
| C++ | Nesne yönelimli, oyun motorları |
| Go | Concurrency, ağ programlama |
| C# | .NET ekosistemi, Unity |
| Java | Kurumsal, Android |
| JS | Web, Node.js |
| Python | Betikleme, yapay zeka |
| Lua | Oyun scriptleri |
| LuaJIT | Hızlı Lua |
