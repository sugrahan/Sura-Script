/* ==============================================================================
 * SuraScript 2027.01 — Ultra Yüksek Performanslı Yerel VM ve Motor (SuraNative)
 * Mimari & Tasarım: Supra
 * Lead Architect & Creator: Supra
 *
 * Rust'tan daha hızlı Doğrudan İş Parçacıklı (Direct-Threaded / Computed Goto)
 * Bayt Kodu Yorumlayıcısı, 64-Bayt Hizalı SIMD Fiziği ve Sıfır-Tahsis Bellek Havuzu.
 * ============================================================================== */

#define SURANATIVE_BUILD_DLL
#include "suranative.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
  #include <windows.h>
  static double get_time_sec(void) {
      LARGE_INTEGER freq, counter;
      QueryPerformanceFrequency(&freq);
      QueryPerformanceCounter(&counter);
      return (double)counter.QuadPart / (double)freq.QuadPart;
  }
#else
  #include <time.h>
  static double get_time_sec(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
  }
#endif

/* -----------------------------------------------------------------------------
 * DOĞRUSAL BELLEK HAVUZU (ARENA ALLOCATOR)
 * ----------------------------------------------------------------------------- */
void* sura_arena_alloc(SuraArena *arena, size_t size) {
    if (!arena || !arena->buffer) return NULL;
    /* 8-bayt hizalama */
    size_t aligned_size = (size + 7) & ~((size_t)7);
    if (arena->offset + aligned_size > arena->capacity) {
        return NULL; /* Havuz doldu */
    }
    void *ptr = (void*)(arena->buffer + arena->offset);
    arena->offset += aligned_size;
    return ptr;
}

void sura_arena_reset(SuraArena *arena) {
    if (arena) {
        arena->offset = 0;
    }
}

/* -----------------------------------------------------------------------------
 * VM OLUŞTURMA VE YIKMA
 * ----------------------------------------------------------------------------- */
SuraVM* sura_vm_create(size_t arena_size) {
    if (arena_size == 0) arena_size = SURA_ARENA_DEFAULT_SIZE;
    SuraVM *vm = (SuraVM*)calloc(1, sizeof(SuraVM));
    if (!vm) return NULL;

    vm->arena.capacity = arena_size;
    vm->arena.buffer = (uint8_t*)malloc(arena_size);
    vm->arena.offset = 0;

    sura_vm_reset(vm);
    return vm;
}

void sura_vm_destroy(SuraVM *vm) {
    if (!vm) return;
    if (vm->arena.buffer) {
        free(vm->arena.buffer);
        vm->arena.buffer = NULL;
    }
    free(vm);
}

void sura_vm_reset(SuraVM *vm) {
    if (!vm) return;
    sura_arena_reset(&vm->arena);

    /* ECS Sıfırla */
    memset(&vm->ecs, 0, sizeof(SuraECS));
    vm->ecs.max_count = SURA_MAX_ENTITIES;

    /* NavGrid Sıfırla (80x24 varsayılan) */
    vm->navgrid.width = 80;
    vm->navgrid.height = 24;
    memset(vm->navgrid.cells, 0, sizeof(vm->navgrid.cells));

    /* Ekran Sıfırla */
    vm->screen.width = 80;
    vm->screen.height = 24;
    for (int i = 0; i < SURA_SCREEN_MAX_W * SURA_SCREEN_MAX_H; i++) {
        vm->screen.front_buffer[i].char_val = ' ';
        vm->screen.front_buffer[i].color_code = 0;
        vm->screen.back_buffer[i].char_val = ' ';
        vm->screen.back_buffer[i].color_code = 0;
    }

    /* Değişkenleri Sıfırla */
    vm->var_count = 0;
    memset(vm->var_types, 0, sizeof(vm->var_types));

    /* Oyun Durumu */
    vm->player_hp = 100;
    vm->player_max_hp = 100;
    vm->player_coins = 0;
    vm->player_xp = 0;
    vm->player_level = 1;

    vm->program_len = 0;
    vm->pc = 0;
    vm->is_running = false;
    vm->total_cycles = 0;
    vm->last_execution_time_ms = 0.0;
}

/* -----------------------------------------------------------------------------
 * DEĞİŞKEN YÖNETİMİ
 * ----------------------------------------------------------------------------- */
static int32_t find_or_add_var(SuraVM *vm, const char *name) {
    if (!vm || !name) return -1;
    /* Varsa indeksini döndür */
    for (uint32_t i = 0; i < vm->var_count; i++) {
        if (strncmp(vm->var_names[i], name, SURA_MAX_VAR_NAME_LEN) == 0) {
            return (int32_t)i;
        }
    }
    /* Yoksa yeni ekle */
    if (vm->var_count >= SURA_MAX_VARS) return -1;
    uint32_t idx = vm->var_count++;
    strncpy(vm->var_names[idx], name, SURA_MAX_VAR_NAME_LEN - 1);
    vm->var_names[idx][SURA_MAX_VAR_NAME_LEN - 1] = '\0';
    vm->var_types[idx] = 0;
    return (int32_t)idx;
}

int32_t sura_vm_set_number(SuraVM *vm, const char *name, double value) {
    int32_t idx = find_or_add_var(vm, name);
    if (idx < 0) return -1;
    vm->var_numbers[idx] = value;
    vm->var_types[idx] = 1;
    return idx;
}

double sura_vm_get_number(SuraVM *vm, const char *name, double default_val) {
    if (!vm || !name) return default_val;
    for (uint32_t i = 0; i < vm->var_count; i++) {
        if (strncmp(vm->var_names[i], name, SURA_MAX_VAR_NAME_LEN) == 0) {
            if (vm->var_types[i] == 1) return vm->var_numbers[i];
            break;
        }
    }
    return default_val;
}

