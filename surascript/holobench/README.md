# HoloBench — Bağımsız & Bilimsel Benchmark Suite
**Lead Architect & Creator:** Supra  
**Mimari & Tasarım:** Supra  
**Telif Hakları:** © 2026 Sura Project  

---

## 🎯 Vizyon ve Tarafsızlık İlkeleri

HoloBench, **SuraScript** ve **SuraNative** dahil olmak üzere modern programlama dilleri ve çalışma zamanları (run-time) arasında **tamamen tarafsız, tekrarlanabilir, bilimsel ve bağımsız** bir performans kıyaslama sistemi sunmak amacıyla geliştirilmiştir.

### ⚖️ Tarafsızlık Kuralları
1. **Özdeş Donanım:** Bütün sistemler aynı CPU, RAM ve işletim sistemi ortamında çalıştırılır.
2. **Özdeş Algoritmalar:** Her dil için aynı veri yapıları, aynı döngü derinlikleri ve birebir özdeş matematiksel algoritmalar kullanılır.
3. **Optimizasyon Seffaflığı:** Bütün derleyici bayrakları (`-O3`, `-O ReleaseFast`, `-C opt-level=3`, `--tiered-pgo` vb.) açıkça listelenir ve eşit derecede agresif optimizasyon uygulanır.
4. **Isınma & İstatistik:** Her test öncesinde CPU önbellek ve JIT ısınması (warmup) yapılır; ardından ölçümler en az 10 kez tekrarlanarak Medyan, Ortalama, Min, Max ve Standart Sapma hesaplanır.
5. **Doğruluk Sağlama Toplamı (Checksum):** Her test çalıştırmasında derleyicilerin ölü kod elemesini (DCE - Dead Code Elimination) engellemek ve işlem doğruluğunu garanti etmek için deterministik sağlama toplamı (Checksum) doğrulanır.
6. **Kritik Koşul (Rule #5):** SuraNative'in daha hızlı çıkması zorunlu değildir. Gerçek sonuç neyse olduğu gibi raporlanır. Amaç Sura Script'i olduğundan hızlı göstermek değil, gerçek performans sınırlarını ölçmektir.

---

## 🔬 Karşılaştırılan 11 Sistem (13 Araç Zinciri)

| Sistem / Çalışma Zamanı | Derleyici / Sürüm | Kategori | Optimizasyon Bayrakları |
| :--- | :--- | :--- | :--- |
| **SuraNative (C23)** | SuraNative C23 Core / Clang 22 | Yerel Derleme | `-target x86_64-windows-gnu -O3 -flto -march=native -s` |
| **SuraNative (Zig)** | SuraNative Zig 0.17 Core | Yerel Derleme | `-O ReleaseFast -target x86_64-windows-gnu` |
| **C23** | Clang 22 (via Zig CC) | Yerel Derleme | `-target x86_64-windows-gnu -O3 -flto -march=native -s` |
| **C++20** | Clang++ 22 (via Zig CXX) | Yerel Derleme | `-target x86_64-windows-gnu -O3 -flto -std=c++20 -march=native -s` |
| **Zig** | Zig 0.17.1 | Yerel Derleme | `-O ReleaseFast -target x86_64-windows-gnu` |
| **Rust** | rustc 1.99.1 | Yerel Derleme | `-C opt-level=3 -C codegen-units=1` |
| **Go** | Go 1.23.2 | Yerel / GC | `-ldflags="-s -w"` |
| **C# (.NET 8)** | .NET SDK 8.0 (RyuJIT) | Yönetilen JIT | `-c Release --tiered-pgo` |
| **Java** | OpenJDK 21 (HotSpot Server) | Yönetilen JIT | `-server -XX:+TieredCompilation` |
| **JavaScript (Node.js)** | Node.js v24.22.1 (V8 Engine) | JIT Scripting | TurboFan JIT |
| **Python** | CPython 3.12.10 | Yorumlamalı | Bytecode Interpreter |
| **Lua 5.4** | PUC-Rio Lua 5.4.7 | Yorumlamalı | Bytecode VM |
| **LuaJIT** | LuaJIT 2.1.0-beta3 | Tracing JIT | `-O3 Tracing JIT` |

---

## 📊 11 Benchmark Kategorisi

1. `01_cpu_primes`: **CPU İşlem Performansı** — Sieve of Eratosthenes ile 2.000.000'a kadar asal sayı eleği (148.933 asal sayı).
2. `02_math_mandelbrot`: **Matematiksel Hesaplamalar** — 400x400 çözünürlükte çift duyarlıklı (64-bit float) Mandelbrot kümesi hesaplaması (100 iterasyon).
3. `03_opcode_vm`: **Opcode Yürütme Hızı** — 8 yazmaçlı sanal makine üzerinde 2.000.000 buyruklu dinamik kayıt yönlendirmesi ve aritmetik/mantık işlemi.
4. `04_tight_loop`: **Döngü Performansı** — 50.000.000 döngü adımlı bit düzeyinde kaydırma, XOR ve tamsayı akümülatörü.
5. `05_memory_alloc`: **Bellek Tahsisi & Yıkımı** — 18 derinlikli tam ikili ağaç üzerinde 524.287 düğüm tahsisi, özyinelemeli toplamı ve bellek iadesi.
6. `06_ram_footprint`: **RAM Tüketimi & Ayak İzi** — 10.000.000 elemanlı tamsayı dizisi stresi ve Win32 PSAPI ile Peak Working Set RSS (MB) ölçümü.
7. `07_file_io`: **Dosya Okuma / Yazma** — 10 MB ikili veri bloğunun diske yazılması, fsync ile boşaltılması, okunması ve FNV-1a 32-bit sağlama toplamı.
8. `08_simd_vector`: **SIMD Vektör Performansı** — 1.000.000 elemanlı tek duyarlıklı (32-bit float) iki vektörün iç çarpımı (10 geçiş).
9. `09_astar_pathfinding`: **A\* Yol Bulma** — 80x40 boyutlarında engelli labirent haritasında kaynaktan hedefe en kısa yol BFS/A* simülasyonu (100 geçiş).
10. `10_entity_physics`: **Entity & Fizik Hesaplamaları** — 4.000 oyun varlığının yerçekimi, hız, Euler entegrasyonu ve sınır yansıması ile 100 çerçeve simülasyonu.
11. `11_multithreading`: **Çoklu İş Parçacığı** — 4 thread ile 8.000.000 elemanlık veri kümesinde paralel haritalama ve indirgeme (map-reduce).

---

## 🚀 Çalıştırma

### 1. Kolay Başlatıcı (Tek Tıkla)
Proje kök dizinindeki `start_holobench.bat` dosyasına çift tıklayın veya terminalden çalıştırın:
```cmd
start_holobench.bat
```

### 2. Python Komut Satırı Seçenekleri
```bash
# Tam kıyaslama testi (10 tekrar, 2 ısınma)
python holobench/runner/holobench.py --passes 10 --warmup 2

# Hızlı kıyaslama testi (3 tekrar, 1 ısınma)
python holobench/runner/holobench.py --passes 3 --warmup 1

# Yalnızca belirli kategorileri çalıştırma
python holobench/runner/holobench.py --categories 01_cpu_primes 02_math_mandelbrot

# Bütün sistemleri yeniden derleme
python holobench/runner/holobench.py --build
```

---

## 📈 Raporlama Çıktıları

Her çalıştırma sonrasında sonuçlar otomatik olarak `holobench/results/` dizinine kaydedilir:
- `holobench_results.json`: Makine tarafından okunabilir detaylı istatistikler ve telemetri verileri.
- `holobench_results.csv`: Excel, R veya Python Pandas ile analiz edilebilir ham veri tablosu.
- `holobench_report.md`: GitHub Flavored Markdown formatında profesyonel sıralama ve özet tablosu.
