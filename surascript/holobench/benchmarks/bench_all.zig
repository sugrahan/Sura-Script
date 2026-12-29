// ==============================================================================
// HoloBench — Zig & SuraNative Zig Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

const std = @import("std");
const print = std.debug.print;

extern "kernel32" fn QueryPerformanceCounter(lpPerformanceCount: *i64) callconv(@import("std").builtin.CallingConvention.winapi) c_int;
extern "kernel32" fn QueryPerformanceFrequency(lpFrequency: *i64) callconv(@import("std").builtin.CallingConvention.winapi) c_int;

fn getNowMs() f64 {
    var counter: i64 = 0;
    var freq: i64 = 0;
    _ = QueryPerformanceFrequency(&freq);
    _ = QueryPerformanceCounter(&counter);
    if (freq == 0) return 0.0;
    return (@as(f64, @floatFromInt(counter)) * 1000.0) / @as(f64, @floatFromInt(freq));
}

// 1. CPU Primes
fn benchCpuPrimes(allocator: std.mem.Allocator) !void {
    const N: usize = 2000000;
    var sieve = try allocator.alloc(u8, N + 1);
    defer allocator.free(sieve);
    @memset(sieve, 1);
    sieve[0] = 0;
    sieve[1] = 0;

    const t0 = getNowMs();
    var p: usize = 2;
    while (p * p <= N) : (p += 1) {
        if (sieve[p] == 1) {
            var i: usize = p * p;
            while (i <= N) : (i += p) {
                sieve[i] = 0;
            }
        }
    }
    var count: usize = 0;
    for (2..N + 1) |i| {
        if (sieve[i] == 1) count += 1;
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, count });
}

// 2. Math Mandelbrot
fn benchMathMandelbrot() void {
    const W: usize = 400;
    const H: usize = 400;
    const MAX_ITER: usize = 100;
    var total_iters: usize = 0;

    const t0 = getNowMs();
    var y: usize = 0;
    while (y < H) : (y += 1) {
        const ci = -1.5 + 3.0 * @as(f64, @floatFromInt(y)) / @as(f64, @floatFromInt(H));
        var x: usize = 0;
        while (x < W) : (x += 1) {
            const cr = -2.0 + 3.0 * @as(f64, @floatFromInt(x)) / @as(f64, @floatFromInt(W));
            var zr: f64 = 0.0;
            var zi: f64 = 0.0;
            var iter: usize = 0;
            while (zr * zr + zi * zi <= 4.0 and iter < MAX_ITER) : (iter += 1) {
                const nzr = zr * zr - zi * zi + cr;
                zi = 2.0 * zr * zi + ci;
                zr = nzr;
            }
            total_iters += iter;
        }
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, total_iters });
}

// 3. Opcode VM
fn benchOpcodeVm() void {
    const N: usize = 2000000;
    var regs: [8]i32 = .{ 1, 2, 3, 4, 5, 6, 7, 8 };

    const t0 = getNowMs();
    for (0..N) |i| {
        const op = i % 5;
        const r = i % 8;
        switch (op) {
            0 => regs[r] += @as(i32, @intCast(i & 0xFF)),
            1 => regs[r] -= @as(i32, @intCast((i >> 2) & 0x7F)),
            2 => regs[r] *= 3,
            3 => regs[r] = if (regs[r] != 0) @divTrunc(regs[r], 2) else 1,
            4 => regs[r] ^= @as(i32, @intCast(i & 0xAA)),
            else => {},
        }
    }
    const t1 = getNowMs();
    var sum: i64 = 0;
    for (regs) |v| sum += v;
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, sum });
}

// 4. Tight Loop
fn benchTightLoop() void {
    const N: i64 = 50000000;
    var acc: i64 = 0;

    const t0 = getNowMs();
    var i: i64 = 0;
    while (i < N) : (i += 1) {
        acc = (acc ^ i) +% (i *% 3) -% (acc >> 5);
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, acc });
}

// 5. Memory Allocation
const TreeNode = struct {
    val: i32 = 1,
    left: ?*TreeNode = null,
    right: ?*TreeNode = null,
};

fn createTree(allocator: std.mem.Allocator, depth: usize) ?*TreeNode {
    if (depth == 0) return null;
    const node = allocator.create(TreeNode) catch return null;
    node.val = 1;
    node.left = createTree(allocator, depth - 1);
    node.right = createTree(allocator, depth - 1);
    return node;
}

