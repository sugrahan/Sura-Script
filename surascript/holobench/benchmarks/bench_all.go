// ==============================================================================
// HoloBench — Go Benchmark Implementation
// Lead Architect & Creator: Supra
// ==============================================================================

package main

import (
	"fmt"
	"math"
	"os"
	"sync"
	"time"
)

// 1. CPU Primes (Sieve of Eratosthenes up to 2,000,000)
func benchCPUPrimes() {
	const N = 2000000
	sieve := make([]bool, N+1)
	for i := 2; i <= N; i++ {
		sieve[i] = true
	}

	t0 := time.Now()
	for p := 2; p*p <= N; p++ {
		if sieve[p] {
			for i := p * p; i <= N; i += p {
				sieve[i] = false
			}
		}
	}
	count := 0
	for i := 2; i <= N; i++ {
		if sieve[i] {
			count++
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, count)
}

// 2. Math Mandelbrot (400x400 grid, 100 max iter)
func benchMathMandelbrot() {
	const W = 400
	const H = 400
	const maxIter = 100
	totalIters := 0

	t0 := time.Now()
	for y := 0; y < H; y++ {
		ci := -1.5 + 3.0*float64(y)/float64(H)
		for x := 0; x < W; x++ {
			cr := -2.0 + 3.0*float64(x)/float64(W)
			zr, zi := 0.0, 0.0
			iter := 0
			for zr*zr+zi*zi <= 4.0 && iter < maxIter {
				nzr := zr*zr - zi*zi + cr
				zi = 2.0*zr*zi + ci
				zr = nzr
				iter++
			}
			totalIters += iter
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, totalIters)
}

// 3. Opcode VM (2,000,000 instructions)
func benchOpcodeVM() {
	const N = 2000000
	regs := [8]int32{1, 2, 3, 4, 5, 6, 7, 8}

	t0 := time.Now()
	for i := 0; i < N; i++ {
		op := i % 5
		r := i % 8
		switch op {
		case 0:
			regs[r] += int32(i & 0xFF)
		case 1:
			regs[r] -= int32((i >> 2) & 0x7F)
		case 2:
			regs[r] *= 3
		case 3:
			if regs[r] != 0 {
				regs[r] /= 2
			} else {
				regs[r] = 1
			}
		case 4:
			regs[r] ^= int32(i & 0xAA)
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	var sum int64
	for _, v := range regs {
		sum += int64(v)
	}
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, sum)
}

// 4. Tight Loop (50,000,000 iterations)
func benchTightLoop() {
	const N int64 = 50000000
	var acc int64 = 0

	t0 := time.Now()
	for i := int64(0); i < N; i++ {
		acc = (acc ^ i) + (i * 3) - (acc >> 5)
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, acc)
}

// 5. Memory Allocation (524,287 tree nodes, depth 18)
type TreeNode struct {
	val         int
	left, right *TreeNode
}

func createTree(depth int) *TreeNode {
	if depth <= 0 {
		return nil
	}
	return &TreeNode{
		val:   1,
		left:  createTree(depth - 1),
		right: createTree(depth - 1),
	}
}

func sumTree(node *TreeNode) int {
	if node == nil {
		return 0
	}
	return node.val + sumTree(node.left) + sumTree(node.right)
}

func benchMemoryAlloc() {
	t0 := time.Now()
	root := createTree(18)
	sum := sumTree(root)
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, sum)
}

// 6. RAM Footprint (10,000,000 32-bit integers)
func benchRAMFootprint() {
	const N = 10000000
	arr := make([]int32, N)

	t0 := time.Now()
	for i := 0; i < N; i++ {
		arr[i] = int32(i ^ 0x5555)
	}
	var sum int64 = 0
	for i := 0; i < N; i++ {
		sum = (sum + int64(arr[i])) % 1000000007
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, sum)
}

// 7. File I/O (10MB block write/read)
func benchFileIO() {
	tmpName := "holobench_tmp_go.bin"
	const blocks = 10000
	const bsize = 1024
	buf := make([]byte, bsize)
	for i := 0; i < bsize; i++ {
		buf[i] = byte(i & 0xFF)
	}

	t0 := time.Now()
	fw, err := os.Create(tmpName)
	if err != nil {
		return
	}
	for i := 0; i < blocks; i++ {
		fw.Write(buf)
	}
	fw.Sync()
	fw.Close()

	fr, err := os.Open(tmpName)
	if err != nil {
		return
	}
	var fnv uint32 = 2166136261
	readBuf := make([]byte, bsize)
	for {
		n, _ := fr.Read(readBuf)
		if n <= 0 {
			break
		}
		for i := 0; i < n; i++ {
			fnv = (fnv ^ uint32(readBuf[i])) * 16777619
		}
	}
	fr.Close()
	os.Remove(tmpName)
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, fnv)
}

// 8. SIMD Vector Math (1,000,000 float elements x 10 passes)
func benchSIMDVector() {
	const N = 1000000
	a := make([]float32, N)
	b := make([]float32, N)
	for i := 0; i < N; i++ {
		a[i] = float32((i % 100)) * 0.1
		b[i] = float32((i % 50)) * 0.2
	}

	t0 := time.Now()
	var dot float64 = 0.0
	for pass := 0; pass < 10; pass++ {
		dot = 0.0
		for i := 0; i < N; i++ {
			dot += float64(a[i] * b[i])
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, int64(dot))
}

// 9. A* Pathfinding (80x40 maze, 100 passes)
const (
	gw = 80
	gh = 40
)

func benchAStarPathfinding() {
	grid := make([]byte, gw*gh)
	for x := 0; x < gw; x += 3 {
		for y := 0; y < gh; y++ {
			if y%7 != 0 {
				grid[y*gw+x] = 1
			}
		}
	}
	grid[1*gw+1] = 0
	grid[38*gw+78] = 0

	dx := [4]int{0, 0, -1, 1}
	dy := [4]int{-1, 1, 0, 0}

	t0 := time.Now()
	pathLenRes := 0
	dist := make([]int, gw*gh)
	queueX := make([]int, gw*gh)
	queueY := make([]int, gw*gh)

	for pass := 0; pass < 100; pass++ {
		for i := range dist {
			dist[i] = -1
		}
		qhead, qtail := 0, 0
		queueX[qtail] = 1
		queueY[qtail] = 1
		qtail++
		dist[1*gw+1] = 0

		for qhead < qtail {
			cx := queueX[qhead]
			cy := queueY[qhead]
			qhead++
			if cx == 78 && cy == 38 {
				pathLenRes = dist[cy*gw+cx]
				break
			}
			for d := 0; d < 4; d++ {
				nx := cx + dx[d]
				ny := cy + dy[d]
				if nx >= 0 && nx < gw && ny >= 0 && ny < gh {
					idx := ny*gw + nx
					if grid[idx] == 0 && dist[idx] == -1 {
						dist[idx] = dist[cy*gw+cx] + 1
						queueX[qtail] = nx
						queueY[qtail] = ny
						qtail++
					}
				}
			}
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, pathLenRes)
}

// 10. Entity & Physics (4,000 entities, 100 frames)
type Entity struct {
	x, y, vx, vy float32
}

func benchEntityPhysics() {
	const N = 4000
	entities := make([]Entity, N)
	for i := 0; i < N; i++ {
		entities[i] = Entity{
			x:  float32(i % 800),
			y:  float32(i % 600),
			vx: float32((i % 10) - 5),
			vy: float32((i % 8) - 4),
		}
	}

	t0 := time.Now()
	dt := float32(0.016)
	gravity := float32(9.8)

	for f := 0; f < 100; f++ {
		for i := 0; i < N; i++ {
			entities[i].vy += gravity * dt
			entities[i].x += entities[i].vx * dt
			entities[i].y += entities[i].vy * dt
			if entities[i].x < 0 || entities[i].x > 800 {
				entities[i].vx = -entities[i].vx * 0.9
			}
			if entities[i].y < 0 || entities[i].y > 600 {
				entities[i].vy = -entities[i].vy * 0.9
			}
		}
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	var sum float64 = 0
	for i := 0; i < N; i++ {
		sum += float64(entities[i].x + entities[i].y)
	}
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, int64(sum))
}

// 11. Multithreading (Parallel map-reduce)
func benchMultithreading() {
	const total int64 = 8000000
	const threads = 4
	chunk := total / threads

	t0 := time.Now()
	var wg sync.WaitGroup
	sums := make([]int64, threads)

	for t := 0; t < threads; t++ {
		wg.Add(1)
		go func(tid int) {
			defer wg.Done()
			start := int64(tid) * chunk
			end := start + chunk
			if tid == threads-1 {
				end = total
			}
			var s int64 = 0
			for i := start; i < end; i++ {
				s += int64(math.Sqrt(float64(i&0xFFFF)) * 10.0)
			}
			sums[tid] = s
		}(t)
	}
	wg.Wait()

	var totalSum int64 = 0
	for _, s := range sums {
		totalSum += s
	}
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, totalSum)
}

// 12. ECS Performance
func runECSStage(count, ticks int) int64 {
	posX := make([]float32, count)
	posY := make([]float32, count)
	posZ := make([]float32, count)
	velX := make([]float32, count)
	velY := make([]float32, count)
	velZ := make([]float32, count)
	hp   := make([]float32, count)

	for i := 0; i < count; i++ {
		posX[i] = float32(i%1000) - 500
		posY[i] = float32((i*3)%1000) - 500
		posZ[i] = float32((i*7)%1000) - 500
		velX[i] = float32(i%11) - 5
		velY[i] = float32(i%13) - 6
		velZ[i] = float32(i%7) - 3
		hp[i]   = float32(i%100) + 1
	}

	dt := float32(0.016)
	for t := 0; t < ticks; t++ {
		for i := 0; i < count; i++ {
			posX[i] += velX[i] * dt
			posY[i] += velY[i] * dt
			posZ[i] += velZ[i] * dt
		}
		for i := 0; i < count; i++ {
			if posX[i] < -500 || posX[i] > 500 { velX[i] = -velX[i] }
			if posY[i] < -500 || posY[i] > 500 { velY[i] = -velY[i] }
			if posZ[i] < -500 || posZ[i] > 500 { velZ[i] = -velZ[i] }
		}
		for i := 0; i < count; i++ {
			hp[i] += 0.5 * dt
			if hp[i] > 100 { hp[i] = 100 }
			if hp[i] > 50  { posX[i] += 0.01 }
		}
	}

	var acc float64
	for i := 0; i < count; i++ {
		acc += float64(posX[i]) + float64(posY[i]) + float64(posZ[i]) + float64(hp[i])
	}
	return int64(acc)
}

func benchECSPerformance() {
	t0 := time.Now()
	s1 := runECSStage(10000, 10)
	s2 := runECSStage(50000, 10)
	s3 := runECSStage(100000, 10)
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, s1+s2+s3)
}

// 13. Collision Detection (AABB + Spatial Hashing)
func benchCollisionDetection() {
	const N = 10000
	const GRID_CELLS = 400
	const MAX_PER_CELL = 512

	minX := make([]float32, N)
	minY := make([]float32, N)
	maxX := make([]float32, N)
	maxY := make([]float32, N)
	for i := 0; i < N; i++ {
		cx := float32(i*17%950)
		cy := float32(i*23%950)
		w  := 10 + float32(i%15)
		h  := 10 + float32(i%15)
		minX[i] = cx; maxX[i] = cx + w
		minY[i] = cy; maxY[i] = cy + h
	}

	cellCount   := make([]int, GRID_CELLS)
	cellEntries := make([]int, GRID_CELLS*MAX_PER_CELL)

	t0 := time.Now()
	var totalCollisions int64

	for step := 0; step < 5; step++ {
		for i := 0; i < N; i++ {
			dx := float32(step*3+(i%5)) - 2
			dy := float32(step*2+(i%7)) - 3
			minX[i] += dx; maxX[i] += dx
			minY[i] += dy; maxY[i] += dy
		}
		for c := range cellCount { cellCount[c] = 0 }

		for i := 0; i < N; i++ {
			gx0 := int(math.Max(0, math.Min(19, float64(minX[i]/50))))
			gx1 := int(math.Max(0, math.Min(19, float64(maxX[i]/50))))
			gy0 := int(math.Max(0, math.Min(19, float64(minY[i]/50))))
			gy1 := int(math.Max(0, math.Min(19, float64(maxY[i]/50))))
			for gy := gy0; gy <= gy1; gy++ {
				for gx := gx0; gx <= gx1; gx++ {
					cIdx := gy*20 + gx
					cnt := cellCount[cIdx]
					if cnt < MAX_PER_CELL {
						cellEntries[cIdx*MAX_PER_CELL+cnt] = i
						cellCount[cIdx]++
					}
				}
			}
		}

		for c := 0; c < GRID_CELLS; c++ {
			cnt  := cellCount[c]
			base := c * MAX_PER_CELL
			for i := 0; i < cnt; i++ {
				a := cellEntries[base+i]
				for j := i + 1; j < cnt; j++ {
					b := cellEntries[base+j]
					if maxX[a] >= minX[b] && minX[a] <= maxX[b] &&
						maxY[a] >= minY[b] && minY[a] <= maxY[b] {
						totalCollisions++
					}
				}
			}
		}
	}

	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, totalCollisions)
}

