# ==============================================================================
# HoloBench — Python (CPython 3.12) Benchmark Implementation
# Lead Architect & Creator: Supra
# ==============================================================================

import os
import sys
import time
import math
from concurrent.futures import ThreadPoolExecutor

def to_int32(x):
    x = x & 0xFFFFFFFF
    return x if x < 0x80000000 else x - 0x100000000

def to_int64(x):
    x = x & 0xFFFFFFFFFFFFFFFF
    return x if x < 0x8000000000000000 else x - 0x10000000000000000

# 1. CPU Primes
def bench_cpu_primes():
    N = 2000000
    sieve = bytearray([1]) * (N + 1)
    sieve[0] = 0
    sieve[1] = 0

    t0 = time.perf_counter()
    p = 2
    while p * p <= N:
        if sieve[p]:
            sieve[p*p : N+1 : p] = b'\x00' * len(range(p*p, N+1, p))
        p += 1
    count = sieve.count(1)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {count}")

# 2. Math Mandelbrot
def bench_math_mandelbrot():
    W, H, MAX_ITER = 400, 400, 100
    total_iters = 0

    t0 = time.perf_counter()
    for y in range(H):
        ci = -1.5 + 3.0 * y / H
        for x in range(W):
            cr = -2.0 + 3.0 * x / W
            zr, zi = 0.0, 0.0
            iter_count = 0
            while zr * zr + zi * zi <= 4.0 and iter_count < MAX_ITER:
                nzr = zr * zr - zi * zi + cr
                zi = 2.0 * zr * zi + ci
                zr = nzr
                iter_count += 1
            total_iters += iter_count
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {total_iters}")

# 3. Opcode VM
def bench_opcode_vm():
    N = 2000000
    regs = [1, 2, 3, 4, 5, 6, 7, 8]

    t0 = time.perf_counter()
    for i in range(N):
        op = i % 5
        r = i % 8
        if op == 0:
            regs[r] = to_int32(regs[r] + (i & 0xFF))
        elif op == 1:
            regs[r] = to_int32(regs[r] - ((i >> 2) & 0x7F))
        elif op == 2:
            regs[r] = to_int32(regs[r] * 3)
        elif op == 3:
            regs[r] = int(regs[r] / 2) if regs[r] != 0 else 1
        elif op == 4:
            regs[r] = to_int32(regs[r] ^ (i & 0xAA))
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {sum(regs)}")

# 4. Tight Loop
def bench_tight_loop():
    N = 50000000
    acc = 0

    t0 = time.perf_counter()
    for i in range(N):
        acc = to_int64((acc ^ i) + (i * 3) - (acc >> 5))
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {acc}")

