// ==============================================================================
// HoloBench — C# (.NET 8) Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

using System;
using System.Diagnostics;
using System.IO;
using System.Threading.Tasks;

namespace HoloBench
{
    class Program
    {
        // 1. CPU Primes
        static void BenchCpuPrimes()
        {
            const int N = 2000000;
            bool[] sieve = new bool[N + 1];
            Array.Fill(sieve, true, 2, N - 1);

            Stopwatch sw = Stopwatch.StartNew();
            for (int p = 2; p * p <= N; p++)
            {
                if (sieve[p])
                {
                    for (int i = p * p; i <= N; i += p)
                    {
                        sieve[i] = false;
                    }
                }
            }
            int count = 0;
            for (int i = 2; i <= N; i++)
            {
                if (sieve[i]) count++;
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {count}");
        }

        // 2. Math Mandelbrot
        static void BenchMathMandelbrot()
        {
            const int W = 400;
            const int H = 400;
            const int MAX_ITER = 100;
            int totalIters = 0;

            Stopwatch sw = Stopwatch.StartNew();
            for (int y = 0; y < H; y++)
            {
                double ci = -1.5 + 3.0 * y / H;
                for (int x = 0; x < W; x++)
                {
                    double cr = -2.0 + 3.0 * x / W;
                    double zr = 0.0, zi = 0.0;
                    int iter = 0;
                    while (zr * zr + zi * zi <= 4.0 && iter < MAX_ITER)
                    {
                        double nzr = zr * zr - zi * zi + cr;
                        zi = 2.0 * zr * zi + ci;
                        zr = nzr;
                        iter++;
                    }
                    totalIters += iter;
                }
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {totalIters}");
        }

        // 3. Opcode VM
        static void BenchOpcodeVm()
        {
            const int N = 2000000;
            int[] regs = new int[8] { 1, 2, 3, 4, 5, 6, 7, 8 };

            Stopwatch sw = Stopwatch.StartNew();
            for (int i = 0; i < N; i++)
            {
                int op = i % 5;
                int r = i % 8;
                switch (op)
                {
                    case 0: unchecked { regs[r] += (i & 0xFF); } break;
                    case 1: unchecked { regs[r] -= ((i >> 2) & 0x7F); } break;
                    case 2: unchecked { regs[r] *= 3; } break;
                    case 3: unchecked { regs[r] = (regs[r] != 0) ? (regs[r] / 2) : 1; } break;
                    case 4: unchecked { regs[r] ^= (i & 0xAA); } break;
                }
            }
            sw.Stop();
            long sum = 0;
            for (int i = 0; i < 8; i++) sum += regs[i];
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {sum}");
        }

        // 4. Tight Loop
        static void BenchTightLoop()
        {
            const long N = 50000000;
            long acc = 0;

            Stopwatch sw = Stopwatch.StartNew();
            for (long i = 0; i < N; i++)
            {
                unchecked
                {
                    acc = (acc ^ i) + (i * 3) - (acc >> 5);
                }
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {acc}");
        }

        // 5. Memory Allocation
        class TreeNode
        {
            public int val;
            public TreeNode? left;
            public TreeNode? right;
        }

        static TreeNode? CreateTree(int depth)
        {
            if (depth <= 0) return null;
            return new TreeNode
            {
                val = 1,
                left = CreateTree(depth - 1),
                right = CreateTree(depth - 1)
            };
        }

        static int SumTree(TreeNode? node)
        {
            if (node == null) return 0;
            return node.val + SumTree(node.left) + SumTree(node.right);
        }

        static void BenchMemoryAlloc()
        {
            Stopwatch sw = Stopwatch.StartNew();
            TreeNode? root = CreateTree(18);
            int sum = SumTree(root);
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {sum}");
        }

        // 6. RAM Footprint
        static void BenchRamFootprint()
        {
            const int N = 10000000;
            int[] arr = new int[N];

            Stopwatch sw = Stopwatch.StartNew();
            for (int i = 0; i < N; i++)
            {
                arr[i] = (i ^ 0x5555);
            }
            long sum = 0;
            for (int i = 0; i < N; i++)
            {
                sum = (sum + arr[i]) % 1000000007;
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {sum}");
        }

        // 7. File I/O
        static void BenchFileIo()
        {
            string tmpName = "holobench_tmp_cs.bin";
            const int BLOCKS = 10000;
            const int BSIZE = 1024;
            byte[] buf = new byte[BSIZE];
            for (int i = 0; i < BSIZE; i++) buf[i] = (byte)(i & 0xFF);

            Stopwatch sw = Stopwatch.StartNew();
            using (FileStream fs = new FileStream(tmpName, FileMode.Create, FileAccess.Write, FileShare.None, 4096, FileOptions.WriteThrough))
            {
                for (int i = 0; i < BLOCKS; i++)
                {
                    fs.Write(buf, 0, BSIZE);
                }
                fs.Flush(true);
            }

            uint fnv = 2166136261u;
            byte[] readBuf = new byte[BSIZE];
            using (FileStream fs = new FileStream(tmpName, FileMode.Open, FileAccess.Read))
            {
                int read;
                while ((read = fs.Read(readBuf, 0, BSIZE)) > 0)
                {
                    for (int i = 0; i < read; i++)
                    {
                        unchecked
                        {
                            fnv = (fnv ^ readBuf[i]) * 16777619u;
                        }
                    }
                }
            }
            File.Delete(tmpName);
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {fnv}");
        }

        // 8. SIMD Vector
        static void BenchSimdVector()
        {
            const int N = 1000000;
            float[] a = new float[N];
            float[] b = new float[N];
            for (int i = 0; i < N; i++)
            {
                a[i] = (float)((i % 100) * 0.1f);
                b[i] = (float)((i % 50) * 0.2f);
            }

            Stopwatch sw = Stopwatch.StartNew();
            double dot = 0;
            for (int pass = 0; pass < 10; pass++)
            {
                dot = 0;
                for (int i = 0; i < N; i++)
                {
                    dot += (double)(a[i] * b[i]);
                }
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {(long)dot}");
        }

        // 9. A* Pathfinding
        const int GW = 80;
        const int GH = 40;
        static void BenchAstarPathfinding()
        {
            byte[] grid = new byte[GW * GH];
            for (int x = 0; x < GW; x += 3)
            {
                for (int y = 0; y < GH; y++)
                {
                    if (y % 7 != 0) grid[y * GW + x] = 1;
                }
            }
            grid[1 * GW + 1] = 0;
            grid[38 * GW + 78] = 0;

            int[] dx = new int[] { 0, 0, -1, 1 };
            int[] dy = new int[] { -1, 1, 0, 0 };

            Stopwatch sw = Stopwatch.StartNew();
            int pathLenRes = 0;
            int[] dist = new int[GW * GH];
            int[] queueX = new int[GW * GH];
            int[] queueY = new int[GW * GH];

            for (int pass = 0; pass < 100; pass++)
            {
                Array.Fill(dist, -1);
                int qhead = 0, qtail = 0;
                queueX[qtail] = 1;
                queueY[qtail] = 1;
                qtail++;
                dist[1 * GW + 1] = 0;

                while (qhead < qtail)
                {
                    int cx = queueX[qhead];
                    int cy = queueY[qhead];
                    qhead++;
                    if (cx == 78 && cy == 38)
                    {
                        pathLenRes = dist[cy * GW + cx];
                        break;
                    }
                    for (int d = 0; d < 4; d++)
                    {
                        int nx = cx + dx[d], ny = cy + dy[d];
                        if (nx >= 0 && nx < GW && ny >= 0 && ny < GH)
                        {
                            int idx = ny * GW + nx;
                            if (grid[idx] == 0 && dist[idx] == -1)
                            {
                                dist[idx] = dist[cy * GW + cx] + 1;
                                queueX[qtail] = nx;
                                queueY[qtail] = ny;
                                qtail++;
                            }
                        }
                    }
                }
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {pathLenRes}");
        }

        // 10. Entity & Physics
        struct Entity
        {
            public float x, y, vx, vy;
        }

        static void BenchEntityPhysics()
        {
            const int N = 4000;
            Entity[] entities = new Entity[N];
            for (int i = 0; i < N; i++)
            {
                entities[i].x = (float)(i % 800);
                entities[i].y = (float)(i % 600);
                entities[i].vx = (float)((i % 10) - 5);
                entities[i].vy = (float)((i % 8) - 4);
            }

            Stopwatch sw = Stopwatch.StartNew();
            float dt = 0.016f;
            float gravity = 9.8f;

            for (int f = 0; f < 100; f++)
            {
                for (int i = 0; i < N; i++)
                {
                    entities[i].vy += gravity * dt;
                    entities[i].x += entities[i].vx * dt;
                    entities[i].y += entities[i].vy * dt;
                    if (entities[i].x < 0 || entities[i].x > 800) entities[i].vx = -entities[i].vx * 0.9f;
                    if (entities[i].y < 0 || entities[i].y > 600) entities[i].vy = -entities[i].vy * 0.9f;
                }
            }
            sw.Stop();
            double sum = 0;
            for (int i = 0; i < N; i++) sum += (entities[i].x + entities[i].y);
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {(long)sum}");
        }

        // 11. Multithreading
        static void BenchMultithreading()
        {
            const long TOTAL = 8000000;
            const int THREADS = 4;
            long chunk = TOTAL / THREADS;
            long[] sums = new long[THREADS];

            Stopwatch sw = Stopwatch.StartNew();
            Parallel.For(0, THREADS, tid =>
            {
                long start = tid * chunk;
                long end = (tid == THREADS - 1) ? TOTAL : (tid + 1) * chunk;
                long s = 0;
                for (long i = start; i < end; i++)
                {
                    s += (long)(Math.Sqrt(i & 0xFFFF) * 10.0);
                }
                sums[tid] = s;
            });
            sw.Stop();
            long totalSum = 0;
            for (int i = 0; i < THREADS; i++) totalSum += sums[i];
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {totalSum}");
        }

        // =========================================================
        // 12. ECS Performance
        // =========================================================
        static long RunEcsStage(int count, int ticks)
        {
            float[] px = new float[count], py = new float[count];
            float[] vx = new float[count], vy = new float[count];
            float[] hp = new float[count];
            bool[] alive = new bool[count];
            for (int i = 0; i < count; i++)
            {
                px[i] = (i % 100) * 1f; py[i] = (i % 50) * 1f;
                vx[i] = ((i % 7) - 3) * 0.1f; vy[i] = ((i % 5) - 2) * 0.1f;
                hp[i] = 100f; alive[i] = true;
            }
            float dt = 0.016f;
            for (int t = 0; t < ticks; t++)
                for (int i = 0; i < count; i++)
                {
                    if (!alive[i]) continue;
                    px[i] += vx[i] * dt; py[i] += vy[i] * dt;
                    hp[i] -= 0.01f;
                    if (hp[i] <= 0) alive[i] = false;
                }
            long checksum = 0;
            for (int i = 0; i < count; i++) checksum += (long)(px[i] + py[i]);
            return checksum;
        }

        static void BenchEcsPerformance()
        {
            int[] counts = { 10000, 50000, 100000 };
            int[] ticks  = { 100, 50, 25 };
            Stopwatch sw = Stopwatch.StartNew();
            long checksum = 0;
            for (int s = 0; s < counts.Length; s++) checksum += RunEcsStage(counts[s], ticks[s]);
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {checksum}");
        }

        // =========================================================
        // 13. Collision Detection (AABB + Spatial Hashing)
        // =========================================================
        static void BenchCollisionDetection()
        {
            int N = 5000;
            float[] x = new float[N], y = new float[N], w = new float[N], h = new float[N];
            for (int i = 0; i < N; i++)
            {
                x[i] = (i * 37) % 1000; y[i] = (i * 53) % 800;
                w[i] = 5 + (i % 10); h[i] = 5 + (i % 10);
            }
            int CELL = 50;
            Stopwatch sw = Stopwatch.StartNew();
            long collisions = 0;
            var grid = new Dictionary<long, List<int>>();
            for (int i = 0; i < N; i++)
            {
                int cx = (int)(x[i] / CELL), cy = (int)(y[i] / CELL);
                long key = ((long)cx << 20) | (long)(cy & 0xFFFFF);
                if (!grid.ContainsKey(key)) grid[key] = new List<int>();
                grid[key].Add(i);
            }
            foreach (var cell in grid.Values)
                for (int ai = 0; ai < cell.Count; ai++)
                    for (int bi = ai + 1; bi < cell.Count; bi++)
                    {
                        int a = cell[ai], b = cell[bi];
                        if (x[a] < x[b]+w[b] && x[a]+w[a] > x[b] && y[a] < y[b]+h[b] && y[a]+h[a] > y[b])
                            collisions++;
                    }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {collisions}");
        }

        // =========================================================
        // 14. Skeletal Animation
        // =========================================================
        static float[] Mat4Mul(float[] a, float[] b)
        {
            float[] o = new float[16];
            for (int i = 0; i < 4; i++)
                for (int j = 0; j < 4; j++)
                    o[i*4+j] = a[i*4+0]*b[0*4+j]+a[i*4+1]*b[1*4+j]+a[i*4+2]*b[2*4+j]+a[i*4+3]*b[3*4+j];
            return o;
        }

        static double RunSkeletalStage(int charCount)
        {
            int BONES = 16;
            int[] parents = { -1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14 };
            double sumTrace = 0;
            for (int c = 0; c < charCount; c++)
            {
                float t = c * 0.05f;
                float[][] local = new float[BONES][];
                float[][] world = new float[BONES][];
                for (int b = 0; b < BONES; b++)
                {
                    float angle = (float)(Math.Sin(t + b * 0.2) * 0.3);
                    float cosA = (float)Math.Cos(angle), sinA = (float)Math.Sin(angle);
                    float[] m = new float[16];
                    m[0]=cosA; m[1]=-sinA; m[3]=(float)(b*0.5f);
                    m[4]=sinA; m[5]=cosA;  m[7]=(float)(b*0.25f);
                    m[10]=1f;  m[11]=0.1f; m[15]=1f;
                    local[b] = m;
                }
                for (int b = 0; b < BONES; b++)
                {
                    int p = parents[b];
                    world[b] = p < 0 ? local[b] : Mat4Mul(world[p], local[b]);
                }
                for (int b = 0; b < BONES; b++) sumTrace += world[b][0] + world[b][5] + world[b][10];
            }
            return sumTrace;
        }

        static void BenchSkeletalAnimation()
        {
            int[] stages = { 100, 500, 1000 };
            Stopwatch sw = Stopwatch.StartNew();
            double total = 0;
            foreach (int s in stages) total += RunSkeletalStage(s);
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {(long)total}");
        }

        // =========================================================
        // 15. Draw Call & CPU Render Preparation
        // =========================================================
        static void BenchDrawCallPrep()
        {
            int N = 20000;
            float[] ox = new float[N], oy = new float[N], oz = new float[N], rad = new float[N];
            int[] matId = new int[N];
            for (int i = 0; i < N; i++)
            {
                ox[i] = (i * 37) % 1000 - 500;
                oy[i] = (i * 53) % 800 - 400;
                oz[i] = (i * 17) % 500;
                rad[i] = 1 + (i % 5);
                matId[i] = i % 16;
            }
            Stopwatch sw = Stopwatch.StartNew();
            bool[] visible = new bool[N]; int visCount = 0;
            for (int i = 0; i < N; i++)
                if (oz[i] > 0 && oz[i] < 400 && Math.Abs(ox[i]) < 450 && Math.Abs(oy[i]) < 350)
                { visible[i] = true; visCount++; }
            int[] visIdx = new int[visCount]; int vi = 0;
            for (int i = 0; i < N; i++) if (visible[i]) visIdx[vi++] = i;
            for (int i = 1; i < visCount; i++)
            {
                int key = visIdx[i]; int j = i - 1;
                while (j >= 0 && matId[visIdx[j]] > matId[key]) { visIdx[j+1] = visIdx[j]; j--; }
                visIdx[j+1] = key;
            }
            long checksum = 0;
            for (int i = 0; i < visCount; i++) checksum += matId[visIdx[i]] + (long)oz[visIdx[i]];
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {checksum}");
        }

        // =========================================================
        // 16. Scene Graph Update
        // =========================================================
        static void BenchSceneGraph()
        {
            int N = 10000;
            int[] parent = new int[N];
            float[] lx = new float[N], ly = new float[N];
            float[] wx = new float[N], wy = new float[N], wz = new float[N];
            bool[] dirty = new bool[N];
            for (int i = 0; i < N; i++)
            {
                parent[i] = i == 0 ? -1 : (i - 1) / 2;
                lx[i] = (i % 10) * 0.1f; ly[i] = (i % 7) * 0.1f;
                dirty[i] = (i % 3 == 0);
            }
            Stopwatch sw = Stopwatch.StartNew();
            long checksum = 0;
            for (int frame = 0; frame < 60; frame++)
            {
                if (frame % 10 == 0) for (int i = 0; i < N; i += 50) dirty[i] = true;
                for (int i = 0; i < N; i++)
                {
                    if (!dirty[i]) continue;
                    int p = parent[i];
                    wx[i] = lx[i] + (p >= 0 ? wx[p] : 0);
                    wy[i] = ly[i] + (p >= 0 ? wy[p] : 0);
                    dirty[i] = false;
                }
                for (int i = 0; i < N; i++) checksum += (long)(wx[i] * 10 + wy[i] * 10);
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {checksum}");
        }

        // =========================================================
        // 17. Asset Loading & Memory Management (LRU Cache)
        // =========================================================
        static void BenchAssetMemory()
        {
            int CACHE_SLOTS = 64;
            int[] cacheAID = new int[CACHE_SLOTS];
            int[] cacheCS  = new int[CACHE_SLOTS];
            int[] cacheLast= new int[CACHE_SLOTS];
            Array.Fill(cacheAID, -1); Array.Fill(cacheLast, -1);
            Stopwatch sw = Stopwatch.StartNew();
            long hits = 0, evictions = 0;
            ulong hashAcc = 0x14650FB0739UL;
            const ulong PRIME64 = 1099511628211UL;
            for (int req = 0; req < 2000; req++)
            {
                int aid = (req % 10 < 7) ? req % 30 : (req * 37) % 500;
                int foundIdx = -1;
                for (int c = 0; c < CACHE_SLOTS; c++) if (cacheAID[c] == aid) { foundIdx = c; break; }
                if (foundIdx >= 0)
                {
                    hits++; cacheCS[foundIdx]++; cacheLast[foundIdx] = req;
                    hashAcc ^= (ulong)cacheCS[foundIdx] * PRIME64;
                }
                else
                {
                    int slot = 0, oldestVal = int.MaxValue;
                    for (int c = 0; c < CACHE_SLOTS; c++)
                    {
                        if (cacheAID[c] == -1) { slot = c; break; }
                        if (cacheLast[c] < oldestVal) { oldestVal = cacheLast[c]; slot = c; }
                    }
                    if (cacheAID[slot] != -1) evictions++;
                    cacheAID[slot] = aid; cacheCS[slot] = 1; cacheLast[slot] = req;
                    int fakeSize = 64 + (aid % 128);
                    hashAcc ^= (ulong)fakeSize * PRIME64;
                    hashAcc += (ulong)aid * 2654435761UL;
                }
            }
            sw.Stop();
            hashAcc ^= (ulong)(hits * 31L) ^ (ulong)(evictions * 17L);
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {(long)hashAcc}");
        }

        // =========================================================
        // 18. Real Game Scene FPS & Frametime
        // =========================================================
        static void BenchGameFrametime()
        {
            int N = 1000;
            float[] px = new float[N], py = new float[N];
            float[] vx = new float[N], vy = new float[N];
            float[] hp = new float[N];
            int[] matId = new int[N];
            for (int i = 0; i < N; i++)
            {
                px[i] = (i * 37) % 800; py[i] = (i * 53) % 600;
                vx[i] = ((i % 7) - 3) * 0.5f; vy[i] = ((i % 5) - 2) * 0.5f;
                hp[i] = 100f; matId[i] = i % 8;
            }
            int FRAMES = 100; float dt = 1f / 60f; float gravity = 9.8f;
            Stopwatch sw = Stopwatch.StartNew();
            long checksum = 0;
            for (int f = 0; f < FRAMES; f++)
            {
                for (int i = 0; i < N; i++)
                {
                    vy[i] += gravity * dt;
                    px[i] += vx[i] * dt; py[i] += vy[i] * dt;
                    if (px[i] < 0 || px[i] > 800) vx[i] = -vx[i] * 0.9f;
                    if (py[i] < 0 || py[i] > 600) { vy[i] = -vy[i] * 0.9f; hp[i] -= 0.5f; }
                }
                for (int i = 0; i < N; i++)
                    for (int j = i + 1; j < N; j++)
                        if (Math.Abs(px[i]-px[j]) < 10 && Math.Abs(py[i]-py[j]) < 10)
                        {
                            (vx[i], vx[j]) = (vx[j], vx[i]);
                            (vy[i], vy[j]) = (vy[j], vy[i]);
                        }
                for (int i = 0; i < N; i++) checksum += (long)(px[i] + py[i]) + matId[i];
            }
            sw.Stop();
            Console.WriteLine($"TIME_MS: {sw.Elapsed.TotalMilliseconds:F3}\nCHECKSUM: {checksum}");
        }

        static void Main(string[] args)
        {
            if (args.Length < 1) return;
            string cat = args[0];
            switch (cat)
            {
                case "01_cpu_primes": case "1": BenchCpuPrimes(); break;
                case "02_math_mandelbrot": case "2": BenchMathMandelbrot(); break;
                case "03_opcode_vm": case "3": BenchOpcodeVm(); break;
                case "04_tight_loop": case "4": BenchTightLoop(); break;
                case "05_memory_alloc": case "5": BenchMemoryAlloc(); break;
                case "06_ram_footprint": case "6": BenchRamFootprint(); break;
                case "07_file_io": case "7": BenchFileIo(); break;
                case "08_simd_vector": case "8": BenchSimdVector(); break;
                case "09_astar_pathfinding": case "9": BenchAstarPathfinding(); break;
                case "10_entity_physics": case "10": BenchEntityPhysics(); break;
                case "11_multithreading": case "11": BenchMultithreading(); break;
                case "12_ecs_performance": case "12": BenchEcsPerformance(); break;
                case "13_collision_detection": case "13": BenchCollisionDetection(); break;
                case "14_skeletal_animation": case "14": BenchSkeletalAnimation(); break;
                case "15_draw_call_prep": case "15": BenchDrawCallPrep(); break;
                case "16_scene_graph": case "16": BenchSceneGraph(); break;
                case "17_asset_memory": case "17": BenchAssetMemory(); break;
                case "18_game_frametime": case "18": BenchGameFrametime(); break;
                default:
                    Console.Error.WriteLine($"Bilinmeyen kategori: {cat}");
                    Environment.Exit(1);
                    break;
            }
        }
    }
}