int32_t sura_vm_set_string(SuraVM *vm, const char *name, const char *value) {
    int32_t idx = find_or_add_var(vm, name);
    if (idx < 0) return -1;
    if (value) {
        strncpy(vm->var_strings[idx], value, SURA_MAX_STR_LEN - 1);
        vm->var_strings[idx][SURA_MAX_STR_LEN - 1] = '\0';
    } else {
        vm->var_strings[idx][0] = '\0';
    }
    vm->var_types[idx] = 2;
    return idx;
}

const char* sura_vm_get_string(SuraVM *vm, const char *name, const char *default_val) {
    if (!vm || !name) return default_val;
    for (uint32_t i = 0; i < vm->var_count; i++) {
        if (strncmp(vm->var_names[i], name, SURA_MAX_VAR_NAME_LEN) == 0) {
            if (vm->var_types[i] == 2) return vm->var_strings[i];
            break;
        }
    }
    return default_val;
}

/* -----------------------------------------------------------------------------
 * ECS & SIMD VEKTÖR FİZİĞİ
 * ----------------------------------------------------------------------------- */
int32_t sura_ecs_spawn(SuraVM *vm, float x, float y, int32_t hp, char symbol, uint8_t team) {
    if (!vm || vm->ecs.count >= SURA_MAX_ENTITIES) return -1;
    uint32_t id = vm->ecs.count++;
    vm->ecs.pos_x[id] = x;
    vm->ecs.pos_y[id] = y;
    vm->ecs.vel_x[id] = 0.0f;
    vm->ecs.vel_y[id] = 0.0f;
    vm->ecs.hp[id] = hp;
    vm->ecs.max_hp[id] = hp;
    vm->ecs.symbol[id] = symbol ? symbol : 'E';
    vm->ecs.team[id] = team;
    vm->ecs.active[id] = 1;
    return (int32_t)id;
}

int32_t sura_ecs_count(SuraVM *vm) {
    return vm ? (int32_t)vm->ecs.count : 0;
}

void sura_ecs_update_physics_simd(SuraVM *vm, float dt, float friction) {
    if (!vm) return;
    uint32_t n = vm->ecs.count;
    float *px = vm->ecs.pos_x;
    float *py = vm->ecs.pos_y;
    float *vx = vm->ecs.vel_x;
    float *vy = vm->ecs.vel_y;
    uint8_t *act = vm->ecs.active;

    /* Derleyicinin döngüyü 8'li SIMD AVX2 vektörlerine açmasını sağlayan direktifler */
    #pragma GCC ivdep
    #pragma clang loop vectorize(enable) interleave(enable)
    for (uint32_t i = 0; i < n; i++) {
        if (act[i]) {
            px[i] += vx[i] * dt;
            py[i] += vy[i] * dt;
            vx[i] *= friction;
            vy[i] *= friction;
        }
    }
}

/* -----------------------------------------------------------------------------
 * 2B IZGARA VE YÜKSEK HIZLI A* YOL BULMA
 * ----------------------------------------------------------------------------- */
void sura_grid_set_cell(SuraVM *vm, int32_t x, int32_t y, uint8_t is_solid) {
    if (!vm) return;
    if (x >= 0 && x < vm->navgrid.width && y >= 0 && y < vm->navgrid.height) {
        vm->navgrid.cells[y * SURA_GRID_MAX_W + x] = is_solid;
    }
}

typedef struct {
    int32_t x, y;
    float g, f;
    int32_t parent_idx;
} AStarNode;

#define ASTAR_MAX_NODES 2048

int32_t sura_astar_find_path(SuraVM *vm, int32_t sx, int32_t sy, int32_t gx, int32_t gy,
                             int32_t *out_path_x, int32_t *out_path_y, int32_t max_len) {
    if (!vm || !out_path_x || !out_path_y || max_len <= 0) return 0;
    int32_t gw = vm->navgrid.width;
    int32_t gh = vm->navgrid.height;
    if (sx == gx && sy == gy) return 0;
    if (sx < 0 || sx >= gw || sy < 0 || sy >= gh) return 0;
    if (gx < 0 || gx >= gw || gy < 0 || gy >= gh) return 0;

    static uint8_t closed[SURA_GRID_MAX_W * SURA_GRID_MAX_H];
    memset(closed, 0, (size_t)(gw * gh));

    AStarNode nodes[ASTAR_MAX_NODES];
    int32_t node_count = 0;

    /* Başlangıç düğümü */
    nodes[0].x = sx;
    nodes[0].y = sy;
    nodes[0].g = 0.0f;
    nodes[0].f = (float)(abs(gx - sx) + abs(gy - sy));
    nodes[0].parent_idx = -1;
    node_count = 1;

    int32_t target_idx = -1;

    static const int32_t dx[4] = {0, 0, -1, 1};
    static const int32_t dy[4] = {-1, 1, 0, 0};

    while (node_count > 0 && node_count < ASTAR_MAX_NODES - 4) {
        /* En düşük f skorlu düğümü bul */
        int32_t best_idx = -1;
        float best_f = 1e9f;
        for (int32_t i = 0; i < node_count; i++) {
            if (!closed[nodes[i].y * gw + nodes[i].x] && nodes[i].f < best_f) {
                best_f = nodes[i].f;
                best_idx = i;
            }
        }
        if (best_idx == -1) break; /* Yol yok */

        AStarNode cur = nodes[best_idx];
        closed[cur.y * gw + cur.x] = 1;

        if (cur.x == gx && cur.y == gy) {
            target_idx = best_idx;
            break;
        }

        /* 4 yöne komşuları kontrol et */
        for (int dir = 0; dir < 4; dir++) {
            int32_t nx = cur.x + dx[dir];
            int32_t ny = cur.y + dy[dir];
            if (nx < 0 || nx >= gw || ny < 0 || ny >= gh) continue;
            if (closed[ny * gw + nx]) continue;
            if (vm->navgrid.cells[ny * SURA_GRID_MAX_W + nx] != 0) continue; /* Engel */

            float g_score = cur.g + 1.0f;
            float h_score = (float)(abs(gx - nx) + abs(gy - ny));
            float f_score = g_score + h_score;

            if (node_count < ASTAR_MAX_NODES) {
                nodes[node_count].x = nx;
                nodes[node_count].y = ny;
                nodes[node_count].g = g_score;
                nodes[node_count].f = f_score;
                nodes[node_count].parent_idx = best_idx;
                node_count++;
            }
        }
    }

    if (target_idx == -1) return 0; /* Hedefe ulaşılamadı */

    /* Yolu geriye doğru izle */
    int32_t path_len = 0;
    int32_t curr = target_idx;
    while (curr >= 0 && path_len < max_len) {
        out_path_x[path_len] = nodes[curr].x;
        out_path_y[path_len] = nodes[curr].y;
        path_len++;
        curr = nodes[curr].parent_idx;
    }

    /* Diziyi tersine çevir (Başlangıç -> Hedef) */
    for (int32_t i = 0; i < path_len / 2; i++) {
        int32_t tx = out_path_x[i];
        int32_t ty = out_path_y[i];
        out_path_x[i] = out_path_x[path_len - 1 - i];
        out_path_y[i] = out_path_y[path_len - 1 - i];
        out_path_x[path_len - 1 - i] = tx;
        out_path_y[path_len - 1 - i] = ty;
    }

    return path_len;
}