# 5. Memory Allocation
class TreeNode:
    __slots__ = ('val', 'left', 'right')
    def __init__(self, val=1, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

def create_tree(depth):
    if depth <= 0:
        return None
    return TreeNode(1, create_tree(depth - 1), create_tree(depth - 1))

def sum_tree(node):
    if node is None:
        return 0
    return node.val + sum_tree(node.left) + sum_tree(node.right)

def bench_memory_alloc():
    t0 = time.perf_counter()
    root = create_tree(18)
    s = sum_tree(root)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {s}")

# 6. RAM Footprint
def bench_ram_footprint():
    N = 10000000
    t0 = time.perf_counter()
    arr = [(i ^ 0x5555) for i in range(N)]
    s = 0
    MOD = 1000000007
    for v in arr:
        s = (s + v) % MOD
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {s}")

# 7. File I/O
def bench_file_io():
    tmp_name = "holobench_tmp_py.bin"
    BLOCKS = 10000
    BSIZE = 1024
    buf = bytes([i & 0xFF for i in range(BSIZE)])

    t0 = time.perf_counter()
    with open(tmp_name, "wb") as fw:
        for _ in range(BLOCKS):
            fw.write(buf)
        fw.flush()
        os.fsync(fw.fileno())

    fnv = 2166136261
    with open(tmp_name, "rb") as fr:
        while True:
            chunk = fr.read(BSIZE)
            if not chunk:
                break
            for b in chunk:
                fnv = ((fnv ^ b) * 16777619) & 0xFFFFFFFF
    os.remove(tmp_name)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {fnv}")

# 8. SIMD Vector
def bench_simd_vector():
    N = 1000000
    a = [(i % 100) * 0.1 for i in range(N)]
    b = [(i % 50) * 0.2 for i in range(N)]

    t0 = time.perf_counter()
    dot = 0.0
    for _ in range(10):
        dot = sum(x * y for x, y in zip(a, b))
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {int(dot)}")

# 9. A* Pathfinding
GW = 80
GH = 40
def bench_astar_pathfinding():
    grid = bytearray(GW * GH)
    for x in range(0, GW, 3):
        for y in range(GH):
            if y % 7 != 0:
                grid[y * GW + x] = 1
    grid[1 * GW + 1] = 0
    grid[38 * GW + 78] = 0

    dx = [0, 0, -1, 1]
    dy = [-1, 1, 0, 0]

    t0 = time.perf_counter()
    path_len_res = 0

    for _ in range(100):
        dist = [-1] * (GW * GH)
        queue_x = [0] * (GW * GH)
        queue_y = [0] * (GW * GH)
        qhead, qtail = 0, 1
        queue_x[0] = 1
        queue_y[0] = 1
        dist[1 * GW + 1] = 0

        while qhead < qtail:
            cx = queue_x[qhead]
            cy = queue_y[qhead]
            qhead += 1
            if cx == 78 and cy == 38:
                path_len_res = dist[cy * GW + cx]
                break
            for d in range(4):
                nx = cx + dx[d]
                ny = cy + dy[d]
                if 0 <= nx < GW and 0 <= ny < GH:
                    idx = ny * GW + nx
                    if grid[idx] == 0 and dist[idx] == -1:
                        dist[idx] = dist[cy * GW + cx] + 1
                        queue_x[qtail] = nx
                        queue_y[qtail] = ny
                        qtail += 1
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {path_len_res}")

# 10. Entity & Physics
class Entity:
    __slots__ = ('x', 'y', 'vx', 'vy')
    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy

def bench_entity_physics():
    N = 4000
    entities = [Entity(float(i % 800), float(i % 600), float((i % 10) - 5), float((i % 8) - 4)) for i in range(N)]

    t0 = time.perf_counter()
    dt = 0.016
    gravity = 9.8

    for _ in range(100):
        for e in entities:
            e.vy += gravity * dt
            e.x += e.vx * dt
            e.y += e.vy * dt
            if e.x < 0 or e.x > 800:
                e.vx = -e.vx * 0.9
            if e.y < 0 or e.y > 600:
                e.vy = -e.vy * 0.9
    t1 = time.perf_counter()
    s = sum(e.x + e.y for e in entities)
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {int(s)}")

# 11. Multithreading
def _worker(start, end):
    s = 0
    for i in range(start, end):
        s += int(math.sqrt(i & 0xFFFF) * 10.0)
    return s

def bench_multithreading():
    TOTAL = 8000000
    THREADS = 4
    chunk = TOTAL // THREADS

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=THREADS) as ex:
        futures = []
        for t in range(THREADS):
            start = t * chunk
            end = TOTAL if t == THREADS - 1 else (t + 1) * chunk
            futures.append(ex.submit(_worker, start, end))
        total_sum = sum(f.result() for f in futures)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {total_sum}")

# 12. ECS Performance
def _run_ecs_stage(count, ticks):
    pos_x = [float((i % 1000) - 500) for i in range(count)]
    pos_y = [float(((i * 3) % 1000) - 500) for i in range(count)]
    pos_z = [float(((i * 7) % 1000) - 500) for i in range(count)]
    vel_vx = [float((i % 11) - 5) for i in range(count)]
    vel_vy = [float((i % 13) - 6) for i in range(count)]
    vel_vz = [float((i % 7) - 3) for i in range(count)]
    hp = [float((i % 100) + 1) for i in range(count)]
    max_hp = 100.0

    dt = 0.016
    for _ in range(ticks):
        for i in range(count):
            pos_x[i] += vel_vx[i] * dt
            pos_y[i] += vel_vy[i] * dt
            pos_z[i] += vel_vz[i] * dt
        for i in range(count):
            if pos_x[i] < -500.0 or pos_x[i] > 500.0: vel_vx[i] = -vel_vx[i]
            if pos_y[i] < -500.0 or pos_y[i] > 500.0: vel_vy[i] = -vel_vy[i]
            if pos_z[i] < -500.0 or pos_z[i] > 500.0: vel_vz[i] = -vel_vz[i]
        for i in range(count):
            hp[i] += 0.5 * dt
            if hp[i] > max_hp: hp[i] = max_hp
            if hp[i] > 50.0: pos_x[i] += 0.01

    acc = sum(pos_x[i] + pos_y[i] + pos_z[i] + hp[i] for i in range(count))
    return int(acc)