fn sumAndFreeTree(allocator: std.mem.Allocator, node: ?*TreeNode) i32 {
    if (node) |n| {
        const s = n.val + sumAndFreeTree(allocator, n.left) + sumAndFreeTree(allocator, n.right);
        allocator.destroy(n);
        return s;
    }
    return 0;
}

fn benchMemoryAlloc() !void {
    // ArenaAllocator kullan: toplu alloc+free, page_allocator'ın her node için
    // ayrı sayfa tahsis etmesinin yol açtığı 1GB bellek sorununu engeller.
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const allocator = arena.allocator();

    const t0 = getNowMs();
    const root = createTree(allocator, 18);
    const total = sumAndFreeTree(allocator, root);
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, total });
}

// 6. RAM Footprint
fn benchRamFootprint(allocator: std.mem.Allocator) !void {
    const N: usize = 10000000;
    var arr = try allocator.alloc(i32, N);
    defer allocator.free(arr);

    const t0 = getNowMs();
    for (0..N) |i| {
        arr[i] = @as(i32, @intCast(i ^ 0x5555));
    }
    var sum: i64 = 0;
    for (0..N) |i| {
        sum = @mod(sum + arr[i], 1000000007);
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, sum });
}

extern "c" fn fopen(filename: [*:0]const u8, mode: [*:0]const u8) ?*anyopaque;
extern "c" fn fwrite(ptr: [*]const u8, size: usize, count: usize, stream: *anyopaque) usize;
extern "c" fn fread(ptr: [*]u8, size: usize, count: usize, stream: *anyopaque) usize;
extern "c" fn fflush(stream: *anyopaque) c_int;
extern "c" fn fclose(stream: *anyopaque) c_int;
extern "c" fn remove(filename: [*:0]const u8) c_int;

// 7. File I/O
fn benchFileIo() !void {
    const tmp_name: [*:0]const u8 = "holobench_tmp_zig.bin";
    const BLOCKS: usize = 10000;
    const BSIZE: usize = 1024;
    var buf: [BSIZE]u8 = undefined;
    for (0..BSIZE) |i| buf[i] = @as(u8, @intCast(i & 0xFF));

    const t0 = getNowMs();
    if (fopen(tmp_name, "wb")) |fw| {
        for (0..BLOCKS) |_| {
            _ = fwrite(&buf, 1, BSIZE, fw);
        }
        _ = fflush(fw);
        _ = fclose(fw);
    }

    var fnv: u32 = 2166136261;
    if (fopen(tmp_name, "rb")) |fr| {
        while (true) {
            const bytes_read = fread(&buf, 1, BSIZE, fr);
            if (bytes_read == 0) break;
            for (buf[0..bytes_read]) |b| {
                fnv = (fnv ^ b) *% 16777619;
            }
        }
        _ = fclose(fr);
    }
    _ = remove(tmp_name);
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, fnv });
}

// 8. SIMD Vector
fn benchSimdVector(allocator: std.mem.Allocator) !void {
    const N: usize = 1000000;
    // f64 dizileri kullan: C/Rust/Go ile özdeş FP davranışı → tutarlı checksum
    var a = try allocator.alloc(f64, N);
    defer allocator.free(a);
    var b = try allocator.alloc(f64, N);
    defer allocator.free(b);

    for (0..N) |i| {
        a[i] = @as(f64, @floatFromInt(i % 100)) * 0.1;
        b[i] = @as(f64, @floatFromInt(i % 50)) * 0.2;
    }

    const t0 = getNowMs();
    var dot: f64 = 0.0;
    for (0..10) |_| {
        dot = 0.0;
        // Scalar döngü: C ile özdeş toplama sırası → tutarlı checksum
        for (0..N) |i| {
            dot += a[i] * b[i];
        }
    }
    const t1 = getNowMs();
    // Tüm dillerde tutarlı checksum: floor kullan (C, Rust, Go ile aynı)
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, @as(i64, @intFromFloat(@floor(dot))) });}