// 14. Skeletal Animation
type Mat4 [16]float32

func mat4Mul(a, b Mat4) Mat4 {
	var out Mat4
	for i := 0; i < 4; i++ {
		for j := 0; j < 4; j++ {
			out[i*4+j] = a[i*4+0]*b[0*4+j] + a[i*4+1]*b[1*4+j] +
				a[i*4+2]*b[2*4+j] + a[i*4+3]*b[3*4+j]
		}
	}
	return out
}

func runSkeletalStage(charCount int) int64 {
	const BONES = 16
	parents := [BONES]int{-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14}
	var sumTrace float64

	for c := 0; c < charCount; c++ {
		t := float32(c) * 0.05
		var localMats [BONES]Mat4
		var worldMats [BONES]Mat4

		for b := 0; b < BONES; b++ {
			angle := float32(math.Sin(float64(t+float32(b)*0.2))) * 0.3
			cosA  := float32(math.Cos(float64(angle)))
			sinA  := float32(math.Sin(float64(angle)))
			localMats[b] = Mat4{
				cosA, -sinA, 0, float32(b) * 0.5,
				sinA,  cosA, 0, float32(b) * 0.25,
				0, 0, 1, 0.1,
				0, 0, 0, 1,
			}
		}

		for b := 0; b < BONES; b++ {
			p := parents[b]
			if p < 0 {
				worldMats[b] = localMats[b]
			} else {
				worldMats[b] = mat4Mul(worldMats[p], localMats[b])
			}
			wm := worldMats[b]
			sumTrace += float64(wm[0] + wm[5] + wm[10] + wm[15])
		}
	}
	return int64(sumTrace)
}

