-- ==============================================================================
-- HoloBench — Lua 5.4 & LuaJIT Benchmark Implementation
-- Lead Architect & Creator: Supra
-- ==============================================================================

local ok, bit = pcall(require, "bit")
if not ok then
    bit = {
        band   = load("return function(a, b) return a & b end")(),
        bor    = load("return function(a, b) return a | b end")(),
        bxor   = load("return function(a, b) return a ~ b end")(),
        rshift = load("return function(a, b) return (a >> b) & 0xFFFFFFFF end")(),
        tobit  = load("return function(a) a = a & 0xFFFFFFFF; if a >= 0x80000000 then return a - 0x100000000 end; return a end")(),
    }
end

local function get_time_ms()
    return os.clock() * 1000.0
end

-- 1. CPU Primes
local function bench_cpu_primes()
    local N = 2000000
    local sieve = {}
    for i = 2, N do sieve[i] = true end

    local t0 = get_time_ms()
    local p = 2
    while p * p <= N do
        if sieve[p] then
            local i = p * p
            while i <= N do
                sieve[i] = false
                i = i + p
            end
        end
        p = p + 1
    end
    local count = 0
    for i = 2, N do
        if sieve[i] then count = count + 1 end
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, count))
end

-- 2. Math Mandelbrot
local function bench_math_mandelbrot()
    local W, H, MAX_ITER = 400, 400, 100
    local total_iters = 0

    local t0 = get_time_ms()
    for y = 0, H - 1 do
        local ci = -1.5 + 3.0 * y / H
        for x = 0, W - 1 do
            local cr = -2.0 + 3.0 * x / W
            local zr, zi = 0.0, 0.0
            local iter = 0
            while zr * zr + zi * zi <= 4.0 and iter < MAX_ITER do
                local nzr = zr * zr - zi * zi + cr
                zi = 2.0 * zr * zi + ci
                zr = nzr
                iter = iter + 1
            end
            total_iters = total_iters + iter
        end
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, total_iters))
end

-- 3. Opcode VM
local function bench_opcode_vm()
    local N = 2000000
    local regs = {1, 2, 3, 4, 5, 6, 7, 8}

    local t0 = get_time_ms()
    for i = 0, N - 1 do
        local op = i % 5
        local r = (i % 8) + 1
        if op == 0 then
            regs[r] = bit.tobit(regs[r] + bit.band(i, 0xFF))
        elseif op == 1 then
            regs[r] = bit.tobit(regs[r] - bit.band(bit.rshift(i, 2), 0x7F))
        elseif op == 2 then
            regs[r] = bit.tobit(regs[r] * 3)
        elseif op == 3 then
            if regs[r] ~= 0 then
                local v = regs[r] / 2
                regs[r] = bit.tobit(v >= 0 and math.floor(v) or math.ceil(v))
            else
                regs[r] = 1
            end
        elseif op == 4 then
            regs[r] = bit.bxor(regs[r], bit.band(i, 0xAA))
        end
    end
    local t1 = get_time_ms()
    local sum = 0
    for i = 1, 8 do sum = sum + regs[i] end
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, sum))
end

-- 4. Tight Loop
-- C dilindeki int64 wrap-around: acc = (acc ^ i) + (i * 3) - (acc >> 5)
-- bit.bxor / bit.rshift kullan: hem Lua 5.4 hem LuaJIT uyumlu
local function bench_tight_loop()
    local N = 50000000
    local acc = 0

    local t0 = get_time_ms()
    for i = 0, N - 1 do
        acc = bit.bxor(acc, i) + (i * 3) - bit.rshift(acc, 5)
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, acc))
end

-- 5. Memory Allocation
local function create_tree(depth)
    if depth <= 0 then return nil end
    return {
        val = 1,
        left = create_tree(depth - 1),
        right = create_tree(depth - 1)
    }
end

local function sum_tree(node)
    if not node then return 0 end
    return node.val + sum_tree(node.left) + sum_tree(node.right)
end

local function bench_memory_alloc()
    local t0 = get_time_ms()
    local root = create_tree(18)
    local s = sum_tree(root)
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, s))
end

-- 6. RAM Footprint
local function bench_ram_footprint()
    local N = 10000000
    local arr = {}
    local t0 = get_time_ms()
    for i = 0, N - 1 do
        arr[i + 1] = bit.bxor(i, 0x5555)
    end
    local s = 0
    local MOD = 1000000007
    for i = 1, N do
        s = (s + arr[i]) % MOD
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, s))
end

