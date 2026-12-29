/* ==============================================================================
 * HoloBench — C++20 Benchmark Implementation
 * Lead Architect & Creator: Supra
 * ============================================================================== */

#include <iostream>
#include <vector>
#include <chrono>
#include <cmath>
#include <memory>
#include <fstream>
#include <thread>
#include <numeric>
#include <string>
#include <cstring>
#include <algorithm>

using namespace std::chrono;

static double now_ms() {
    return duration<double, std::milli>(high_resolution_clock::now().time_since_epoch()).count();
}

void bench_cpu_primes() {
    const int N = 2000000;
    std::vector<uint8_t> sieve(N + 1, 1);
    sieve[0] = sieve[1] = 0;

    double t0 = now_ms();
    for (int p = 2; p * p <= N; p++) {
        if (sieve[p]) {
            for (int i = p * p; i <= N; i += p) sieve[i] = 0;
        }
    }
    int count = 0;
    for (int i = 2; i <= N; i++) {
        if (sieve[i]) count++;
    }
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << count << "\n";
}

void bench_math_mandelbrot() {
    const int W = 400, H = 400, MAX_ITER = 100;
    int total_iters = 0;

    double t0 = now_ms();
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
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << total_iters << "\n";
}

void bench_opcode_vm() {
    const int N = 2000000;
    int regs[8] = {1, 2, 3, 4, 5, 6, 7, 8};

    double t0 = now_ms();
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
    double t1 = now_ms();
    long long sum = 0;
    for (int i = 0; i < 8; i++) sum += regs[i];
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << sum << "\n";
}

void bench_tight_loop() {
    const int64_t N = 50000000;
    int64_t acc = 0;

    double t0 = now_ms();
    for (int64_t i = 0; i < N; i++) {
        acc = (acc ^ i) + (i * 3) - (acc >> 5);
    }
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << acc << "\n";
}

struct TreeNode {
    int val = 1;
    std::unique_ptr<TreeNode> left;
    std::unique_ptr<TreeNode> right;
};

static std::unique_ptr<TreeNode> create_tree(int depth) {
    if (depth <= 0) return nullptr;
    auto node = std::make_unique<TreeNode>();
    node->left = create_tree(depth - 1);
    node->right = create_tree(depth - 1);
    return node;
}

static int sum_tree(const TreeNode *node) {
    if (!node) return 0;
    return node->val + sum_tree(node->left.get()) + sum_tree(node->right.get());
}

void bench_memory_alloc() {
    double t0 = now_ms();
    auto root = create_tree(18);
    int total = sum_tree(root.get());
    root.reset();
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << total << "\n";
}

void bench_ram_footprint() {
    const size_t N = 10000000;
    std::vector<int32_t> arr(N);

    double t0 = now_ms();
    for (size_t i = 0; i < N; i++) arr[i] = static_cast<int32_t>(i ^ 0x5555);
    int64_t sum = 0;
    for (size_t i = 0; i < N; i++) sum = (sum + arr[i]) % 1000000007;
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << sum << "\n";
}

void bench_file_io() {
    const std::string tmp_name = "holobench_tmp_cpp.bin";
    const int BLOCKS = 10000;
    const int BSIZE = 1024;
    std::vector<char> buf(BSIZE);
    for (int i = 0; i < BSIZE; i++) buf[i] = static_cast<char>(i & 0xFF);

    double t0 = now_ms();
    {
        std::ofstream out(tmp_name, std::ios::binary);
        for (int i = 0; i < BLOCKS; i++) out.write(buf.data(), BSIZE);
        out.flush();
    }

    uint32_t fnv = 2166136261u;
    {
        std::ifstream in(tmp_name, std::ios::binary);
        while (in.read(buf.data(), BSIZE)) {
            for (int i = 0; i < BSIZE; i++) {
                fnv = (fnv ^ static_cast<uint8_t>(buf[i])) * 16777619u;
            }
        }
    }
    std::remove(tmp_name.c_str());
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << fnv << "\n";
}

void bench_simd_vector() {
    const int N = 1000000;
    std::vector<float> a(N), b(N);
    for (int i = 0; i < N; i++) {
        a[i] = (i % 100) * 0.1f;
        b[i] = (i % 50) * 0.2f;
    }

    double t0 = now_ms();
    double dot = 0.0;
    for (int pass = 0; pass < 10; pass++) {
        dot = 0.0;
        #pragma clang loop vectorize(enable)
        for (int i = 0; i < N; i++) dot += (double)(a[i] * b[i]);
    }
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << static_cast<long long>(dot) << "\n";
}