func benchSkeletalAnimation() {
	t0 := time.Now()
	r1 := runSkeletalStage(100)
	r2 := runSkeletalStage(500)
	r3 := runSkeletalStage(1000)
	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, r1+r2+r3)
}

// 15. Draw Call & CPU Render Prep
type RenderObj struct {
	x, y, z   float32
	shaderID  uint32
	textureID uint32
	meshID    uint32
	depth     float32
}

func benchDrawCallPrep() {
	const N = 20000
	objs := make([]RenderObj, N)
	for i := 0; i < N; i++ {
		z := float32(i*47%3000) + 10
		objs[i] = RenderObj{
			x: float32(i*31%2000) - 1000, y: float32(i*17%600) - 300, z: z,
			shaderID: uint32(i % 8), textureID: uint32(i % 16), meshID: uint32(i % 32),
			depth: z,
		}
	}

	t0 := time.Now()
	var visible []RenderObj
	for _, o := range objs {
		z := o.z
		if z >= 10 && z <= 2500 {
			xLim := z*0.8 + 5
			yLim := z*0.6 + 5
			ax := o.x; if ax < 0 { ax = -ax }
			ay := o.y; if ay < 0 { ay = -ay }
			if ax <= xLim && ay <= yLim {
				visible = append(visible, o)
			}
		}
	}

	// Sort by shader, texture, mesh, depth
	for i := 1; i < len(visible); i++ {
		key := visible[i]
		j := i - 1
		for j >= 0 && (visible[j].shaderID > key.shaderID ||
			(visible[j].shaderID == key.shaderID && visible[j].textureID > key.textureID) ||
			(visible[j].shaderID == key.shaderID && visible[j].textureID == key.textureID && visible[j].meshID > key.meshID) ||
			(visible[j].shaderID == key.shaderID && visible[j].textureID == key.textureID && visible[j].meshID == key.meshID && visible[j].depth > key.depth)) {
			visible[j+1] = visible[j]
			j--
		}
		visible[j+1] = key
	}

	visCount := int64(len(visible))
	var batches, instancesInBatch, batchHash int64
	for i, v := range visible {
		newBatch := i == 0 || v.shaderID != visible[i-1].shaderID || v.textureID != visible[i-1].textureID || v.meshID != visible[i-1].meshID
		if newBatch {
			if i > 0 { batchHash = (batchHash*31 + instancesInBatch) & 0x7FFFFFFF }
			batches++
			instancesInBatch = 1
		} else {
			instancesInBatch++
		}
	}
	if visCount > 0 { batchHash = (batchHash*31 + instancesInBatch) & 0x7FFFFFFF }

	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	checksum := visCount*100003 + batches*7919 + batchHash
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, checksum)
}

