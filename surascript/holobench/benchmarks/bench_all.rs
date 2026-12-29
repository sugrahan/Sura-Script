// ==============================================================================
// HoloBench — Rust Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

use std::env;
use std::fs::{File, remove_file};
use std::io::{Write, Read};
use std::thread;
use std::time::Instant;

fn bench_cpu_primes() {
    const N: usize = 2000000;
    let mut sieve = vec![true; N + 1];
    sieve[0] = false;
    sieve[1] = false;

    let t0 = Instant::now();
    let mut p = 2;
    while p * p <= N {
        if sieve[p] {
            let mut i = p * p;
            while i <= N {
                sieve[i] = false;
                i += p;
            }
        }
        p += 1;
    }
    let count = sieve.iter().filter(|&&b| b).count();
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, count);
}

fn bench_math_mandelbrot() {
    const W: usize = 400;
    const H: usize = 400;
    const MAX_ITER: usize = 100;
    let mut total_iters = 0;

    let t0 = Instant::now();
    for y in 0..H {
        let ci = -1.5 + 3.0 * (y as f64) / (H as f64);
        for x in 0..W {
            let cr = -2.0 + 3.0 * (x as f64) / (W as f64);
            let mut zr = 0.0f64;
            let mut zi = 0.0f64;
            let mut iter = 0;
            while zr * zr + zi * zi <= 4.0 && iter < MAX_ITER {
                let nzr = zr * zr - zi * zi + cr;
                zi = 2.0 * zr * zi + ci;
                zr = nzr;
                iter += 1;
            }
            total_iters += iter;
        }
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, total_iters);
}

fn bench_opcode_vm() {
    const N: usize = 2000000;
    let mut regs: [i32; 8] = [1, 2, 3, 4, 5, 6, 7, 8];

    let t0 = Instant::now();
    for i in 0..N {
        let op = i % 5;
        let r = i % 8;
        match op {
            0 => regs[r] += (i & 0xFF) as i32,
            1 => regs[r] -= ((i >> 2) & 0x7F) as i32,
            2 => regs[r] = regs[r].wrapping_mul(3),
            3 => regs[r] = if regs[r] != 0 { regs[r] / 2 } else { 1 },
            4 => regs[r] ^= (i & 0xAA) as i32,
            _ => {},
        }
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    let sum: i64 = regs.iter().map(|&x| x as i64).sum();
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, sum);
}

fn bench_tight_loop() {
    const N: i64 = 50000000;
    let mut acc: i64 = 0;

    let t0 = Instant::now();
    for i in 0..N {
        acc = (acc ^ i).wrapping_add(i.wrapping_mul(3)).wrapping_sub(acc >> 5);
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, acc);
}

struct TreeNode {
    val: i32,
    left: Option<Box<TreeNode>>,
    right: Option<Box<TreeNode>>,
}

fn create_tree(depth: usize) -> Option<Box<TreeNode>> {
    if depth == 0 { return None; }
    Some(Box::new(TreeNode {
        val: 1,
        left: create_tree(depth - 1),
        right: create_tree(depth - 1),
    }))
}

fn sum_tree(node: &Option<Box<TreeNode>>) -> i32 {
    match node {
        None => 0,
        Some(n) => n.val + sum_tree(&n.left) + sum_tree(&n.right),
    }
}

fn bench_memory_alloc() {
    let t0 = Instant::now();
    let root = create_tree(18);
    let total = sum_tree(&root);
    drop(root);
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, total);
}

fn bench_ram_footprint() {
    const N: usize = 10000000;
    let mut arr: Vec<i32> = vec![0; N];

    let t0 = Instant::now();
    for i in 0..N {
        arr[i] = (i ^ 0x5555) as i32;
    }
    let mut sum: i64 = 0;
    for i in 0..N {
        sum = (sum + arr[i] as i64) % 1000000007;
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, sum);
}

fn bench_file_io() {
    let tmp_name = "holobench_tmp_rust.bin";
    const BLOCKS: usize = 10000;
    const BSIZE: usize = 1024;
    let mut buf = [0u8; BSIZE];
    for i in 0..BSIZE { buf[i] = (i & 0xFF) as u8; }

    let t0 = Instant::now();
    {
        let mut f = File::create(tmp_name).unwrap();
        for _ in 0..BLOCKS {
            f.write_all(&buf).unwrap();
        }
        f.sync_all().unwrap();
    }

    let mut fnv: u32 = 2166136261;
    {
        let mut f = File::open(tmp_name).unwrap();
        while let Ok(n) = f.read(&mut buf) {
            if n == 0 { break; }
            for &b in &buf[..n] {
                fnv = (fnv ^ (b as u32)).wrapping_mul(16777619);
            }
        }
    }
    let _ = remove_file(tmp_name);
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, fnv);
}