-- 7. File I/O
-- FNV-1a u32: LuaJIT ve Lua 5.4 arasında tutarlılık için modüler aritmetik kullan
local function bench_file_io()
    local tmp_name = "holobench_tmp_lua.bin"
    local BLOCKS = 10000
    local BSIZE = 1024
    local t = {}
    for i = 0, BSIZE - 1 do
        t[#t + 1] = string.char(i % 256)
    end
    local block_str = table.concat(t)

    local t0 = get_time_ms()
    local fw = io.open(tmp_name, "wb")
    if fw then
        for i = 1, BLOCKS do
            fw:write(block_str)
        end
        fw:flush()
        fw:close()
    end

    -- FNV-1a hash — u32 wrap-around: bit.band ile maskele (Lua 5.4 + LuaJIT uyumlu)
    local fnv = 2166136261
    local FNV_PRIME = 16777619
    local MASK32 = 0xFFFFFFFF
    local fr = io.open(tmp_name, "rb")
    if fr then
        while true do
            local chunk = fr:read(BSIZE)
            if not chunk or #chunk == 0 then break end
            for i = 1, #chunk do
                local b = string.byte(chunk, i)
                fnv = bit.band(bit.bxor(fnv, b) * FNV_PRIME, MASK32)
            end
        end
        fr:close()
    end
    os.remove(tmp_name)
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, fnv))
end

-- 8. SIMD Vector
local function bench_simd_vector()
    local N = 1000000
    local a, b = {}, {}
    for i = 0, N - 1 do
        a[i + 1] = (i % 100) * 0.1
        b[i + 1] = (i % 50) * 0.2
    end

    local t0 = get_time_ms()
    local dot = 0.0
    for pass = 1, 10 do
        dot = 0.0
        for i = 1, N do
            dot = dot + a[i] * b[i]
        end
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, math.floor(dot)))
end

-- 9. A* Pathfinding
-- Duvar: grid[idx] == true (nil = açık yol, true = duvar)
local GW, GH = 80, 40
local function bench_astar_pathfinding()
    local grid = {}
    -- Duvarları true olarak işaretle (Lua'da 0 truthy olduğundan boolean kullan)
    for x = 0, GW - 1, 3 do
        for y = 0, GH - 1 do
            if y % 7 ~= 0 then
                grid[y * GW + x] = true  -- duvar
            end
        end
    end
    -- Başlangıç ve bitiş noktalarını aç (duvar değil)
    grid[1 * GW + 1] = nil
    grid[38 * GW + 78] = nil

    local dx = {0, 0, -1, 1}
    local dy = {-1, 1, 0, 0}

    local t0 = get_time_ms()
    local path_len_res = 0

    for pass = 1, 100 do
        local dist = {}
        local queue_x, queue_y = {}, {}
        local qhead, qtail = 1, 1

        queue_x[1] = 1
        queue_y[1] = 1
        dist[1 * GW + 1] = 0
        qtail = 1

        while qhead <= qtail do
            local cx = queue_x[qhead]
            local cy = queue_y[qhead]
            qhead = qhead + 1

            if cx == 78 and cy == 38 then
                path_len_res = dist[cy * GW + cx]
                break
            end

            for d = 1, 4 do
                local nx = cx + dx[d]
                local ny = cy + dy[d]
                if nx >= 0 and nx < GW and ny >= 0 and ny < GH then
                    local idx = ny * GW + nx
                    -- Açık hücre (duvar değil) ve henüz ziyaret edilmemiş
                    if not grid[idx] and dist[idx] == nil then
                        dist[idx] = dist[cy * GW + cx] + 1
                        qtail = qtail + 1
                        queue_x[qtail] = nx
                        queue_y[qtail] = ny
                    end
                end
            end
        end
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, path_len_res))
end