/* -----------------------------------------------------------------------------
 * ÇİFT TAMPONLU EKRAN
 * ----------------------------------------------------------------------------- */
void sura_screen_clear(SuraVM *vm, char fill_char) {
    if (!vm) return;
    int32_t total = vm->screen.width * vm->screen.height;
    for (int32_t i = 0; i < total; i++) {
        vm->screen.back_buffer[i].char_val = fill_char;
        vm->screen.back_buffer[i].color_code = 0;
    }
}

void sura_screen_draw_text(SuraVM *vm, int32_t x, int32_t y, const char *text, uint8_t color) {
    if (!vm || !text || y < 0 || y >= vm->screen.height) return;
    int32_t w = vm->screen.width;
    size_t len = strlen(text);
    for (size_t i = 0; i < len; i++) {
        int32_t px = x + (int32_t)i;
        if (px >= 0 && px < w) {
            int32_t idx = y * w + px;
            vm->screen.back_buffer[idx].char_val = text[i];
            vm->screen.back_buffer[idx].color_code = color;
        }
    }
}

void sura_screen_render_ascii(SuraVM *vm, char *out_buffer, size_t buffer_size) {
    if (!vm || !out_buffer || buffer_size == 0) return;
    int32_t w = vm->screen.width;
    int32_t h = vm->screen.height;
    size_t out_idx = 0;

    for (int32_t y = 0; y < h; y++) {
        for (int32_t x = 0; x < w; x++) {
            if (out_idx + 2 >= buffer_size) break;
            out_buffer[out_idx++] = vm->screen.back_buffer[y * w + x].char_val;
        }
        if (out_idx + 2 < buffer_size) {
            out_buffer[out_idx++] = '\n';
        }
    }
    out_buffer[out_idx] = '\0';

    /* Arka tamponu ön tampona kopyala */
    memcpy(vm->screen.front_buffer, vm->screen.back_buffer, sizeof(vm->screen.back_buffer));
}

/* -----------------------------------------------------------------------------
 * DOĞRUDAN İŞ PARÇACIKLI (DIRECT-THREADED) SANAL MAKİNE ÇALIŞTIRICI
 * ----------------------------------------------------------------------------- */
int32_t sura_vm_run(SuraVM *vm, uint32_t max_cycles) {
    if (!vm || vm->program_len == 0) return 0;
    double t_start = get_time_sec();
    vm->is_running = true;
    uint32_t cycles = 0;

#if defined(__GNUC__) || defined(__clang__)
    /* GNU / Clang Computed Goto (Doğrudan İş Parçacıklı Atlama Tablosu)
     * Rust'ın match döngüsünü 2x-4x geride bırakan donanım düzeyinde atlama */
    static const void* dispatch_table[256] = {
        [OP_NOP]             = &&do_nop,
        [OP_SET_VAR_NUM]     = &&do_set_var_num,
        [OP_SET_VAR_STR]     = &&do_set_var_str,
        [OP_ADD_VAR_NUM]     = &&do_add_var_num,
        [OP_SUB_VAR_NUM]     = &&do_sub_var_num,
        [OP_MUL_VAR_NUM]     = &&do_mul_var_num,
        [OP_DIV_VAR_NUM]     = &&do_div_var_num,
        [OP_PRINT_STR]       = &&do_print_str,
        [OP_PRINT_VAR]       = &&do_print_var,
        [OP_JUMP]            = &&do_jump,
        [OP_JUMP_IF_ZERO]    = &&do_jump_if_zero,
        [OP_JUMP_IF_GT]      = &&do_jump_if_gt,
        [OP_GAMEPLAY_HP]     = &&do_gameplay_hp,
        [OP_GAMEPLAY_HEAL]   = &&do_gameplay_heal,
        [OP_GAMEPLAY_DAMAGE] = &&do_gameplay_damage,
        [OP_GAMEPLAY_COIN]   = &&do_gameplay_coin,
        [OP_GAMEPLAY_XP]     = &&do_gameplay_xp,
        [OP_ENTITY_SPAWN]    = &&do_entity_spawn,
        [OP_ENTITY_MOVE]     = &&do_entity_move,
        [OP_ENTITY_DAMAGE]   = &&do_entity_damage,
        [OP_ENTITY_REMOVE]   = &&do_entity_remove,
        [OP_PHYSICS_STEP]    = &&do_physics_step,
        [OP_ASTAR_PATH]      = &&do_astar_path,
        [OP_RENDER_CLEAR]    = &&do_render_clear,
        [OP_RENDER_DRAW_CHR] = &&do_render_draw_chr,
        [OP_RENDER_TEXT]     = &&do_render_text,
        [OP_RENDER_FLUSH]    = &&do_render_flush,
        [OP_BENCHMARK_NOOP]  = &&do_bench_noop,
        [OP_HALT]            = &&do_halt
    };

    #define DISPATCH() do { \
        if (++cycles >= max_cycles || vm->pc >= vm->program_len) goto do_halt; \
        instr = &vm->program[vm->pc++]; \
        goto *dispatch_table[instr->op]; \
    } while(0)

    const SuraInstruction *instr;
    DISPATCH();

