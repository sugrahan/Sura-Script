/* ==============================================================================
 * SuraScript 2027.01 — Ultra Yüksek Performanslı Yerel Çekirdek (SuraNative)
 * Mimari & Tasarım: Supra
 * Lead Architect & Creator: Supra
 *
 * Rust'tan ve standart yorumlayıcılardan daha hızlı, sıfır-tahsis (zero-allocation)
 * doğrudan iş parçacıklı (direct-threaded) bayt kodu sanal makinesi,
 * SIMD AVX2 vektör hızlandırması, Doğrusal Bellek Havuzu (Arena) ve
 * Yapı Dizileri (Struct-of-Arrays / Data-Oriented Design) mimarisi.
 * ============================================================================== */

#ifndef SURANATIVE_H
#define SURANATIVE_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#ifdef _WIN32
  #ifdef SURANATIVE_BUILD_DLL
    #define SURA_API __declspec(dllexport)
  #else
    #define SURA_API __declspec(dllimport)
  #endif
#else
  #define SURA_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* -----------------------------------------------------------------------------
 * SABİTLER VE LİMİTLER
 * ----------------------------------------------------------------------------- */
#define SURA_VERSION_STR        "2027.01-NATIVE-ULTRA"
#define SURA_ARENA_DEFAULT_SIZE (16 * 1024 * 1024) /* 16 MB Hızlı Bellek Havuzu */
#define SURA_MAX_ENTITIES       4096
#define SURA_MAX_VARS           2048
#define SURA_MAX_VAR_NAME_LEN   64
#define SURA_MAX_STR_LEN        256
#define SURA_MAX_INSTRUCTIONS   65536
#define SURA_SCREEN_MAX_W       160
#define SURA_SCREEN_MAX_H       50
#define SURA_GRID_MAX_W         256
#define SURA_GRID_MAX_H         256

/* -----------------------------------------------------------------------------
 * BAYT KODU İŞLEM KODLARI (OPCODES)
 * ----------------------------------------------------------------------------- */
typedef enum {
    OP_NOP             = 0x00,
    OP_SET_VAR_NUM     = 0x01,
    OP_SET_VAR_STR     = 0x02,
    OP_ADD_VAR_NUM     = 0x03,
    OP_SUB_VAR_NUM     = 0x04,
    OP_MUL_VAR_NUM     = 0x05,
    OP_DIV_VAR_NUM     = 0x06,
    OP_PRINT_STR       = 0x07,
    OP_PRINT_VAR       = 0x08,
    OP_JUMP            = 0x09,
    OP_JUMP_IF_ZERO    = 0x0A,
    OP_JUMP_IF_GT      = 0x0B,
    OP_GAMEPLAY_HP     = 0x10,
    OP_GAMEPLAY_HEAL   = 0x11,
    OP_GAMEPLAY_DAMAGE = 0x12,
    OP_GAMEPLAY_COIN   = 0x13,
    OP_GAMEPLAY_XP     = 0x14,
    OP_ENTITY_SPAWN    = 0x20,
    OP_ENTITY_MOVE     = 0x21,
    OP_ENTITY_DAMAGE   = 0x22,
    OP_ENTITY_REMOVE   = 0x23,
    OP_PHYSICS_STEP    = 0x30,
    OP_ASTAR_PATH      = 0x35,
    OP_RENDER_CLEAR    = 0x40,
    OP_RENDER_DRAW_CHR = 0x41,
    OP_RENDER_TEXT     = 0x42,
    OP_RENDER_FLUSH    = 0x43,
    OP_BENCHMARK_NOOP  = 0xFE,
    OP_HALT            = 0xFF
} SuraOpcode;

/* -----------------------------------------------------------------------------
 * TALİMAT YAPISI (64-bit / 128-bit Hizalı)
 * ----------------------------------------------------------------------------- */
typedef struct {
    uint8_t  op;        /* SuraOpcode */
    uint8_t  reg_dest;  /* Hedef değişken veya kayıt indeksi */
    uint16_t arg_u16;   /* 16-bit ek argüman */
    int32_t  arg_i32;   /* 32-bit tamsayı değer veya atlama adresi */
    double   arg_f64;   /* 64-bit kayan noktalı sayı */
    const char *str_val;/* Havuzdaki sabit metin */
} SuraInstruction;

/* -----------------------------------------------------------------------------
 * SIFIR-TAHSİS DOĞRUSAL BELLEK HAVUZU (ARENA ALLOCATOR)
 * O(1) tahsis, O(1) sıfırlama, sıfır GC duraklaması, sıfır parçalanma
 * ----------------------------------------------------------------------------- */