fn bench_simd_vector() {
    const N: usize = 1000000;
    let mut a: Vec<f32> = vec![0.0; N];
    let mut b: Vec<f32> = vec![0.0; N];
    for i in 0..N {
        a[i] = (i % 100) as f32 * 0.1;
        b[i] = (i % 50) as f32 * 0.2;
    }

    let t0 = Instant::now();
    let mut dot: f64 = 0.0;
    for _ in 0..10 {
        dot = 0.0;
        for i in 0..N {
            dot += (a[i] * b[i]) as f64;
        }
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, dot as i64);
}

const GW: usize = 80;
const GH: usize = 40;
fn bench_astar_pathfinding() {
    let mut grid = [0u8; GW * GH];
    let mut x = 0;
    while x < GW {
        for y in 0..GH {
            if (y % 7) != 0 { grid[y * GW + x] = 1; }
        }
        x += 3;
    }
    grid[1 * GW + 1] = 0;
    grid[38 * GW + 78] = 0;

    let t0 = Instant::now();
    let mut path_len_res: i32 = 0;

    for _ in 0..100 {
        let mut dist = [-1i32; GW * GH];
        let mut q: Vec<(usize, usize)> = Vec::with_capacity(GW * GH);
        let mut qhead = 0;

        q.push((1, 1));
        dist[1 * GW + 1] = 0;

        let dx: [i32; 4] = [0, 0, -1, 1];
        let dy: [i32; 4] = [-1, 1, 0, 0];

        while qhead < q.len() {
            let (cx, cy) = q[qhead];
            qhead += 1;

            if cx == 78 && cy == 38 {
                path_len_res = dist[cy * GW + cx];
                break;
            }

            for d in 0..4 {
                let nx_i = cx as i32 + dx[d];
                let ny_i = cy as i32 + dy[d];
                if nx_i >= 0 && nx_i < GW as i32 && ny_i >= 0 && ny_i < GH as i32 {
                    let nx = nx_i as usize;
                    let ny = ny_i as usize;
                    if grid[ny * GW + nx] == 0 && dist[ny * GW + nx] == -1 {
                        dist[ny * GW + nx] = dist[cy * GW + cx] + 1;
                        q.push((nx, ny));
                    }
                }
            }
        }
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, path_len_res);
}

#[derive(Clone, Copy)]
struct Particle { x: f32, y: f32, vx: f32, vy: f32 }

fn bench_entity_physics() {
    const N: usize = 4000;
    let mut entities: Vec<Particle> = (0..N).map(|i| Particle {
        x: (i % 800) as f32,
        y: (i % 600) as f32,
        vx: (i % 10) as f32 - 5.0,
        vy: (i % 8) as f32 - 4.0,
    }).collect();

    let t0 = Instant::now();
    let dt: f32 = 0.016;
    let gravity: f32 = 9.8;

    for _ in 0..100 {
        for i in 0..N {
            entities[i].vy += gravity * dt;
            entities[i].x += entities[i].vx * dt;
            entities[i].y += entities[i].vy * dt;
            if entities[i].x < 0.0 || entities[i].x > 800.0 { entities[i].vx = -entities[i].vx * 0.9; }
            if entities[i].y < 0.0 || entities[i].y > 600.0 { entities[i].vy = -entities[i].vy * 0.9; }
        }
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    let sum: f64 = entities.iter().map(|e| (e.x + e.y) as f64).sum();
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, sum as i64);
}

fn bench_multithreading() {
    const TOTAL: usize = 8000000;
    const THREADS: usize = 4;

    let t0 = Instant::now();
    let chunk = TOTAL / THREADS;
    let mut handles = Vec::new();

    for t in 0..THREADS {
        let start = t * chunk;
        let end = if t == THREADS - 1 { TOTAL } else { (t + 1) * chunk };
        handles.push(thread::spawn(move || {
            let mut s: i64 = 0;
            for i in start..end {
                let root = ((i & 0xFFFF) as f64).sqrt();
                s += (root * 10.0) as i64;
            }
            s
        }));
    }

    let mut total: i64 = 0;
    for h in handles {
        total += h.join().unwrap();
    }
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, total);
}