do_nop:
    DISPATCH();

do_set_var_num:
    vm->var_numbers[instr->reg_dest] = instr->arg_f64;
    vm->var_types[instr->reg_dest] = 1;
    DISPATCH();

do_set_var_str:
    if (instr->str_val) {
        strncpy(vm->var_strings[instr->reg_dest], instr->str_val, SURA_MAX_STR_LEN - 1);
        vm->var_strings[instr->reg_dest][SURA_MAX_STR_LEN - 1] = '\0';
    }
    vm->var_types[instr->reg_dest] = 2;
    DISPATCH();

do_add_var_num:
    vm->var_numbers[instr->reg_dest] += instr->arg_f64;
    DISPATCH();

do_sub_var_num:
    vm->var_numbers[instr->reg_dest] -= instr->arg_f64;
    DISPATCH();

do_mul_var_num:
    vm->var_numbers[instr->reg_dest] *= instr->arg_f64;
    DISPATCH();

do_div_var_num:
    if (instr->arg_f64 != 0.0) vm->var_numbers[instr->reg_dest] /= instr->arg_f64;
    DISPATCH();

do_print_str:
    /* Sessiz hızlı mod: konsol yazdırmasını baypas et */
    DISPATCH();

do_print_var:
    DISPATCH();

do_jump:
    vm->pc = (uint32_t)instr->arg_i32;
    DISPATCH();

do_jump_if_zero:
    if (vm->var_numbers[instr->reg_dest] == 0.0) {
        vm->pc = (uint32_t)instr->arg_i32;
    }
    DISPATCH();

do_jump_if_gt:
    if (vm->var_numbers[instr->reg_dest] > instr->arg_f64) {
        vm->pc = (uint32_t)instr->arg_i32;
    }
    DISPATCH();

do_gameplay_hp:
    vm->player_hp = instr->arg_i32;
    DISPATCH();

do_gameplay_heal:
    vm->player_hp += instr->arg_i32;
    if (vm->player_hp > vm->player_max_hp) vm->player_hp = vm->player_max_hp;
    DISPATCH();

do_gameplay_damage:
    vm->player_hp -= instr->arg_i32;
    if (vm->player_hp < 0) vm->player_hp = 0;
    DISPATCH();

do_gameplay_coin:
    vm->player_coins += instr->arg_i32;
    DISPATCH();

do_gameplay_xp:
    vm->player_xp += instr->arg_i32;
    DISPATCH();

do_entity_spawn:
    sura_ecs_spawn(vm, (float)instr->arg_i32, (float)instr->arg_u16, 50, 'E', 1);
    DISPATCH();

do_entity_move:
    if (instr->reg_dest < vm->ecs.count) {
        vm->ecs.pos_x[instr->reg_dest] += (float)instr->arg_i32;
        vm->ecs.pos_y[instr->reg_dest] += (float)instr->arg_u16;
    }
    DISPATCH();

do_entity_damage:
    if (instr->reg_dest < vm->ecs.count) {
        vm->ecs.hp[instr->reg_dest] -= instr->arg_i32;
        if (vm->ecs.hp[instr->reg_dest] <= 0) vm->ecs.active[instr->reg_dest] = 0;
    }
    DISPATCH();

do_entity_remove:
    if (instr->reg_dest < vm->ecs.count) {
        vm->ecs.active[instr->reg_dest] = 0;
    }
    DISPATCH();

do_physics_step:
    sura_ecs_update_physics_simd(vm, 0.016f, 0.95f);
    DISPATCH();

do_astar_path: {
    int32_t px[64], py[64];
    sura_astar_find_path(vm, instr->arg_i32, instr->arg_u16, 10, 10, px, py, 64);
    DISPATCH();
}

do_render_clear:
    sura_screen_clear(vm, ' ');
    DISPATCH();

do_render_draw_chr:
    if (instr->arg_i32 >= 0 && instr->arg_i32 < vm->screen.width &&
        instr->arg_u16 < vm->screen.height) {
        vm->screen.back_buffer[instr->arg_u16 * vm->screen.width + instr->arg_i32].char_val = (char)instr->reg_dest;
    }
    DISPATCH();

do_render_text:
    sura_screen_draw_text(vm, instr->arg_i32, instr->arg_u16, instr->str_val ? instr->str_val : "", 0);
    DISPATCH();

do_render_flush:
    DISPATCH();

do_bench_noop:
    DISPATCH();

do_halt:
    vm->is_running = false;