def bench_ecs_performance():
    t0 = time.perf_counter()
    s1 = _run_ecs_stage(10000, 10)
    s2 = _run_ecs_stage(50000, 10)
    s3 = _run_ecs_stage(100000, 10)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {s1 + s2 + s3}")

# 13. Collision Detection (AABB + Spatial Hashing)
def bench_collision_detection():
    N = 10000
    boxes = []
    for i in range(N):
        cx = float((i * 17) % 950)
        cy = float((i * 23) % 950)
        w = 10.0 + float(i % 15)
        h = 10.0 + float(i % 15)
        boxes.append([cx, cy, cx + w, cy + h])

    GRID_CELLS = 400
    MAX_PER_CELL = 512
    cell_count = [0] * GRID_CELLS
    cell_entries = [0] * (GRID_CELLS * MAX_PER_CELL)

    t0 = time.perf_counter()
    total_collisions = 0

    for step in range(5):
        for i in range(N):
            dx = float((step * 3 + (i % 5)) - 2)
            dy = float((step * 2 + (i % 7)) - 3)
            boxes[i][0] += dx
            boxes[i][2] += dx
            boxes[i][1] += dy
            boxes[i][3] += dy

        cell_count = [0] * GRID_CELLS

        for i in range(N):
            b = boxes[i]
            gx0 = max(0, min(19, int(b[0] / 50.0)))
            gx1 = max(0, min(19, int(b[2] / 50.0)))
            gy0 = max(0, min(19, int(b[1] / 50.0)))
            gy1 = max(0, min(19, int(b[3] / 50.0)))

            for gy in range(gy0, gy1 + 1):
                for gx in range(gx0, gx1 + 1):
                    c_idx = gy * 20 + gx
                    cnt = cell_count[c_idx]
                    if cnt < MAX_PER_CELL:
                        cell_entries[c_idx * MAX_PER_CELL + cnt] = i
                        cell_count[c_idx] = cnt + 1

        for c in range(GRID_CELLS):
            cnt = cell_count[c]
            base = c * MAX_PER_CELL
            for i in range(cnt):
                a = cell_entries[base + i]
                ba = boxes[a]
                for j in range(i + 1, cnt):
                    b_idx = cell_entries[base + j]
                    bb = boxes[b_idx]
                    if (ba[2] >= bb[0] and ba[0] <= bb[2] and
                        ba[3] >= bb[1] and ba[1] <= bb[3]):
                        total_collisions += 1

    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {total_collisions}")

# 14. Skeletal Animation
def _mat4_identity():
    return [1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0]

def _mat4_mul(a, b):
    out = [0.0] * 16
    for i in range(4):
        for j in range(4):
            out[i * 4 + j] = (a[i * 4 + 0] * b[0 * 4 + j] +
                              a[i * 4 + 1] * b[1 * 4 + j] +
                              a[i * 4 + 2] * b[2 * 4 + j] +
                              a[i * 4 + 3] * b[3 * 4 + j])
    return out

def _run_skeletal_stage(char_count):
    BONES = 16
    parents = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14]
    sum_trace = 0.0

    for c in range(char_count):
        t = c * 0.05
        local_mats = []
        for b in range(BONES):
            m = _mat4_identity()
            angle = math.sin(t + b * 0.2) * 0.3
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            m[0] = cos_a
            m[1] = -sin_a
            m[4] = sin_a
            m[5] = cos_a
            m[3] = b * 0.5
            m[7] = b * 0.25
            m[11] = 0.1
            local_mats.append(m)

        world_mats = [None] * BONES
        for b in range(BONES):
            p = parents[b]
            if p < 0:
                world_mats[b] = local_mats[b]
            else:
                world_mats[b] = _mat4_mul(world_mats[p], local_mats[b])
            wm = world_mats[b]
            sum_trace += wm[0] + wm[5] + wm[10] + wm[15]
    return int(sum_trace)

def bench_skeletal_animation():
    t0 = time.perf_counter()
    r1 = _run_skeletal_stage(100)
    r2 = _run_skeletal_stage(500)
    r3 = _run_skeletal_stage(1000)
    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {r1 + r2 + r3}")

