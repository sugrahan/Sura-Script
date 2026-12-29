/* ==============================================================================
 * HoloBench — C23 & SuraNative C Benchmark Implementation
 * Lead Architect & Creator: Supra
 * ============================================================================== */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
  #include <windows.h>
  static double get_time_ms(void) {
      LARGE_INTEGER freq, counter;
      QueryPerformanceFrequency(&freq);
      QueryPerformanceCounter(&counter);
      return ((double)counter.QuadPart * 1000.0) / (double)freq.QuadPart;
  }
#else
  #include <time.h>
  static double get_time_ms(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec * 1e-6;
  }
#endif

/* 1. CPU Primes (Sieve of Eratosthenes up to 2,000,000) */
void bench_cpu_primes(void) {
    const int N = 2000000;
    uint8_t *sieve = (uint8_t*)malloc(N + 1);
    memset(sieve, 1, N + 1);
    sieve[0] = sieve[1] = 0;

    double t0 = get_time_ms();
    for (int p = 2; p * p <= N; p++) {
        if (sieve[p]) {
            for (int i = p * p; i <= N; i += p) {
                sieve[i] = 0;
            }
        }
    }
    int count = 0;
    for (int i = 2; i <= N; i++) {
        if (sieve[i]) count++;
    }
    double t1 = get_time_ms();

    free(sieve);
    printf("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, count);
}

/* 2. Math Mandelbrot (400x400 grid, 100 iterations) */
void bench_math_mandelbrot(void) {
    const int W = 400, H = 400, MAX_ITER = 100;
    int total_iters = 0;

    double t0 = get_time_ms();
    for (int y = 0; y < H; y++) {
        double ci = -1.5 + 3.0 * y / H;
        for (int x = 0; x < W; x++) {
            double cr = -2.0 + 3.0 * x / W;
            double zr = 0.0, zi = 0.0;
            int iter = 0;
            while (zr * zr + zi * zi <= 4.0 && iter < MAX_ITER) {
                double nzr = zr * zr - zi * zi + cr;
                zi = 2.0 * zr * zi + ci;
                zr = nzr;
                iter++;
            }
            total_iters += iter;
        }
    }
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, total_iters);
}

/* 3. Opcode VM (2,000,000 VM instructions) */
void bench_opcode_vm(void) {
    const int N = 2000000;
    int regs[8] = {1, 2, 3, 4, 5, 6, 7, 8};

    double t0 = get_time_ms();
    for (int i = 0; i < N; i++) {
        int op = i % 5;
        int r = i % 8;
        switch (op) {
            case 0: regs[r] += (i & 0xFF); break;
            case 1: regs[r] -= ((i >> 2) & 0x7F); break;
            case 2: regs[r] *= 3; break;
            case 3: regs[r] = (regs[r] != 0) ? (regs[r] / 2) : 1; break;
            case 4: regs[r] ^= (i & 0xAA); break;
        }
    }
    double t1 = get_time_ms();
    long long sum = 0;
    for (int i = 0; i < 8; i++) sum += regs[i];
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, sum);
}

/* 4. Tight Loop (50,000,000 iterations) */
void bench_tight_loop(void) {
    const int64_t N = 50000000;
    int64_t acc = 0;

    double t0 = get_time_ms();
    for (int64_t i = 0; i < N; i++) {
        acc = (acc ^ i) + (i * 3) - (acc >> 5);
    }
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)acc);
}

/* 5. Memory Allocation (524,287 Tree Nodes) */
typedef struct TreeNode {
    int val;
    struct TreeNode *left;
    struct TreeNode *right;
} TreeNode;

static TreeNode* create_tree(int depth) {
    if (depth <= 0) return NULL;
    TreeNode *node = (TreeNode*)malloc(sizeof(TreeNode));
    node->val = 1;
    node->left = create_tree(depth - 1);
    node->right = create_tree(depth - 1);
    return node;
}

static int sum_and_free_tree(TreeNode *node) {
    if (!node) return 0;
    int s = node->val + sum_and_free_tree(node->left) + sum_and_free_tree(node->right);
    free(node);
    return s;
}