// 12. ECS Performance
fn run_ecs_stage(count: usize, ticks: usize) -> i64 {
    let mut pos_x: Vec<f32> = (0..count).map(|i| (i % 1000) as f32 - 500.0).collect();
    let mut pos_y: Vec<f32> = (0..count).map(|i| ((i * 3) % 1000) as f32 - 500.0).collect();
    let mut pos_z: Vec<f32> = (0..count).map(|i| ((i * 7) % 1000) as f32 - 500.0).collect();
    let mut vel_x: Vec<f32> = (0..count).map(|i| (i % 11) as f32 - 5.0).collect();
    let mut vel_y: Vec<f32> = (0..count).map(|i| (i % 13) as f32 - 6.0).collect();
    let mut vel_z: Vec<f32> = (0..count).map(|i| (i % 7) as f32 - 3.0).collect();
    let mut hp:    Vec<f32> = (0..count).map(|i| (i % 100) as f32 + 1.0).collect();

    let dt = 0.016_f32;
    for _ in 0..ticks {
        for i in 0..count {
            pos_x[i] += vel_x[i] * dt;
            pos_y[i] += vel_y[i] * dt;
            pos_z[i] += vel_z[i] * dt;
        }
        for i in 0..count {
            if pos_x[i] < -500.0 || pos_x[i] > 500.0 { vel_x[i] = -vel_x[i]; }
            if pos_y[i] < -500.0 || pos_y[i] > 500.0 { vel_y[i] = -vel_y[i]; }
            if pos_z[i] < -500.0 || pos_z[i] > 500.0 { vel_z[i] = -vel_z[i]; }
        }
        for i in 0..count {
            hp[i] += 0.5 * dt;
            if hp[i] > 100.0 { hp[i] = 100.0; }
            if hp[i] > 50.0 { pos_x[i] += 0.01; }
        }
    }

    let acc: f64 = (0..count).map(|i| {
        pos_x[i] as f64 + pos_y[i] as f64 + pos_z[i] as f64 + hp[i] as f64
    }).sum();
    acc as i64
}

fn bench_ecs_performance() {
    let t0 = Instant::now();
    let s1 = run_ecs_stage(10000, 10);
    let s2 = run_ecs_stage(50000, 10);
    let s3 = run_ecs_stage(100000, 10);
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, s1 + s2 + s3);
}

// 13. Collision Detection (AABB + Spatial Hashing)
fn bench_collision_detection() {
    const N: usize = 10000;
    const GRID_CELLS: usize = 400;
    const MAX_PER_CELL: usize = 512;

    let mut min_x: Vec<f32> = (0..N).map(|i| (i * 17 % 950) as f32).collect();
    let mut min_y: Vec<f32> = (0..N).map(|i| (i * 23 % 950) as f32).collect();
    let mut max_x: Vec<f32> = (0..N).map(|i| (i * 17 % 950) as f32 + 10.0 + (i % 15) as f32).collect();
    let mut max_y: Vec<f32> = (0..N).map(|i| (i * 23 % 950) as f32 + 10.0 + (i % 15) as f32).collect();

    let mut cell_count = vec![0usize; GRID_CELLS];
    let mut cell_entries = vec![0usize; GRID_CELLS * MAX_PER_CELL];

    let t0 = Instant::now();
    let mut total_collisions: i64 = 0;

    for step in 0..5usize {
        for i in 0..N {
            let dx = (step * 3 + (i % 5)) as f32 - 2.0;
            let dy = (step * 2 + (i % 7)) as f32 - 3.0;
            min_x[i] += dx; max_x[i] += dx;
            min_y[i] += dy; max_y[i] += dy;
        }

        cell_count.iter_mut().for_each(|c| *c = 0);

        for i in 0..N {
            let gx0 = (min_x[i] / 50.0).max(0.0).min(19.0) as usize;
            let gx1 = (max_x[i] / 50.0).max(0.0).min(19.0) as usize;
            let gy0 = (min_y[i] / 50.0).max(0.0).min(19.0) as usize;
            let gy1 = (max_y[i] / 50.0).max(0.0).min(19.0) as usize;

            for gy in gy0..=gy1 {
                for gx in gx0..=gx1 {
                    let c_idx = gy * 20 + gx;
                    let cnt = cell_count[c_idx];
                    if cnt < MAX_PER_CELL {
                        cell_entries[c_idx * MAX_PER_CELL + cnt] = i;
                        cell_count[c_idx] = cnt + 1;
                    }
                }
            }
        }

        for c in 0..GRID_CELLS {
            let cnt = cell_count[c];
            let base = c * MAX_PER_CELL;
            for i in 0..cnt {
                let a = cell_entries[base + i];
                for j in (i + 1)..cnt {
                    let b = cell_entries[base + j];
                    if max_x[a] >= min_x[b] && min_x[a] <= max_x[b] &&
                       max_y[a] >= min_y[b] && min_y[a] <= max_y[b] {
                        total_collisions += 1;
                    }
                }
            }
        }
    }

    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, total_collisions);
}

