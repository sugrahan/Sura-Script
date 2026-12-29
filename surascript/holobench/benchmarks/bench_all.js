// ==============================================================================
// HoloBench — JavaScript (Node.js) Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

const fs = require('fs');
const { performance } = require('perf_hooks');

// 1. CPU Primes
function benchCpuPrimes() {
    const N = 2000000;
    const sieve = new Uint8Array(N + 1);
    sieve.fill(1);
    sieve[0] = 0;
    sieve[1] = 0;

    const t0 = performance.now();
    for (let p = 2; p * p <= N; p++) {
        if (sieve[p]) {
            for (let i = p * p; i <= N; i += p) {
                sieve[i] = 0;
            }
        }
    }
    let count = 0;
    for (let i = 2; i <= N; i++) {
        if (sieve[i]) count++;
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${count}`);
}

// 2. Math Mandelbrot
function benchMathMandelbrot() {
    const W = 400, H = 400, MAX_ITER = 100;
    let totalIters = 0;

    const t0 = performance.now();
    for (let y = 0; y < H; y++) {
        const ci = -1.5 + 3.0 * y / H;
        for (let x = 0; x < W; x++) {
            const cr = -2.0 + 3.0 * x / W;
            let zr = 0.0, zi = 0.0;
            let iter = 0;
            while (zr * zr + zi * zi <= 4.0 && iter < MAX_ITER) {
                const nzr = zr * zr - zi * zi + cr;
                zi = 2.0 * zr * zi + ci;
                zr = nzr;
                iter++;
            }
            totalIters += iter;
        }
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${totalIters}`);
}

// 3. Opcode VM
function benchOpcodeVm() {
    const N = 2000000;
    const regs = new Int32Array([1, 2, 3, 4, 5, 6, 7, 8]);

    const t0 = performance.now();
    for (let i = 0; i < N; i++) {
        const op = i % 5;
        const r = i % 8;
        switch (op) {
            case 0: regs[r] = (regs[r] + (i & 0xFF)) | 0; break;
            case 1: regs[r] = (regs[r] - ((i >> 2) & 0x7F)) | 0; break;
            case 2: regs[r] = Math.imul(regs[r], 3); break;
            case 3: regs[r] = (regs[r] !== 0) ? ((regs[r] / 2) | 0) : 1; break;
            case 4: regs[r] = (regs[r] ^ (i & 0xAA)) | 0; break;
        }
    }
    const t1 = performance.now();
    let sum = BigInt(0);
    for (let i = 0; i < 8; i++) sum += BigInt(regs[i]);
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${sum.toString()}`);
}

// 4. Tight Loop
function benchTightLoop() {
    const N = 50000000n;
    let acc = 0n;

    const t0 = performance.now();
    for (let i = 0n; i < N; i++) {
        acc = BigInt.asIntN(64, (acc ^ i) + (i * 3n) - (acc >> 5n));
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${acc.toString()}`);
}

// 5. Memory Allocation
class TreeNode {
    constructor(val, left = null, right = null) {
        this.val = val;
        this.left = left;
        this.right = right;
    }
}

function createTree(depth) {
    if (depth <= 0) return null;
    return new TreeNode(1, createTree(depth - 1), createTree(depth - 1));
}

function sumTree(node) {
    if (!node) return 0;
    return node.val + sumTree(node.left) + sumTree(node.right);
}

function benchMemoryAlloc() {
    const t0 = performance.now();
    const root = createTree(18);
    const sum = sumTree(root);
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${sum}`);
}

// 6. RAM Footprint
function benchRamFootprint() {
    const N = 10000000;
    const arr = new Int32Array(N);

    const t0 = performance.now();
    for (let i = 0; i < N; i++) {
        arr[i] = (i ^ 0x5555) | 0;
    }
    let sum = 0n;
    const MOD = 1000000007n;
    for (let i = 0; i < N; i++) {
        sum = (sum + BigInt(arr[i])) % MOD;
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${sum.toString()}`);
}