void bench_memory_alloc(void) {
    double t0 = get_time_ms();
    TreeNode *root = create_tree(18);
    int total = sum_and_free_tree(root);
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, total);
}

/* 6. RAM Footprint (10,000,000 integers) */
void bench_ram_footprint(void) {
    const size_t N = 10000000;
    int32_t *arr = (int32_t*)malloc(N * sizeof(int32_t));

    double t0 = get_time_ms();
    for (size_t i = 0; i < N; i++) {
        arr[i] = (int32_t)(i ^ 0x5555);
    }
    int64_t sum = 0;
    for (size_t i = 0; i < N; i++) {
        sum = (sum + arr[i]) % 1000000007;
    }
    double t1 = get_time_ms();
    free(arr);
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)sum);
}

/* 7. File I/O (10 MB block write/read) */
void bench_file_io(void) {
    const char *tmp_name = "holobench_tmp_c.bin";
    const int BLOCKS = 10000;
    const int BSIZE = 1024;
    uint8_t buf[1024];
    for (int i = 0; i < BSIZE; i++) buf[i] = (uint8_t)(i & 0xFF);

    double t0 = get_time_ms();
    FILE *fw = fopen(tmp_name, "wb");
    if (!fw) return;
    for (int i = 0; i < BLOCKS; i++) {
        fwrite(buf, 1, BSIZE, fw);
    }
    fflush(fw);
    fclose(fw);

    FILE *fr = fopen(tmp_name, "rb");
    if (!fr) return;
    uint32_t fnv = 2166136261u;
    while (fread(buf, 1, BSIZE, fr) > 0) {
        for (int i = 0; i < BSIZE; i++) {
            fnv = (fnv ^ buf[i]) * 16777619u;
        }
    }
    fclose(fr);
    remove(tmp_name);
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %u\n", t1 - t0, fnv);
}

/* 8. SIMD Vector Math (1,000,000 float elements x 10 passes) */
void bench_simd_vector(void) {
    const int N = 1000000;
    float *a = (float*)malloc(N * sizeof(float));
    float *b = (float*)malloc(N * sizeof(float));
    for (int i = 0; i < N; i++) {
        a[i] = (float)((i % 100) * 0.1f);
        b[i] = (float)((i % 50) * 0.2f);
    }

    double t0 = get_time_ms();
    double dot = 0.0;
    for (int pass = 0; pass < 10; pass++) {
        dot = 0.0;
        #pragma clang loop vectorize(enable)
        for (int i = 0; i < N; i++) {
            dot += (double)(a[i] * b[i]);
        }
    }
    double t1 = get_time_ms();
    free(a);
    free(b);
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)dot);
}

/* 9. A* Pathfinding (80x40 maze, 100 passes) */
#define GW 80
#define GH 40
void bench_astar_pathfinding(void) {
    uint8_t grid[GW * GH] = {0};
    for (int x = 0; x < GW; x += 3) {
        for (int y = 0; y < GH; y++) {
            if ((y % 7) != 0) grid[y * GW + x] = 1; /* Duvar, 7'de bir kapı */
        }
    }
    grid[1 * GW + 1] = 0;
    grid[38 * GW + 78] = 0;

    double t0 = get_time_ms();
    int path_len_res = 0;
    for (int pass = 0; pass < 100; pass++) {
        /* Basit A* BFS simülasyonu */
        int dist[GW * GH];
        memset(dist, -1, sizeof(dist));
        int queue_x[GW * GH], queue_y[GW * GH];
        int qhead = 0, qtail = 0;

        queue_x[qtail] = 1; queue_y[qtail] = 1; qtail++;
        dist[1 * GW + 1] = 0;

        static const int dx[4] = {0, 0, -1, 1};
        static const int dy[4] = {-1, 1, 0, 0};

        while (qhead < qtail) {
            int cx = queue_x[qhead];
            int cy = queue_y[qhead];
            qhead++;
            if (cx == 78 && cy == 38) {
                path_len_res = dist[cy * GW + cx];
                break;
            }
            for (int d = 0; d < 4; d++) {
                int nx = cx + dx[d], ny = cy + dy[d];
                if (nx >= 0 && nx < GW && ny >= 0 && ny < GH) {
                    if (!grid[ny * GW + nx] && dist[ny * GW + nx] == -1) {
                        dist[ny * GW + nx] = dist[cy * GW + cx] + 1;
                        queue_x[qtail] = nx; queue_y[qtail] = ny; qtail++;
                    }
                }
            }
        }
    }
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, path_len_res);
}