-- 10. Entity & Physics
local function bench_entity_physics()
    local N = 4000
    local entities = {}
    for i = 0, N - 1 do
        entities[i + 1] = {
            x = i % 800,
            y = i % 600,
            vx = (i % 10) - 5,
            vy = (i % 8) - 4
        }
    end

    local t0 = get_time_ms()
    local dt = 0.016
    local gravity = 9.8

    for f = 1, 100 do
        for i = 1, N do
            local e = entities[i]
            e.vy = e.vy + gravity * dt
            e.x = e.x + e.vx * dt
            e.y = e.y + e.vy * dt
            if e.x < 0 or e.x > 800 then e.vx = -e.vx * 0.9 end
            if e.y < 0 or e.y > 600 then e.vy = -e.vy * 0.9 end
        end
    end
    local t1 = get_time_ms()
    local sum = 0.0
    for i = 1, N do
        local e = entities[i]
        sum = sum + e.x + e.y
    end
    -- C ile tutarlı: math.modf ile trunc (sıfıra doğru yuvarla)
    local isum = math.modf(sum)
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %d\n", t1 - t0, isum))
end

-- 11. Multithreading (Single thread fallback for Lua)
local function bench_multithreading()
    local TOTAL = 8000000
    local THREADS = 4
    local chunk = math.floor(TOTAL / THREADS)

    local t0 = get_time_ms()
    local total_sum = 0
    for t = 0, THREADS - 1 do
        local s = 0
        local start = t * chunk
        local stop = (t == THREADS - 1) and (TOTAL - 1) or ((t + 1) * chunk - 1)
        for i = start, stop do
            s = s + math.floor(math.sqrt(bit.band(i, 0xFFFF)) * 10.0)
        end
        total_sum = total_sum + s
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, total_sum))
end

local cat = arg[1]
if not cat then os.exit(0) end

-- 12. ECS Performance
local function bench_ecs_performance()
    local function run_ecs_stage(count, ticks)
        local posX, posY, posZ = {}, {}, {}
        local velX, velY, velZ = {}, {}, {}
        local hp = {}
        for i = 1, count do
            posX[i] = (i-1) % 1000 - 500
            posY[i] = ((i-1)*3) % 1000 - 500
            posZ[i] = ((i-1)*7) % 1000 - 500
            velX[i] = (i-1) % 11 - 5
            velY[i] = (i-1) % 13 - 6
            velZ[i] = (i-1) % 7 - 3
            hp[i]   = (i-1) % 100 + 1
        end
        local dt = 0.016
        for _ = 1, ticks do
            for i = 1, count do
                posX[i] = posX[i] + velX[i] * dt
                posY[i] = posY[i] + velY[i] * dt
                posZ[i] = posZ[i] + velZ[i] * dt
            end
            for i = 1, count do
                if posX[i] < -500 or posX[i] > 500 then velX[i] = -velX[i] end
                if posY[i] < -500 or posY[i] > 500 then velY[i] = -velY[i] end
                if posZ[i] < -500 or posZ[i] > 500 then velZ[i] = -velZ[i] end
            end
            for i = 1, count do
                hp[i] = hp[i] + 0.5 * dt
                if hp[i] > 100 then hp[i] = 100 end
                if hp[i] > 50  then posX[i] = posX[i] + 0.01 end
            end
        end
        local acc = 0
        for i = 1, count do acc = acc + posX[i] + posY[i] + posZ[i] + hp[i] end
        return math.floor(acc)
    end

    local t0 = get_time_ms()
    local s1 = run_ecs_stage(10000, 10)
    local s2 = run_ecs_stage(50000, 10)
    local s3 = run_ecs_stage(100000, 10)
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, s1 + s2 + s3))
end