#define GW 80
#define GH 40
void bench_astar_pathfinding() {
    std::vector<uint8_t> grid(GW * GH, 0);
    for (int x = 0; x < GW; x += 3) {
        for (int y = 0; y < GH; y++) {
            if ((y % 7) != 0) grid[y * GW + x] = 1;
        }
    }
    grid[1 * GW + 1] = 0;
    grid[38 * GW + 78] = 0;

    double t0 = now_ms();
    int path_len_res = 0;
    for (int pass = 0; pass < 100; pass++) {
        std::vector<int> dist(GW * GH, -1);
        std::vector<std::pair<int, int>> q;
        q.reserve(GW * GH);
        int qhead = 0;

        q.push_back({1, 1});
        dist[1 * GW + 1] = 0;

        static const int dx[4] = {0, 0, -1, 1};
        static const int dy[4] = {-1, 1, 0, 0};

        while (qhead < static_cast<int>(q.size())) {
            auto [cx, cy] = q[qhead++];
            if (cx == 78 && cy == 38) {
                path_len_res = dist[cy * GW + cx];
                break;
            }
            for (int d = 0; d < 4; d++) {
                int nx = cx + dx[d], ny = cy + dy[d];
                if (nx >= 0 && nx < GW && ny >= 0 && ny < GH) {
                    if (!grid[ny * GW + nx] && dist[ny * GW + nx] == -1) {
                        dist[ny * GW + nx] = dist[cy * GW + cx] + 1;
                        q.push_back({nx, ny});
                    }
                }
            }
        }
    }
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << path_len_res << "\n";
}

struct Particle { float x, y, vx, vy; };
void bench_entity_physics() {
    const int N = 4000;
    std::vector<Particle> entities(N);
    for (int i = 0; i < N; i++) {
        entities[i] = { static_cast<float>(i % 800), static_cast<float>(i % 600),
                        static_cast<float>((i % 10) - 5), static_cast<float>((i % 8) - 4) };
    }

    double t0 = now_ms();
    float dt = 0.016f, gravity = 9.8f;
    for (int f = 0; f < 100; f++) {
        for (int i = 0; i < N; i++) {
            entities[i].vy += gravity * dt;
            entities[i].x += entities[i].vx * dt;
            entities[i].y += entities[i].vy * dt;
            if (entities[i].x < 0 || entities[i].x > 800) entities[i].vx = -entities[i].vx * 0.9f;
            if (entities[i].y < 0 || entities[i].y > 600) entities[i].vy = -entities[i].vy * 0.9f;
        }
    }
    double t1 = now_ms();
    double sum = 0.0;
    for (int i = 0; i < N; i++) sum += entities[i].x + entities[i].y;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << static_cast<long long>(sum) << "\n";
}

void bench_multithreading() {
    const int64_t TOTAL = 8000000;
    const int THREADS = 4;
    std::vector<int64_t> partial_sums(THREADS, 0);
    std::vector<std::thread> workers;

    double t0 = now_ms();
    int64_t chunk = TOTAL / THREADS;
    for (int t = 0; t < THREADS; t++) {
        int64_t start = t * chunk;
        int64_t end = (t == THREADS - 1) ? TOTAL : (t + 1) * chunk;
        workers.emplace_back([&, t, start, end]() {
            int64_t s = 0;
            for (int64_t i = start; i < end; i++) {
                s += static_cast<int64_t>(std::sqrt(static_cast<double>(i & 0xFFFF)) * 10.0);
            }
            partial_sums[t] = s;
        });
    }
    for (auto &th : workers) th.join();
    int64_t total = std::accumulate(partial_sums.begin(), partial_sums.end(), 0LL);
    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << total << "\n";
}

/* 12. ECS Performance (10K, 50K, 100K entities) */
struct EcsPos { float x, y, z; };
struct EcsVel { float vx, vy, vz; };
struct EcsHealth { float hp, max_hp; };