// 7. File I/O
function benchFileIo() {
    const tmpName = 'holobench_tmp_js.bin';
    const BLOCKS = 10000;
    const BSIZE = 1024;
    const buf = Buffer.alloc(BSIZE);
    for (let i = 0; i < BSIZE; i++) buf[i] = i & 0xFF;

    const t0 = performance.now();
    const fd = fs.openSync(tmpName, 'w');
    for (let i = 0; i < BLOCKS; i++) {
        fs.writeSync(fd, buf, 0, BSIZE);
    }
    fs.fsyncSync(fd);
    fs.closeSync(fd);

    let fnv = 2166136261 >>> 0;
    const readBuf = Buffer.alloc(BSIZE);
    const rfd = fs.openSync(tmpName, 'r');
    let bytesRead = 0;
    while ((bytesRead = fs.readSync(rfd, readBuf, 0, BSIZE, null)) > 0) {
        for (let i = 0; i < bytesRead; i++) {
            fnv = (Math.imul(fnv ^ readBuf[i], 16777619)) >>> 0;
        }
    }
    fs.closeSync(rfd);
    fs.unlinkSync(tmpName);
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${fnv}`);
}

// 8. SIMD Vector
function benchSimdVector() {
    const N = 1000000;
    const a = new Float32Array(N);
    const b = new Float32Array(N);
    for (let i = 0; i < N; i++) {
        a[i] = (i % 100) * 0.1;
        b[i] = (i % 50) * 0.2;
    }

    const t0 = performance.now();
    let dot = 0.0;
    for (let pass = 0; pass < 10; pass++) {
        dot = 0.0;
        for (let i = 0; i < N; i++) {
            dot += a[i] * b[i];
        }
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${Math.floor(dot)}`);
}

// 9. A* Pathfinding
const GW = 80;
const GH = 40;
function benchAstarPathfinding() {
    const grid = new Uint8Array(GW * GH);
    for (let x = 0; x < GW; x += 3) {
        for (let y = 0; y < GH; y++) {
            if (y % 7 !== 0) grid[y * GW + x] = 1;
        }
    }
    grid[1 * GW + 1] = 0;
    grid[38 * GW + 78] = 0;

    const dx = [0, 0, -1, 1];
    const dy = [-1, 1, 0, 0];

    const t0 = performance.now();
    let pathLenRes = 0;
    const dist = new Int32Array(GW * GH);
    const queueX = new Int32Array(GW * GH);
    const queueY = new Int32Array(GW * GH);

    for (let pass = 0; pass < 100; pass++) {
        dist.fill(-1);
        let qhead = 0, qtail = 0;
        queueX[qtail] = 1;
        queueY[qtail] = 1;
        qtail++;
        dist[1 * GW + 1] = 0;

        while (qhead < qtail) {
            const cx = queueX[qhead];
            const cy = queueY[qhead];
            qhead++;
            if (cx === 78 && cy === 38) {
                pathLenRes = dist[cy * GW + cx];
                break;
            }
            for (let d = 0; d < 4; d++) {
                const nx = cx + dx[d];
                const ny = cy + dy[d];
                if (nx >= 0 && nx < GW && ny >= 0 && ny < GH) {
                    const idx = ny * GW + nx;
                    if (grid[idx] === 0 && dist[idx] === -1) {
                        dist[idx] = dist[cy * GW + cx] + 1;
                        queueX[qtail] = nx;
                        queueY[qtail] = ny;
                        qtail++;
                    }
                }
            }
        }
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${pathLenRes}`);
}

// 10. Entity & Physics
function benchEntityPhysics() {
    const N = 4000;
    const x = new Float32Array(N);
    const y = new Float32Array(N);
    const vx = new Float32Array(N);
    const vy = new Float32Array(N);

    for (let i = 0; i < N; i++) {
        x[i] = i % 800;
        y[i] = i % 600;
        vx[i] = (i % 10) - 5;
        vy[i] = (i % 8) - 4;
    }

    const t0 = performance.now();
    const dt = 0.016;
    const gravity = 9.8;

    for (let f = 0; f < 100; f++) {
        for (let i = 0; i < N; i++) {
            vy[i] += gravity * dt;
            x[i] += vx[i] * dt;
            y[i] += vy[i] * dt;
            if (x[i] < 0 || x[i] > 800) vx[i] = -vx[i] * 0.9;
            if (y[i] < 0 || y[i] > 600) vy[i] = -vy[i] * 0.9;
        }
    }
    const t1 = performance.now();
    let sum = 0;
    for (let i = 0; i < N; i++) sum += (x[i] + y[i]);
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${Math.floor(sum)}`);
}