// 16. Scene Graph Update
func benchSceneGraph() {
	const N = 10000
	parents := make([]int, N)
	parents[0] = -1
	for i := 1; i < N; i++ { parents[i] = (i - 1) / 4 }

	localX := make([]float32, N)
	localY := make([]float32, N)
	localZ := make([]float32, N)
	for i := 1; i < N; i++ {
		localX[i] = (float32(i%7) - 3) * 1.5
		localY[i] = (float32(i%5) - 2) * 1.2
		localZ[i] = (float32(i%11) - 5) * 0.8
	}

	worldX := make([]float32, N)
	worldY := make([]float32, N)
	worldZ := make([]float32, N)
	dirty  := make([]bool, N)
	for i := range dirty { dirty[i] = true }

	t0 := time.Now()
	for frame := 0; frame < 20; frame++ {
		for m := 0; m < 500; m++ {
			target := (frame*179 + m*37) % N
			localX[target] += 0.1
			dirty[target] = true
		}
		for i := 0; i < N; i++ {
			p := parents[i]
			if p >= 0 && dirty[p] { dirty[i] = true }
			if dirty[i] {
				if p < 0 {
					worldX[i] = localX[i]; worldY[i] = localY[i]; worldZ[i] = localZ[i]
				} else {
					worldX[i] = worldX[p] + localX[i]
					worldY[i] = worldY[p] + localY[i]
					worldZ[i] = worldZ[p] + localZ[i]
				}
			}
		}
		for i := range dirty { dirty[i] = false }
	}

	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	var sum float64
	for i := 0; i < N; i++ { sum += float64(worldX[i]) + float64(worldY[i]) + float64(worldZ[i]) }
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, int64(sum))
}