# 15. Draw Call Prep
def bench_draw_call_prep():
    N = 20000
    objs = []
    for i in range(N):
        objs.append({
            "x": float((i * 31) % 2000 - 1000),
            "y": float((i * 17) % 600 - 300),
            "z": float((i * 47) % 3000 + 10),
            "radius": 5.0,
            "shader_id": i % 8,
            "texture_id": i % 16,
            "mesh_id": i % 32,
            "depth": float((i * 47) % 3000 + 10)
        })

    t0 = time.perf_counter()
    visible = []
    for o in objs:
        z = o["z"]
        if 10.0 <= z <= 2500.0:
            x_lim = z * 0.8 + o["radius"]
            y_lim = z * 0.6 + o["radius"]
            if abs(o["x"]) <= x_lim and abs(o["y"]) <= y_lim:
                visible.append(o)

    visible.sort(key=lambda o: (o["shader_id"], o["texture_id"], o["mesh_id"], o["depth"]))

    batches = 0
    instances_in_batch = 0
    batch_hash = 0
    vis_count = len(visible)

    for i in range(vis_count):
        curr = visible[i]
        prev = visible[i - 1] if i > 0 else None
        if i == 0 or (curr["shader_id"] != prev["shader_id"] or
                      curr["texture_id"] != prev["texture_id"] or
                      curr["mesh_id"] != prev["mesh_id"]):
            if i > 0:
                batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF
            batches += 1
            instances_in_batch = 1
        else:
            instances_in_batch += 1

    if vis_count > 0:
        batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF

    t1 = time.perf_counter()
    checksum = vis_count * 100003 + batches * 7919 + batch_hash
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {checksum}")