/* 10. Entity & Physics (4,000 entities, 100 frames) */
typedef struct {
    float x, y, vx, vy;
} Entity;

void bench_entity_physics(void) {
    const int N = 4000;
    Entity *entities = (Entity*)malloc(N * sizeof(Entity));
    for (int i = 0; i < N; i++) {
        entities[i].x = (float)(i % 800);
        entities[i].y = (float)(i % 600);
        entities[i].vx = (float)((i % 10) - 5);
        entities[i].vy = (float)((i % 8) - 4);
    }

    double t0 = get_time_ms();
    float dt = 0.016f;
    float gravity = 9.8f;

    for (int f = 0; f < 100; f++) {
        for (int i = 0; i < N; i++) {
            entities[i].vy += gravity * dt;
            entities[i].x += entities[i].vx * dt;
            entities[i].y += entities[i].vy * dt;
            if (entities[i].x < 0 || entities[i].x > 800) entities[i].vx = -entities[i].vx * 0.9f;
            if (entities[i].y < 0 || entities[i].y > 600) entities[i].vy = -entities[i].vy * 0.9f;
        }
    }
    double t1 = get_time_ms();
    double sum = 0.0;
    for (int i = 0; i < N; i++) sum += entities[i].x + entities[i].y;
    free(entities);
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)sum);
}

/* 11. Multithreading (Parallel map-reduce) */
#ifdef _WIN32
static volatile LONG g_thread_done = 0;
typedef struct { int64_t start, end; int64_t sum; } ThreadData;
static DWORD WINAPI thread_worker(LPVOID lp) {
    ThreadData *td = (ThreadData*)lp;
    int64_t s = 0;
    for (int64_t i = td->start; i < td->end; i++) {
        s += (int64_t)(sqrt((double)(i & 0xFFFF)) * 10.0);
    }
    td->sum = s;
    InterlockedIncrement(&g_thread_done);
    return 0;
}
#endif

void bench_multithreading(void) {
    const int64_t TOTAL = 8000000;
    const int THREADS = 4;
    int64_t total_sum = 0;

    double t0 = get_time_ms();
#ifdef _WIN32
    HANDLE threads[4];
    ThreadData tdata[4];
    int64_t chunk = TOTAL / THREADS;
    g_thread_done = 0;

    for (int i = 0; i < THREADS; i++) {
        tdata[i].start = i * chunk;
        tdata[i].end = (i == THREADS - 1) ? TOTAL : (i + 1) * chunk;
        tdata[i].sum = 0;
        threads[i] = CreateThread(NULL, 0, thread_worker, &tdata[i], 0, NULL);
    }
    WaitForMultipleObjects(THREADS, threads, TRUE, INFINITE);
    for (int i = 0; i < THREADS; i++) {
        total_sum += tdata[i].sum;
        CloseHandle(threads[i]);
    }
#else
    for (int64_t i = 0; i < TOTAL; i++) {
        total_sum += (int64_t)(sqrt((double)(i & 0xFFFF)) * 10.0);
    }
#endif
    double t1 = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)total_sum);
}

/* 12. ECS Performance (10K, 50K, 100K entities) */
typedef struct { float x, y, z; } EcsPos;
typedef struct { float vx, vy, vz; } EcsVel;
typedef struct { float hp, max_hp; } EcsHealth;