// 9. A* Pathfinding
const GW: usize = 80;
const GH: usize = 40;
fn benchAstarPathfinding() void {
    var grid: [GW * GH]u8 = @splat(0);
    var x: usize = 0;
    while (x < GW) : (x += 3) {
        var y: usize = 0;
        while (y < GH) : (y += 1) {
            if ((y % 7) != 0) grid[y * GW + x] = 1;
        }
    }
    grid[1 * GW + 1] = 0;
    grid[38 * GW + 78] = 0;

    const t0 = getNowMs();
    var path_len_res: i32 = 0;

    for (0..100) |_| {
        var dist: [GW * GH]i32 = @splat(-1);
        var qx: [GW * GH]usize = undefined;
        var qy: [GW * GH]usize = undefined;
        var qhead: usize = 0;
        var qtail: usize = 0;

        qx[qtail] = 1;
        qy[qtail] = 1;
        qtail += 1;
        dist[1 * GW + 1] = 0;

        const dx = [_]i32{ 0, 0, -1, 1 };
        const dy = [_]i32{ -1, 1, 0, 0 };

        while (qhead < qtail) {
            const cx = qx[qhead];
            const cy = qy[qhead];
            qhead += 1;

            if (cx == 78 and cy == 38) {
                path_len_res = dist[cy * GW + cx];
                break;
            }

            for (0..4) |d| {
                const nx_i = @as(i32, @intCast(cx)) + dx[d];
                const ny_i = @as(i32, @intCast(cy)) + dy[d];
                if (nx_i >= 0 and nx_i < GW and ny_i >= 0 and ny_i < GH) {
                    const nx = @as(usize, @intCast(nx_i));
                    const ny = @as(usize, @intCast(ny_i));
                    if (grid[ny * GW + nx] == 0 and dist[ny * GW + nx] == -1) {
                        dist[ny * GW + nx] = dist[cy * GW + cx] + 1;
                        qx[qtail] = nx;
                        qy[qtail] = ny;
                        qtail += 1;
                    }
                }
            }
        }
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, path_len_res });
}

// 10. Entity Physics
const Particle = struct { x: f32, y: f32, vx: f32, vy: f32 };
fn benchEntityPhysics(allocator: std.mem.Allocator) !void {
    const N: usize = 4000;
    var entities = try allocator.alloc(Particle, N);
    defer allocator.free(entities);

    for (0..N) |i| {
        entities[i] = .{
            .x = @as(f32, @floatFromInt(i % 800)),
            .y = @as(f32, @floatFromInt(i % 600)),
            .vx = @as(f32, @floatFromInt((i % 10))) - 5.0,
            .vy = @as(f32, @floatFromInt((i % 8))) - 4.0,
        };
    }

    const t0 = getNowMs();
    const dt: f32 = 0.016;
    const gravity: f32 = 9.8;

    for (0..100) |_| {
        for (0..N) |i| {
            entities[i].vy += gravity * dt;
            entities[i].x += entities[i].vx * dt;
            entities[i].y += entities[i].vy * dt;
            if (entities[i].x < 0 or entities[i].x > 800) entities[i].vx = -entities[i].vx * 0.9;
            if (entities[i].y < 0 or entities[i].y > 600) entities[i].vy = -entities[i].vy * 0.9;
        }
    }
    const t1 = getNowMs();
    var sum: f64 = 0.0;
    for (0..N) |i| sum += entities[i].x + entities[i].y;
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, @as(i64, @intFromFloat(sum)) });
}

// 11. Multithreading
fn benchMultithreading() !void {
    const TOTAL: usize = 8000000;
    const THREADS: usize = 4;
    var sums: [THREADS]i64 = @splat(0);
    var threads: [THREADS]std.Thread = undefined;

    const Worker = struct {
        fn run(start: usize, end: usize, out_sum: *i64) void {
            var s: i64 = 0;
            for (start..end) |i| {
                const root = @sqrt(@as(f64, @floatFromInt(i & 0xFFFF)));
                s += @as(i64, @intFromFloat(root * 10.0));
            }
            out_sum.* = s;
        }
    };

    const t0 = getNowMs();
    const chunk = TOTAL / THREADS;
    for (0..THREADS) |t| {
        const start = t * chunk;
        const end = if (t == THREADS - 1) TOTAL else (t + 1) * chunk;
        threads[t] = try std.Thread.spawn(.{}, Worker.run, .{ start, end, &sums[t] });
    }
    for (0..THREADS) |t| {
        threads[t].join();
    }
    var total_sum: i64 = 0;
    for (sums) |s| total_sum += s;
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, total_sum });
}