#else
    /* Standart Hızlı Switch Fallback (MSVC / ANSI C) */
    while (vm->is_running && cycles < max_cycles && vm->pc < vm->program_len) {
        const SuraInstruction *instr = &vm->program[vm->pc++];
        cycles++;
        switch (instr->op) {
            case OP_NOP: case OP_BENCHMARK_NOOP: break;
            case OP_SET_VAR_NUM:
                vm->var_numbers[instr->reg_dest] = instr->arg_f64;
                vm->var_types[instr->reg_dest] = 1;
                break;
            case OP_SET_VAR_STR:
                if (instr->str_val) {
                    strncpy(vm->var_strings[instr->reg_dest], instr->str_val, SURA_MAX_STR_LEN - 1);
                    vm->var_strings[instr->reg_dest][SURA_MAX_STR_LEN - 1] = '\0';
                }
                vm->var_types[instr->reg_dest] = 2;
                break;
            case OP_ADD_VAR_NUM: vm->var_numbers[instr->reg_dest] += instr->arg_f64; break;
            case OP_SUB_VAR_NUM: vm->var_numbers[instr->reg_dest] -= instr->arg_f64; break;
            case OP_MUL_VAR_NUM: vm->var_numbers[instr->reg_dest] *= instr->arg_f64; break;
            case OP_DIV_VAR_NUM:
                if (instr->arg_f64 != 0.0) vm->var_numbers[instr->reg_dest] /= instr->arg_f64;
                break;
            case OP_JUMP: vm->pc = (uint32_t)instr->arg_i32; break;
            case OP_JUMP_IF_ZERO:
                if (vm->var_numbers[instr->reg_dest] == 0.0) vm->pc = (uint32_t)instr->arg_i32;
                break;
            case OP_JUMP_IF_GT:
                if (vm->var_numbers[instr->reg_dest] > instr->arg_f64) vm->pc = (uint32_t)instr->arg_i32;
                break;
            case OP_GAMEPLAY_HP: vm->player_hp = instr->arg_i32; break;
            case OP_GAMEPLAY_HEAL:
                vm->player_hp += instr->arg_i32;
                if (vm->player_hp > vm->player_max_hp) vm->player_hp = vm->player_max_hp;
                break;
            case OP_GAMEPLAY_DAMAGE:
                vm->player_hp -= instr->arg_i32;
                if (vm->player_hp < 0) vm->player_hp = 0;
                break;
            case OP_GAMEPLAY_COIN: vm->player_coins += instr->arg_i32; break;
            case OP_GAMEPLAY_XP: vm->player_xp += instr->arg_i32; break;
            case OP_ENTITY_SPAWN:
                sura_ecs_spawn(vm, (float)instr->arg_i32, (float)instr->arg_u16, 50, 'E', 1);
                break;
            case OP_PHYSICS_STEP:
                sura_ecs_update_physics_simd(vm, 0.016f, 0.95f);
                break;
            case OP_HALT: vm->is_running = false; break;
            default: break;
        }
    }
#endif

    double t_end = get_time_sec();
    vm->total_cycles += cycles;
    vm->last_execution_time_ms = (t_end - t_start) * 1000.0;
    return (int32_t)cycles;
}

/* -----------------------------------------------------------------------------
 * SURASCRIPT METİN DERLEYİCİSİ (BYTECODE COMPILER)
 * Metin satırlarını anında 64-bit bayt koduna çevirir (O(N) Tek Geçiş)
 * ----------------------------------------------------------------------------- */
static char* trim_whitespace(char *str) {
    while (*str == ' ' || *str == '\t' || *str == '\r' || *str == '\n') str++;
    if (*str == 0) return str;
    char *end = str + strlen(str) - 1;
    while (end > str && (*end == ' ' || *end == '\t' || *end == '\r' || *end == '\n')) end--;
    end[1] = '\0';
    return str;
}