// 14. Skeletal Animation
fn mat4_mul(a: &[f32; 16], b: &[f32; 16]) -> [f32; 16] {
    let mut out = [0.0_f32; 16];
    for i in 0..4 {
        for j in 0..4 {
            out[i * 4 + j] = a[i * 4 + 0] * b[0 * 4 + j]
                            + a[i * 4 + 1] * b[1 * 4 + j]
                            + a[i * 4 + 2] * b[2 * 4 + j]
                            + a[i * 4 + 3] * b[3 * 4 + j];
        }
    }
    out
}

fn run_skeletal_stage(char_count: usize) -> i64 {
    const BONES: usize = 16;
    let parents: [i32; 16] = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14];
    let mut sum_trace = 0.0_f64;

    for c in 0..char_count {
        let t = c as f32 * 0.05;
        let mut local_mats = [[0.0_f32; 16]; BONES];
        let mut world_mats = [[0.0_f32; 16]; BONES];

        for b in 0..BONES {
            let angle = (t + b as f32 * 0.2).sin() * 0.3;
            let cos_a = angle.cos();
            let sin_a = angle.sin();
            local_mats[b] = [
                cos_a, -sin_a, 0.0, b as f32 * 0.5,
                sin_a,  cos_a, 0.0, b as f32 * 0.25,
                0.0,    0.0,   1.0, 0.1,
                0.0,    0.0,   0.0, 1.0,
            ];
        }

        for b in 0..BONES {
            let p = parents[b];
            if p < 0 {
                world_mats[b] = local_mats[b];
            } else {
                world_mats[b] = mat4_mul(&world_mats[p as usize], &local_mats[b]);
            }
            let wm = &world_mats[b];
            sum_trace += (wm[0] + wm[5] + wm[10] + wm[15]) as f64;
        }
    }
    sum_trace as i64
}

fn bench_skeletal_animation() {
    let t0 = Instant::now();
    let r1 = run_skeletal_stage(100);
    let r2 = run_skeletal_stage(500);
    let r3 = run_skeletal_stage(1000);
    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, r1 + r2 + r3);
}

// 15. Draw Call & CPU Render Prep
fn bench_draw_call_prep() {
    const N: usize = 20000;
    let mut xs:    Vec<f32> = (0..N).map(|i| (i * 31 % 2000) as f32 - 1000.0).collect();
    let     ys:    Vec<f32> = (0..N).map(|i| (i * 17 % 600)  as f32 - 300.0).collect();
    let     zs:    Vec<f32> = (0..N).map(|i| (i * 47 % 3000) as f32 + 10.0).collect();
    let shaders:   Vec<u32> = (0..N).map(|i| (i % 8) as u32).collect();
    let textures:  Vec<u32> = (0..N).map(|i| (i % 16) as u32).collect();
    let meshes:    Vec<u32> = (0..N).map(|i| (i % 32) as u32).collect();

    let t0 = Instant::now();

    let mut visible: Vec<(u32, u32, u32, f32, usize)> = Vec::with_capacity(N);
    for i in 0..N {
        let z = zs[i];
        if z >= 10.0 && z <= 2500.0 {
            let x_lim = z * 0.8 + 5.0;
            let y_lim = z * 0.6 + 5.0;
            if xs[i].abs() <= x_lim && ys[i].abs() <= y_lim {
                visible.push((shaders[i], textures[i], meshes[i], z, i));
            }
        }
    }

    visible.sort_unstable_by(|a, b| {
        a.0.cmp(&b.0).then(a.1.cmp(&b.1)).then(a.2.cmp(&b.2))
            .then(a.3.partial_cmp(&b.3).unwrap_or(std::cmp::Ordering::Equal))
    });

    let vis_count = visible.len() as i64;
    let mut batches: i64 = 0;
    let mut instances_in_batch: i64 = 0;
    let mut batch_hash: i64 = 0;

    for i in 0..visible.len() {
        let curr = &visible[i];
        let new_batch = i == 0 || {
            let prev = &visible[i - 1];
            curr.0 != prev.0 || curr.1 != prev.1 || curr.2 != prev.2
        };
        if new_batch {
            if i > 0 {
                batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF;
            }
            batches += 1;
            instances_in_batch = 1;
        } else {
            instances_in_batch += 1;
        }
    }
    if !visible.is_empty() {
        batch_hash = (batch_hash * 31 + instances_in_batch) & 0x7FFFFFFF;
    }

    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    let checksum = vis_count * 100003 + batches * 7919 + batch_hash;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, checksum);
}