// 12. ECS Performance
fn runEcsStage(allocator: std.mem.Allocator, count: usize, ticks: usize) !i64 {
    var posX = try allocator.alloc(f32, count); defer allocator.free(posX);
    var posY = try allocator.alloc(f32, count); defer allocator.free(posY);
    var posZ = try allocator.alloc(f32, count); defer allocator.free(posZ);
    var velX = try allocator.alloc(f32, count); defer allocator.free(velX);
    var velY = try allocator.alloc(f32, count); defer allocator.free(velY);
    var velZ = try allocator.alloc(f32, count); defer allocator.free(velZ);
    var hp   = try allocator.alloc(f32, count); defer allocator.free(hp);

    for (0..count) |i| {
        posX[i] = @as(f32, @floatFromInt(i % 1000)) - 500;
        posY[i] = @as(f32, @floatFromInt((i * 3) % 1000)) - 500;
        posZ[i] = @as(f32, @floatFromInt((i * 7) % 1000)) - 500;
        velX[i] = @as(f32, @floatFromInt(i % 11)) - 5;
        velY[i] = @as(f32, @floatFromInt(i % 13)) - 6;
        velZ[i] = @as(f32, @floatFromInt(i % 7)) - 3;
        hp[i]   = @as(f32, @floatFromInt(i % 100)) + 1;
    }
    const dt: f32 = 0.016;
    for (0..ticks) |_| {
        for (0..count) |i| {
            posX[i] += velX[i] * dt;
            posY[i] += velY[i] * dt;
            posZ[i] += velZ[i] * dt;
        }
        for (0..count) |i| {
            if (posX[i] < -500 or posX[i] > 500) velX[i] = -velX[i];
            if (posY[i] < -500 or posY[i] > 500) velY[i] = -velY[i];
            if (posZ[i] < -500 or posZ[i] > 500) velZ[i] = -velZ[i];
        }
        for (0..count) |i| {
            hp[i] += 0.5 * dt;
            if (hp[i] > 100) hp[i] = 100;
            if (hp[i] > 50)  posX[i] += 0.01;
        }
    }
    var acc: f64 = 0;
    for (0..count) |i| acc += @as(f64, posX[i]) + @as(f64, posY[i]) + @as(f64, posZ[i]) + @as(f64, hp[i]);
    return @as(i64, @intFromFloat(acc));
}

fn benchEcsPerformance(allocator: std.mem.Allocator) !void {
    const t0 = getNowMs();
    const s1 = try runEcsStage(allocator, 10000, 10);
    const s2 = try runEcsStage(allocator, 50000, 10);
    const s3 = try runEcsStage(allocator, 100000, 10);
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, s1 + s2 + s3 });
}

// 13. Collision Detection (AABB + Spatial Hashing)
fn benchCollisionDetection(allocator: std.mem.Allocator) !void {
    const N: usize = 10000;
    const GRID_CELLS: usize = 400;
    const MAX_PER_CELL: usize = 512;

    var minX = try allocator.alloc(f32, N); defer allocator.free(minX);
    var minY = try allocator.alloc(f32, N); defer allocator.free(minY);
    var maxX = try allocator.alloc(f32, N); defer allocator.free(maxX);
    var maxY = try allocator.alloc(f32, N); defer allocator.free(maxY);

    for (0..N) |i| {
        const cx: f32 = @floatFromInt(i * 17 % 950);
        const cy: f32 = @floatFromInt(i * 23 % 950);
        const w: f32  = 10 + @as(f32, @floatFromInt(i % 15));
        const h: f32  = 10 + @as(f32, @floatFromInt(i % 15));
        minX[i] = cx; maxX[i] = cx + w;
        minY[i] = cy; maxY[i] = cy + h;
    }

    var cellCount   = try allocator.alloc(usize, GRID_CELLS);       defer allocator.free(cellCount);
    var cellEntries = try allocator.alloc(usize, GRID_CELLS * MAX_PER_CELL); defer allocator.free(cellEntries);

    const t0 = getNowMs();
    var totalCollisions: i64 = 0;

    for (0..5) |step| {
        for (0..N) |i| {
            const dx: f32 = @as(f32, @floatFromInt(step * 3 + (i % 5))) - 2;
            const dy: f32 = @as(f32, @floatFromInt(step * 2 + (i % 7))) - 3;
            minX[i] += dx; maxX[i] += dx;
            minY[i] += dy; maxY[i] += dy;
        }
        @memset(cellCount, 0);
        for (0..N) |i| {
            const gx0: usize = @intFromFloat(@max(0.0, @min(19.0, @floor(minX[i] / 50.0))));
            const gx1: usize = @intFromFloat(@max(0.0, @min(19.0, @floor(maxX[i] / 50.0))));
            const gy0: usize = @intFromFloat(@max(0.0, @min(19.0, @floor(minY[i] / 50.0))));
            const gy1: usize = @intFromFloat(@max(0.0, @min(19.0, @floor(maxY[i] / 50.0))));
            var gy = gy0;
            while (gy <= gy1) : (gy += 1) {
                var gx = gx0;
                while (gx <= gx1) : (gx += 1) {
                    const cIdx = gy * 20 + gx;
                    const cnt = cellCount[cIdx];
                    if (cnt < MAX_PER_CELL) {
                        cellEntries[cIdx * MAX_PER_CELL + cnt] = i;
                        cellCount[cIdx] = cnt + 1;
                    }
                }
            }
        }
        for (0..GRID_CELLS) |c| {
            const cnt = cellCount[c];
            const base = c * MAX_PER_CELL;
            var i: usize = 0;
            while (i < cnt) : (i += 1) {
                const a = cellEntries[base + i];
                var j = i + 1;
                while (j < cnt) : (j += 1) {
                    const b = cellEntries[base + j];
                    if (maxX[a] >= minX[b] and minX[a] <= maxX[b] and
                        maxY[a] >= minY[b] and minY[a] <= maxY[b]) {
                        totalCollisions += 1;
                    }
                }
            }
        }
    }
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, totalCollisions });
}