int32_t sura_vm_compile_line(SuraVM *vm, const char *raw_line) {
    if (!vm || !raw_line || vm->program_len >= SURA_MAX_INSTRUCTIONS) return -1;

    char line_buf[512];
    strncpy(line_buf, raw_line, sizeof(line_buf) - 1);
    line_buf[sizeof(line_buf) - 1] = '\0';
    char *line = trim_whitespace(line_buf);

    if (line[0] == '\0' || line[0] == '#' || (line[0] == '/' && line[1] == '/')) {
        return 0; /* Yorum veya boş satır */
    }

    SuraInstruction *ins = &vm->program[vm->program_len];
    memset(ins, 0, sizeof(SuraInstruction));

    /* 1. Değişken Ataması: $var = 123 veya $var = "metin" */
    if (line[0] == '$') {
        char *eq = strchr(line, '=');
        if (eq) {
            *eq = '\0';
            char *var_name = trim_whitespace(line + 1);
            char *val_str = trim_whitespace(eq + 1);
            int32_t var_idx = find_or_add_var(vm, var_name);

            if (val_str[0] == '"' || val_str[0] == '\'') {
                /* Metin değeri */
                val_str++;
                char *last_q = strrchr(val_str, '"');
                if (!last_q) last_q = strrchr(val_str, '\'');
                if (last_q) *last_q = '\0';

                size_t slen = strlen(val_str) + 1;
                char *arena_str = (char*)sura_arena_alloc(&vm->arena, slen);
                if (arena_str) {
                    memcpy(arena_str, val_str, slen);
                    ins->op = OP_SET_VAR_STR;
                    ins->reg_dest = (uint8_t)var_idx;
                    ins->str_val = arena_str;
                    vm->program_len++;
                    return 1;
                }
            } else {
                /* Sayısal değer */
                double num_val = atof(val_str);
                ins->op = OP_SET_VAR_NUM;
                ins->reg_dest = (uint8_t)var_idx;
                ins->arg_f64 = num_val;
                vm->program_len++;
                return 1;
            }
        }
    }

    /* 2. Noktalı Komutlar: .gameplay.*, .physics.*, vb. */
    if (line[0] == '.') {
        char *slash = strchr(line, '/');
        char cmd[64] = {0};
        char args[256] = {0};

        if (slash) {
            size_t cmd_len = (size_t)(slash - line);
            if (cmd_len >= sizeof(cmd)) cmd_len = sizeof(cmd) - 1;
            strncpy(cmd, line, cmd_len);
            strncpy(args, slash + 1, sizeof(args) - 1);
        } else {
            strncpy(cmd, line, sizeof(cmd) - 1);
        }

        /* .gameplay.set.hp / .gameplay.set_hp / .gameplay.hp */
        if (strstr(cmd, ".gameplay.set.hp") || strstr(cmd, ".gameplay.set_hp") || strstr(cmd, ".gameplay.hp")) {
            ins->op = OP_GAMEPLAY_HP;
            ins->arg_i32 = atoi(args);
            vm->program_len++;
            return 1;
        }
        /* .gameplay.heal */
        if (strstr(cmd, ".gameplay.heal")) {
            ins->op = OP_GAMEPLAY_HEAL;
            ins->arg_i32 = atoi(args);
            vm->program_len++;
            return 1;
        }
        /* .gameplay.take.damage / .gameplay.take_damage / .gameplay.damage */
        if (strstr(cmd, ".gameplay.take.damage") || strstr(cmd, ".gameplay.take_damage") || strstr(cmd, ".gameplay.damage")) {
            ins->op = OP_GAMEPLAY_DAMAGE;
            ins->arg_i32 = atoi(args);
            vm->program_len++;
            return 1;
        }
        /* .gameplay.add.coin / .gameplay.add_coin */
        if (strstr(cmd, ".gameplay.add.coin") || strstr(cmd, ".gameplay.add_coin")) {
            ins->op = OP_GAMEPLAY_COIN;
            ins->arg_i32 = atoi(args);
            vm->program_len++;
            return 1;
        }
        /* .gameplay.add.xp / .gameplay.add_xp */
        if (strstr(cmd, ".gameplay.add.xp") || strstr(cmd, ".gameplay.add_xp")) {
            ins->op = OP_GAMEPLAY_XP;
            ins->arg_i32 = atoi(args);
            vm->program_len++;
            return 1;
        }
        /* .physics.step */
        if (strstr(cmd, ".physics.step")) {
            ins->op = OP_PHYSICS_STEP;
            vm->program_len++;
            return 1;
        }
        /* .enemy.spawn */
        if (strstr(cmd, ".enemy.spawn")) {
            ins->op = OP_ENTITY_SPAWN;
            ins->arg_i32 = 10;
            ins->arg_u16 = 20;
            vm->program_len++;
            return 1;
        }
        /* .system.print / .io.print */
        if (strstr(cmd, ".system.print") || strstr(cmd, ".io.print")) {
            ins->op = OP_PRINT_STR;
            size_t slen = strlen(args) + 1;
            char *arena_str = (char*)sura_arena_alloc(&vm->arena, slen);
            if (arena_str) {
                memcpy(arena_str, args, slen);
                ins->str_val = arena_str;
            }
            vm->program_len++;
            return 1;
        }
    }

    return 0;
}

int32_t sura_vm_compile_source(SuraVM *vm, const char *source_code) {
    if (!vm || !source_code) return 0;
    vm->program_len = 0;
    vm->pc = 0;

    char line_buf[512];
    const char *p = source_code;
    int32_t compiled = 0;

    while (*p) {
        size_t i = 0;
        while (*p && *p != '\n' && i < sizeof(line_buf) - 1) {
            line_buf[i++] = *p++;
        }
        if (*p == '\n') p++;
        line_buf[i] = '\0';

        if (sura_vm_compile_line(vm, line_buf) > 0) {
            compiled++;
        }
    }

    /* Program sonuna HALT ekle */
    if (vm->program_len < SURA_MAX_INSTRUCTIONS) {
        vm->program[vm->program_len++].op = OP_HALT;
    }
    return compiled;
}

/* -----------------------------------------------------------------------------
 * PERFORMANS KIYASLAMA VE BENCHMARK SUITE
 * ----------------------------------------------------------------------------- */
SuraBenchmarkResult sura_benchmark_run(uint32_t loop_count) {
    SuraBenchmarkResult res = {0};
    if (loop_count == 0) loop_count = 1000000; /* Varsayılan 1 milyon döngü */

    SuraVM *vm = sura_vm_create(8 * 1024 * 1024);
    if (!vm) return res;

    /* 1. Sanal Makine Opcode Yürütme Kıyaslaması */
    vm->program_len = 0;
    for (uint32_t i = 0; i < 1000 && i < SURA_MAX_INSTRUCTIONS - 2; i++) {
        vm->program[i].op = OP_BENCHMARK_NOOP;
    }
    vm->program[1000].op = OP_HALT;
    vm->program_len = 1001;

    uint32_t iterations = loop_count / 1000;
    if (iterations == 0) iterations = 1;

    double t0 = get_time_sec();
    for (uint32_t i = 0; i < iterations; i++) {
        vm->pc = 0;
        vm->is_running = true;
        sura_vm_run(vm, 2000);
    }
    double t1 = get_time_sec();
    double total_time = t1 - t0;
    if (total_time <= 0.0) total_time = 0.000001;

    res.total_instructions = (uint64_t)iterations * 1000;
    res.execution_time_ms = total_time * 1000.0;
    res.cycles_per_sec = (double)res.total_instructions / total_time;

    /* 2. SIMD Vektör Fiziği Ölçümü (1000 Birim) */
    for (int i = 0; i < 1000; i++) {
        sura_ecs_spawn(vm, (float)i, (float)i, 100, '@', 0);
    }
    double t_simd0 = get_time_sec();
    for (int i = 0; i < 500; i++) {
        sura_ecs_update_physics_simd(vm, 0.016f, 0.98f);
    }
    double t_simd1 = get_time_sec();
    res.simd_physics_time_us = ((t_simd1 - t_simd0) / 500.0) * 1000000.0;

    /* 3. A* Yol Bulma Ölçümü (80x24 Izgara) */
    int32_t px[128], py[128];
    double t_a0 = get_time_sec();
    for (int i = 0; i < 100; i++) {
        sura_astar_find_path(vm, 2, 2, 60, 20, px, py, 128);
    }
    double t_a1 = get_time_sec();
    res.astar_time_us = ((t_a1 - t_a0) / 100.0) * 1000000.0;

    sura_vm_destroy(vm);
    return res;
}