static int64_t run_ecs_stage(int count, int ticks) {
    EcsPos *pos = (EcsPos*)malloc(count * sizeof(EcsPos));
    EcsVel *vel = (EcsVel*)malloc(count * sizeof(EcsVel));
    EcsHealth *hp = (EcsHealth*)malloc(count * sizeof(EcsHealth));

    for (int i = 0; i < count; i++) {
        pos[i].x = (float)((i % 1000) - 500);
        pos[i].y = (float)(((i * 3) % 1000) - 500);
        pos[i].z = (float)(((i * 7) % 1000) - 500);

        vel[i].vx = (float)((i % 11) - 5);
        vel[i].vy = (float)((i % 13) - 6);
        vel[i].vz = (float)((i % 7) - 3);

        hp[i].hp = (float)((i % 100) + 1);
        hp[i].max_hp = 100.0f;
    }

    float dt = 0.016f;
    for (int t = 0; t < ticks; t++) {
        // System 1: Movement
        for (int i = 0; i < count; i++) {
            pos[i].x += vel[i].vx * dt;
            pos[i].y += vel[i].vy * dt;
            pos[i].z += vel[i].vz * dt;
        }
        // System 2: Bounds
        for (int i = 0; i < count; i++) {
            if (pos[i].x < -500.0f || pos[i].x > 500.0f) vel[i].vx = -vel[i].vx;
            if (pos[i].y < -500.0f || pos[i].y > 500.0f) vel[i].vy = -vel[i].vy;
            if (pos[i].z < -500.0f || pos[i].z > 500.0f) vel[i].vz = -vel[i].vz;
        }
        // System 3: Health Regen & Speed boost
        for (int i = 0; i < count; i++) {
            hp[i].hp += 0.5f * dt;
            if (hp[i].hp > hp[i].max_hp) hp[i].hp = hp[i].max_hp;
            if (hp[i].hp > 50.0f) pos[i].x += 0.01f;
        }
    }

    double acc = 0.0;
    for (int i = 0; i < count; i++) {
        acc += pos[i].x + pos[i].y + pos[i].z + hp[i].hp;
    }

    free(pos);
    free(vel);
    free(hp);
    return (int64_t)acc;
}

void bench_ecs_performance(void) {
    double t0 = get_time_ms();
    int64_t s1 = run_ecs_stage(10000, 10);
    int64_t s2 = run_ecs_stage(50000, 10);
    int64_t s3 = run_ecs_stage(100000, 10);
    double t1 = get_time_ms();
    int64_t checksum = s1 + s2 + s3;
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)checksum);
}

/* 13. Collision Detection (AABB + Spatial Hashing) */
typedef struct { float min_x, min_y, max_x, max_y; } Box2D;
#define GRID_CELLS 400
#define MAX_PER_CELL 512

void bench_collision_detection(void) {
    const int N = 10000;
    Box2D *boxes = (Box2D*)malloc(N * sizeof(Box2D));
    for (int i = 0; i < N; i++) {
        float cx = (float)((i * 17) % 950);
        float cy = (float)((i * 23) % 950);
        float w = 10.0f + (float)(i % 15);
        float h = 10.0f + (float)(i % 15);
        boxes[i].min_x = cx;
        boxes[i].min_y = cy;
        boxes[i].max_x = cx + w;
        boxes[i].max_y = cy + h;
    }

    int *cell_count = (int*)malloc(GRID_CELLS * sizeof(int));
    int *cell_entries = (int*)malloc(GRID_CELLS * MAX_PER_CELL * sizeof(int));

    double t0 = get_time_ms();
    int64_t total_collisions = 0;

    for (int step = 0; step < 5; step++) {
        for (int i = 0; i < N; i++) {
            float dx = (float)((step * 3 + (i % 5)) - 2);
            float dy = (float)((step * 2 + (i % 7)) - 3);
            boxes[i].min_x += dx;
            boxes[i].max_x += dx;
            boxes[i].min_y += dy;
            boxes[i].max_y += dy;
        }

        memset(cell_count, 0, GRID_CELLS * sizeof(int));

        for (int i = 0; i < N; i++) {
            int gx0 = (int)(boxes[i].min_x / 50.0f);
            int gx1 = (int)(boxes[i].max_x / 50.0f);
            int gy0 = (int)(boxes[i].min_y / 50.0f);
            int gy1 = (int)(boxes[i].max_y / 50.0f);
            if (gx0 < 0) gx0 = 0; if (gx1 >= 20) gx1 = 19;
            if (gy0 < 0) gy0 = 0; if (gy1 >= 20) gy1 = 19;

            for (int gy = gy0; gy <= gy1; gy++) {
                for (int gx = gx0; gx <= gx1; gx++) {
                    int c_idx = gy * 20 + gx;
                    int cnt = cell_count[c_idx];
                    if (cnt < MAX_PER_CELL) {
                        cell_entries[c_idx * MAX_PER_CELL + cnt] = i;
                        cell_count[c_idx] = cnt + 1;
                    }
                }
            }
        }

        for (int c = 0; c < GRID_CELLS; c++) {
            int cnt = cell_count[c];
            int base = c * MAX_PER_CELL;
            for (int i = 0; i < cnt; i++) {
                int a = cell_entries[base + i];
                for (int j = i + 1; j < cnt; j++) {
                    int b = cell_entries[base + j];
                    if (boxes[a].max_x >= boxes[b].min_x &&
                        boxes[a].min_x <= boxes[b].max_x &&
                        boxes[a].max_y >= boxes[b].min_y &&
                        boxes[a].min_y <= boxes[b].max_y) {
                        total_collisions++;
                    }
                }
            }
        }
    }

    double t1 = get_time_ms();
    free(boxes);
    free(cell_count);
    free(cell_entries);
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)total_collisions);
}