// 14. Skeletal Animation
const Mat4 = [16]f32;

fn mat4Mul(a: Mat4, b: Mat4) Mat4 {
    var out: Mat4 = std.mem.zeroes(Mat4);
    for (0..4) |i| {
        for (0..4) |j| {
            out[i * 4 + j] = a[i*4+0]*b[0*4+j] + a[i*4+1]*b[1*4+j]
                           + a[i*4+2]*b[2*4+j] + a[i*4+3]*b[3*4+j];
        }
    }
    return out;
}

fn runSkeletalStage(char_count: usize) i64 {
    const BONES: usize = 16;
    const parents = [BONES]i32{-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14};
    var sum_trace: f64 = 0;

    for (0..char_count) |c| {
        const t: f32 = @as(f32, @floatFromInt(c)) * 0.05;
        var localMats: [BONES]Mat4 = undefined;
        var worldMats: [BONES]Mat4 = undefined;

        for (0..BONES) |b| {
            const angle = @sin(t + @as(f32, @floatFromInt(b)) * 0.2) * 0.3;
            const cosA = @cos(angle);
            const sinA = @sin(angle);
            var m: Mat4 = std.mem.zeroes(Mat4);
            m[0]  = cosA;  m[1]  = -sinA; m[3]  = @as(f32, @floatFromInt(b)) * 0.5;
            m[4]  = sinA;  m[5]  =  cosA; m[7]  = @as(f32, @floatFromInt(b)) * 0.25;
            m[10] = 1.0;   m[11] = 0.1;   m[15] = 1.0;
            localMats[b] = m;
        }

        for (0..BONES) |b| {
            const p = parents[b];
            if (p < 0) {
                worldMats[b] = localMats[b];
            } else {
                worldMats[b] = mat4Mul(worldMats[@intCast(p)], localMats[b]);
            }
            const wm = worldMats[b];
            sum_trace += @as(f64, wm[0] + wm[5] + wm[10] + wm[15]);
        }
    }
    return @intFromFloat(sum_trace);
}

fn benchSkeletalAnimation() void {
    const t0 = getNowMs();
    const r1 = runSkeletalStage(100);
    const r2 = runSkeletalStage(500);
    const r3 = runSkeletalStage(1000);
    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, r1 + r2 + r3 });
}

// 15. Draw Call & CPU Render Prep
const RenderObj = struct { x: f32, y: f32, z: f32, sid: u32, tid: u32, mid: u32, depth: f32 };