// 16. Scene Graph Update
fn bench_scene_graph() {
    const N: usize = 10000;
    let parents: Vec<i32> = std::iter::once(-1i32).chain((1..N).map(|i| ((i - 1) / 4) as i32)).collect();
    let local_x: Vec<f32> = std::iter::once(0.0_f32).chain((1..N).map(|i| (i % 7) as f32 - 3.0).map(|v| v * 1.5)).collect();
    let local_y: Vec<f32> = std::iter::once(0.0_f32).chain((1..N).map(|i| (i % 5) as f32 - 2.0).map(|v| v * 1.2)).collect();
    let local_z: Vec<f32> = std::iter::once(0.0_f32).chain((1..N).map(|i| (i % 11) as f32 - 5.0).map(|v| v * 0.8)).collect();
    let mut world_x = vec![0.0_f32; N];
    let mut world_y = vec![0.0_f32; N];
    let mut world_z = vec![0.0_f32; N];
    let mut dirty = vec![true; N];

    let t0 = Instant::now();

    for frame in 0..20usize {
        for m in 0..500usize {
            let target = (frame * 179 + m * 37) % N;
            dirty[target] = true;
        }
        for i in 0..N {
            let p = parents[i];
            if p >= 0 && dirty[p as usize] { dirty[i] = true; }
            if dirty[i] {
                if p < 0 {
                    world_x[i] = local_x[i];
                    world_y[i] = local_y[i];
                    world_z[i] = local_z[i];
                } else {
                    let pu = p as usize;
                    world_x[i] = world_x[pu] + local_x[i];
                    world_y[i] = world_y[pu] + local_y[i];
                    world_z[i] = world_z[pu] + local_z[i];
                }
            }
        }
        dirty.iter_mut().for_each(|d| *d = false);
    }

    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    let sum: f64 = (0..N).map(|i| world_x[i] as f64 + world_y[i] as f64 + world_z[i] as f64).sum();
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, sum as i64);
}

// 17. Asset Loading & Memory Management
fn bench_asset_memory() {
    const CACHE_SLOTS: usize = 64;
    const TOTAL_ASSETS: usize = 500;

    let mut cache_aid  = [-1i32; CACHE_SLOTS];
    let mut cache_cs   = [0u32;  CACHE_SLOTS];
    let mut cache_last = [-1i32; CACHE_SLOTS];

    let t0 = Instant::now();
    let mut hits: i64 = 0;
    let mut evictions: i64 = 0;
    let mut hash_accumulator: u64 = 14695981039346656037;
    const PRIME64: u64 = 1099511628211;

    for req in 0..2000usize {
        let aid = if req % 10 < 7 { req % 30 } else { (req * 37) % TOTAL_ASSETS };

        let found = cache_aid.iter().position(|&a| a == aid as i32);

        if let Some(idx) = found {
            hits += 1;
            cache_last[idx] = req as i32;
            hash_accumulator = (hash_accumulator ^ cache_cs[idx] as u64).wrapping_mul(PRIME64);
        } else {
            let asset_size = 2048 + (aid % 32) * 512;
            let mut data_cs = 0u32;
            for b in 0..asset_size {
                let byte_val = ((aid as u64 * 13 + b as u64 * 7) & 0xFF) as u8;
                data_cs = data_cs.wrapping_mul(33) ^ byte_val as u32;
            }

            let victim = cache_aid.iter().position(|&a| a == -1).unwrap_or_else(|| {
                cache_last.iter().enumerate()
                    .min_by_key(|&(_, &t)| t)
                    .map(|(i, _)| i).unwrap_or(0)
            });

            if cache_aid[victim] != -1 { evictions += 1; }
            cache_aid[victim]  = aid as i32;
            cache_cs[victim]   = data_cs;
            cache_last[victim] = req as i32;
            hash_accumulator = (hash_accumulator ^ data_cs as u64).wrapping_mul(PRIME64);
        }
    }

    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    let checksum = (hash_accumulator & 0x7FFFFFFF) as i64 + hits * 1009 + evictions * 31;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, checksum);
}