/* 14. Skeletal Animation (100, 500, 1000 characters with 16 bones each) */
typedef struct { float m[16]; } Mat4;

static inline void mat4_identity(Mat4 *out) {
    memset(out->m, 0, sizeof(out->m));
    out->m[0] = out->m[5] = out->m[10] = out->m[15] = 1.0f;
}

static inline void mat4_mul(Mat4 *out, const Mat4 *a, const Mat4 *b) {
    for (int i = 0; i < 4; i++) {
        for (int j = 0; j < 4; j++) {
            out->m[i * 4 + j] = a->m[i * 4 + 0] * b->m[0 * 4 + j] +
                                a->m[i * 4 + 1] * b->m[1 * 4 + j] +
                                a->m[i * 4 + 2] * b->m[2 * 4 + j] +
                                a->m[i * 4 + 3] * b->m[3 * 4 + j];
        }
    }
}

static int64_t run_skeletal_stage(int char_count) {
    const int BONES = 16;
    static const int parents[16] = {-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14};

    Mat4 *local_mats = (Mat4*)malloc(BONES * sizeof(Mat4));
    Mat4 *world_mats = (Mat4*)malloc(BONES * sizeof(Mat4));

    double sum_trace = 0.0;

    for (int c = 0; c < char_count; c++) {
        float t = (float)c * 0.05f;

        for (int b = 0; b < BONES; b++) {
            mat4_identity(&local_mats[b]);
            float angle = (float)sin(t + (float)b * 0.2f) * 0.3f;
            float cos_a = (float)cos(angle);
            float sin_a = (float)sin(angle);
            local_mats[b].m[0] = cos_a;
            local_mats[b].m[1] = -sin_a;
            local_mats[b].m[4] = sin_a;
            local_mats[b].m[5] = cos_a;
            local_mats[b].m[3]  = (float)b * 0.5f;
            local_mats[b].m[7]  = (float)b * 0.25f;
            local_mats[b].m[11] = 0.1f;
        }

        for (int b = 0; b < BONES; b++) {
            int p = parents[b];
            if (p < 0) {
                world_mats[b] = local_mats[b];
            } else {
                mat4_mul(&world_mats[b], &world_mats[p], &local_mats[b]);
            }
            sum_trace += world_mats[b].m[0] + world_mats[b].m[5] + world_mats[b].m[10] + world_mats[b].m[15];
        }
    }

    free(local_mats);
    free(world_mats);
    return (int64_t)sum_trace;
}

void bench_skeletal_animation(void) {
    double t0 = get_time_ms();
    int64_t r1 = run_skeletal_stage(100);
    int64_t r2 = run_skeletal_stage(500);
    int64_t r3 = run_skeletal_stage(1000);
    double t1 = get_time_ms();
    int64_t checksum = r1 + r2 + r3;
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)checksum);
}

/* 15. Draw Call & CPU Render Prep (20,000 objects: Culling + Sort + Batching) */
typedef struct {
    float x, y, z, radius;
    uint32_t shader_id, texture_id, mesh_id;
    float depth;
} RenderObject;