# 16. Scene Graph Update
def bench_scene_graph():
    N = 10000
    parents = [-1] + [(i - 1) // 4 for i in range(1, N)]
    local_x = [0.0] + [float((i % 7) - 3) * 1.5 for i in range(1, N)]
    local_y = [0.0] + [float((i % 5) - 2) * 1.2 for i in range(1, N)]
    local_z = [0.0] + [float((i % 11) - 5) * 0.8 for i in range(1, N)]
    world_x = [0.0] * N
    world_y = [0.0] * N
    world_z = [0.0] * N
    dirty = [1] * N

    t0 = time.perf_counter()

    for frame in range(20):
        for m in range(500):
            target = (frame * 179 + m * 37) % N
            local_x[target] += 0.1
            dirty[target] = 1

        for i in range(N):
            p = parents[i]
            if p >= 0 and dirty[p]:
                dirty[i] = 1
            if dirty[i]:
                if p < 0:
                    world_x[i] = local_x[i]
                    world_y[i] = local_y[i]
                    world_z[i] = local_z[i]
                else:
                    world_x[i] = world_x[p] + local_x[i]
                    world_y[i] = world_y[p] + local_y[i]
                    world_z[i] = world_z[p] + local_z[i]

        for i in range(N):
            dirty[i] = 0

    t1 = time.perf_counter()
    s = sum(world_x[i] + world_y[i] + world_z[i] for i in range(N))
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {int(s)}")

# 17. Asset Loading & Memory Management
def bench_asset_memory():
    TOTAL_ASSETS = 500
    CACHE_SLOTS = 64
    cache_aid = [-1] * CACHE_SLOTS
    cache_cs = [0] * CACHE_SLOTS
    cache_last = [-1] * CACHE_SLOTS

    t0 = time.perf_counter()
    hits = 0
    misses = 0
    evictions = 0
    hash_accumulator = 14695981039346656037
    MASK64 = 0xFFFFFFFFFFFFFFFF
    PRIME64 = 1099511628211

    for req in range(2000):
        aid = (req % 30) if (req % 10 < 7) else ((req * 37) % TOTAL_ASSETS)

        found_idx = -1
        for c in range(CACHE_SLOTS):
            if cache_aid[c] == aid:
                found_idx = c
                break

        if found_idx >= 0:
            hits += 1
            cache_last[found_idx] = req
            hash_accumulator = ((hash_accumulator ^ cache_cs[found_idx]) * PRIME64) & MASK64
        else:
            misses += 1
            asset_size = 2048 + (aid % 32) * 512
            data_cs = 0
            for b in range(asset_size):
                byte_val = (aid * 13 + b * 7) & 0xFF
                data_cs = ((data_cs * 33) ^ byte_val) & 0xFFFFFFFF

            victim = 0
            oldest = req + 1
            for c in range(CACHE_SLOTS):
                if cache_aid[c] == -1:
                    victim = c
                    break
                if cache_last[c] < oldest:
                    oldest = cache_last[c]
                    victim = c
            if cache_aid[victim] != -1:
                evictions += 1

            cache_aid[victim] = aid
            cache_cs[victim] = data_cs
            cache_last[victim] = req
            hash_accumulator = ((hash_accumulator ^ data_cs) * PRIME64) & MASK64

    t1 = time.perf_counter()
    checksum = (hash_accumulator & 0x7FFFFFFF) + hits * 1009 + evictions * 31
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {checksum}")

# 18. Real Game Scene Loop: FPS & Frametime
def bench_game_frametime():
    FRAMES = 100
    ENTITIES = 1000
    px = [float((i % 200) - 100) for i in range(ENTITIES)]
    py = [float(((i * 3) % 200) - 100) for i in range(ENTITIES)]
    pz = [float(((i * 7) % 500) + 10) for i in range(ENTITIES)]
    vx = [float((i % 7) - 3) * 0.5 for i in range(ENTITIES)]
    vy = [float((i % 5) - 2) * 0.5 for i in range(ENTITIES)]
    vz = [float((i % 11) - 5) * 0.5 for i in range(ENTITIES)]

    frame_hash = 0
    t0 = time.perf_counter()

    for f in range(FRAMES):
        dt = 0.016
        for i in range(ENTITIES):
            px[i] += vx[i] * dt
            py[i] += vy[i] * dt
            pz[i] += vz[i] * dt
            if px[i] < -100.0 or px[i] > 100.0: vx[i] = -vx[i]
            if py[i] < -100.0 or py[i] > 100.0: vy[i] = -vy[i]
            if pz[i] < 10.0 or pz[i] > 510.0: vz[i] = -vz[i]

        collisions = 0
        for i in range(200):
            for j in range(i + 1, 200):
                dx = px[i] - px[j]
                dy = py[i] - py[j]
                dz = pz[i] - pz[j]
                if dx*dx + dy*dy + dz*dz < 4.0:
                    collisions += 1

        visible = 0
        for i in range(ENTITIES):
            if 10.0 < pz[i] < 450.0 and abs(px[i]) < pz[i] * 0.8:
                visible += 1

        frame_hash = (frame_hash * 33 + collisions * 17 + visible) & 0x7FFFFFFF

    t1 = time.perf_counter()
    print(f"TIME_MS: {(t1 - t0) * 1000.0:.3f}\nCHECKSUM: {frame_hash}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(0)
    cat = sys.argv[1]
    dispatch = {
        "01_cpu_primes": bench_cpu_primes, "1": bench_cpu_primes,
        "02_math_mandelbrot": bench_math_mandelbrot, "2": bench_math_mandelbrot,
        "03_opcode_vm": bench_opcode_vm, "3": bench_opcode_vm,
        "04_tight_loop": bench_tight_loop, "4": bench_tight_loop,
        "05_memory_alloc": bench_memory_alloc, "5": bench_memory_alloc,
        "06_ram_footprint": bench_ram_footprint, "6": bench_ram_footprint,
        "07_file_io": bench_file_io, "7": bench_file_io,
        "08_simd_vector": bench_simd_vector, "8": bench_simd_vector,
        "09_astar_pathfinding": bench_astar_pathfinding, "9": bench_astar_pathfinding,
        "10_entity_physics": bench_entity_physics, "10": bench_entity_physics,
        "11_multithreading": bench_multithreading, "11": bench_multithreading,
        "12_ecs_performance": bench_ecs_performance, "12": bench_ecs_performance,
        "13_collision_detection": bench_collision_detection, "13": bench_collision_detection,
        "14_skeletal_animation": bench_skeletal_animation, "14": bench_skeletal_animation,
        "15_draw_call_prep": bench_draw_call_prep, "15": bench_draw_call_prep,
        "16_scene_graph": bench_scene_graph, "16": bench_scene_graph,
        "17_asset_memory": bench_asset_memory, "17": bench_asset_memory,
        "18_game_frametime": bench_game_frametime, "18": bench_game_frametime,
    }
    fn = dispatch.get(cat)
    if fn:
        fn()
    else:
        sys.stderr.write(f"Bilinmeyen kategori: {cat}\n")
        sys.exit(1)