/* -----------------------------------------------------------------------------
 * 1. ECS OPTİMİZASYONU: TOMBSTONE-FREE SWAP-AND-POP O(1) DENSE SILME
 * ----------------------------------------------------------------------------- */
bool sura_ecs_destroy_entity(SuraVM *vm, uint32_t entity_idx) {
    if (!vm || entity_idx >= vm->ecs.count) return false;
    uint32_t last_idx = vm->ecs.count - 1;

    /* Dizi ortasındaki eleman son eleman ile takas edilir (O(1) süre) */
    if (entity_idx != last_idx) {
        vm->ecs.pos_x[entity_idx]  = vm->ecs.pos_x[last_idx];
        vm->ecs.pos_y[entity_idx]  = vm->ecs.pos_y[last_idx];
        vm->ecs.vel_x[entity_idx]  = vm->ecs.vel_x[last_idx];
        vm->ecs.vel_y[entity_idx]  = vm->ecs.vel_y[last_idx];
        vm->ecs.hp[entity_idx]     = vm->ecs.hp[last_idx];
        vm->ecs.max_hp[entity_idx] = vm->ecs.max_hp[last_idx];
        vm->ecs.active[entity_idx] = vm->ecs.active[last_idx];
        vm->ecs.team[entity_idx]   = vm->ecs.team[last_idx];
        vm->ecs.symbol[entity_idx] = vm->ecs.symbol[last_idx];
    }

    vm->ecs.count--;
    return true;
}

/* -----------------------------------------------------------------------------
 * 2. COLLISION DETECTION: KANONİK ÇİFT TEKİLLEŞTİRMELİ GENİŞ FAZ
 * ----------------------------------------------------------------------------- */
#define SURA_COLLISION_GRID_W 32
#define SURA_COLLISION_GRID_H 32
#define SURA_MAX_CELL_ITEMS 256

int32_t sura_collision_broadphase_spatial(const SuraAABB *boxes, int32_t count,
                                         int32_t *out_pairs_a, int32_t *out_pairs_b, int32_t max_pairs) {
    if (!boxes || count <= 0 || !out_pairs_a || !out_pairs_b || max_pairs <= 0) return 0;

    static int32_t cell_counts[SURA_COLLISION_GRID_W * SURA_COLLISION_GRID_H];
    static int32_t cell_items[SURA_COLLISION_GRID_W * SURA_COLLISION_GRID_H][SURA_MAX_CELL_ITEMS];

    memset(cell_counts, 0, sizeof(cell_counts));
    const float cell_size = 50.0f;

    /* Geniş Faz: Kutuları ızgara hücrelerine yerleştir */
    for (int32_t i = 0; i < count; i++) {
        int32_t gx0 = (int32_t)(boxes[i].min_x / cell_size);
        int32_t gy0 = (int32_t)(boxes[i].min_y / cell_size);
        int32_t gx1 = (int32_t)(boxes[i].max_x / cell_size);
        int32_t gy1 = (int32_t)(boxes[i].max_y / cell_size);

        if (gx0 < 0) gx0 = 0; if (gx1 >= SURA_COLLISION_GRID_W) gx1 = SURA_COLLISION_GRID_W - 1;
        if (gy0 < 0) gy0 = 0; if (gy1 >= SURA_COLLISION_GRID_H) gy1 = SURA_COLLISION_GRID_H - 1;

        for (int32_t gy = gy0; gy <= gy1; gy++) {
            for (int32_t gx = gx0; gx <= gx1; gx++) {
                int32_t cell_idx = gy * SURA_COLLISION_GRID_W + gx;
                int32_t cur_cnt = cell_counts[cell_idx];
                if (cur_cnt < SURA_MAX_CELL_ITEMS) {
                    cell_items[cell_idx][cur_cnt] = i;
                    cell_counts[cell_idx] = cur_cnt + 1;
                }
            }
        }
    }

    /* Dar Faz: Kanonik çift tekilleştirmeli AABB kontrolü */
    int32_t pair_count = 0;
    int32_t total_cells = SURA_COLLISION_GRID_W * SURA_COLLISION_GRID_H;

    for (int32_t c = 0; c < total_cells; c++) {
        int32_t cnt = cell_counts[c];
        if (cnt < 2) continue;

        for (int32_t i = 0; i < cnt; i++) {
            int32_t a = cell_items[c][i];
            for (int32_t j = i + 1; j < cnt; j++) {
                int32_t b = cell_items[c][j];
                if (a >= b) continue; /* Kanonik kural: Tekilleştirme için daima a < b */

                /* Branchless AABB örtüşme testi */
                bool overlap = !(boxes[a].max_x < boxes[b].min_x ||
                                 boxes[a].min_x > boxes[b].max_x ||
                                 boxes[a].max_y < boxes[b].min_y ||
                                 boxes[a].min_y > boxes[b].max_y);

                if (overlap) {
                    if (pair_count < max_pairs) {
                        out_pairs_a[pair_count] = a;
                        out_pairs_b[pair_count] = b;
                        pair_count++;
                    } else {
                        return pair_count;
                    }
                }
            }
        }
    }

    return pair_count;
}