// 11. Multithreading (Parallel map-reduce)
function benchMultithreading() {
    const TOTAL = 8000000;
    const THREADS = 4;
    const chunk = Math.floor(TOTAL / THREADS);

    const t0 = performance.now();
    let totalSum = 0n;

    // Direct synchronous loop chunked (simulating 4 workers in single thread runtime)
    for (let t = 0; t < THREADS; t++) {
        const start = t * chunk;
        const end = (t === THREADS - 1) ? TOTAL : (t + 1) * chunk;
        let s = 0n;
        for (let i = start; i < end; i++) {
            s += BigInt(Math.floor(Math.sqrt(i & 0xFFFF) * 10.0));
        }
        totalSum += s;
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1 - t0).toFixed(3)}\nCHECKSUM: ${totalSum.toString()}`);
}

const cat = process.argv[2];
switch (cat) {
    case '01_cpu_primes': case '1': benchCpuPrimes(); break;
    case '02_math_mandelbrot': case '2': benchMathMandelbrot(); break;
    case '03_opcode_vm': case '3': benchOpcodeVm(); break;
    case '04_tight_loop': case '4': benchTightLoop(); break;
    case '05_memory_alloc': case '5': benchMemoryAlloc(); break;
    case '06_ram_footprint': case '6': benchRamFootprint(); break;
    case '07_file_io': case '7': benchFileIo(); break;
    case '08_simd_vector': case '8': benchSimdVector(); break;
    case '09_astar_pathfinding': case '9': benchAstarPathfinding(); break;
    case '10_entity_physics': case '10': benchEntityPhysics(); break;
    case '11_multithreading': case '11': benchMultithreading(); break;
    case '12_ecs_performance': case '12': benchEcsPerformance(); break;
    case '13_collision_detection': case '13': benchCollisionDetection(); break;
    case '14_skeletal_animation': case '14': benchSkeletalAnimation(); break;
    case '15_draw_call_prep': case '15': benchDrawCallPrep(); break;
    case '16_scene_graph': case '16': benchSceneGraph(); break;
    case '17_asset_memory': case '17': benchAssetMemory(); break;
    case '18_game_frametime': case '18': benchGameFrametime(); break;
    default:
        console.error(`Bilinmeyen kategori: ${cat}`);
        process.exit(1);
}

// 12. ECS Performance
function benchEcsPerformance() {
    function runECSStage(count, ticks) {
        const posX = new Float32Array(count);
        const posY = new Float32Array(count);
        const posZ = new Float32Array(count);
        const velX = new Float32Array(count);
        const velY = new Float32Array(count);
        const velZ = new Float32Array(count);
        const hp   = new Float32Array(count);
        for (let i = 0; i < count; i++) {
            posX[i] = (i % 1000) - 500; posY[i] = ((i*3) % 1000) - 500; posZ[i] = ((i*7) % 1000) - 500;
            velX[i] = (i % 11) - 5;     velY[i] = (i % 13) - 6;         velZ[i] = (i % 7) - 3;
            hp[i]   = (i % 100) + 1;
        }
        const dt = 0.016;
        for (let t = 0; t < ticks; t++) {
            for (let i = 0; i < count; i++) { posX[i] += velX[i]*dt; posY[i] += velY[i]*dt; posZ[i] += velZ[i]*dt; }
            for (let i = 0; i < count; i++) {
                if (posX[i] < -500 || posX[i] > 500) velX[i] = -velX[i];
                if (posY[i] < -500 || posY[i] > 500) velY[i] = -velY[i];
                if (posZ[i] < -500 || posZ[i] > 500) velZ[i] = -velZ[i];
            }
            for (let i = 0; i < count; i++) {
                hp[i] += 0.5 * dt;
                if (hp[i] > 100) hp[i] = 100;
                if (hp[i] > 50)  posX[i] += 0.01;
            }
        }
        let acc = 0;
        for (let i = 0; i < count; i++) acc += posX[i] + posY[i] + posZ[i] + hp[i];
        return Math.trunc(acc);
    }
    const t0 = performance.now();
    const s1 = runECSStage(10000, 10);
    const s2 = runECSStage(50000, 10);
    const s3 = runECSStage(100000, 10);
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${s1+s2+s3}`);
}