-- 13. Collision Detection
local function bench_collision_detection()
    local N = 10000
    local GRID_CELLS = 400
    local MAX_PER_CELL = 512
    local minX, minY, maxX, maxY = {}, {}, {}, {}
    for i = 1, N do
        local idx = i - 1
        local cx = idx * 17 % 950
        local cy = idx * 23 % 950
        local w = 10 + idx % 15
        local h = 10 + idx % 15
        minX[i]=cx; maxX[i]=cx+w; minY[i]=cy; maxY[i]=cy+h
    end

    local t0 = get_time_ms()
    local total_collisions = 0
    local cell_count = {}
    local cell_entries = {}
    for c = 1, GRID_CELLS do cell_count[c] = 0 end
    for c = 1, GRID_CELLS * MAX_PER_CELL do cell_entries[c] = 0 end

    for step = 0, 4 do
        for i = 1, N do
            local dx = (step * 3 + (i-1) % 5) - 2
            local dy = (step * 2 + (i-1) % 7) - 3
            minX[i]=minX[i]+dx; maxX[i]=maxX[i]+dx
            minY[i]=minY[i]+dy; maxY[i]=maxY[i]+dy
        end
        for c = 1, GRID_CELLS do cell_count[c] = 0 end
        for i = 1, N do
            local gx0 = math.max(0, math.min(19, math.floor(minX[i] / 50)))
            local gx1 = math.max(0, math.min(19, math.floor(maxX[i] / 50)))
            local gy0 = math.max(0, math.min(19, math.floor(minY[i] / 50)))
            local gy1 = math.max(0, math.min(19, math.floor(maxY[i] / 50)))
            for gy = gy0, gy1 do
                for gx = gx0, gx1 do
                    local c_idx = gy * 20 + gx + 1
                    local cnt = cell_count[c_idx]
                    if cnt < MAX_PER_CELL then
                        cell_entries[c_idx * MAX_PER_CELL - MAX_PER_CELL + cnt + 1] = i
                        cell_count[c_idx] = cnt + 1
                    end
                end
            end
        end
        for c = 1, GRID_CELLS do
            local cnt = cell_count[c]
            local base = (c - 1) * MAX_PER_CELL
            for i = 1, cnt do
                local a = cell_entries[base + i]
                for j = i + 1, cnt do
                    local b = cell_entries[base + j]
                    if maxX[a] >= minX[b] and minX[a] <= maxX[b] and
                       maxY[a] >= minY[b] and minY[a] <= maxY[b] then
                        total_collisions = total_collisions + 1
                    end
                end
            end
        end
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, total_collisions))
end

-- 14. Skeletal Animation
local function bench_skeletal_animation()
    local BONES = 16
    local parents = {-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14}

    local function mat4_mul(a, b)
        local out = {}
        for i = 0, 3 do
            for j = 0, 3 do
                local v = 0
                for k = 0, 3 do v = v + a[i*4+k+1] * b[k*4+j+1] end
                out[i*4+j+1] = v
            end
        end
        return out
    end

    local function run_stage(char_count)
        local sum_trace = 0.0
        local local_mats = {}
        local world_mats = {}
        for b = 1, BONES do local_mats[b] = {}; world_mats[b] = {} end

        for c = 0, char_count - 1 do
            local t = c * 0.05
            for b = 1, BONES do
                local angle = math.sin(t + (b-1) * 0.2) * 0.3
                local cos_a = math.cos(angle)
                local sin_a = math.sin(angle)
                local m = {
                    cos_a, -sin_a, 0, (b-1)*0.5,
                    sin_a,  cos_a, 0, (b-1)*0.25,
                    0,      0,     1, 0.1,
                    0,      0,     0, 1
                }
                local_mats[b] = m
            end
            for b = 1, BONES do
                local p = parents[b]
                if p < 0 then
                    world_mats[b] = {table.unpack(local_mats[b])}
                else
                    world_mats[b] = mat4_mul(world_mats[p+1], local_mats[b])
                end
                local wm = world_mats[b]
                sum_trace = sum_trace + wm[1] + wm[6] + wm[11] + wm[16]
            end
        end
        return math.floor(sum_trace)
    end

    local t0 = get_time_ms()
    local r1 = run_stage(100)
    local r2 = run_stage(500)
    local r3 = run_stage(1000)
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, r1 + r2 + r3))
end