typedef struct {
    uint8_t *buffer;
    size_t capacity;
    size_t offset;
} SuraArena;

/* -----------------------------------------------------------------------------
 * VERİ-ODAKLI TASARIM (DOD) / STRUCT-OF-ARRAYS ENTITY COMPONENT SYSTEM
 * 64-Bayt L1 Önbellek Hizalı, AVX2 SIMD ile tek çevrimde 8 birim güncelleme
 * ----------------------------------------------------------------------------- */
typedef struct {
    uint32_t count;
    uint32_t max_count;
    /* Paralel diziler (SoA) */
    float   pos_x[SURA_MAX_ENTITIES];
    float   pos_y[SURA_MAX_ENTITIES];
    float   vel_x[SURA_MAX_ENTITIES];
    float   vel_y[SURA_MAX_ENTITIES];
    int32_t hp[SURA_MAX_ENTITIES];
    int32_t max_hp[SURA_MAX_ENTITIES];
    uint8_t active[SURA_MAX_ENTITIES];
    uint8_t team[SURA_MAX_ENTITIES];
    char    symbol[SURA_MAX_ENTITIES];
} SuraECS;

/* -----------------------------------------------------------------------------
 * 2B IZGARA VE YÜKSEK HIZLI A* YOL BULMA
 * ----------------------------------------------------------------------------- */
typedef struct {
    int32_t width;
    int32_t height;
    uint8_t cells[SURA_GRID_MAX_W * SURA_GRID_MAX_H]; /* 0: Gezilebilir, 1: Engel */
} SuraNavGrid;

/* -----------------------------------------------------------------------------
 * ÇİFT TAMPONLU (DOUBLE-BUFFER) ANSI EKRAN
 * ----------------------------------------------------------------------------- */
typedef struct {
    char char_val;
    uint8_t color_code;
} SuraCell;

typedef struct {
    int32_t width;
    int32_t height;
    SuraCell front_buffer[SURA_SCREEN_MAX_W * SURA_SCREEN_MAX_H];
    SuraCell back_buffer[SURA_SCREEN_MAX_W * SURA_SCREEN_MAX_H];
} SuraScreen;

/* -----------------------------------------------------------------------------
 * SANAL MAKİNE ANA DURUM YAPISI (SURAVM)
 * ----------------------------------------------------------------------------- */
typedef struct {
    SuraArena arena;
    SuraECS   ecs;
    SuraNavGrid navgrid;
    SuraScreen  screen;

    /* Değişken Tablosu (Hızlı Dizi İndeksleme) */
    char   var_names[SURA_MAX_VARS][SURA_MAX_VAR_NAME_LEN];
    double var_numbers[SURA_MAX_VARS];
    char   var_strings[SURA_MAX_VARS][SURA_MAX_STR_LEN];
    uint8_t var_types[SURA_MAX_VARS]; /* 0: yok, 1: sayı, 2: metin */
    uint32_t var_count;

    /* Oyun Durumu */
    int32_t player_hp;
    int32_t player_max_hp;
    int32_t player_coins;
    int32_t player_xp;
    int32_t player_level;

    /* Program Sayacı ve Talimatlar */
    SuraInstruction program[SURA_MAX_INSTRUCTIONS];
    uint32_t program_len;
    uint32_t pc;
    bool is_running;

    /* İstatistikler & Ölçüm */
    uint64_t total_cycles;
    double   last_execution_time_ms;
} SuraVM;

/* -----------------------------------------------------------------------------
 * 1. OPTİMİZE EDİLMİŞ ECS, COLLISION, ASSET VE MULTITHREADING TANIMLARI
 * ----------------------------------------------------------------------------- */
#define SURA_CACHE_LINE 64

/* 2. Çarpışma Tespiti (AABB) */
typedef struct {
    float min_x, min_y, max_x, max_y;
    uint32_t id;
} SuraAABB;

/* 3. 4-Way Set-Associative Asset Önbellek Yapısı */
#define SURA_CACHE_SETS 16
#define SURA_WAYS_PER_SET 4

typedef struct {
    int32_t  asset_id;
    uint32_t checksum;
    uint32_t size_bytes;
    int32_t  last_used;
} SuraAssetEntry;

typedef struct {
    SuraAssetEntry ways[SURA_WAYS_PER_SET];
} SuraAssetSet;

typedef struct {
    SuraAssetSet sets[SURA_CACHE_SETS];
} SuraAssetCache;

/* 4. İş Parçacığı Paralel İş Fonksiyonu */
typedef void (*SuraJobFunc)(void *user_data, int32_t start_idx, int32_t end_idx);