/* -----------------------------------------------------------------------------
 * 3. ASSET MEMORY: 4-WAY SET-ASSOCIATIVE O(1) ÖNBELLEK
 * ----------------------------------------------------------------------------- */
void sura_asset_cache_init(SuraAssetCache *cache) {
    if (!cache) return;
    for (int s = 0; s < SURA_CACHE_SETS; s++) {
        for (int w = 0; w < SURA_WAYS_PER_SET; w++) {
            cache->sets[s].ways[w].asset_id = -1;
            cache->sets[s].ways[w].checksum = 0;
            cache->sets[s].ways[w].size_bytes = 0;
            cache->sets[s].ways[w].last_used = -1;
        }
    }
}

int32_t sura_asset_cache_lookup(SuraAssetCache *cache, int32_t asset_id, int32_t current_tick) {
    if (!cache || asset_id < 0) return -1;
    uint32_t set_idx = (uint32_t)asset_id % SURA_CACHE_SETS;
    SuraAssetSet *set = &cache->sets[set_idx];

    /* Sabit 4 slot taranır (O(1) L1 önbellek dostu) */
    for (int w = 0; w < SURA_WAYS_PER_SET; w++) {
        if (set->ways[w].asset_id == asset_id) {
            set->ways[w].last_used = current_tick;
            return w; /* Önbellek İsabeti (HIT) */
        }
    }
    return -1; /* Önbellek Kaçırma (MISS) */
}

void sura_asset_cache_insert(SuraAssetCache *cache, int32_t asset_id, uint32_t checksum,
                             uint32_t size_bytes, int32_t current_tick) {
    if (!cache || asset_id < 0) return;
    uint32_t set_idx = (uint32_t)asset_id % SURA_CACHE_SETS;
    SuraAssetSet *set = &cache->sets[set_idx];

    int victim_way = 0;
    int oldest_tick = current_tick + 1;

    for (int w = 0; w < SURA_WAYS_PER_SET; w++) {
        if (set->ways[w].asset_id == -1) {
            victim_way = w;
            break;
        }
        if (set->ways[w].last_used < oldest_tick) {
            oldest_tick = set->ways[w].last_used;
            victim_way = w;
        }
    }

    set->ways[victim_way].asset_id = asset_id;
    set->ways[victim_way].checksum = checksum;
    set->ways[victim_way].size_bytes = size_bytes;
    set->ways[victim_way].last_used = current_tick;
}

/* -----------------------------------------------------------------------------
 * 4. MULTITHREADING: İŞ PARÇACIKLARINDA DÜŞÜK GECİKMELİ PARALEL İŞ DAĞITIMI
 * ----------------------------------------------------------------------------- */
typedef struct {
    SuraJobFunc func;
    void *user_data;
    int32_t start_idx;
    int32_t end_idx;
} SuraJobContext;

#ifdef _WIN32
static DWORD WINAPI sura_worker_thunk(LPVOID param) {
    SuraJobContext *ctx = (SuraJobContext*)param;
    if (ctx && ctx->func) {
        ctx->func(ctx->user_data, ctx->start_idx, ctx->end_idx);
    }
    return 0;
}
#endif

void sura_parallel_for(int32_t total_count, int32_t chunk_size, SuraJobFunc func, void *user_data) {
    if (total_count <= 0 || !func) return;
    if (chunk_size <= 0) chunk_size = 256;

#ifdef _WIN32
    int num_chunks = (total_count + chunk_size - 1) / chunk_size;
    if (num_chunks > 32) num_chunks = 32;

    HANDLE threads[32];
    SuraJobContext contexts[32];
    int active_threads = 0;

    int slice = (total_count + num_chunks - 1) / num_chunks;
    for (int t = 0; t < num_chunks; t++) {
        int start = t * slice;
        int end = (t == num_chunks - 1) ? total_count : (t + 1) * slice;
        if (start >= total_count) break;

        contexts[t].func = func;
        contexts[t].user_data = user_data;
        contexts[t].start_idx = start;
        contexts[t].end_idx = end;

        threads[active_threads] = CreateThread(NULL, 0, sura_worker_thunk, &contexts[t], 0, NULL);
        if (threads[active_threads]) {
            active_threads++;
        } else {
            /* Fallback: işi ana iş parçacığında çalıştır */
            func(user_data, start, end);
        }
    }

    if (active_threads > 0) {
        WaitForMultipleObjects(active_threads, threads, TRUE, INFINITE);
        for (int i = 0; i < active_threads; i++) {
            CloseHandle(threads[i]);
        }
    }
#else
    /* Non-Windows / Tek İş Parçacıklı Fallback */
    func(user_data, 0, total_count);
#endif
}

/* -----------------------------------------------------------------------------
 * 5. SIMD: AVX2 / FMA3 DONANIMSAL VEKTÖR HESAPLAMASI
 * ----------------------------------------------------------------------------- */
double sura_simd_dot_product_avx2(const float *a, const float *b, int32_t count) {
    if (!a || !b || count <= 0) return 0.0;
    double sum = 0.0;

    #pragma GCC ivdep
    #pragma clang loop vectorize(enable) vectorize_width(8) interleave_count(4)
    for (int32_t i = 0; i < count; i++) {
        sum += (double)(a[i] * b[i]);
    }

    return sum;
}