-- 15. Draw Call & CPU Render Prep
local function bench_draw_call_prep()
    local N = 20000
    local xs, ys, zs, sids, tids, mids = {}, {}, {}, {}, {}, {}
    for i = 1, N do
        local idx = i - 1
        xs[i]  = idx * 31 % 2000 - 1000
        ys[i]  = idx * 17 % 600 - 300
        zs[i]  = idx * 47 % 3000 + 10
        sids[i] = idx % 8
        tids[i] = idx % 16
        mids[i] = idx % 32
    end

    local t0 = get_time_ms()
    local visible = {}
    for i = 1, N do
        local z = zs[i]
        if z >= 10 and z <= 2500 then
            local ax = math.abs(xs[i])
            local ay = math.abs(ys[i])
            if ax <= z * 0.8 + 5 and ay <= z * 0.6 + 5 then
                visible[#visible+1] = {sid=sids[i], tid=tids[i], mid=mids[i], d=z}
            end
        end
    end
    table.sort(visible, function(a, b)
        if a.sid ~= b.sid then return a.sid < b.sid end
        if a.tid ~= b.tid then return a.tid < b.tid end
        if a.mid ~= b.mid then return a.mid < b.mid end
        return a.d < b.d
    end)

    local vis_count = #visible
    local batches, inst, batch_hash = 0, 0, 0
    for i = 1, vis_count do
        local v = visible[i]
        local is_new = (i == 1) or (v.sid ~= visible[i-1].sid or v.tid ~= visible[i-1].tid or v.mid ~= visible[i-1].mid)
        if is_new then
            if i > 1 then batch_hash = bit.band(batch_hash * 31 + inst, 0x7FFFFFFF) end
            batches = batches + 1; inst = 1
        else
            inst = inst + 1
        end
    end
    if vis_count > 0 then batch_hash = bit.band(batch_hash * 31 + inst, 0x7FFFFFFF) end

    local t1 = get_time_ms()
    local checksum = vis_count * 100003 + batches * 7919 + batch_hash
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, checksum))
end

-- 16. Scene Graph Update
local function bench_scene_graph()
    local N = 10000
    local parents = {-1}
    for i = 2, N do parents[i] = math.floor((i - 2) / 4) end
    local localX, localY, localZ = {0.0}, {0.0}, {0.0}
    for i = 2, N do
        localX[i] = ((i-1) % 7 - 3) * 1.5
        localY[i] = ((i-1) % 5 - 2) * 1.2
        localZ[i] = ((i-1) % 11 - 5) * 0.8
    end
    local worldX, worldY, worldZ = {}, {}, {}
    local dirty = {}
    for i = 1, N do worldX[i]=0; worldY[i]=0; worldZ[i]=0; dirty[i]=true end

    local t0 = get_time_ms()
    for frame = 0, 19 do
        for m = 0, 499 do
            local target = (frame * 179 + m * 37) % N + 1
            localX[target] = localX[target] + 0.1
            dirty[target] = true
        end
        for i = 1, N do
            local p = parents[i]
            if p >= 0 and dirty[p + 1] then dirty[i] = true end
            if dirty[i] then
                if p < 0 then
                    worldX[i]=localX[i]; worldY[i]=localY[i]; worldZ[i]=localZ[i]
                else
                    worldX[i]=worldX[p+1]+localX[i]; worldY[i]=worldY[p+1]+localY[i]; worldZ[i]=worldZ[p+1]+localZ[i]
                end
            end
        end
        for i = 1, N do dirty[i] = false end
    end
    local t1 = get_time_ms()
    local sum = 0
    for i = 1, N do sum = sum + worldX[i] + worldY[i] + worldZ[i] end
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, sum))
end

-- 17. Asset Loading & Memory Management
local function bench_asset_memory()
    local CACHE_SLOTS = 64
    local cache_aid  = {}; for i=1,CACHE_SLOTS do cache_aid[i]  = -1 end
    local cache_cs   = {}; for i=1,CACHE_SLOTS do cache_cs[i]   = 0  end
    local cache_last = {}; for i=1,CACHE_SLOTS do cache_last[i]  = -1 end

    local t0 = get_time_ms()
    local hits, evictions = 0, 0
    local hash_acc = 14695981039346656037.0
    local PRIME64  = 1099511628211.0
    local MASK30   = 0x7FFFFFFF

    for req = 0, 1999 do
        local aid = req % 10 < 7 and (req % 30) or (req * 37 % 500)
        local found_idx = -1
        for c = 1, CACHE_SLOTS do
            if cache_aid[c] == aid then found_idx = c; break end
        end
        if found_idx >= 0 then
            hits = hits + 1
            cache_last[found_idx] = req
            hash_acc = (hash_acc + cache_cs[found_idx]) * PRIME64
        else
            local asset_size = 2048 + (aid % 32) * 512
            local data_cs = 0
            for b = 0, asset_size - 1 do
                local bv = (aid * 13 + b * 7) % 256
                data_cs = (data_cs * 33 + bv) % 4294967296
            end
            local victim = 1
            local oldest = req + 1
            for c = 1, CACHE_SLOTS do
                if cache_aid[c] == -1 then victim = c; break end
                if cache_last[c] < oldest then oldest = cache_last[c]; victim = c end
            end
            if cache_aid[victim] ~= -1 then evictions = evictions + 1 end
            cache_aid[victim] = aid; cache_cs[victim] = data_cs; cache_last[victim] = req
            hash_acc = (hash_acc + data_cs) * PRIME64
        end
    end
    local t1 = get_time_ms()
    local cs_base = bit.band(math.floor(hash_acc) % 2147483648, MASK30)
    local checksum = cs_base + hits * 1009 + evictions * 31
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, checksum))
end