// 13. Collision Detection
function benchCollisionDetection() {
    const N = 10000, GRID_CELLS = 400, MAX_PER_CELL = 512;
    const minX = new Float32Array(N); const minY = new Float32Array(N);
    const maxX = new Float32Array(N); const maxY = new Float32Array(N);
    for (let i = 0; i < N; i++) {
        const cx = (i*17) % 950, cy = (i*23) % 950, w = 10 + (i%15), h = 10 + (i%15);
        minX[i]=cx; maxX[i]=cx+w; minY[i]=cy; maxY[i]=cy+h;
    }
    const cellCount   = new Int32Array(GRID_CELLS);
    const cellEntries = new Int32Array(GRID_CELLS * MAX_PER_CELL);
    const t0 = performance.now();
    let totalCollisions = 0;
    for (let step = 0; step < 5; step++) {
        for (let i = 0; i < N; i++) {
            const dx = (step*3+(i%5))-2, dy = (step*2+(i%7))-3;
            minX[i]+=dx; maxX[i]+=dx; minY[i]+=dy; maxY[i]+=dy;
        }
        cellCount.fill(0);
        for (let i = 0; i < N; i++) {
            const gx0=Math.max(0,Math.min(19,Math.floor(minX[i]/50)));
            const gx1=Math.max(0,Math.min(19,Math.floor(maxX[i]/50)));
            const gy0=Math.max(0,Math.min(19,Math.floor(minY[i]/50)));
            const gy1=Math.max(0,Math.min(19,Math.floor(maxY[i]/50)));
            for (let gy=gy0;gy<=gy1;gy++) for (let gx=gx0;gx<=gx1;gx++) {
                const ci=gy*20+gx, cnt=cellCount[ci];
                if (cnt < MAX_PER_CELL) { cellEntries[ci*MAX_PER_CELL+cnt]=i; cellCount[ci]++; }
            }
        }
        for (let c = 0; c < GRID_CELLS; c++) {
            const cnt=cellCount[c], base=c*MAX_PER_CELL;
            for (let i=0;i<cnt;i++) {
                const a=cellEntries[base+i];
                for (let j=i+1;j<cnt;j++) {
                    const b=cellEntries[base+j];
                    if (maxX[a]>=minX[b]&&minX[a]<=maxX[b]&&maxY[a]>=minY[b]&&minY[a]<=maxY[b]) totalCollisions++;
                }
            }
        }
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${totalCollisions}`);
}

// 14. Skeletal Animation
function benchSkeletalAnimation() {
    const BONES = 16;
    const parents = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14];
    function mat4Mul(a, b) {
        const out = new Float32Array(16);
        for (let i=0;i<4;i++) for (let j=0;j<4;j++)
            out[i*4+j] = a[i*4+0]*b[j]+a[i*4+1]*b[4+j]+a[i*4+2]*b[8+j]+a[i*4+3]*b[12+j];
        return out;
    }
    function runStage(charCount) {
        let sumTrace = 0;
        const local = new Array(BONES).fill(null).map(() => new Float32Array(16));
        const world = new Array(BONES).fill(null).map(() => new Float32Array(16));
        for (let c = 0; c < charCount; c++) {
            const t = c * 0.05;
            for (let b = 0; b < BONES; b++) {
                const angle = Math.sin(t + b * 0.2) * 0.3;
                const cosA = Math.cos(angle), sinA = Math.sin(angle);
                local[b].fill(0);
                local[b][0]=cosA; local[b][1]=-sinA; local[b][3]=b*0.5;
                local[b][4]=sinA; local[b][5]=cosA;  local[b][7]=b*0.25;
                local[b][10]=1; local[b][11]=0.1; local[b][15]=1;
            }
            for (let b = 0; b < BONES; b++) {
                const p = parents[b];
                world[b] = p < 0 ? Float32Array.from(local[b]) : mat4Mul(world[p], local[b]);
                sumTrace += world[b][0] + world[b][5] + world[b][10] + world[b][15];
            }
        }
        return Math.trunc(sumTrace);
    }
    const t0 = performance.now();
    const r1 = runStage(100), r2 = runStage(500), r3 = runStage(1000);
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${r1+r2+r3}`);
}