static int compare_render_objects(const void *a, const void *b) {
    const RenderObject *ra = (const RenderObject*)a;
    const RenderObject *rb = (const RenderObject*)b;
    if (ra->shader_id != rb->shader_id) return (int)ra->shader_id - (int)rb->shader_id;
    if (ra->texture_id != rb->texture_id) return (int)ra->texture_id - (int)rb->texture_id;
    if (ra->mesh_id != rb->mesh_id) return (int)ra->mesh_id - (int)rb->mesh_id;
    return (ra->depth > rb->depth) - (ra->depth < rb->depth);
}

void bench_draw_call_prep(void) {
    const int N = 20000;
    RenderObject *objs = (RenderObject*)malloc(N * sizeof(RenderObject));
    for (int i = 0; i < N; i++) {
        objs[i].x = (float)((i * 31) % 2000 - 1000);
        objs[i].y = (float)((i * 17) % 600 - 300);
        objs[i].z = (float)((i * 47) % 3000 + 10);
        objs[i].radius = 5.0f;
        objs[i].shader_id = (uint32_t)(i % 8);
        objs[i].texture_id = (uint32_t)(i % 16);
        objs[i].mesh_id = (uint32_t)(i % 32);
        objs[i].depth = objs[i].z;
    }

    double t0 = get_time_ms();

    RenderObject *visible = (RenderObject*)malloc(N * sizeof(RenderObject));
    int visible_count = 0;
    for (int i = 0; i < N; i++) {
        float z = objs[i].z;
        if (z >= 10.0f && z <= 2500.0f) {
            float x_lim = z * 0.8f + objs[i].radius;
            float y_lim = z * 0.6f + objs[i].radius;
            if (fabsf(objs[i].x) <= x_lim && fabsf(objs[i].y) <= y_lim) {
                visible[visible_count++] = objs[i];
            }
        }
    }

    qsort(visible, visible_count, sizeof(RenderObject), compare_render_objects);

    int batches = 0;
    int instances_in_batch = 0;
    int64_t batch_hash = 0;

    for (int i = 0; i < visible_count; i++) {
        if (i == 0 ||
            visible[i].shader_id != visible[i - 1].shader_id ||
            visible[i].texture_id != visible[i - 1].texture_id ||
            visible[i].mesh_id != visible[i - 1].mesh_id) {
            if (i > 0) {
                batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF;
            }
            batches++;
            instances_in_batch = 1;
        } else {
            instances_in_batch++;
        }
    }
    if (visible_count > 0) {
        batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF;
    }

    double t1 = get_time_ms();
    free(objs);
    free(visible);

    int64_t checksum = (int64_t)visible_count * 100003 + (int64_t)batches * 7919 + batch_hash;
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)checksum);
}

/* 16. Scene Graph Update (10,000 hierarchical nodes with dirty flags) */
typedef struct {
    int parent;
    float local_x, local_y, local_z;
    float world_x, world_y, world_z;
    uint8_t dirty;
} SceneNode;

void bench_scene_graph(void) {
    const int N = 10000;
    SceneNode *nodes = (SceneNode*)malloc(N * sizeof(SceneNode));
    nodes[0].parent = -1;
    nodes[0].local_x = nodes[0].local_y = nodes[0].local_z = 0.0f;
    nodes[0].world_x = nodes[0].world_y = nodes[0].world_z = 0.0f;
    nodes[0].dirty = 1;

    for (int i = 1; i < N; i++) {
        nodes[i].parent = (i - 1) / 4;
        nodes[i].local_x = (float)((i % 7) - 3) * 1.5f;
        nodes[i].local_y = (float)((i % 5) - 2) * 1.2f;
        nodes[i].local_z = (float)((i % 11) - 5) * 0.8f;
        nodes[i].world_x = nodes[i].world_y = nodes[i].world_z = 0.0f;
        nodes[i].dirty = 1;
    }

    double t0 = get_time_ms();

    for (int frame = 0; frame < 20; frame++) {
        for (int m = 0; m < 500; m++) {
            int target = (frame * 179 + m * 37) % N;
            nodes[target].local_x += 0.1f;
            nodes[target].dirty = 1;
        }

        for (int i = 0; i < N; i++) {
            int p = nodes[i].parent;
            if (p >= 0 && nodes[p].dirty) {
                nodes[i].dirty = 1;
            }
            if (nodes[i].dirty) {
                if (p < 0) {
                    nodes[i].world_x = nodes[i].local_x;
                    nodes[i].world_y = nodes[i].local_y;
                    nodes[i].world_z = nodes[i].local_z;
                } else {
                    nodes[i].world_x = nodes[p].world_x + nodes[i].local_x;
                    nodes[i].world_y = nodes[p].world_y + nodes[i].local_y;
                    nodes[i].world_z = nodes[p].world_z + nodes[i].local_z;
                }
            }
        }

        for (int i = 0; i < N; i++) nodes[i].dirty = 0;
    }

    double t1 = get_time_ms();

    double sum = 0.0;
    for (int i = 0; i < N; i++) {
        sum += nodes[i].world_x + nodes[i].world_y + nodes[i].world_z;
    }
    free(nodes);

    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)sum);
}

