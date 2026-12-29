// ==============================================================================
// HoloBench — Java (JDK 21) Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

import java.io.*;
import java.util.*;
import java.util.concurrent.*;

public class BenchAll {

    // 1. CPU Primes
    public static void benchCpuPrimes() {
        final int N = 2000000;
        boolean[] sieve = new boolean[N + 1];
        Arrays.fill(sieve, true);
        sieve[0] = false;
        sieve[1] = false;

        long t0 = System.nanoTime();
        for (int p = 2; (long)p * p <= N; p++) {
            if (sieve[p]) {
                for (int i = p * p; i <= N; i += p) {
                    sieve[i] = false;
                }
            }
        }
        int count = 0;
        for (int i = 2; i <= N; i++) {
            if (sieve[i]) count++;
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, count);
    }

    // 2. Math Mandelbrot
    public static void benchMathMandelbrot() {
        final int W = 400, H = 400, MAX_ITER = 100;
        int totalIters = 0;

        long t0 = System.nanoTime();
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
                totalIters += iter;
            }
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, totalIters);
    }

    // 3. Opcode VM
    public static void benchOpcodeVm() {
        final int N = 2000000;
        int[] regs = new int[]{1, 2, 3, 4, 5, 6, 7, 8};

        long t0 = System.nanoTime();
        for (int i = 0; i < N; i++) {
            int op = i % 5;
            int r = i % 8;
            switch (op) {
                case 0 -> regs[r] += (i & 0xFF);
                case 1 -> regs[r] -= ((i >> 2) & 0x7F);
                case 2 -> regs[r] *= 3;
                case 3 -> regs[r] = (regs[r] != 0) ? (regs[r] / 2) : 1;
                case 4 -> regs[r] ^= (i & 0xAA);
            }
        }
        long t1 = System.nanoTime();
        long sum = 0;
        for (int reg : regs) sum += reg;
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, sum);
    }

    // 4. Tight Loop
    public static void benchTightLoop() {
        final long N = 50000000L;
        long acc = 0;

        long t0 = System.nanoTime();
        for (long i = 0; i < N; i++) {
            acc = (acc ^ i) + (i * 3) - (acc >> 5);
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, acc);
    }

    // 5. Memory Allocation
    static class TreeNode {
        int val;
        TreeNode left, right;
        TreeNode(int v) { this.val = v; }
    }

    static TreeNode createTree(int depth) {
        if (depth <= 0) return null;
        TreeNode node = new TreeNode(1);
        node.left = createTree(depth - 1);
        node.right = createTree(depth - 1);
        return node;
    }

    static int sumTree(TreeNode node) {
        if (node == null) return 0;
        return node.val + sumTree(node.left) + sumTree(node.right);
    }

    public static void benchMemoryAlloc() {
        long t0 = System.nanoTime();
        TreeNode root = createTree(18);
        int total = sumTree(root);
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, total);
    }

    // 6. RAM Footprint
    public static void benchRamFootprint() {
        final int N = 10000000;
        int[] arr = new int[N];

        long t0 = System.nanoTime();
        for (int i = 0; i < N; i++) {
            arr[i] = (i ^ 0x5555);
        }
        long sum = 0;
        for (int i = 0; i < N; i++) {
            sum = (sum + arr[i]) % 1000000007L;
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, sum);
    }

    // 7. File I/O
    public static void benchFileIo() throws IOException {
        String tmpName = "holobench_tmp_java.bin";
        final int BLOCKS = 10000;
        final int BSIZE = 1024;
        byte[] buf = new byte[BSIZE];
        for (int i = 0; i < BSIZE; i++) buf[i] = (byte)(i & 0xFF);

        long t0 = System.nanoTime();
        try (FileOutputStream fos = new FileOutputStream(tmpName);
             BufferedOutputStream bos = new BufferedOutputStream(fos)) {
            for (int i = 0; i < BLOCKS; i++) {
                bos.write(buf);
            }
            bos.flush();
            fos.getFD().sync();
        }

        int fnv = (int)2166136261L;
        byte[] readBuf = new byte[BSIZE];
        try (FileInputStream fis = new FileInputStream(tmpName);
             BufferedInputStream bis = new BufferedInputStream(fis)) {
            int read;
            while ((read = bis.read(readBuf)) != -1) {
                for (int i = 0; i < read; i++) {
                    fnv = (fnv ^ (readBuf[i] & 0xFF)) * 16777619;
                }
            }
        }
        new File(tmpName).delete();
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        long ufnv = Integer.toUnsignedLong(fnv);
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, ufnv);
    }

    // 8. SIMD Vector
    public static void benchSimdVector() {
        final int N = 1000000;
        float[] a = new float[N];
        float[] b = new float[N];
        for (int i = 0; i < N; i++) {
            a[i] = (float)((i % 100) * 0.1f);
            b[i] = (float)((i % 50) * 0.2f);
        }

        long t0 = System.nanoTime();
        double dot = 0.0;
        for (int pass = 0; pass < 10; pass++) {
            dot = 0.0;
            for (int i = 0; i < N; i++) {
                dot += (double)(a[i] * b[i]);
            }
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, (long)dot);
    }

    // 9. A* Pathfinding
    static final int GW = 80;
    static final int GH = 40;

    public static void benchAstarPathfinding() {
        byte[] grid = new byte[GW * GH];
        for (int x = 0; x < GW; x += 3) {
            for (int y = 0; y < GH; y++) {
                if (y % 7 != 0) grid[y * GW + x] = 1;
            }
        }
        grid[1 * GW + 1] = 0;
        grid[38 * GW + 78] = 0;

        int[] dx = {0, 0, -1, 1};
        int[] dy = {-1, 1, 0, 0};

        long t0 = System.nanoTime();
        int pathLenRes = 0;
        int[] dist = new int[GW * GH];
        int[] queueX = new int[GW * GH];
        int[] queueY = new int[GW * GH];

        for (int pass = 0; pass < 100; pass++) {
            Arrays.fill(dist, -1);
            int qhead = 0, qtail = 0;
            queueX[qtail] = 1;
            queueY[qtail] = 1;
            qtail++;
            dist[1 * GW + 1] = 0;

            while (qhead < qtail) {
                int cx = queueX[qhead];
                int cy = queueY[qhead];
                qhead++;
                if (cx == 78 && cy == 38) {
                    pathLenRes = dist[cy * GW + cx];
                    break;
                }
                for (int d = 0; d < 4; d++) {
                    int nx = cx + dx[d], ny = cy + dy[d];
                    if (nx >= 0 && nx < GW && ny >= 0 && ny < GH) {
                        int idx = ny * GW + nx;
                        if (grid[idx] == 0 && dist[idx] == -1) {
                            dist[idx] = dist[cy * GW + cx] + 1;
                            queueX[qtail] = nx;
                            queueY[qtail] = ny;
                            qtail++;
                        }
                    }
                }
            }
        }
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, pathLenRes);
    }

    // 10. Entity & Physics
    static class Entity {
        float x, y, vx, vy;
        Entity(float x, float y, float vx, float vy) {
            this.x = x; this.y = y; this.vx = vx; this.vy = vy;
        }
    }

    public static void benchEntityPhysics() {
        final int N = 4000;
        Entity[] entities = new Entity[N];
        for (int i = 0; i < N; i++) {
            entities[i] = new Entity(
                (float)(i % 800),
                (float)(i % 600),
                (float)((i % 10) - 5),
                (float)((i % 8) - 4)
            );
        }

        long t0 = System.nanoTime();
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
        long t1 = System.nanoTime();
        double sum = 0.0;
        for (int i = 0; i < N; i++) sum += (entities[i].x + entities[i].y);
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, (long)sum);
    }

    // 11. Multithreading
    public static void benchMultithreading() throws InterruptedException, ExecutionException {
        final long TOTAL = 8000000L;
        final int THREADS = 4;
        long chunk = TOTAL / THREADS;

        long t0 = System.nanoTime();
        ExecutorService executor = Executors.newFixedThreadPool(THREADS);
        List<Future<Long>> futures = new ArrayList<>();

        for (int t = 0; t < THREADS; t++) {
            final int tid = t;
            futures.add(executor.submit(() -> {
                long start = tid * chunk;
                long end = (tid == THREADS - 1) ? TOTAL : (tid + 1) * chunk;
                long s = 0;
                for (long i = start; i < end; i++) {
                    s += (long)(Math.sqrt(i & 0xFFFF) * 10.0);
                }
                return s;
            }));
        }

        long totalSum = 0;
        for (Future<Long> f : futures) {
            totalSum += f.get();
        }
        executor.shutdown();
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6;
        System.out.printf(Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", ms, totalSum);
    }

    // =========================================================
    // 12. ECS Performance
    // =========================================================
    static long runEcsStage(int count, int ticks) {
        float[] px = new float[count], py = new float[count], pz = new float[count];
        float[] vx = new float[count], vy = new float[count], vz = new float[count];
        float[] hp = new float[count];
        boolean[] alive = new boolean[count];
        for (int i = 0; i < count; i++) {
            px[i] = (i % 100) * 1.0f; py[i] = (i % 50) * 1.0f; pz[i] = 0;
            vx[i] = ((i % 7) - 3) * 0.1f; vy[i] = ((i % 5) - 2) * 0.1f; vz[i] = 0;
            hp[i] = 100.0f; alive[i] = true;
        }
        float dt = 0.016f;
        for (int t = 0; t < ticks; t++) {
            for (int i = 0; i < count; i++) {
                if (!alive[i]) continue;
                px[i] += vx[i] * dt; py[i] += vy[i] * dt;
                hp[i] -= 0.01f;
                if (hp[i] <= 0) alive[i] = false;
            }
        }
        long checksum = 0;
        for (int i = 0; i < count; i++) checksum += (long)(px[i] + py[i]);
        return checksum;
    }

    public static void benchEcsPerformance() {
        int[] counts = {10000, 50000, 100000};
        int[] ticks  = {100, 50, 25};
        long t0 = System.nanoTime();
        long checksum = 0;
        for (int s = 0; s < counts.length; s++) checksum += runEcsStage(counts[s], ticks[s]);
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, checksum);
    }

    // =========================================================
    // 13. Collision Detection (AABB + Spatial Hashing)
    // =========================================================
    public static void benchCollisionDetection() {
        int N = 5000;
        float[] x = new float[N], y = new float[N], w = new float[N], h = new float[N];
        for (int i = 0; i < N; i++) {
            x[i] = (i * 37) % 1000; y[i] = (i * 53) % 800;
            w[i] = 5 + (i % 10); h[i] = 5 + (i % 10);
        }
        long t0 = System.nanoTime();
        long collisions = 0;
        int CELL = 50;
        java.util.HashMap<Long, java.util.ArrayList<Integer>> grid = new java.util.HashMap<>();
        for (int i = 0; i < N; i++) {
            int cx = (int)(x[i] / CELL), cy = (int)(y[i] / CELL);
            long key = ((long)cx << 20) | (long)(cy & 0xFFFFF);
            grid.computeIfAbsent(key, k -> new java.util.ArrayList<>()).add(i);
        }
        for (java.util.ArrayList<Integer> cell : grid.values()) {
            for (int ai = 0; ai < cell.size(); ai++) {
                int a = cell.get(ai);
                for (int bi = ai+1; bi < cell.size(); bi++) {
                    int b = cell.get(bi);
                    if (x[a] < x[b]+w[b] && x[a]+w[a] > x[b] && y[a] < y[b]+h[b] && y[a]+h[a] > y[b])
                        collisions++;
                }
            }
        }
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, collisions);
    }

    // =========================================================
    // 14. Skeletal Animation
    // =========================================================
    static float[] mat4Mul(float[] a, float[] b) {
        float[] out = new float[16];
        for (int i = 0; i < 4; i++)
            for (int j = 0; j < 4; j++)
                out[i*4+j] = a[i*4+0]*b[0*4+j] + a[i*4+1]*b[1*4+j] + a[i*4+2]*b[2*4+j] + a[i*4+3]*b[3*4+j];
        return out;
    }

    static double runSkeletalStage(int charCount) {
        int BONES = 16;
        int[] parents = {-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14};
        double sumTrace = 0;
        for (int c = 0; c < charCount; c++) {
            float t = c * 0.05f;
            float[][] localMats = new float[BONES][16];
            float[][] worldMats = new float[BONES][16];
            for (int b = 0; b < BONES; b++) {
                float angle = (float)(Math.sin(t + b * 0.2) * 0.3);
                float cosA = (float)Math.cos(angle), sinA = (float)Math.sin(angle);
                float[] m = new float[16];
                m[0]=cosA; m[1]=-sinA; m[3]=(float)(b*0.5f);
                m[4]=sinA; m[5]=cosA;  m[7]=(float)(b*0.25f);
                m[10]=1f;  m[11]=0.1f; m[15]=1f;
                localMats[b] = m;
            }
            for (int b = 0; b < BONES; b++) {
                int p = parents[b];
                worldMats[b] = p < 0 ? localMats[b] : mat4Mul(worldMats[p], localMats[b]);
            }
            for (int b = 0; b < BONES; b++) sumTrace += worldMats[b][0] + worldMats[b][5] + worldMats[b][10];
        }
        return sumTrace;
    }

    public static void benchSkeletalAnimation() {
        int[] stages = {100, 500, 1000};
        long t0 = System.nanoTime();
        double total = 0;
        for (int s : stages) total += runSkeletalStage(s);
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, (long)total);
    }

    // =========================================================
    // 15. Draw Call & CPU Render Preparation
    // =========================================================
    public static void benchDrawCallPrep() {
        int N = 20000;
        float[] ox = new float[N], oy = new float[N], oz = new float[N], rad = new float[N];
        int[] matId = new int[N];
        for (int i = 0; i < N; i++) {
            ox[i] = (i * 37) % 1000 - 500;
            oy[i] = (i * 53) % 800 - 400;
            oz[i] = (i * 17) % 500;
            rad[i] = 1 + (i % 5);
            matId[i] = i % 16;
        }
        long t0 = System.nanoTime();
        // Frustum culling
        boolean[] visible = new boolean[N];
        int visCount = 0;
        for (int i = 0; i < N; i++) {
            if (oz[i] > 0 && oz[i] < 400 && Math.abs(ox[i]) < 450 && Math.abs(oy[i]) < 350) {
                visible[i] = true; visCount++;
            }
        }
        // Sort by material (insertion sort on visible subset)
        int[] visIdx = new int[visCount];
        int vi = 0;
        for (int i = 0; i < N; i++) if (visible[i]) visIdx[vi++] = i;
        for (int i = 1; i < visCount; i++) {
            int key = visIdx[i]; int j = i - 1;
            while (j >= 0 && matId[visIdx[j]] > matId[key]) { visIdx[j+1] = visIdx[j]; j--; }
            visIdx[j+1] = key;
        }
        // Batch
        long checksum = 0;
        for (int i = 0; i < visCount; i++) checksum += matId[visIdx[i]] + (long)oz[visIdx[i]];
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, checksum);
    }

    // =========================================================
    // 16. Scene Graph Update
    // =========================================================
    public static void benchSceneGraph() {
        int N = 10000;
        int[] parent = new int[N];
        float[] lx = new float[N], ly = new float[N], lz = new float[N];
        float[] wx = new float[N], wy = new float[N], wz = new float[N];
        boolean[] dirty = new boolean[N];
        for (int i = 0; i < N; i++) {
            parent[i] = i == 0 ? -1 : (i - 1) / 2;
            lx[i] = (i % 10) * 0.1f; ly[i] = (i % 7) * 0.1f; lz[i] = 0;
            dirty[i] = (i % 3 == 0);
        }
        long t0 = System.nanoTime();
        long checksum = 0;
        for (int frame = 0; frame < 60; frame++) {
            if (frame % 10 == 0) for (int i = 0; i < N; i += 50) dirty[i] = true;
            for (int i = 0; i < N; i++) {
                if (!dirty[i]) continue;
                int p = parent[i];
                wx[i] = lx[i] + (p >= 0 ? wx[p] : 0);
                wy[i] = ly[i] + (p >= 0 ? wy[p] : 0);
                wz[i] = lz[i] + (p >= 0 ? wz[p] : 0);
                dirty[i] = false;
            }
            for (int i = 0; i < N; i++) checksum += (long)(wx[i] * 10 + wy[i] * 10);
        }
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, checksum);
    }

    // =========================================================
    // 17. Asset Loading & Memory Management (LRU Cache)
    // =========================================================
    public static void benchAssetMemory() {
        int CACHE_SLOTS = 64;
        int[] cacheAID = new int[CACHE_SLOTS];
        int[] cacheCS  = new int[CACHE_SLOTS];
        int[] cacheLast= new int[CACHE_SLOTS];
        java.util.Arrays.fill(cacheAID, -1);
        java.util.Arrays.fill(cacheLast, -1);
        long t0 = System.nanoTime();
        long hits = 0, evictions = 0;
        long hashAcc = 0x14650FB0739L;
        final long PRIME64 = 1099511628211L;
        for (int req = 0; req < 2000; req++) {
            int aid = (req % 10 < 7) ? req % 30 : (req * 37) % 500;
            int foundIdx = -1;
            for (int c = 0; c < CACHE_SLOTS; c++) if (cacheAID[c] == aid) { foundIdx = c; break; }
            if (foundIdx >= 0) {
                hits++; cacheCS[foundIdx]++; cacheLast[foundIdx] = req;
                hashAcc ^= (long)cacheCS[foundIdx] * PRIME64;
            } else {
                int slot = 0; int oldestVal = Integer.MAX_VALUE;
                for (int c = 0; c < CACHE_SLOTS; c++) {
                    if (cacheAID[c] == -1) { slot = c; break; }
                    if (cacheLast[c] < oldestVal) { oldestVal = cacheLast[c]; slot = c; }
                }
                if (cacheAID[slot] != -1) evictions++;
                cacheAID[slot] = aid; cacheCS[slot] = 1; cacheLast[slot] = req;
                int fakeSize = 64 + (aid % 128);
                hashAcc ^= (long)fakeSize * PRIME64;
                hashAcc += (long)aid * 2654435761L;
            }
        }
        long t1 = System.nanoTime();
        hashAcc ^= (hits * 31L) ^ (evictions * 17L);
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, hashAcc);
    }

    // =========================================================
    // 18. Real Game Scene FPS & Frametime
    // =========================================================
    public static void benchGameFrametime() {
        int N = 1000;
        float[] px = new float[N], py = new float[N];
        float[] vx = new float[N], vy = new float[N];
        float[] hp = new float[N];
        int[] matId = new int[N];
        for (int i = 0; i < N; i++) {
            px[i] = (i * 37) % 800; py[i] = (i * 53) % 600;
            vx[i] = ((i % 7) - 3) * 0.5f; vy[i] = ((i % 5) - 2) * 0.5f;
            hp[i] = 100f; matId[i] = i % 8;
        }
        int FRAMES = 100;
        float dt = 1f / 60f;
        float gravity = 9.8f;
        long t0 = System.nanoTime();
        long checksum = 0;
        for (int f = 0; f < FRAMES; f++) {
            // Physics
            for (int i = 0; i < N; i++) {
                vy[i] += gravity * dt;
                px[i] += vx[i] * dt; py[i] += vy[i] * dt;
                if (px[i] < 0 || px[i] > 800) vx[i] = -vx[i] * 0.9f;
                if (py[i] < 0 || py[i] > 600) { vy[i] = -vy[i] * 0.9f; hp[i] -= 0.5f; }
            }
            // Collision (simple AABB)
            for (int i = 0; i < N; i++)
                for (int j = i+1; j < N; j++)
                    if (Math.abs(px[i]-px[j]) < 10 && Math.abs(py[i]-py[j]) < 10) {
                        float tx = vx[i]; vx[i] = vx[j]; vx[j] = tx;
                        float ty = vy[i]; vy[i] = vy[j]; vy[j] = ty;
                    }
            // Render prep checksum
            for (int i = 0; i < N; i++) checksum += (long)(px[i] + py[i]) + matId[i];
        }
        long t1 = System.nanoTime();
        System.out.printf(java.util.Locale.US, "TIME_MS: %.3f\nCHECKSUM: %d\n", (t1-t0)/1e6, checksum);
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) return;
        String cat = args[0];
        switch (cat) {
            case "01_cpu_primes", "1" -> benchCpuPrimes();
            case "02_math_mandelbrot", "2" -> benchMathMandelbrot();
            case "03_opcode_vm", "3" -> benchOpcodeVm();
            case "04_tight_loop", "4" -> benchTightLoop();
            case "05_memory_alloc", "5" -> benchMemoryAlloc();
            case "06_ram_footprint", "6" -> benchRamFootprint();
            case "07_file_io", "7" -> benchFileIo();
            case "08_simd_vector", "8" -> benchSimdVector();
            case "09_astar_pathfinding", "9" -> benchAstarPathfinding();
            case "10_entity_physics", "10" -> benchEntityPhysics();
            case "11_multithreading", "11" -> benchMultithreading();
            case "12_ecs_performance", "12" -> benchEcsPerformance();
            case "13_collision_detection", "13" -> benchCollisionDetection();
            case "14_skeletal_animation", "14" -> benchSkeletalAnimation();
            case "15_draw_call_prep", "15" -> benchDrawCallPrep();
            case "16_scene_graph", "16" -> benchSceneGraph();
            case "17_asset_memory", "17" -> benchAssetMemory();
            case "18_game_frametime", "18" -> benchGameFrametime();
            default -> {
                System.err.println("Bilinmeyen kategori: " + cat);
                System.exit(1);
            }
        }
    }
}