// 15. Draw Call & CPU Render Prep
function benchDrawCallPrep() {
    const N = 20000;
    const xs = new Float32Array(N); const ys = new Float32Array(N);
    const zs = new Float32Array(N);
    const shaders = new Uint32Array(N); const textures = new Uint32Array(N); const meshes = new Uint32Array(N);
    for (let i = 0; i < N; i++) {
        xs[i]=(i*31%2000)-1000; ys[i]=(i*17%600)-300; zs[i]=(i*47%3000)+10;
        shaders[i]=i%8; textures[i]=i%16; meshes[i]=i%32;
    }
    const t0 = performance.now();
    const visible = [];
    for (let i = 0; i < N; i++) {
        const z = zs[i];
        if (z >= 10 && z <= 2500 && Math.abs(xs[i]) <= z*0.8+5 && Math.abs(ys[i]) <= z*0.6+5)
            visible.push({ sid: shaders[i], tid: textures[i], mid: meshes[i], d: z });
    }
    visible.sort((a,b) => a.sid-b.sid || a.tid-b.tid || a.mid-b.mid || a.d-b.d);
    const visCount = visible.length;
    let batches=0, inst=0, batchHash=0;
    for (let i=0;i<visCount;i++) {
        const v=visible[i], isNew = i===0||v.sid!==visible[i-1].sid||v.tid!==visible[i-1].tid||v.mid!==visible[i-1].mid;
        if (isNew) { if(i>0) batchHash=(batchHash*31+inst)&0x7FFFFFFF; batches++; inst=1; } else inst++;
    }
    if (visCount>0) batchHash=(batchHash*31+inst)&0x7FFFFFFF;
    const t1 = performance.now();
    const checksum = visCount*100003 + batches*7919 + batchHash;
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${checksum}`);
}

// 16. Scene Graph Update
function benchSceneGraph() {
    const N = 10000;
    const parents = new Int32Array(N); parents[0] = -1;
    for (let i = 1; i < N; i++) parents[i] = Math.floor((i-1)/4);
    const localX = new Float32Array(N); const localY = new Float32Array(N); const localZ = new Float32Array(N);
    for (let i = 1; i < N; i++) {
        localX[i] = ((i%7)-3)*1.5; localY[i] = ((i%5)-2)*1.2; localZ[i] = ((i%11)-5)*0.8;
    }
    const worldX = new Float32Array(N); const worldY = new Float32Array(N); const worldZ = new Float32Array(N);
    const dirty  = new Uint8Array(N).fill(1);
    const t0 = performance.now();
    for (let frame = 0; frame < 20; frame++) {
        for (let m = 0; m < 500; m++) {
            const target = (frame*179 + m*37) % N;
            localX[target] += 0.1; dirty[target] = 1;
        }
        for (let i = 0; i < N; i++) {
            const p = parents[i];
            if (p >= 0 && dirty[p]) dirty[i] = 1;
            if (dirty[i]) {
                if (p < 0) { worldX[i]=localX[i]; worldY[i]=localY[i]; worldZ[i]=localZ[i]; }
                else { worldX[i]=worldX[p]+localX[i]; worldY[i]=worldY[p]+localY[i]; worldZ[i]=worldZ[p]+localZ[i]; }
            }
        }
        dirty.fill(0);
    }
    const t1 = performance.now();
    let sum = 0;
    for (let i = 0; i < N; i++) sum += worldX[i] + worldY[i] + worldZ[i];
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${Math.trunc(sum)}`);
}