fn benchDrawCallPrep(allocator: std.mem.Allocator) !void {
    const N: usize = 20000;
    var objs = try allocator.alloc(RenderObj, N); defer allocator.free(objs);
    for (0..N) |i| {
        const z: f32 = @as(f32, @floatFromInt(i * 47 % 3000)) + 10;
        objs[i] = .{
            .x = @as(f32, @floatFromInt(i * 31 % 2000)) - 1000,
            .y = @as(f32, @floatFromInt(i * 17 % 600)) - 300,
            .z = z, .depth = z,
            .sid = @intCast(i % 8), .tid = @intCast(i % 16), .mid = @intCast(i % 32),
        };
    }

    const t0 = getNowMs();
    var visible = try allocator.alloc(RenderObj, N); defer allocator.free(visible);
    var visCount: usize = 0;

    for (objs) |o| {
        const z = o.z;
        if (z >= 10 and z <= 2500) {
            const ax = @abs(o.x);
            const ay = @abs(o.y);
            if (ax <= z * 0.8 + 5 and ay <= z * 0.6 + 5) {
                visible[visCount] = o;
                visCount += 1;
            }
        }
    }

    const slice = visible[0..visCount];
    std.mem.sort(RenderObj, slice, {}, struct {
        fn lt(_: void, a: RenderObj, b: RenderObj) bool {
            if (a.sid != b.sid) return a.sid < b.sid;
            if (a.tid != b.tid) return a.tid < b.tid;
            if (a.mid != b.mid) return a.mid < b.mid;
            return a.depth < b.depth;
        }
    }.lt);

    var batches: i64 = 0;
    var inst: i64 = 0;
    var batchHash: i64 = 0;
    for (slice, 0..) |v, i| {
        const isNew = i == 0 or v.sid != slice[i-1].sid or v.tid != slice[i-1].tid or v.mid != slice[i-1].mid;
        if (isNew) {
            if (i > 0) batchHash = (batchHash * 31 + inst) & 0x7FFFFFFF;
            batches += 1; inst = 1;
        } else inst += 1;
    }
    if (visCount > 0) batchHash = (batchHash * 31 + inst) & 0x7FFFFFFF;

    const t1 = getNowMs();
    const checksum: i64 = @as(i64, @intCast(visCount)) * 100003 + batches * 7919 + batchHash;
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, checksum });
}

// 16. Scene Graph Update
fn benchSceneGraph(allocator: std.mem.Allocator) !void {
    const N: usize = 10000;
    var parents = try allocator.alloc(i32, N); defer allocator.free(parents);
    var localX  = try allocator.alloc(f32, N); defer allocator.free(localX);
    var localY  = try allocator.alloc(f32, N); defer allocator.free(localY);
    var localZ  = try allocator.alloc(f32, N); defer allocator.free(localZ);
    var worldX  = try allocator.alloc(f32, N); defer allocator.free(worldX);
    var worldY  = try allocator.alloc(f32, N); defer allocator.free(worldY);
    var worldZ  = try allocator.alloc(f32, N); defer allocator.free(worldZ);
    var dirty   = try allocator.alloc(bool, N); defer allocator.free(dirty);

    parents[0] = -1; localX[0] = 0; localY[0] = 0; localZ[0] = 0; dirty[0] = true;
    for (1..N) |i| {
        parents[i] = @intCast((i - 1) / 4);
        localX[i] = (@as(f32, @floatFromInt(i % 7)) - 3) * 1.5;
        localY[i] = (@as(f32, @floatFromInt(i % 5)) - 2) * 1.2;
        localZ[i] = (@as(f32, @floatFromInt(i % 11)) - 5) * 0.8;
        worldX[i] = 0; worldY[i] = 0; worldZ[i] = 0; dirty[i] = true;
    }

    const t0 = getNowMs();
    for (0..20) |frame| {
        for (0..500) |m| {
            const target = (frame * 179 + m * 37) % N;
            localX[target] += 0.1;
            dirty[target] = true;
        }
        for (0..N) |i| {
            const p = parents[i];
            if (p >= 0 and dirty[@intCast(p)]) dirty[i] = true;
            if (dirty[i]) {
                if (p < 0) {
                    worldX[i] = localX[i]; worldY[i] = localY[i]; worldZ[i] = localZ[i];
                } else {
                    const pu: usize = @intCast(p);
                    worldX[i] = worldX[pu] + localX[i];
                    worldY[i] = worldY[pu] + localY[i];
                    worldZ[i] = worldZ[pu] + localZ[i];
                }
            }
        }
        @memset(dirty, false);
    }

    const t1 = getNowMs();
    var sum: f64 = 0;
    for (0..N) |i| sum += @as(f64, worldX[i]) + @as(f64, worldY[i]) + @as(f64, worldZ[i]);
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, @as(i64, @intFromFloat(sum)) });
}