-- 18. Real Game Scene Loop
local function bench_game_frametime()
    local FRAMES = 100
    local ENTITIES = 1000
    local px, py, pz = {}, {}, {}
    local vx, vy, vz = {}, {}, {}
    for i = 1, ENTITIES do
        local idx = i - 1
        px[i] = idx % 200 - 100
        py[i] = (idx * 3) % 200 - 100
        pz[i] = (idx * 7) % 500 + 10
        vx[i] = (idx % 7) * 0.5 - 1.5
        vy[i] = (idx % 5) * 0.5 - 1.0
        vz[i] = (idx % 11) * 0.5 - 2.5
    end

    local t0 = get_time_ms()
    local frame_hash = 0
    for _ = 1, FRAMES do
        local dt = 0.016
        for i = 1, ENTITIES do
            px[i]=px[i]+vx[i]*dt; py[i]=py[i]+vy[i]*dt; pz[i]=pz[i]+vz[i]*dt
            if px[i] < -100 or px[i] > 100 then vx[i] = -vx[i] end
            if py[i] < -100 or py[i] > 100 then vy[i] = -vy[i] end
            if pz[i] < 10   or pz[i] > 510  then vz[i] = -vz[i] end
        end
        local collisions = 0
        for i = 1, 200 do
            for j = i + 1, 200 do
                local dx=px[i]-px[j]; local dy=py[i]-py[j]; local dz=pz[i]-pz[j]
                if dx*dx+dy*dy+dz*dz < 4 then collisions = collisions + 1 end
            end
        end
        local visible = 0
        for i = 1, ENTITIES do
            if pz[i] > 10 and pz[i] < 450 and math.abs(px[i]) < pz[i] * 0.8 then
                visible = visible + 1
            end
        end
        frame_hash = bit.band(frame_hash * 33 + collisions * 17 + visible, 0x7FFFFFFF)
    end
    local t1 = get_time_ms()
    io.write(string.format("TIME_MS: %.3f\nCHECKSUM: %.0f\n", t1 - t0, frame_hash))
end


-- ===== DISPATCH (must be at end, after all local function definitions) =====
if cat == "01_cpu_primes" or cat == "1" then bench_cpu_primes()
elseif cat == "02_math_mandelbrot" or cat == "2" then bench_math_mandelbrot()
elseif cat == "03_opcode_vm" or cat == "3" then bench_opcode_vm()
elseif cat == "04_tight_loop" or cat == "4" then bench_tight_loop()
elseif cat == "05_memory_alloc" or cat == "5" then bench_memory_alloc()
elseif cat == "06_ram_footprint" or cat == "6" then bench_ram_footprint()
elseif cat == "07_file_io" or cat == "7" then bench_file_io()
elseif cat == "08_simd_vector" or cat == "8" then bench_simd_vector()
elseif cat == "09_astar_pathfinding" or cat == "9" then bench_astar_pathfinding()
elseif cat == "10_entity_physics" or cat == "10" then bench_entity_physics()
elseif cat == "11_multithreading" or cat == "11" then bench_multithreading()
elseif cat == "12_ecs_performance" or cat == "12" then bench_ecs_performance()
elseif cat == "13_collision_detection" or cat == "13" then bench_collision_detection()
elseif cat == "14_skeletal_animation" or cat == "14" then bench_skeletal_animation()
elseif cat == "15_draw_call_prep" or cat == "15" then bench_draw_call_prep()
elseif cat == "16_scene_graph" or cat == "16" then bench_scene_graph()
elseif cat == "17_asset_memory" or cat == "17" then bench_asset_memory()
elseif cat == "18_game_frametime" or cat == "18" then bench_game_frametime()
else
    io.stderr:write("Bilinmeyen kategori: " .. tostring(cat) .. "\n")
    os.exit(1)
end