/* 17. Asset Loading & Memory Management (LRU Cache + Decompression) */
typedef struct {
    int asset_id;
    int size_bytes;
    uint32_t checksum;
    int last_used;
} CachedAsset;

void bench_asset_memory(void) {
    const int TOTAL_ASSETS = 500;
    const int CACHE_SLOTS = 64;
    CachedAsset cache[64];
    for (int i = 0; i < CACHE_SLOTS; i++) {
        cache[i].asset_id = -1;
        cache[i].size_bytes = 0;
        cache[i].checksum = 0;
        cache[i].last_used = -1;
    }

    double t0 = get_time_ms();

    int hits = 0;
    int misses = 0;
    int evictions = 0;
    uint32_t total_decompressed_bytes = 0;
    uint64_t hash_accumulator = 14695981039346656037ULL;

    for (int req = 0; req < 2000; req++) {
        int aid = (req % 10 < 7) ? (req % 30) : ((req * 37) % TOTAL_ASSETS);

        int found_idx = -1;
        for (int c = 0; c < CACHE_SLOTS; c++) {
            if (cache[c].asset_id == aid) {
                found_idx = c;
                break;
            }
        }

        if (found_idx >= 0) {
            hits++;
            cache[found_idx].last_used = req;
            hash_accumulator = (hash_accumulator ^ cache[found_idx].checksum) * 1099511628211ULL;
        } else {
            misses++;
            int asset_size = 2048 + (aid % 32) * 512;
            uint32_t data_cs = 0;
            for (int b = 0; b < asset_size; b++) {
                uint8_t byte_val = (uint8_t)((aid * 13 + b * 7) & 0xFF);
                data_cs = (data_cs * 33) ^ byte_val;
            }
            total_decompressed_bytes += asset_size;

            int victim = 0;
            int oldest = req + 1;
            for (int c = 0; c < CACHE_SLOTS; c++) {
                if (cache[c].asset_id == -1) {
                    victim = c;
                    break;
                }
                if (cache[c].last_used < oldest) {
                    oldest = cache[c].last_used;
                    victim = c;
                }
            }
            if (cache[victim].asset_id != -1) {
                evictions++;
            }
            cache[victim].asset_id = aid;
            cache[victim].size_bytes = asset_size;
            cache[victim].checksum = data_cs;
            cache[victim].last_used = req;

            hash_accumulator = (hash_accumulator ^ data_cs) * 1099511628211ULL;
        }
    }

    double t1 = get_time_ms();
    int64_t checksum = (int64_t)(hash_accumulator & 0x7FFFFFFF) + (int64_t)hits * 1009 + (int64_t)evictions * 31;
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", t1 - t0, (long long)checksum);
}