static int64_t run_ecs_stage(int count, int ticks) {
    std::vector<EcsPos> pos(count);
    std::vector<EcsVel> vel(count);
    std::vector<EcsHealth> hp(count);

    for (int i = 0; i < count; i++) {
        pos[i] = { static_cast<float>((i % 1000) - 500),
                   static_cast<float>(((i * 3) % 1000) - 500),
                   static_cast<float>(((i * 7) % 1000) - 500) };
        vel[i] = { static_cast<float>((i % 11) - 5),
                   static_cast<float>((i % 13) - 6),
                   static_cast<float>((i % 7) - 3) };
        hp[i] = { static_cast<float>((i % 100) + 1), 100.0f };
    }

    float dt = 0.016f;
    for (int t = 0; t < ticks; t++) {
        for (int i = 0; i < count; i++) {
            pos[i].x += vel[i].vx * dt;
            pos[i].y += vel[i].vy * dt;
            pos[i].z += vel[i].vz * dt;
        }
        for (int i = 0; i < count; i++) {
            if (pos[i].x < -500.0f || pos[i].x > 500.0f) vel[i].vx = -vel[i].vx;
            if (pos[i].y < -500.0f || pos[i].y > 500.0f) vel[i].vy = -vel[i].vy;
            if (pos[i].z < -500.0f || pos[i].z > 500.0f) vel[i].vz = -vel[i].vz;
        }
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
    return static_cast<int64_t>(acc);
}

void bench_ecs_performance() {
    double t0 = now_ms();
    int64_t s1 = run_ecs_stage(10000, 10);
    int64_t s2 = run_ecs_stage(50000, 10);
    int64_t s3 = run_ecs_stage(100000, 10);
    double t1 = now_ms();
    int64_t checksum = s1 + s2 + s3;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << checksum << "\n";
}

/* 13. Collision Detection (AABB + Spatial Hashing) */
struct Box2D { float min_x, min_y, max_x, max_y; };

void bench_collision_detection() {
    const int N = 10000;
    std::vector<Box2D> boxes(N);
    for (int i = 0; i < N; i++) {
        float cx = static_cast<float>((i * 17) % 950);
        float cy = static_cast<float>((i * 23) % 950);
        float w = 10.0f + static_cast<float>(i % 15);
        float h = 10.0f + static_cast<float>(i % 15);
        boxes[i] = { cx, cy, cx + w, cy + h };
    }

    const int GRID_CELLS = 400;
    const int MAX_PER_CELL = 512;
    std::vector<int> cell_count(GRID_CELLS, 0);
    std::vector<int> cell_entries(GRID_CELLS * MAX_PER_CELL, 0);

    double t0 = now_ms();
    int64_t total_collisions = 0;

    for (int step = 0; step < 5; step++) {
        for (int i = 0; i < N; i++) {
            float dx = static_cast<float>((step * 3 + (i % 5)) - 2);
            float dy = static_cast<float>((step * 2 + (i % 7)) - 3);
            boxes[i].min_x += dx; boxes[i].max_x += dx;
            boxes[i].min_y += dy; boxes[i].max_y += dy;
        }

        std::fill(cell_count.begin(), cell_count.end(), 0);

        for (int i = 0; i < N; i++) {
            int gx0 = std::max(0, std::min(19, static_cast<int>(boxes[i].min_x / 50.0f)));
            int gx1 = std::max(0, std::min(19, static_cast<int>(boxes[i].max_x / 50.0f)));
            int gy0 = std::max(0, std::min(19, static_cast<int>(boxes[i].min_y / 50.0f)));
            int gy1 = std::max(0, std::min(19, static_cast<int>(boxes[i].max_y / 50.0f)));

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

    double t1 = now_ms();
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << total_collisions << "\n";
}

/* 14. Skeletal Animation (100, 500, 1000 characters) */
struct Mat4 { float m[16]; };

static inline void mat4_identity(Mat4 &out) {
    std::memset(out.m, 0, sizeof(out.m));
    out.m[0] = out.m[5] = out.m[10] = out.m[15] = 1.0f;
}

static inline void mat4_mul(Mat4 &out, const Mat4 &a, const Mat4 &b) {
    for (int i = 0; i < 4; i++) {
        for (int j = 0; j < 4; j++) {
            out.m[i * 4 + j] = a.m[i * 4 + 0] * b.m[0 * 4 + j] +
                               a.m[i * 4 + 1] * b.m[1 * 4 + j] +
                               a.m[i * 4 + 2] * b.m[2 * 4 + j] +
                               a.m[i * 4 + 3] * b.m[3 * 4 + j];
        }
    }
}

static int64_t run_skeletal_stage(int char_count) {
    const int BONES = 16;
    static const int parents[16] = {-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14};

    std::vector<Mat4> local_mats(BONES);
    std::vector<Mat4> world_mats(BONES);
    double sum_trace = 0.0;

    for (int c = 0; c < char_count; c++) {
        float t = static_cast<float>(c) * 0.05f;

        for (int b = 0; b < BONES; b++) {
            mat4_identity(local_mats[b]);
            float angle = std::sin(t + static_cast<float>(b) * 0.2f) * 0.3f;
            float cos_a = std::cos(angle);
            float sin_a = std::sin(angle);
            local_mats[b].m[0] = cos_a;
            local_mats[b].m[1] = -sin_a;
            local_mats[b].m[4] = sin_a;
            local_mats[b].m[5] = cos_a;
            local_mats[b].m[3]  = static_cast<float>(b) * 0.5f;
            local_mats[b].m[7]  = static_cast<float>(b) * 0.25f;
            local_mats[b].m[11] = 0.1f;
        }

        for (int b = 0; b < BONES; b++) {
            int p = parents[b];
            if (p < 0) {
                world_mats[b] = local_mats[b];
            } else {
                mat4_mul(world_mats[b], world_mats[p], local_mats[b]);
            }
            sum_trace += world_mats[b].m[0] + world_mats[b].m[5] + world_mats[b].m[10] + world_mats[b].m[15];
        }
    }
    return static_cast<int64_t>(sum_trace);
}

void bench_skeletal_animation() {
    double t0 = now_ms();
    int64_t r1 = run_skeletal_stage(100);
    int64_t r2 = run_skeletal_stage(500);
    int64_t r3 = run_skeletal_stage(1000);
    double t1 = now_ms();
    int64_t checksum = r1 + r2 + r3;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << checksum << "\n";
}

/* 15. Draw Call & CPU Render Prep */
struct RenderObject {
    float x, y, z, radius;
    uint32_t shader_id, texture_id, mesh_id;
    float depth;
};

void bench_draw_call_prep() {
    const int N = 20000;
    std::vector<RenderObject> objs(N);
    for (int i = 0; i < N; i++) {
        objs[i] = {
            static_cast<float>((i * 31) % 2000 - 1000),
            static_cast<float>((i * 17) % 600 - 300),
            static_cast<float>((i * 47) % 3000 + 10),
            5.0f,
            static_cast<uint32_t>(i % 8),
            static_cast<uint32_t>(i % 16),
            static_cast<uint32_t>(i % 32),
            static_cast<float>((i * 47) % 3000 + 10)
        };
    }

    double t0 = now_ms();

    std::vector<RenderObject> visible;
    visible.reserve(N);
    for (int i = 0; i < N; i++) {
        float z = objs[i].z;
        if (z >= 10.0f && z <= 2500.0f) {
            float x_lim = z * 0.8f + objs[i].radius;
            float y_lim = z * 0.6f + objs[i].radius;
            if (std::abs(objs[i].x) <= x_lim && std::abs(objs[i].y) <= y_lim) {
                visible.push_back(objs[i]);
            }
        }
    }

    std::sort(visible.begin(), visible.end(), [](const RenderObject &a, const RenderObject &b) {
        if (a.shader_id != b.shader_id) return a.shader_id < b.shader_id;
        if (a.texture_id != b.texture_id) return a.texture_id < b.texture_id;
        if (a.mesh_id != b.mesh_id) return a.mesh_id < b.mesh_id;
        return a.depth < b.depth;
    });

    int batches = 0;
    int instances_in_batch = 0;
    int64_t batch_hash = 0;
    int vis_count = static_cast<int>(visible.size());

    for (int i = 0; i < vis_count; i++) {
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
    if (vis_count > 0) {
        batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF;
    }

    double t1 = now_ms();
    int64_t checksum = static_cast<int64_t>(vis_count) * 100003 + static_cast<int64_t>(batches) * 7919 + batch_hash;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << checksum << "\n";
}

/* 16. Scene Graph Update */
struct SceneNode {
    int parent;
    float local_x, local_y, local_z;
    float world_x, world_y, world_z;
    uint8_t dirty;
};

void bench_scene_graph() {
    const int N = 10000;
    std::vector<SceneNode> nodes(N);
    nodes[0] = { -1, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1 };

    for (int i = 1; i < N; i++) {
        nodes[i] = {
            (i - 1) / 4,
            static_cast<float>((i % 7) - 3) * 1.5f,
            static_cast<float>((i % 5) - 2) * 1.2f,
            static_cast<float>((i % 11) - 5) * 0.8f,
            0.0f, 0.0f, 0.0f,
            1
        };
    }

    double t0 = now_ms();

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

    double t1 = now_ms();
    double sum = 0.0;
    for (int i = 0; i < N; i++) sum += nodes[i].world_x + nodes[i].world_y + nodes[i].world_z;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << static_cast<long long>(sum) << "\n";
}

/* 17. Asset Loading & Memory Management */
struct CachedAsset {
    int asset_id;
    int size_bytes;
    uint32_t checksum;
    int last_used;
};

void bench_asset_memory() {
    const int TOTAL_ASSETS = 500;
    const int CACHE_SLOTS = 64;
    CachedAsset cache[CACHE_SLOTS];
    for (int i = 0; i < CACHE_SLOTS; i++) cache[i] = { -1, 0, 0, -1 };

    double t0 = now_ms();
    int hits = 0, misses = 0, evictions = 0;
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
                uint8_t byte_val = static_cast<uint8_t>((aid * 13 + b * 7) & 0xFF);
                data_cs = (data_cs * 33) ^ byte_val;
            }

            int victim = 0, oldest = req + 1;
            for (int c = 0; c < CACHE_SLOTS; c++) {
                if (cache[c].asset_id == -1) { victim = c; break; }
                if (cache[c].last_used < oldest) { oldest = cache[c].last_used; victim = c; }
            }
            if (cache[victim].asset_id != -1) evictions++;

            cache[victim] = { aid, asset_size, data_cs, req };
            hash_accumulator = (hash_accumulator ^ data_cs) * 1099511628211ULL;
        }
    }

    double t1 = now_ms();
    int64_t checksum = static_cast<int64_t>(hash_accumulator & 0x7FFFFFFF) + static_cast<int64_t>(hits) * 1009 + static_cast<int64_t>(evictions) * 31;
    std::cout << "TIME_MS: " << (t1 - t0) << "\nCHECKSUM: " << checksum << "\n";
}

/* 18. Real Game Scene Loop: FPS & Frametime */
void bench_game_frametime() {
    const int FRAMES = 100;
    const int ENTITIES = 1000;
    std::vector<float> px(ENTITIES), py(ENTITIES), pz(ENTITIES);
    std::vector<float> vx(ENTITIES), vy(ENTITIES), vz(ENTITIES);

    for (int i = 0; i < ENTITIES; i++) {
        px[i] = static_cast<float>((i % 200) - 100);
        py[i] = static_cast<float>(((i * 3) % 200) - 100);
        pz[i] = static_cast<float>(((i * 7) % 500) + 10);
        vx[i] = static_cast<float>((i % 7) - 3) * 0.5f;
        vy[i] = static_cast<float>((i % 5) - 2) * 0.5f;
        vz[i] = static_cast<float>((i % 11) - 5) * 0.5f;
    }

    int64_t frame_hash = 0;
    double start_total = now_ms();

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
                float dx = px[i] - px[j], dy = py[i] - py[j], dz = pz[i] - pz[j];
                if (dx*dx + dy*dy + dz*dz < 4.0f) collisions++;
            }
        }

        int visible = 0;
        for (int i = 0; i < ENTITIES; i++) {
            if (pz[i] > 10.0f && pz[i] < 450.0f && std::abs(px[i]) < pz[i] * 0.8f) {
                visible++;
            }
        }

        frame_hash = (frame_hash * 33 + collisions * 17 + visible) & 0x7FFFFFFF;
    }

    double end_total = now_ms();
    std::cout << "TIME_MS: " << (end_total - start_total) << "\nCHECKSUM: " << frame_hash << "\n";
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    std::string cat = argv[1];
    if (cat == "01_cpu_primes" || cat == "1") bench_cpu_primes();
    else if (cat == "02_math_mandelbrot" || cat == "2") bench_math_mandelbrot();
    else if (cat == "03_opcode_vm" || cat == "3") bench_opcode_vm();
    else if (cat == "04_tight_loop" || cat == "4") bench_tight_loop();
    else if (cat == "05_memory_alloc" || cat == "5") bench_memory_alloc();
    else if (cat == "06_ram_footprint" || cat == "6") bench_ram_footprint();
    else if (cat == "07_file_io" || cat == "7") bench_file_io();
    else if (cat == "08_simd_vector" || cat == "8") bench_simd_vector();
    else if (cat == "09_astar_pathfinding" || cat == "9") bench_astar_pathfinding();
    else if (cat == "10_entity_physics" || cat == "10") bench_entity_physics();
    else if (cat == "11_multithreading" || cat == "11") bench_multithreading();
    else if (cat == "12_ecs_performance" || cat == "12") bench_ecs_performance();
    else if (cat == "13_collision_detection" || cat == "13") bench_collision_detection();
    else if (cat == "14_skeletal_animation" || cat == "14") bench_skeletal_animation();
    else if (cat == "15_draw_call_prep" || cat == "15") bench_draw_call_prep();
    else if (cat == "16_scene_graph" || cat == "16") bench_scene_graph();
    else if (cat == "17_asset_memory" || cat == "17") bench_asset_memory();
    else if (cat == "18_game_frametime" || cat == "18") bench_game_frametime();
    else return 1;
    return 0;
}
