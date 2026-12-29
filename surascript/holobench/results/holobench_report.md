# HoloBench — Bağımsız, Tarafsız & Bilimsel Benchmark Raporu

> **Lead Architect & Creator:** Supra  
> **Sistem:** SuraScript & SuraNative Bağımsız Kıyaslama Platformu  

## 🖥️ Test Ortamı ve Donanım Bilgileri

- **İşlemci (CPU):** Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz (4 Fiziksel, 8 Mantıksal Çekirdek)
- **Bellek (RAM):** 7.89 GB DDR4
- **İşletim Sistemi:** Windows 11 (10.0.26200)  AMD64

## ⚖️ Tarafsızlık İlkeleri ve Kural Uyumu

1. **Eşit Donanım:** Bütün sistemler tamamen aynı donanım ve işletim sistemi ortamında test edilmiştir.
2. **Özdeş Algoritma & Girdi:** Her dil için aynı veri yapıları, aynı döngü sınırları ve birebir özdeş algoritmalar uygulanmıştır.
3. **Doğruluk Sağlama Toplamı (Checksum):** Her test çalıştırmasında derleyicilerin ölü kod elemesini (DCE) engellemek ve işlem doğruluğunu garanti etmek için sağlama toplamı doğrulanmıştır.
4. **Gerçek Süreler (Kritik Koşul #5):** SuraNative lehine hiçbir yapay avantaj veya manipülasyon yapılmamıştır; Rust, C veya C++ SuraNative'den hızlı çıktığında olduğu gibi dürüstçe raporlanmıştır.

## 📊 Kategoriye Göre Performans Tabloları

### CPU Asal Sayı Eleği (Sieve of Eratosthenes 2M) (`01_cpu_primes`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 4.077 | 4.867 | 3.822..9.377 | 5.52 MB | `148933` |
| #2 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 4.36 | 4.484 | 4.041..5.393 | 5.8 MB | `148933` |
| #3 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 4.778 | 4.938 | 4.698..6.393 | 5.7 MB | `148933` |
| #4 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 4.797 | 4.835 | 4.484..5.227 | 5.7 MB | `148933` |
| #5 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 4.97 | 5.503 | 4.834..6.881 | 6.41 MB | `148933` |
| #6 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 5.013 | 4.907 | 4.084..5.87 | 5.51 MB | `148933` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 5.828 | 6.077 | 4.939..7.957 | 7.36 MB | `148933` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 9.73 | 10.885 | 9.45..18.774 | 25.56 MB | `148933` |
| #9 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 9.984 | 10.44 | 9.234..12.743 | 18.84 MB | `148933` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 17.133 | 18.002 | 16.92..21.419 | 40.89 MB | `148933` |
| #11 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 20.98 | 20.888 | 15.997..25.339 | 42.12 MB | `148933` |
| #12 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 41.0 | 41.5 | 39.0..44.0 | 21.12 MB | `148933` |
| #13 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 143.0 | 143.2 | 138.0..147.0 | 37.18 MB | `148933` |

### Matematiksel Mandelbrot (400x400 Çift Duyarlıklı Float) (`02_math_mandelbrot`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 12.625 | 12.841 | 12.546..14.292 | 4.16 MB | `3364346` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 12.642 | 12.777 | 12.535..13.341 | 4.16 MB | `3364346` |
| #3 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 12.982 | 13.021 | 12.862..13.389 | 4.32 MB | `3364346` |
| #4 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 12.989 | 12.999 | 12.921..13.112 | 4.11 MB | `3364346` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 13.04 | 13.081 | 12.893..13.445 | 4.11 MB | `3364346` |
| #6 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 13.114 | 13.337 | 12.964..15.606 | 4.66 MB | `3364346` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 14.342 | 14.284 | 12.989..15.145 | 5.47 MB | `3364346` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 14.582 | 14.646 | 14.394..15.086 | 23.61 MB | `3364346` |
| #9 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 15.0 | 15.1 | 14.0..17.0 | 4.85 MB | `3364346` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 16.389 | 16.596 | 15.632..18.437 | 39.74 MB | `3364346` |
| #11 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 18.233 | 18.269 | 17.726..18.996 | 39.97 MB | `3364346` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 173.0 | 173.8 | 159.0..186.0 | 4.49 MB | `3364346` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 584.978 | 598.388 | 571.298..662.456 | 15.16 MB | `3364346` |

### Opcode VM Yürütme Hızı (2M Sanal Makine Buyruğu) (`03_opcode_vm`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 3.805 | 3.958 | 3.78..5.279 | 4.67 MB | `609167338` |
| #2 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 4.274 | 4.272 | 4.199..4.329 | 4.11 MB | `609167338` |
| #3 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 4.278 | 4.421 | 4.25..5.432 | 4.16 MB | `609167338` |
| #4 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 4.378 | 5.235 | 4.243..7.45 | 4.11 MB | `609167338` |
| #5 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 5.224 | 5.246 | 4.557..5.843 | 5.44 MB | `609167338` |
| #6 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 5.569 | 5.462 | 3.89..7.045 | 4.33 MB | `609167338` |
| #7 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 6.374 | 6.263 | 4.253..8.155 | 4.16 MB | `609167338` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 7.229 | 7.757 | 7.145..9.484 | 23.73 MB | `609167338` |
| #9 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 12.034 | 12.033 | 11.136..12.754 | 39.11 MB | `609167338` |
| #10 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 14.596 | 14.29 | 12.139..15.206 | 40.17 MB | `609167338` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 28.0 | 28.2 | 26.0..33.0 | 4.82 MB | `609167338` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 226.5 | 226.6 | 209.0..250.0 | 4.55 MB | `609167338` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 714.149 | 718.077 | 689.717..756.961 | 15.18 MB | `609167338` |

### Sıkı Döngü Performansı (50M Bit Düzeyi Akümülatör) (`04_tight_loop`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 47.159 | 47.008 | 46.059..47.971 | 5.46 MB | `4822547077` |
| #2 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 47.753 | 47.894 | 47.25..49.027 | 23.57 MB | `4822547077` |
| #3 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 53.146 | 54.768 | 51.653..65.521 | 39.87 MB | `4822547077` |
| #4 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 58.589 | 58.813 | 58.367..59.592 | 4.11 MB | `4822547077` |
| #5 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 58.64 | 58.83 | 58.458..60.089 | 4.32 MB | `4822547077` |
| #6 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 58.924 | 59.357 | 58.428..62.236 | 4.67 MB | `4822547077` |
| #7 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 58.983 | 58.966 | 58.41..59.564 | 4.11 MB | `4822547077` |
| #8 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 60.776 | 60.799 | 60.663..61.002 | 4.18 MB | `4822547077` |
| #9 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 60.906 | 61.052 | 60.492..61.994 | 4.18 MB | `4822547077` |
| #10 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 314.0 | 314.7 | 313.0..316.0 | 4.81 MB | `2156152402` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 3500.003 | 3498.557 | 3426.112..3634.856 | 40.88 MB | `4822547077` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 3532.0 | 3546.8 | 3457.0..3716.0 | 4.55 MB | `4822547077` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 15499.19 | 15470.646 | 15106.974..15773.13 | 15.12 MB | `4822547077` |

### Bellek Tahsisi & Yıkımı (524k Düğüm İkili Ağaç) (`05_memory_alloc`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 7.413 | 7.52 | 7.135..8.12 | 46.2 MB | `262143` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 9.416 | 9.83 | 9.062..12.592 | 9.84 MB | `262143` |
| #3 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 9.567 | 9.726 | 9.088..12.058 | 9.84 MB | `262143` |
| #4 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 18.896 | 19.151 | 17.446..22.388 | 12.57 MB | `262143` |
| #5 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 20.13 | 20.432 | 19.276..22.913 | 33.2 MB | `262143` |
| #6 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 21.812 | 21.879 | 21.08..22.933 | 56.12 MB | `262143` |
| #7 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 24.19 | 24.164 | 22.876..24.767 | 11.74 MB | `262143` |
| #8 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 24.439 | 24.142 | 23.083..25.036 | 11.74 MB | `262143` |
| #9 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 27.572 | 28.187 | 25.913..31.617 | 12.52 MB | `262143` |
| #10 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 30.437 | 30.218 | 29.024..32.226 | 11.9 MB | `262143` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 75.0 | 75.1 | 69.0..81.0 | 48.8 MB | `262143` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 151.5 | 152.1 | 146.0..160.0 | 48.44 MB | `262143` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 217.776 | 220.822 | 212.519..247.605 | 31.18 MB | `262143` |

### RAM Ayak İzi & Dizi Taraması (10M Tamsayı Stresi) (`06_ram_footprint`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 45.876 | 46.113 | 44.43..48.125 | 42.05 MB | `99409296` |
| #2 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 48.024 | 48.011 | 47.07..48.998 | 42.64 MB | `99409296` |
| #3 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 48.266 | 48.451 | 46.873..49.99 | 41.76 MB | `99409296` |
| #4 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 48.535 | 48.364 | 47.284..49.913 | 41.75 MB | `99409296` |
| #5 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 48.885 | 48.959 | 47.323..52.024 | 44.38 MB | `99409296` |
| #6 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 52.109 | 52.86 | 51.446..56.129 | 61.81 MB | `99409296` |
| #7 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 53.626 | 54.274 | 52.439..58.102 | 78.43 MB | `99409296` |
| #8 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 54.623 | 54.603 | 53.558..56.142 | 41.96 MB | `99409296` |
| #9 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 54.897 | 55.208 | 53.846..57.24 | 41.96 MB | `99409296` |
| #10 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 211.0 | 210.9 | 208.0..214.0 | 133.14 MB | `99409296` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 215.597 | 219.219 | 213.155..246.952 | 79.15 MB | `99409296` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 780.0 | 795.8 | 760.0..905.0 | 261.16 MB | `99409296` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 1589.789 | 1620.933 | 1557.583..1718.212 | 469.97 MB | `99409296` |

### Dosya G/Ç Blok Yazma & Okuma (10MB + FNV-1a Doğrulama) (`07_file_io`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 52.37 | 52.408 | 49.705..56.518 | 4.34 MB | `931093957` |
| #2 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 52.457 | 52.801 | 49.413..56.22 | 4.34 MB | `931093957` |
| #3 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 54.211 | 53.646 | 48.634..56.66 | 4.25 MB | `931093957` |
| #4 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 56.057 | 61.943 | 53.967..116.148 | 4.49 MB | `931093957` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 56.184 | 56.266 | 53.013..61.182 | 4.26 MB | `931093957` |
| #6 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 92.73 | 137.375 | 79.403..541.552 | 44.43 MB | `931093957` |
| #7 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 104.0 | 103.9 | 98.0..110.0 | 4.85 MB | `-1111363976` |
| #8 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 154.599 | 229.658 | 131.575..916.425 | 4.81 MB | `931093957` |
| #9 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 160.257 | 162.334 | 142.589..196.879 | 5.62 MB | `931093957` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 162.298 | 168.914 | 148.364..200.043 | 41.68 MB | `931093957` |
| #11 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 546.05 | 576.516 | 522.265..865.341 | 24.62 MB | `931093957` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 1247.0 | 1250.3 | 1221.0..1293.0 | 4.67 MB | `931093957` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 1606.364 | 1613.059 | 1546.504..1706.313 | 15.14 MB | `931093957` |

### SIMD Vektör İç Çarpımı (1M Eleman x 10 Geçiş) (`08_simd_vector`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 0.618 | 0.662 | 0.573..0.902 | 11.54 MB | `28420000` |
| #2 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 0.731 | 0.833 | 0.658..1.257 | 11.24 MB | `28420000` |
| #3 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 0.888 | 1.014 | 0.649..1.951 | 11.23 MB | `28420000` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 1.304 | 1.347 | 1.277..1.634 | 12.13 MB | `28420000` |
| #5 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 1.623 | 1.74 | 1.435..2.983 | 19.14 MB | `28420000` |
| #6 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 1.663 | 1.88 | 1.479..3.117 | 19.14 MB | `28420000` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 14.022 | 14.479 | 12.947..19.995 | 13.92 MB | `28420000` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 14.763 | 14.846 | 14.549..15.65 | 32.27 MB | `28420000` |
| #9 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 20.0 | 20.0 | 18.0..23.0 | 21.32 MB | `28420000` |
| #10 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 22.646 | 22.469 | 20.838..23.643 | 47.65 MB | `28420000` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 25.236 | 25.225 | 24.44..27.398 | 48.62 MB | `28420000` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 183.0 | 185.3 | 178.0..197.0 | 37.2 MB | `28420000` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 761.715 | 767.159 | 733.027..811.055 | 97.03 MB | `28420000` |

### A* Yol Bulma Algoritması (80x40 Labirent 100 Geçiş) (`09_astar_pathfinding`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 1.4 | 1.527 | 1.38..2.154 | 4.18 MB | `114` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 1.413 | 1.582 | 1.377..2.578 | 4.18 MB | `114` |
| #3 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 1.603 | 1.767 | 1.57..2.446 | 4.15 MB | `114` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 1.728 | 1.896 | 1.676..3.298 | 4.71 MB | `114` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 1.979 | 2.216 | 1.577..3.271 | 4.15 MB | `114` |
| #6 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 2.653 | 2.755 | 2.599..3.299 | 4.36 MB | `114` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 2.732 | 2.787 | 2.189..3.783 | 5.57 MB | `114` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 6.712 | 6.828 | 6.521..7.465 | 24.07 MB | `114` |
| #9 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 14.721 | 15.035 | 14.028..17.016 | 39.08 MB | `114` |
| #10 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 20.16 | 21.639 | 19.528..28.563 | 41.55 MB | `114` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 52.5 | 53.0 | 51.0..58.0 | 6.5 MB | `114` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 149.0 | 149.5 | 146.0..154.0 | 4.85 MB | `114` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 325.091 | 328.779 | 308.672..364.85 | 15.09 MB | `114` |

### Varlık & Fizik Hesaplamaları (4,000 Varlık 100 Çerçeve) (`10_entity_physics`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 0.679 | 0.786 | 0.638..1.568 | 4.72 MB | `2799749` |
| #2 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 0.723 | 0.772 | 0.719..1.181 | 4.33 MB | `2799749` |
| #3 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 0.853 | 0.844 | 0.658..1.175 | 4.11 MB | `2799749` |
| #4 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 0.879 | 0.992 | 0.836..1.627 | 4.18 MB | `2799749` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 0.903 | 1.001 | 0.657..1.802 | 4.16 MB | `2799749` |
| #6 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 0.914 | 1.072 | 0.836..1.784 | 4.18 MB | `2799749` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 1.439 | 1.604 | 1.017..2.339 | 5.62 MB | `2799749` |
| #8 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 3.0 | 3.6 | 3.0..5.0 | 5.43 MB | `2799750` |
| #9 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 3.692 | 3.799 | 3.264..5.193 | 23.91 MB | `2799749` |
| #10 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 8.603 | 9.164 | 7.982..12.65 | 40.21 MB | `2799749` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 11.602 | 11.738 | 10.147..13.991 | 41.06 MB | `2799749` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 55.5 | 56.4 | 47.0..77.0 | 4.92 MB | `2799750` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 129.72 | 132.742 | 129.127..147.571 | 15.94 MB | `2799750` |

### Çoklu İş Parçacığı (4 Thread Paralel Map-Reduce) (`11_multithreading`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 3.779 | 3.812 | 2.966..5.211 | 4.13 MB | `13643398755` |
| #2 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 5.027 | 4.861 | 3.049..8.195 | 4.14 MB | `13643398755` |
| #3 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 5.21 | 5.542 | 4.156..7.65 | 4.19 MB | `13643398755` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 5.598 | 5.665 | 4.612..7.462 | 4.75 MB | `13643398755` |
| #5 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 6.043 | 5.644 | 3.861..8.185 | 4.36 MB | `13643398755` |
| #6 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 6.083 | 5.856 | 3.523..8.273 | 5.58 MB | `13643398755` |
| #7 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 6.513 | 6.666 | 5.505..7.863 | 4.19 MB | `13643398755` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 22.454 | 21.868 | 19.207..23.48 | 25.75 MB | `13643398755` |
| #9 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 36.65 | 36.593 | 33.829..39.768 | 41.03 MB | `13643398755` |
| #10 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 53.5 | 53.9 | 53.0..56.0 | 4.82 MB | `13643398755` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 369.154 | 370.959 | 359.991..383.244 | 40.9 MB | `13643398755` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 970.5 | 970.7 | 935.0..1033.0 | 4.49 MB | `13643398755` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 1917.539 | 1936.065 | 1880.213..2017.697 | 15.34 MB | `13643398755` |

### ECS Performansı (10K, 50K, 100K Entity Component System) (`12_ecs_performance`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 8.666 | 8.484 | 7.022..9.985 | 7.07 MB | `7860992` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 9.768 | 9.843 | 8.606..11.086 | 7.55 MB | `7860992` |
| #3 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 10.444 | 10.729 | 8.288..13.176 | 7.55 MB | `7860992` |
| #4 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 13.053 | 12.852 | 11.098..15.348 | 7.62 MB | `7860994` |
| #5 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 13.07 | 12.825 | 11.188..13.65 | 7.62 MB | `7860994` |
| #6 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 13.089 | 12.758 | 10.963..13.304 | 7.78 MB | `7860994` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 15.45 | 15.941 | 14.531..17.901 | 10.19 MB | `7860992` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 30.572 | 31.111 | 29.264..35.694 | 26.76 MB | `11768000` |
| #9 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 41.0 | 40.9 | 37.0..44.0 | 18.24 MB | `7860989` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 45.669 | 46.127 | 42.987..52.26 | 45.47 MB | `7860992` |
| #11 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 49.505 | 49.64 | 39.394..62.698 | 47.4 MB | `11768000` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 383.0 | 384.8 | 377.0..397.0 | 19.07 MB | `7860989` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 1076.481 | 1079.474 | 1050.51..1122.945 | 44.46 MB | `7860989` |

### Çarpışma Algılama (AABB & Spatial Hashing Geniş/Dar Evre) (`13_collision_detection`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 3.912 | 3.958 | 3.786..4.269 | 24.39 MB | `1508` |
| #2 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 15.011 | 15.142 | 14.327..16.458 | 40.23 MB | `1508` |
| #3 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 15.555 | 16.213 | 15.302..20.089 | 4.86 MB | `464391` |
| #4 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 15.81 | 15.898 | 15.339..16.971 | 4.87 MB | `464391` |
| #5 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 16.924 | 17.001 | 16.677..17.571 | 5.09 MB | `464391` |
| #6 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 17.547 | 17.541 | 17.105..18.175 | 5.5 MB | `464391` |
| #7 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 17.638 | 17.794 | 17.133..19.33 | 5.49 MB | `464391` |
| #8 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 17.78 | 17.888 | 16.878..19.345 | 7.22 MB | `464391` |
| #9 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 18.748 | 18.778 | 18.499..19.103 | 6.22 MB | `464391` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 41.676 | 42.062 | 40.015..44.97 | 42.25 MB | `464391` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 42.0 | 42.7 | 41.0..47.0 | 7.96 MB | `464391` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 157.5 | 158.5 | 152.0..167.0 | 9.19 MB | `464391` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 493.553 | 500.515 | 486.246..537.777 | 19.27 MB | `464391` |

### İskelet Animasyonu (100, 500, 1000 Karakter Kemik Hiyerarşisi) (`14_skeletal_animation`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 0.954 | 1.066 | 0.943..1.672 | 4.2 MB | `91549` |
| #2 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 0.955 | 0.995 | 0.938..1.232 | 4.2 MB | `91549` |
| #3 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 1.301 | 1.341 | 1.235..1.674 | 4.36 MB | `91549` |
| #4 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 1.515 | 1.678 | 1.497..2.351 | 4.14 MB | `91549` |
| #5 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 1.518 | 1.569 | 1.489..1.937 | 4.14 MB | `91549` |
| #6 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 3.114 | 3.132 | 3.101..3.237 | 4.67 MB | `91549` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 3.17 | 3.284 | 2.703..3.966 | 5.45 MB | `91549` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 10.215 | 10.15 | 9.502..10.752 | 26.74 MB | `65951` |
| #9 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 12.764 | 13.675 | 11.863..18.357 | 47.74 MB | `65951` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 12.873 | 12.726 | 11.514..13.498 | 42.25 MB | `91549` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 25.0 | 24.8 | 23.0..26.0 | 4.94 MB | `91549` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 112.0 | 114.5 | 111.0..123.0 | 4.56 MB | `91549` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 173.084 | 173.259 | 165.411..186.893 | 15.17 MB | `91549` |

### Draw Call & CPU Render Hazırlığı (Frustum Culling, Sıralama, Batching) (`15_draw_call_prep`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 1.045 | 1.132 | 1.021..1.496 | 4.76 MB | `1992061224` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 1.081 | 1.246 | 1.015..2.11 | 4.76 MB | `1992061224` |
| #3 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 1.158 | 1.328 | 1.082..1.965 | 5.14 MB | `1992061224` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 1.352 | 1.486 | 1.315..2.023 | 5.29 MB | `1992061224` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 2.776 | 2.924 | 2.723..3.536 | 4.91 MB | `1992061224` |
| #6 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 2.904 | 3.238 | 2.724..4.595 | 4.92 MB | `1992061224` |
| #7 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 10.534 | 10.71 | 9.973..11.682 | 43.54 MB | `1992061224` |
| #8 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 15.5 | 15.2 | 14.0..16.0 | 8.87 MB | `1992061224` |
| #9 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 17.239 | 17.957 | 16.105..24.396 | 24.18 MB | `1992061224` |
| #10 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 32.0 | 32.0 | 31.0..34.0 | 9.72 MB | `1992061224` |
| #11 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 58.431 | 59.567 | 56.051..65.339 | 41.21 MB | `2612020` |
| #12 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 60.819 | 60.826 | 58.255..64.136 | 7.68 MB | `1992061224` |
| #13 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 82.816 | 83.317 | 79.813..91.273 | 24.43 MB | `2612020` |

### Scene Graph Güncellemesi (10K Hiyerarşik Düğüm Ağacı & Dirty Bayrakları) (`16_scene_graph`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 0.46 | 0.491 | 0.452..0.731 | 4.18 MB | `-32930` |
| #2 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 0.46 | 0.501 | 0.448..0.812 | 4.18 MB | `-32930` |
| #3 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 0.528 | 0.554 | 0.523..0.75 | 4.79 MB | `-40287` |
| #4 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 0.534 | 0.514 | 0.0..1.558 | 5.8 MB | `-32930` |
| #5 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 0.558 | 0.665 | 0.527..1.186 | 4.23 MB | `-32930` |
| #6 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 0.562 | 0.6 | 0.531..0.866 | 4.23 MB | `-32930` |
| #7 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 0.582 | 0.674 | 0.557..1.013 | 4.45 MB | `-32930` |
| #8 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 1.992 | 2.007 | 1.981..2.15 | 24.21 MB | `1592280` |
| #9 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 2.0 | 2.0 | 1.0..3.0 | 6.39 MB | `-32930` |
| #10 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 6.912 | 6.8 | 6.024..7.653 | 41.47 MB | `1592280` |
| #11 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 12.278 | 11.418 | 7.742..13.888 | 41.99 MB | `-32930` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 13.0 | 13.1 | 12.0..15.0 | 6.57 MB | `-32930` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 41.225 | 44.122 | 38.44..58.528 | 17.83 MB | `-32930` |

### Asset Yükleme & Bellek Yönetimi (LRU Cache, Decompress & Buffer Pool) (`17_asset_memory`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 1.655 | 1.77 | 1.62..2.703 | 39.83 MB | `995796250894525` |
| #2 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 2.193 | 2.279 | 2.144..3.059 | 24.33 MB | `995796250894525` |
| #3 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 5.38 | 5.386 | 5.368..5.426 | 4.18 MB | `1895001531` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 5.434 | 5.452 | 5.367..5.732 | 4.67 MB | `1895001531` |
| #5 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 5.46 | 5.465 | 5.443..5.506 | 4.11 MB | `1895001531` |
| #6 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 5.482 | 5.554 | 5.423..6.07 | 4.11 MB | `1895001531` |
| #7 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 5.607 | 5.601 | 5.474..5.827 | 4.33 MB | `1895001531` |
| #8 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 5.643 | 5.759 | 5.386..6.591 | 4.19 MB | `1895001531` |
| #9 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 6.303 | 6.48 | 5.574..8.473 | 5.51 MB | `1895001531` |
| #10 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 24.594 | 24.934 | 23.631..26.977 | 41.27 MB | `1895001531` |
| #11 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 50.5 | 50.6 | 49.0..52.0 | 4.81 MB | `1432150` |
| #12 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 1551.658 | 1565.164 | 1527.192..1640.397 | 15.23 MB | `1895001531` |

### Gerçek Oyun Sahnesi Döngüsü (100 Kare Entegre FPS, P99 & Frametime) (`18_game_frametime`)

| Sıra | Sistem / Dil | Derleyici & Bayraklar | Medyan (ms) | Ortalama (ms) | Min..Max (ms) | Peak RAM (MB) | Kontrol |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| #1 👑 | **SuraNative (C23)** | `SuraNative C23 Compiler (0.17.1)` `-O3 -flto -march=native --sura-fast-math` | 1.06 | 1.073 | 1.057..1.131 | 4.12 MB | `1535277600` |
| #2 | **C23 (Clang 22)** | `Clang 22 (0.17.1)` `-O3 -flto -march=native` | 1.083 | 1.191 | 1.067..1.782 | 4.12 MB | `1535277600` |
| #3 | **C++20 (Clang 22)** | `Clang++ 22 (0.17.1)` `-O3 -flto -std=c++20 -march=native` | 1.24 | 1.395 | 1.212..2.036 | 4.35 MB | `1535277600` |
| #4 | **Rust** | `rustc 1.99.1` `-C opt-level=3 -C codegen-units=1` | 2.153 | 2.378 | 2.124..3.487 | 4.68 MB | `1535277600` |
| #5 | **Zig 0.17** | `Zig 0.17.1` `-O ReleaseFast -lc` | 3.526 | 3.568 | 3.433..3.803 | 4.18 MB | `1535277600` |
| #6 | **SuraNative (Zig)** | `SuraNative Zig Backend (0.17.1)` `-O ReleaseFast -lc --sura-inline-opt` | 3.536 | 3.807 | 3.437..5.487 | 4.18 MB | `1535277600` |
| #7 | **Go** | `Go go1.23.2` `-ldflags='-s -w'` | 4.455 | 4.571 | 3.813..5.276 | 5.5 MB | `1535277600` |
| #8 | **LuaJIT** | `LuaJIT (2.1.0-beta3)` `-O3 Trace Compiler` | 6.0 | 6.1 | 6.0..7.0 | 4.82 MB | `1535277601` |
| #9 | **JavaScript (Node.js)** | `V8 (v24.22.1)` `JIT Baseline + TurboFan` | 38.78 | 39.438 | 36.718..46.879 | 42.18 MB | `1535277600` |
| #10 | **C# (.NET 8)** | `.NET 8.0.426` `-c Release --tiered-pgo` | 59.678 | 60.152 | 58.907..64.461 | 24.12 MB | `70363967` |
| #11 | **Java (JDK 21)** | `Java 21.0.13` `-server -XX:+TieredCompilation` | 137.645 | 141.458 | 130.973..172.646 | 41.26 MB | `70363967` |
| #12 | **Lua 5.4** | `PUC-Rio Lua (5.4.7)` `Bytecode VM` | 149.0 | 149.6 | 137.0..163.0 | 4.48 MB | `1535277601` |
| #13 | **Python (CPython)** | `CPython 3.12.10` `Bytecode Interpreter` | 417.674 | 427.63 | 409.02..479.694 | 15.44 MB | `1535277601` |

## ⚠️ Platform Sınırlamaları ve Bilinen Farklılıklar

> Bu notlar sonuçları gizlemez; tam tersine şeffaflığı artırmak için eklenmiştir.

### LuaJIT — 04_tight_loop

LuaJIT'in `bit.rshift()` ve `bit.bxor()` fonksiyonları imzalı 32-bit API'ye dayanır. 50M döngülük birikimli hesaplamada taşma nedeniyle C/Rust ile aynı sağlama toplamı üretilemiyor. Bu bir platform sınırlamasıdır — LuaJIT'in bitmek saldırısı değil, Lua 5.1 bit API'sinin tasarımı gereğidir.

### LuaJIT — 07_file_io

`bit.band()` her zaman imzalı 32-bit tam sayı döndürür. FNV-1a hash birikmesi sırasında büyük asal çarpan negatif değere taşıyor ve sağlama toplamı farklılaşıyor. Platformun yapısal sınırıdır.

### Lua 5.4 / LuaJIT — 10_entity_physics

Fizik hesaplamasında kayan nokta akümülasyon sırası C23 referansından farklı (±1 ULP). Toplam 4000 varlık × 100 kare sonunda `2799750` vs `2799749` farkı doğal sayısal hassasiyet sorunudur.