// 17. Asset Loading & Memory Management
func benchAssetMemory() {
	const CACHE_SLOTS = 64
	cacheAID  := [CACHE_SLOTS]int{}
	cacheCS   := [CACHE_SLOTS]uint32{}
	cacheLast := [CACHE_SLOTS]int{}
	for i := range cacheAID { cacheAID[i] = -1; cacheLast[i] = -1 }

	t0 := time.Now()
	var hits, evictions int64
	hashAcc := uint64(14695981039346656037)
	const prime64 = uint64(1099511628211)

	for req := 0; req < 2000; req++ {
		aid := req % 30
		if req%10 >= 7 { aid = (req * 37) % 500 }

		foundIdx := -1
		for c := 0; c < CACHE_SLOTS; c++ {
			if cacheAID[c] == aid { foundIdx = c; break }
		}

		if foundIdx >= 0 {
			hits++
			cacheLast[foundIdx] = req
			hashAcc = (hashAcc ^ uint64(cacheCS[foundIdx])) * prime64
		} else {
			assetSize := 2048 + (aid%32)*512
			var dataCS uint32
			for b := 0; b < assetSize; b++ {
				byteVal := byte((aid*13 + b*7) & 0xFF)
				dataCS = dataCS*33 ^ uint32(byteVal)
			}

			victim := 0
			oldest := req + 1
			for c := 0; c < CACHE_SLOTS; c++ {
				if cacheAID[c] == -1 { victim = c; break }
				if cacheLast[c] < oldest { oldest = cacheLast[c]; victim = c }
			}
			if cacheAID[victim] != -1 { evictions++ }
			cacheAID[victim] = aid; cacheCS[victim] = dataCS; cacheLast[victim] = req
			hashAcc = (hashAcc ^ uint64(dataCS)) * prime64
		}
	}

	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	checksum := int64(hashAcc&0x7FFFFFFF) + hits*1009 + evictions*31
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, checksum)
}