// 18. Real Game Scene Loop
fn bench_game_frametime() {
    const FRAMES: usize = 100;
    const ENTITIES: usize = 1000;

    let mut px: Vec<f32> = (0..ENTITIES).map(|i| (i % 200) as f32 - 100.0).collect();
    let mut py: Vec<f32> = (0..ENTITIES).map(|i| ((i * 3) % 200) as f32 - 100.0).collect();
    let mut pz: Vec<f32> = (0..ENTITIES).map(|i| ((i * 7) % 500) as f32 + 10.0).collect();
    let mut vx: Vec<f32> = (0..ENTITIES).map(|i| (i % 7) as f32 * 0.5 - 1.5).collect();
    let mut vy: Vec<f32> = (0..ENTITIES).map(|i| (i % 5) as f32 * 0.5 - 1.0).collect();
    let mut vz: Vec<f32> = (0..ENTITIES).map(|i| (i % 11) as f32 * 0.5 - 2.5).collect();

    let t0 = Instant::now();
    let mut frame_hash: i64 = 0;

    for _ in 0..FRAMES {
        let dt = 0.016_f32;
        for i in 0..ENTITIES {
            px[i] += vx[i] * dt; py[i] += vy[i] * dt; pz[i] += vz[i] * dt;
            if px[i] < -100.0 || px[i] > 100.0 { vx[i] = -vx[i]; }
            if py[i] < -100.0 || py[i] > 100.0 { vy[i] = -vy[i]; }
            if pz[i] < 10.0 || pz[i] > 510.0 { vz[i] = -vz[i]; }
        }

        let mut collisions: i64 = 0;
        for i in 0..200 {
            for j in (i + 1)..200 {
                let dx = px[i] - px[j]; let dy = py[i] - py[j]; let dz = pz[i] - pz[j];
                if dx*dx + dy*dy + dz*dz < 4.0 { collisions += 1; }
            }
        }

        let visible: i64 = (0..ENTITIES)
            .filter(|&i| pz[i] > 10.0 && pz[i] < 450.0 && px[i].abs() < pz[i] * 0.8)
            .count() as i64;

        frame_hash = (frame_hash * 33 + collisions * 17 + visible) & 0x7FFFFFFF;
    }

    let elapsed = t0.elapsed().as_secs_f64() * 1000.0;
    println!("TIME_MS: {:.3}\nCHECKSUM: {}", elapsed, frame_hash);
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 { return; }
    let cat = &args[1];

    match cat.as_str() {
        "01_cpu_primes" | "1" => bench_cpu_primes(),
        "02_math_mandelbrot" | "2" => bench_math_mandelbrot(),
        "03_opcode_vm" | "3" => bench_opcode_vm(),
        "04_tight_loop" | "4" => bench_tight_loop(),
        "05_memory_alloc" | "5" => bench_memory_alloc(),
        "06_ram_footprint" | "6" => bench_ram_footprint(),
        "07_file_io" | "7" => bench_file_io(),
        "08_simd_vector" | "8" => bench_simd_vector(),
        "09_astar_pathfinding" | "9" => bench_astar_pathfinding(),
        "10_entity_physics" | "10" => bench_entity_physics(),
        "11_multithreading" | "11" => bench_multithreading(),
        "12_ecs_performance" | "12" => bench_ecs_performance(),
        "13_collision_detection" | "13" => bench_collision_detection(),
        "14_skeletal_animation" | "14" => bench_skeletal_animation(),
        "15_draw_call_prep" | "15" => bench_draw_call_prep(),
        "16_scene_graph" | "16" => bench_scene_graph(),
        "17_asset_memory" | "17" => bench_asset_memory(),
        "18_game_frametime" | "18" => bench_game_frametime(),
        _ => {},
    }
}