// 17. Asset Loading & Memory Management
fn benchAssetMemory() void {
    const CACHE_SLOTS: usize = 64;
    var cacheAID: [CACHE_SLOTS]i32 = std.mem.zeroes([CACHE_SLOTS]i32);
    var cacheCS: [CACHE_SLOTS]u32 = std.mem.zeroes([CACHE_SLOTS]u32);
    var cacheLast: [CACHE_SLOTS]i32 = std.mem.zeroes([CACHE_SLOTS]i32);
    @memset(&cacheAID, -1);
    @memset(&cacheLast, -1);

    const t0 = getNowMs();
    var hits: i64 = 0;
    var evictions: i64 = 0;
    var hashAcc: u64 = 14695981039346656037;
    const PRIME64: u64 = 1099511628211;

    for (0..2000) |req| {
        const aid: usize = if (req % 10 < 7) req % 30 else (req * 37) % 500;

        var foundIdx: i32 = -1;
        for (0..CACHE_SLOTS) |c| {
            if (cacheAID[c] == @as(i32, @intCast(aid))) { foundIdx = @intCast(c); break; }
        }

        if (foundIdx >= 0) {
            hits += 1;
            cacheLast[@intCast(foundIdx)] = @intCast(req);
            hashAcc = (hashAcc ^ @as(u64, cacheCS[@intCast(foundIdx)])) *% PRIME64;
        } else {
            const assetSize: usize = 2048 + (aid % 32) * 512;
            var dataCS: u32 = 0;
            for (0..assetSize) |b| {
                const bv: u8 = @truncate((aid * 13 + b * 7) & 0xFF);
                dataCS = dataCS *% 33 ^ @as(u32, bv);
            }
            var victim: usize = 0;
            var oldest: i32 = @intCast(req + 1);
            for (0..CACHE_SLOTS) |c| {
                if (cacheAID[c] == -1) { victim = c; break; }
                if (cacheLast[c] < oldest) { oldest = cacheLast[c]; victim = c; }
            }
            if (cacheAID[victim] != -1) evictions += 1;
            cacheAID[victim]  = @intCast(aid);
            cacheCS[victim]   = dataCS;
            cacheLast[victim] = @intCast(req);
            hashAcc = (hashAcc ^ @as(u64, dataCS)) *% PRIME64;
        }
    }

    const t1 = getNowMs();
    const checksum: i64 = @as(i64, @intCast(hashAcc & 0x7FFFFFFF)) + hits * 1009 + evictions * 31;
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, checksum });
}

// 18. Real Game Scene Loop
fn benchGameFrametime(allocator: std.mem.Allocator) !void {
    const FRAMES: usize = 100;
    const ENTITIES: usize = 1000;

    var px = try allocator.alloc(f32, ENTITIES); defer allocator.free(px);
    var py = try allocator.alloc(f32, ENTITIES); defer allocator.free(py);
    var pz = try allocator.alloc(f32, ENTITIES); defer allocator.free(pz);
    var vx = try allocator.alloc(f32, ENTITIES); defer allocator.free(vx);
    var vy = try allocator.alloc(f32, ENTITIES); defer allocator.free(vy);
    var vz = try allocator.alloc(f32, ENTITIES); defer allocator.free(vz);

    for (0..ENTITIES) |i| {
        px[i] = @as(f32, @floatFromInt(i % 200)) - 100;
        py[i] = @as(f32, @floatFromInt((i * 3) % 200)) - 100;
        pz[i] = @as(f32, @floatFromInt((i * 7) % 500)) + 10;
        vx[i] = @as(f32, @floatFromInt(i % 7)) * 0.5 - 1.5;
        vy[i] = @as(f32, @floatFromInt(i % 5)) * 0.5 - 1.0;
        vz[i] = @as(f32, @floatFromInt(i % 11)) * 0.5 - 2.5;
    }

    const t0 = getNowMs();
    var frameHash: i64 = 0;

    for (0..FRAMES) |_| {
        const dt: f32 = 0.016;
        for (0..ENTITIES) |i| {
            px[i] += vx[i]*dt; py[i] += vy[i]*dt; pz[i] += vz[i]*dt;
            if (px[i] < -100 or px[i] > 100) vx[i] = -vx[i];
            if (py[i] < -100 or py[i] > 100) vy[i] = -vy[i];
            if (pz[i] < 10   or pz[i] > 510) vz[i] = -vz[i];
        }
        var collisions: i64 = 0;
        for (0..200) |i| {
            for ((i+1)..200) |j| {
                const dx = px[i]-px[j]; const dy = py[i]-py[j]; const dz = pz[i]-pz[j];
                if (dx*dx+dy*dy+dz*dz < 4) collisions += 1;
            }
        }
        var visible: i64 = 0;
        for (0..ENTITIES) |i| {
            if (pz[i] > 10 and pz[i] < 450 and @abs(px[i]) < pz[i]*0.8) visible += 1;
        }
        frameHash = (frameHash*33 + collisions*17 + visible) & 0x7FFFFFFF;
    }

    const t1 = getNowMs();
    print("TIME_MS: {d:.3}\nCHECKSUM: {}\n", .{ t1 - t0, frameHash });
}