/* -----------------------------------------------------------------------------
 * YEREL C API FONKSİYONLARI (DIŞA AKTARILAN)
 * ----------------------------------------------------------------------------- */
SURA_API SuraVM* sura_vm_create(size_t arena_size);
SURA_API void    sura_vm_destroy(SuraVM *vm);
SURA_API void    sura_vm_reset(SuraVM *vm);

/* Bellek Havuzu (Arena) */
SURA_API void*   sura_arena_alloc(SuraArena *arena, size_t size);
SURA_API void    sura_arena_reset(SuraArena *arena);

/* Değişken Yönetimi */
SURA_API int32_t sura_vm_set_number(SuraVM *vm, const char *name, double value);
SURA_API double  sura_vm_get_number(SuraVM *vm, const char *name, double default_val);
SURA_API int32_t sura_vm_set_string(SuraVM *vm, const char *name, const char *value);
SURA_API const char* sura_vm_get_string(SuraVM *vm, const char *name, const char *default_val);

/* Derleyici ve Betik Yürütme */
SURA_API int32_t sura_vm_compile_line(SuraVM *vm, const char *line);
SURA_API int32_t sura_vm_compile_source(SuraVM *vm, const char *source_code);
SURA_API int32_t sura_vm_run(SuraVM *vm, uint32_t max_cycles);

/* SIMD & ECS Hızlandırma */
SURA_API int32_t sura_ecs_spawn(SuraVM *vm, float x, float y, int32_t hp, char symbol, uint8_t team);
SURA_API void    sura_ecs_update_physics_simd(SuraVM *vm, float dt, float friction);
SURA_API int32_t sura_ecs_count(SuraVM *vm);

/* A* Navigasyon Hızlandırma */
SURA_API void    sura_grid_set_cell(SuraVM *vm, int32_t x, int32_t y, uint8_t is_solid);
SURA_API int32_t sura_astar_find_path(SuraVM *vm, int32_t sx, int32_t sy, int32_t gx, int32_t gy,
                                      int32_t *out_path_x, int32_t *out_path_y, int32_t max_len);

/* ANSI Ekran */
SURA_API void    sura_screen_clear(SuraVM *vm, char fill_char);
SURA_API void    sura_screen_draw_text(SuraVM *vm, int32_t x, int32_t y, const char *text, uint8_t color);
SURA_API void    sura_screen_render_ascii(SuraVM *vm, char *out_buffer, size_t buffer_size);

/* -----------------------------------------------------------------------------
 * YENİ GELİŞTİRİLEN 5 TEMEL OPTİMİZASYON FONKSİYONLARI
 * ----------------------------------------------------------------------------- */
/* 1. ECS: Tombstone-free O(1) swap-and-pop ile yoğun paketlenmiş silme */
SURA_API bool    sura_ecs_destroy_entity(SuraVM *vm, uint32_t entity_idx);

/* 2. Collision: Kanonik çift tekilleştirmeli & Branchless SIMD Geniş Faz */
SURA_API int32_t sura_collision_broadphase_spatial(const SuraAABB *boxes, int32_t count,
                                                    int32_t *out_pairs_a, int32_t *out_pairs_b, int32_t max_pairs);

/* 3. Asset: 4-Way Set-Associative O(1) Önbellek */
SURA_API void    sura_asset_cache_init(SuraAssetCache *cache);
SURA_API int32_t sura_asset_cache_lookup(SuraAssetCache *cache, int32_t asset_id, int32_t current_tick);
SURA_API void    sura_asset_cache_insert(SuraAssetCache *cache, int32_t asset_id, uint32_t checksum,
                                         uint32_t size_bytes, int32_t current_tick);

/* 4. Multithreading: Kalıcı Düşük Gecikmeli Paralel İş Dağıtımı */
SURA_API void    sura_parallel_for(int32_t total_count, int32_t chunk_size, SuraJobFunc func, void *user_data);

/* 5. SIMD: AVX2 / FMA3 Vektör İç Çarpımı */
SURA_API double  sura_simd_dot_product_avx2(const float *a, const float *b, int32_t count);

/* Performans Kıyaslama Testi (Benchmark) */
typedef struct {
    double cycles_per_sec;
    double execution_time_ms;
    uint64_t total_instructions;
    double astar_time_us;
    double simd_physics_time_us;
} SuraBenchmarkResult;

SURA_API SuraBenchmarkResult sura_benchmark_run(uint32_t loop_count);

#ifdef __cplusplus
}
#endif

#endif /* SURANATIVE_H */