// 18. Real Game Scene Loop
func benchGameFrametime() {
	const FRAMES = 100
	const ENTITIES = 1000
	px := make([]float32, ENTITIES)
	py := make([]float32, ENTITIES)
	pz := make([]float32, ENTITIES)
	vx := make([]float32, ENTITIES)
	vy := make([]float32, ENTITIES)
	vz := make([]float32, ENTITIES)
	for i := 0; i < ENTITIES; i++ {
		px[i] = float32(i%200) - 100; py[i] = float32((i*3)%200) - 100; pz[i] = float32((i*7)%500) + 10
		vx[i] = float32(i%7)*0.5 - 1.5; vy[i] = float32(i%5)*0.5 - 1.0; vz[i] = float32(i%11)*0.5 - 2.5
	}

	t0 := time.Now()
	var frameHash int64
	for f := 0; f < FRAMES; f++ {
		dt := float32(0.016)
		for i := 0; i < ENTITIES; i++ {
			px[i] += vx[i]*dt; py[i] += vy[i]*dt; pz[i] += vz[i]*dt
			if px[i] < -100 || px[i] > 100 { vx[i] = -vx[i] }
			if py[i] < -100 || py[i] > 100 { vy[i] = -vy[i] }
			if pz[i] < 10   || pz[i] > 510 { vz[i] = -vz[i] }
		}
		var collisions int64
		for i := 0; i < 200; i++ {
			for j := i + 1; j < 200; j++ {
				dx := px[i]-px[j]; dy := py[i]-py[j]; dz := pz[i]-pz[j]
				if dx*dx+dy*dy+dz*dz < 4 { collisions++ }
			}
		}
		var visible int64
		for i := 0; i < ENTITIES; i++ {
			axPx := px[i]; if axPx < 0 { axPx = -axPx }
			if pz[i] > 10 && pz[i] < 450 && axPx < pz[i]*0.8 { visible++ }
		}
		frameHash = (frameHash*33 + collisions*17 + visible) & 0x7FFFFFFF
	}

	elapsed := float64(time.Since(t0).Nanoseconds()) / 1e6
	fmt.Printf("TIME_MS: %.3f\nCHECKSUM: %d\n", elapsed, frameHash)
}

func main() {
	if len(os.Args) < 2 { return }
	cat := os.Args[1]
	switch cat {
	case "01_cpu_primes", "1":        benchCPUPrimes()
	case "02_math_mandelbrot", "2":   benchMathMandelbrot()
	case "03_opcode_vm", "3":         benchOpcodeVM()
	case "04_tight_loop", "4":        benchTightLoop()
	case "05_memory_alloc", "5":      benchMemoryAlloc()
	case "06_ram_footprint", "6":     benchRAMFootprint()
	case "07_file_io", "7":           benchFileIO()
	case "08_simd_vector", "8":       benchSIMDVector()
	case "09_astar_pathfinding", "9": benchAStarPathfinding()
	case "10_entity_physics", "10":   benchEntityPhysics()
	case "11_multithreading", "11":   benchMultithreading()
	case "12_ecs_performance", "12":  benchECSPerformance()
	case "13_collision_detection", "13": benchCollisionDetection()
	case "14_skeletal_animation", "14": benchSkeletalAnimation()
	case "15_draw_call_prep", "15":   benchDrawCallPrep()
	case "16_scene_graph", "16":      benchSceneGraph()
	case "17_asset_memory", "17":     benchAssetMemory()
	case "18_game_frametime", "18":   benchGameFrametime()
	default:
		fmt.Fprintf(os.Stderr, "Bilinmeyen kategori: %s\n", cat)
		os.Exit(1)
	}
}