extern "kernel32" fn GetCommandLineA() callconv(@import("std").builtin.CallingConvention.winapi) [*:0]const u8;

pub fn main() !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const allocator = arena.allocator();
    const cmd_ptr = GetCommandLineA();
    const cmd_slice = std.mem.sliceTo(cmd_ptr, 0);

    if (std.mem.indexOf(u8, cmd_slice, "01_cpu_primes") != null or std.mem.endsWith(u8, cmd_slice, " 1")) {
        try benchCpuPrimes(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "02_math_mandelbrot") != null or std.mem.endsWith(u8, cmd_slice, " 2")) {
        benchMathMandelbrot();
    } else if (std.mem.indexOf(u8, cmd_slice, "03_opcode_vm") != null or std.mem.endsWith(u8, cmd_slice, " 3")) {
        benchOpcodeVm();
    } else if (std.mem.indexOf(u8, cmd_slice, "04_tight_loop") != null or std.mem.endsWith(u8, cmd_slice, " 4")) {
        benchTightLoop();
    } else if (std.mem.indexOf(u8, cmd_slice, "05_memory_alloc") != null or std.mem.endsWith(u8, cmd_slice, " 5")) {
        try benchMemoryAlloc();
    } else if (std.mem.indexOf(u8, cmd_slice, "06_ram_footprint") != null or std.mem.endsWith(u8, cmd_slice, " 6")) {
        try benchRamFootprint(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "07_file_io") != null or std.mem.endsWith(u8, cmd_slice, " 7")) {
        try benchFileIo();
    } else if (std.mem.indexOf(u8, cmd_slice, "08_simd_vector") != null or std.mem.endsWith(u8, cmd_slice, " 8")) {
        try benchSimdVector(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "09_astar_pathfinding") != null or std.mem.endsWith(u8, cmd_slice, " 9")) {
        benchAstarPathfinding();
    } else if (std.mem.indexOf(u8, cmd_slice, "10_entity_physics") != null or std.mem.endsWith(u8, cmd_slice, " 10")) {
        try benchEntityPhysics(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "11_multithreading") != null or std.mem.endsWith(u8, cmd_slice, " 11")) {
        try benchMultithreading();
    } else if (std.mem.indexOf(u8, cmd_slice, "12_ecs_performance") != null or std.mem.endsWith(u8, cmd_slice, " 12")) {
        try benchEcsPerformance(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "13_collision_detection") != null or std.mem.endsWith(u8, cmd_slice, " 13")) {
        try benchCollisionDetection(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "14_skeletal_animation") != null or std.mem.endsWith(u8, cmd_slice, " 14")) {
        benchSkeletalAnimation();
    } else if (std.mem.indexOf(u8, cmd_slice, "15_draw_call_prep") != null or std.mem.endsWith(u8, cmd_slice, " 15")) {
        try benchDrawCallPrep(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "16_scene_graph") != null or std.mem.endsWith(u8, cmd_slice, " 16")) {
        try benchSceneGraph(allocator);
    } else if (std.mem.indexOf(u8, cmd_slice, "17_asset_memory") != null or std.mem.endsWith(u8, cmd_slice, " 17")) {
        benchAssetMemory();
    } else if (std.mem.indexOf(u8, cmd_slice, "18_game_frametime") != null or std.mem.endsWith(u8, cmd_slice, " 18")) {
        try benchGameFrametime(allocator);
    }
}