// 17. Asset Loading & Memory Management
function benchAssetMemory() {
    const CACHE_SLOTS = 64;
    const cacheAID  = new Int32Array(CACHE_SLOTS).fill(-1);
    const cacheCS   = new Uint32Array(CACHE_SLOTS);
    const cacheLast = new Int32Array(CACHE_SLOTS).fill(-1);
    const t0 = performance.now();
    let hits = 0, evictions = 0;
    let hashAcc = BigInt("14695981039346656037");
    const PRIME64 = BigInt("1099511628211");
    const MASK64  = BigInt("0xFFFFFFFFFFFFFFFF");
    for (let req = 0; req < 2000; req++) {
        const aid = (req%10 < 7) ? (req%30) : ((req*37)%500);
        let foundIdx = -1;
        for (let c = 0; c < CACHE_SLOTS; c++) if (cacheAID[c] === aid) { foundIdx = c; break; }
        if (foundIdx >= 0) {
            hits++; cacheLast[foundIdx] = req;
            hashAcc = (hashAcc ^ BigInt(cacheCS[foundIdx])) * PRIME64 & MASK64;
        } else {
            const assetSize = 2048 + (aid%32)*512;
            let dataCS = 0;
            for (let b = 0; b < assetSize; b++) {
                const bv = (aid*13 + b*7) & 0xFF;
                dataCS = ((dataCS * 33) ^ bv) >>> 0;
            }
            let victim = 0, oldest = req + 1;
            for (let c = 0; c < CACHE_SLOTS; c++) {
                if (cacheAID[c] === -1) { victim = c; break; }
                if (cacheLast[c] < oldest) { oldest = cacheLast[c]; victim = c; }
            }
            if (cacheAID[victim] !== -1) evictions++;
            cacheAID[victim] = aid; cacheCS[victim] = dataCS; cacheLast[victim] = req;
            hashAcc = (hashAcc ^ BigInt(dataCS)) * PRIME64 & MASK64;
        }
    }
    const t1 = performance.now();
    const checksum = Number(hashAcc & BigInt(0x7FFFFFFF)) + hits*1009 + evictions*31;
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${checksum}`);
}

// 18. Real Game Scene Loop
function benchGameFrametime() {
    const FRAMES = 100, ENTITIES = 1000;
    const px = new Float32Array(ENTITIES); const py = new Float32Array(ENTITIES); const pz = new Float32Array(ENTITIES);
    const vx = new Float32Array(ENTITIES); const vy = new Float32Array(ENTITIES); const vz = new Float32Array(ENTITIES);
    for (let i = 0; i < ENTITIES; i++) {
        px[i]=(i%200)-100; py[i]=((i*3)%200)-100; pz[i]=((i*7)%500)+10;
        vx[i]=(i%7)*0.5-1.5; vy[i]=(i%5)*0.5-1.0; vz[i]=(i%11)*0.5-2.5;
    }
    let frameHash = 0;
    const t0 = performance.now();
    for (let f = 0; f < FRAMES; f++) {
        const dt = 0.016;
        for (let i = 0; i < ENTITIES; i++) {
            px[i]+=vx[i]*dt; py[i]+=vy[i]*dt; pz[i]+=vz[i]*dt;
            if(px[i]<-100||px[i]>100) vx[i]=-vx[i];
            if(py[i]<-100||py[i]>100) vy[i]=-vy[i];
            if(pz[i]<10  ||pz[i]>510) vz[i]=-vz[i];
        }
        let collisions = 0;
        for (let i=0;i<200;i++) for (let j=i+1;j<200;j++) {
            const dx=px[i]-px[j],dy=py[i]-py[j],dz=pz[i]-pz[j];
            if (dx*dx+dy*dy+dz*dz < 4) collisions++;
        }
        let visible = 0;
        for (let i=0;i<ENTITIES;i++) if(pz[i]>10&&pz[i]<450&&Math.abs(px[i])<pz[i]*0.8) visible++;
        frameHash = (frameHash*33 + collisions*17 + visible) & 0x7FFFFFFF;
    }
    const t1 = performance.now();
    console.log(`TIME_MS: ${(t1-t0).toFixed(3)}\nCHECKSUM: ${frameHash}`);
}