/* 18. Real Game Scene Loop: FPS & Frametime (100 frames integrated) */
void bench_game_frametime(void) {
    const int FRAMES = 100;
    const int ENTITIES = 1000;
    float px[1000], py[1000], pz[1000];
    float vx[1000], vy[1000], vz[1000];
    for (int i = 0; i < ENTITIES; i++) {
        px[i] = (float)((i % 200) - 100);
        py[i] = (float)(((i * 3) % 200) - 100);
        pz[i] = (float)(((i * 7) % 500) + 10);
        vx[i] = (float)((i % 7) - 3) * 0.5f;
        vy[i] = (float)((i % 5) - 2) * 0.5f;
        vz[i] = (float)((i % 11) - 5) * 0.5f;
    }

    int64_t frame_hash = 0;
    double start_total = get_time_ms();

    for (int f = 0; f < FRAMES; f++) {
        float dt = 0.016f;
        for (int i = 0; i < ENTITIES; i++) {
            px[i] += vx[i] * dt;
            py[i] += vy[i] * dt;
            pz[i] += vz[i] * dt;
            if (px[i] < -100.0f || px[i] > 100.0f) vx[i] = -vx[i];
            if (py[i] < -100.0f || py[i] > 100.0f) vy[i] = -vy[i];
            if (pz[i] < 10.0f || pz[i] > 510.0f) vz[i] = -vz[i];
        }

        int collisions = 0;
        for (int i = 0; i < 200; i++) {
            for (int j = i + 1; j < 200; j++) {
                float dx = px[i] - px[j];
                float dy = py[i] - py[j];
                float dz = pz[i] - pz[j];
                if (dx*dx + dy*dy + dz*dz < 4.0f) {
                    collisions++;
                }
            }
        }

        int visible = 0;
        for (int i = 0; i < ENTITIES; i++) {
            if (pz[i] > 10.0f && pz[i] < 450.0f && fabsf(px[i]) < pz[i] * 0.8f) {
                visible++;
            }
        }

        frame_hash = (frame_hash * 33 + collisions * 17 + visible) & 0x7FFFFFFF;
    }

    double end_total = get_time_ms();
    printf("TIME_MS: %.3f\nCHECKSUM: %lld\n", end_total - start_total, (long long)frame_hash);
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    const char *cat = argv[1];

    if (strcmp(cat, "01_cpu_primes") == 0 || strcmp(cat, "1") == 0) bench_cpu_primes();
    else if (strcmp(cat, "02_math_mandelbrot") == 0 || strcmp(cat, "2") == 0) bench_math_mandelbrot();
    else if (strcmp(cat, "03_opcode_vm") == 0 || strcmp(cat, "3") == 0) bench_opcode_vm();
    else if (strcmp(cat, "04_tight_loop") == 0 || strcmp(cat, "4") == 0) bench_tight_loop();
    else if (strcmp(cat, "05_memory_alloc") == 0 || strcmp(cat, "5") == 0) bench_memory_alloc();
    else if (strcmp(cat, "06_ram_footprint") == 0 || strcmp(cat, "6") == 0) bench_ram_footprint();
    else if (strcmp(cat, "07_file_io") == 0 || strcmp(cat, "7") == 0) bench_file_io();
    else if (strcmp(cat, "08_simd_vector") == 0 || strcmp(cat, "8") == 0) bench_simd_vector();
    else if (strcmp(cat, "09_astar_pathfinding") == 0 || strcmp(cat, "9") == 0) bench_astar_pathfinding();
    else if (strcmp(cat, "10_entity_physics") == 0 || strcmp(cat, "10") == 0) bench_entity_physics();
    else if (strcmp(cat, "11_multithreading") == 0 || strcmp(cat, "11") == 0) bench_multithreading();
    else if (strcmp(cat, "12_ecs_performance") == 0 || strcmp(cat, "12") == 0) bench_ecs_performance();
    else if (strcmp(cat, "13_collision_detection") == 0 || strcmp(cat, "13") == 0) bench_collision_detection();
    else if (strcmp(cat, "14_skeletal_animation") == 0 || strcmp(cat, "14") == 0) bench_skeletal_animation();
    else if (strcmp(cat, "15_draw_call_prep") == 0 || strcmp(cat, "15") == 0) bench_draw_call_prep();
    else if (strcmp(cat, "16_scene_graph") == 0 || strcmp(cat, "16") == 0) bench_scene_graph();
    else if (strcmp(cat, "17_asset_memory") == 0 || strcmp(cat, "17") == 0) bench_asset_memory();
    else if (strcmp(cat, "18_game_frametime") == 0 || strcmp(cat, "18") == 0) bench_game_frametime();
    else {
        fprintf(stderr, "Bilinmeyen kategori: %s\n", cat);
        return 1;
    }
    return 0;
}
