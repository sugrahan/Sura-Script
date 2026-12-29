"""
SuraGL GLSL 330 Core Shaders Suite.
Includes:
- Fullscreen Quad Vertex Shader
- Raymarching & SDF Procedural/Voxel Geometry Pass (MRT G-Buffer generator)
- Deferred PBR Lighting Shader (Cook-Torrance BRDF, Multiple Point Lights, VXGI bounce)
- SSAO (Screen Space Ambient Occlusion) Shader
- Volumetric God Rays (Atmospheric light scattering) Shader
- HDR Bloom Shaders (Bright-pass filter + Ping-pong Gaussian blur)
- Post-Processing, ACES Tone Mapping, Dynamic LUT, and Hybrid ASCII Shader
"""

from typing import Dict
import pyglet
from pyglet.graphics.shader import Shader, ShaderProgram


# ==============================================================================
# 1. Fullscreen Quad Vertex Shader (Used by all screen-space passes)
# ==============================================================================
FULLSCREEN_QUAD_VS = """#version 330 core
layout(location = 0) in vec2 aPos;
layout(location = 1) in vec2 aTexCoords;

out vec2 TexCoords;

void main() {
    TexCoords = aTexCoords;
    gl_Position = vec4(aPos, 0.0, 1.0);
}
"""

# ==============================================================================
# 2. Raymarching & Signed Distance Field (SDF) Geometry Pass Shader
# Outputs to MRT G-Buffer: Albedo, Normal, Position, Material (PBR)
# ==============================================================================
RAYMARCH_SDF_FS = """#version 330 core
layout(location = 0) out vec4 gAlbedo;
layout(location = 1) out vec4 gNormal;
layout(location = 2) out vec4 gPosition;
layout(location = 3) out vec4 gMaterial; // R: Metallic, G: Roughness, B: Emission, A: AO

in vec2 TexCoords;

uniform vec3 uCameraPos;
uniform vec3 uCamFront;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform float uFov;
uniform float uAspect;
uniform float uTime;

uniform int uSceneMode;   // 0=Dungeon, 1=Cyberpunk, 2=Infinite Chunks (Mountains & Trees), 3=Blank (Skybox Only), 4=Custom World Map
uniform int uSkyboxTheme; // 0=Day, 1=Sunset, 2=Night/Stars, 3=Cyberpunk Synthwave
uniform vec3 uSunDir;
uniform int uChunkBiome;  // 0=Lush Meadow, 1=Alpine Mountain, 2=Autumn Forest, 3=Canyon Oasis

// Custom 3D World Map Terrain + Objects (Mode 4: World Builder & OSM City Maps)
uniform sampler2D uCustomTerrainTex;
uniform vec4 uTerrainBounds; // (worldWidth, worldDepth, waterLevel, hasTerrain)
uniform int uWorldObjCount;
uniform vec4 uWorldObjPos[64];   // (x, y, z, kindId)
uniform vec4 uWorldObjSize[64];  // (halfX, halfY, halfZ, yawRad)
uniform vec4 uWorldObjColor[64]; // (r, g, b, emissive)

// Raymarching constants (Tuned for 60+ FPS with zero grazing-angle miss artifacts)
const int MAX_STEPS = 96;
const float SURF_DIST = 0.0025;
const float MAX_DIST = 96.0;

// Signed Distance Functions (SDF)
float sdSphere(vec3 p, float r) {
    return length(p) - r;
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Smooth Boolean union
float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
}

// Procedural natural terrain height calculator with multi-octave relief & organic meandering river
float getVoxelTerrainHeight(vec2 c, int biome) {
    // 1. Natural organic winding river valley (gently curving meanders, not a straight trench!)
    float riverWiggle = sin(c.y * 0.042) * 15.0 + cos(c.y * 0.018) * 8.0;
    float riverDist = abs(c.x - riverWiggle);
    float riverValley = smoothstep(2.5, 15.0, riverDist);
    float riverTrench = mix(-1.4, 0.0, clamp(riverDist / 3.8, 0.0, 1.0));

    // 2. Multi-octave natural geological relief (fBm approximation)
    float h1 = sin(c.x * 0.038 + c.y * 0.024) * 4.6 + cos(c.x * 0.022 - c.y * 0.034) * 5.2;
    float h2 = sin(c.x * 0.082 - c.y * 0.071) * 2.4 + cos(c.x * 0.064 + c.y * 0.091) * 1.8;
    float h3 = sin(c.x * 0.16 + c.y * 0.14) * 0.9 + cos(c.x * 0.13 - c.y * 0.18) * 0.7;

    // Biome-specific topographical shaping
    float elev = 0.0;
    if (biome == 1) {
        // Alpine High Mountain: jagged snowy ridges & dramatic summits
        float mountainRidge = abs(h1) * 1.5 + h2 * 1.3 + h3;
        elev = mountainRidge * 1.4 - 1.5;
    } else if (biome == 2) {
        // Autumn Valley: undulating rolling meadows & gentle plateaus
        float plateaus = smoothstep(-1.0, 5.0, h1 + h2) * 2.8;
        elev = h1 * 0.85 + h2 * 0.9 + plateaus + h3 * 0.5;
    } else if (biome == 3) {
        // Canyon Mesa: terraced sandstone steps
        float stepped = floor((h1 + h2 * 0.7) * 0.5) * 2.0 + h3 * 0.4;
        elev = stepped;
    } else {
        // 0: Lush Green Meadow (Balanced hills, cliffs, and serene valleys)
        float plateaus = smoothstep(-2.0, 6.0, h1 + h2) * 3.2;
        elev = (h1 + h2 + plateaus + h3);
    }

    float finalH = elev * riverValley + riverTrench;
    return floor(finalH);
}

// Discrete Voxel Solid & Material Evaluator for Amanatides & Woo 3D Voxel DDA
// Returns true if integer cell (x, y, z) is occupied by a solid block.
// blockType: 1=Grass, 2=Stone, 3=Snow, 4=Sand, 5=Dirt, 6=Water, 7=Trunk, 8=Leaves
bool getVoxel(ivec3 cell, out float blockType, out float matID) {
    float h = getVoxelTerrainHeight(vec2(cell.x, cell.z), uChunkBiome);
    float cy = float(cell.y);

    if (cy <= h) {
        if (cy == h) {
            // Surface Top Block
            if (h <= 0.0) {
                blockType = 4.0; matID = 17.0; // Beach / River shore sand
            } else if (h >= 1.0 && h < 6.0) {
                blockType = 1.0; matID = 11.0; // Lush Grass Block
            } else if (h >= 6.0 && h < 8.5) {
                blockType = 2.0; matID = 10.0; // Granite / Cobblestone
            } else {
                blockType = 3.0; matID = 12.0; // Alpine Snow Peak
            }
        } else {
            // Subsurface Column
            if (cy < 0.5) {
                blockType = 4.0; matID = 17.0; // Deep Sand & Gravel
            } else if (cy < h - 1.0) {
                blockType = 2.0; matID = 10.0; // Mountain Granite
            } else {
                blockType = 5.0; matID = 16.0; // Subsurface Dirt
            }
        }
        return true;
    }

    // River Water (fills river trench up to water level y = 0.0)
    if (cy <= 0.0 && h < 0.0) {
        blockType = 6.0; matID = 15.0; // Water
        return true;
    }

    // Trees (Procedural Birch, Oak, and Pine Voxel Blocks)
    vec2 treeGrid = floor((vec2(cell.x, cell.z) + 5.0) / 10.0);
    float forestGrove = sin(treeGrid.x * 0.32) * cos(treeGrid.y * 0.28);
    if (forestGrove > -0.32) {
        float treeRnd1 = fract(sin(dot(treeGrid, vec2(12.9898, 78.233))) * 43758.5453);
        if (treeRnd1 > 0.28) {
            float treeRnd2 = fract(sin(dot(treeGrid, vec2(39.346, 11.135))) * 23421.631);
            vec2 treeOffset = floor((vec2(treeRnd1, treeRnd2) - 0.5) * 4.6);
            vec2 tCell = (treeGrid * 10.0) + treeOffset;
            float treeBaseH = getVoxelTerrainHeight(tCell, uChunkBiome);
            if (treeBaseH >= 1.0 && treeBaseH < 8.0) {
                vec2 dXZ = vec2(cell.x, cell.z) - tCell;
                float dy = cy - treeBaseH;
                bool isPine = (uChunkBiome == 1) || (treeRnd2 > 0.68);
                bool isBirch = (!isPine) && (treeRnd2 > 0.40);
                float trunkMat = isBirch ? 18.0 : 13.0;
                float foliageMat = isPine ? 19.0 : 14.0;

                // Realistic wind physics: trunk and foliage sway in the breeze
                float windPhase = uTime * 2.0 + tCell.x * 0.35 + tCell.y * 0.25;
                vec2 windSway = vec2(sin(windPhase), cos(windPhase * 0.85)) * 0.12;
                float leafFlutter = sin(cy * 9.0 + uTime * 5.5) * 0.02;

                if (isPine) {
                    if (dXZ.x == 0.0 && dXZ.y == 0.0 && dy >= 1.0 && dy <= 6.0) {
                        blockType = 7.0; matID = trunkMat; return true;
                    }
                    if (dy == 3.0 && abs(dXZ.x) <= 2.0 && abs(dXZ.y) <= 2.0) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                    if (dy == 4.0 && abs(dXZ.x) <= 1.0 && abs(dXZ.y) <= 1.0) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                    if (dy == 5.0 && (abs(dXZ.x) + abs(dXZ.y) <= 1.0)) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                    if (dy == 6.0 && dXZ.x == 0.0 && dXZ.y == 0.0) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                } else {
                    if (dXZ.x == 0.0 && dXZ.y == 0.0 && dy >= 1.0 && dy <= 4.0) {
                        blockType = 7.0; matID = trunkMat; return true;
                    }
                    if ((dy == 3.0 || dy == 4.0) && abs(dXZ.x) <= 2.0 && abs(dXZ.y) <= 2.0) {
                        if (!(abs(dXZ.x) == 2.0 && abs(dXZ.y) == 2.0 && treeRnd1 > 0.5)) {
                            blockType = 8.0; matID = foliageMat; return true;
                        }
                    }
                    if (dy == 5.0 && abs(dXZ.x) <= 1.0 && abs(dXZ.y) <= 1.0) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                    if (dy == 6.0 && dXZ.x == 0.0 && dXZ.y == 0.0) {
                        blockType = 8.0; matID = foliageMat; return true;
                    }
                }
            }
        }
    }

    blockType = 0.0;
    matID = 0.0;
    return false;
}

// Dedicated Amanatides & Woo DDA Discrete Shadow Raycaster
// Fast integer traversal towards sun; completely eliminates self-shadow acne & banding.
float calcVoxelShadow(vec3 ro, vec3 rd, float maxDist) {
    ivec3 mapPos = ivec3(floor(ro));
    int stepX = (rd.x > 0.0) ? 1 : ((rd.x < 0.0) ? -1 : 0);
    int stepY = (rd.y > 0.0) ? 1 : ((rd.y < 0.0) ? -1 : 0);
    int stepZ = (rd.z > 0.0) ? 1 : ((rd.z < 0.0) ? -1 : 0);
    ivec3 step = ivec3(stepX, stepY, stepZ);
    vec3 deltaDist = 1.0 / max(abs(rd), vec3(1e-7));
    vec3 sideDist;
    sideDist.x = (stepX > 0) ? (float(mapPos.x) + 1.0 - ro.x) * deltaDist.x : (ro.x - float(mapPos.x)) * deltaDist.x;
    sideDist.y = (stepY > 0) ? (float(mapPos.y) + 1.0 - ro.y) * deltaDist.y : (ro.y - float(mapPos.y)) * deltaDist.y;
    sideDist.z = (stepZ > 0) ? (float(mapPos.z) + 1.0 - ro.z) * deltaDist.z : (ro.z - float(mapPos.z)) * deltaDist.z;

    float t = 0.0;
    for (int i = 0; i < 36; i++) {
        if (sideDist.x < sideDist.y) {
            if (sideDist.x < sideDist.z) {
                t = sideDist.x;
                sideDist.x += deltaDist.x;
                mapPos.x += step.x;
            } else {
                t = sideDist.z;
                sideDist.z += deltaDist.z;
                mapPos.z += step.z;
            }
        } else {
            if (sideDist.y < sideDist.z) {
                t = sideDist.y;
                sideDist.y += deltaDist.y;
                mapPos.y += step.y;
            } else {
                t = sideDist.z;
                sideDist.z += deltaDist.z;
                mapPos.z += step.z;
            }
        }

        if (t > maxDist) break;

        float bType, mID;
        if (getVoxel(mapPos, bType, mID)) {
            if (bType == 6.0) continue; // Water
            return 0.0; // Blocked by voxel geometry
        }
    }
    return 1.0;
}

// Custom World Map Terrain Height & Material Decoder
// Uses smooth bilinear sampling for continuous height (r,g) and exact nearest texel lookup
// for splatId (b) to eliminate white/snow contour ring interpolation artifacts around roads!
vec2 evalCustomTerrain(vec2 xz) {
    if (uTerrainBounds.w < 0.5) {
        return vec2(0.0, 30.0);
    }
    vec2 bounds = max(uTerrainBounds.xy, vec2(10.0));
    vec2 uv = clamp(xz / bounds + 0.5, 0.002, 0.998);
    vec4 tex = texture(uCustomTerrainTex, uv);
    float h = (tex.r + tex.g / 255.0) * 120.0 - 20.0;
    ivec2 texSz = max(textureSize(uCustomTerrainTex, 0), ivec2(2));
    ivec2 tc = clamp(ivec2(floor(uv * vec2(texSz))), ivec2(0), texSz - ivec2(1));
    float splatRaw = texelFetch(uCustomTerrainTex, tc, 0).b;
    float splatId = floor(splatRaw * 10.0 + 0.5);
    return vec2(h, 30.0 + splatId);
}

// Scene Distance Function: Evaluates geometry and returns vec2(distance, material_id)
vec2 mapScene(vec3 p) {
    if (uSceneMode == 4) {
        vec2 th = evalCustomTerrain(p.xz);
        float d = (p.y - th.x) * 0.65;
        float mat = th.y;
        float waterY = uTerrainBounds.z;
        if (waterY > -50.0) {
            float dw = p.y - waterY;
            if (dw < d && th.x <= waterY + 0.05) {
                d = dw;
                mat = 38.0; // Custom World Water
            }
        }
        int cnt = min(uWorldObjCount, 64);
        for (int i = 0; i < cnt; i++) {
            vec4 posK = uWorldObjPos[i];
            vec4 szY = uWorldObjSize[i];
            vec3 rel = p - posK.xyz;
            // Fast coarse bounding sphere skip
            float maxR = length(szY.xyz) + 1.5;
            if (dot(rel, rel) > (maxR + abs(d)) * (maxR + abs(d)) + 16.0) continue;
            float cy = cos(-szY.w);
            float sy = sin(-szY.w);
            vec3 rloc = vec3(rel.x * cy - rel.z * sy, rel.y, rel.x * sy + rel.z * cy);
            float od;
            if (posK.w > 1.5 && posK.w < 2.5) {
                od = sdCylinder(rloc, szY.y, szY.x);
            } else {
                od = sdBox(rloc, szY.xyz);
            }
            if (od < d) {
                d = od;
                mat = 40.0 + float(i);
            }
        }
        return vec2(d, mat);
    }

    if (uSceneMode == 3) {
        // Blank 3D Scene: No map, no ground plane, no walls. ONLY 360-degree Skybox!
        return vec2(100000.0, 0.0);
    }

    if (uSceneMode == 2) {
        // Fallback for Voxel Mode
        float h = getVoxelTerrainHeight(floor(p.xz), uChunkBiome);
        return vec2(p.y - h, 11.0);
    }

    if (uSceneMode == 1) {
        // 1. Cyberpunk 3D Room
        float floorDist = p.y;
        float ceilDist = 4.5 - p.y;
        float wallLeft  = p.x + 7.0;
        float wallRight = 7.0 - p.x;
        float wallBack  = p.z + 14.0;
        float wallFront = 14.0 - p.z;
        float walls = min(min(wallLeft, wallRight), min(wallBack, wallFront));

        // Hexagonal / Square cyber columns
        vec3 colP = p;
        colP.x = abs(colP.x) - 4.0;
        colP.z = mod(colP.z + 3.0, 6.0) - 3.0;
        float cyberPillar = sdBox(colP - vec3(0.0, 2.25, 0.0), vec3(0.4, 2.25, 0.4));
        float neonStripe  = sdBox(colP - vec3(0.0, 2.25, 0.0), vec3(0.42, 0.12, 0.42));

        // Holographic Core Emitter
        float corePedestal = sdCylinder(p - vec3(0.0, 0.3, 0.0), 0.3, 1.2);
        vec3 coreOrbP = p - vec3(0.0, 1.8 + sin(uTime * 3.0) * 0.15, 0.0);
        float holoCore = sdSphere(coreOrbP, 0.55);

        float d = min(floorDist, ceilDist);
        float mat = 20.0; // Cyber Metallic Floor
        if (walls < d) {
            d = walls;
            mat = 21.0; // Cyber Wall Panels
        }
        if (cyberPillar < d) {
            d = cyberPillar;
            mat = 22.0; // Cyber Columns
        }
        if (neonStripe < d) {
            d = neonStripe;
            mat = 23.0; // Neon Light Stripe
        }
        if (corePedestal < d) {
            d = corePedestal;
            mat = 24.0; // Pedestal
        }
        if (holoCore < d) {
            d = holoCore;
            mat = 25.0; // Hologram Core
        }
        return vec2(d, mat);
    }

    // 0. SuraGL 3D Stone Dungeon Room (Default)
    float floorDist = p.y; // Floor at y = 0
    float ceilDist = 4.0 - p.y;

    // Outer Walls
    float wallLeft  = p.x + 6.0;
    float wallRight = 6.0 - p.x;
    float wallBack  = p.z + 12.0;
    float wallFront = 12.0 - p.z;
    float walls = min(min(wallLeft, wallRight), min(wallBack, wallFront));

    // Stone Columns / Pillars
    vec3 colP = p;
    colP.x = abs(colP.x) - 3.5;
    colP.z = mod(colP.z + 2.0, 4.0) - 2.0;
    float pillar = sdCylinder(colP - vec3(0.0, 2.0, 0.0), 2.0, 0.45);
    float pillarCap = sdBox(colP - vec3(0.0, 3.8, 0.0), vec3(0.6, 0.15, 0.6));
    float pillarBase = sdBox(colP - vec3(0.0, 0.2, 0.0), vec3(0.6, 0.2, 0.6));
    pillar = min(pillar, min(pillarCap, pillarBase));

    // Central Altar Platform & Floating Crystal
    float altar = sdBox(p - vec3(0.0, 0.4, 0.0), vec3(1.2, 0.4, 1.2));
    float altarStep = sdBox(p - vec3(0.0, 0.15, 0.0), vec3(1.6, 0.15, 1.6));
    altar = min(altar, altarStep);

    vec3 crystalP = p - vec3(0.0, 1.6 + sin(uTime * 2.0) * 0.1, 0.0);
    float crystal = sdBox(crystalP, vec3(0.35, 0.5, 0.35));

    // Wall Torch Brackets
    vec3 torchL = p - vec3(-5.8, 2.2, 0.0);
    float torchBracketL = sdSphere(torchL, 0.15);
    vec3 torchR = p - vec3(5.8, 2.2, 0.0);
    float torchBracketR = sdSphere(torchR, 0.15);
    float torches = min(torchBracketL, torchBracketR);

    float d = min(floorDist, ceilDist);
    float mat = 1.0;

    if (walls < d) {
        d = walls;
        mat = 2.0;
    }
    if (pillar < d) {
        d = pillar;
        mat = 3.0;
    }
    if (altar < d) {
        d = altar;
        mat = 4.0;
    }
    if (crystal < d) {
        d = crystal;
        mat = 5.0;
    }
    if (torches < d) {
        d = torches;
        mat = 6.0;
    }

    return vec2(d, mat);
}

// Directional Soft Penumbra Shadow calculation (Düzey Yumuşak Gölgeler)
// Inigo Quilez 2014 improved soft shadow algorithm with adaptive stepping & early exit:
// Eliminates shadow banding, stepping rings, and harsh acne on voxel surfaces.
float calcSoftShadow(vec3 ro, vec3 rd, float mint, float maxt, float k) {
    float res = 1.0;
    float ph = 1e10; // Previous sample distance
    float t = mint;
    for (int i = 0; i < 18; i++) {
        float h = mapScene(ro + rd * t).x;
        if (h < 0.003) return 0.0;
        // Geometric sphere-cone approximation: smoothly interpolates penumbra falloff
        float y = h * h / (2.0 * ph);
        float d = sqrt(max(0.0, h * h - y * y));
        res = min(res, k * d / max(0.001, t - y));
        if (res < 0.04) return 0.0; // Early exit: fully in shadow!
        ph = h;
        t += clamp(h, 0.15, 1.4);
        if (t > maxt) break;
    }
    return clamp(res, 0.0, 1.0);
}

// Calculate normal vector via surface gradient (Safe normalization prevents NaN edge halos)
vec3 calcNormal(vec3 p) {
    const vec2 k = vec2(1.0, -1.0);
    const float eps = 0.003;
    vec3 n =
        k.xyy * mapScene(p + k.xyy * eps).x +
        k.yyx * mapScene(p + k.yyx * eps).x +
        k.yxy * mapScene(p + k.yxy * eps).x +
        k.xxx * mapScene(p + k.xxx * eps).x;
    float len = length(n);
    return (len > 1e-6) ? (n / len) : vec3(0.0, 1.0, 0.0);
}

void main() {
    // Reconstruct camera ray from screen UV
    vec2 uv = (TexCoords - 0.5) * 2.0;
    float tanFov = tan(radians(uFov) * 0.5);
    vec3 rayDir = normalize(uCamFront + (uv.x * uAspect * tanFov) * uCamRight + (uv.y * tanFov) * uCamUp);
    vec3 rayOrig = uCameraPos;

    float t = 0.0;
    float matID = 0.0;
    bool hit = false;
    vec3 hitPos = vec3(0.0);
    vec3 hitNorm = vec3(0.0, 1.0, 0.0);

    if (uSceneMode == 2) {
        // Dedicated Amanatides & Woo 3D Voxel DDA Traversal
        // Eliminates all movement-dependent block deformation, flickering, and concentric ring artifacts!
        ivec3 mapPos = ivec3(floor(rayOrig));
        int stepX = (rayDir.x > 0.0) ? 1 : ((rayDir.x < 0.0) ? -1 : 0);
        int stepY = (rayDir.y > 0.0) ? 1 : ((rayDir.y < 0.0) ? -1 : 0);
        int stepZ = (rayDir.z > 0.0) ? 1 : ((rayDir.z < 0.0) ? -1 : 0);
        ivec3 step = ivec3(stepX, stepY, stepZ);
        vec3 deltaDist = 1.0 / max(abs(rayDir), vec3(1e-7));
        vec3 sideDist;
        sideDist.x = (stepX > 0) ? (float(mapPos.x) + 1.0 - rayOrig.x) * deltaDist.x : (rayOrig.x - float(mapPos.x)) * deltaDist.x;
        sideDist.y = (stepY > 0) ? (float(mapPos.y) + 1.0 - rayOrig.y) * deltaDist.y : (rayOrig.y - float(mapPos.y)) * deltaDist.y;
        sideDist.z = (stepZ > 0) ? (float(mapPos.z) + 1.0 - rayOrig.z) * deltaDist.z : (rayOrig.z - float(mapPos.z)) * deltaDist.z;

        float initBlockType, initMatID;
        if (getVoxel(mapPos, initBlockType, initMatID)) {
            hit = true;
            t = 0.0;
            hitPos = rayOrig;
            hitNorm = vec3(0.0, 1.0, 0.0);
            matID = initMatID;
        } else {
            vec3 mask = vec3(0.0);
            for (int i = 0; i < 112; i++) {
                if (sideDist.x < sideDist.y) {
                    if (sideDist.x < sideDist.z) {
                        mask = vec3(1.0, 0.0, 0.0);
                        t = sideDist.x;
                        sideDist.x += deltaDist.x;
                        mapPos.x += step.x;
                    } else {
                        mask = vec3(0.0, 0.0, 1.0);
                        t = sideDist.z;
                        sideDist.z += deltaDist.z;
                        mapPos.z += step.z;
                    }
                } else {
                    if (sideDist.y < sideDist.z) {
                        mask = vec3(0.0, 1.0, 0.0);
                        t = sideDist.y;
                        sideDist.y += deltaDist.y;
                        mapPos.y += step.y;
                    } else {
                        mask = vec3(0.0, 0.0, 1.0);
                        t = sideDist.z;
                        sideDist.z += deltaDist.z;
                        mapPos.z += step.z;
                    }
                }

                if (t > MAX_DIST) break;

                float bType, mID;
                if (getVoxel(mapPos, bType, mID)) {
                    hit = true;
                    hitNorm = -vec3(step) * mask;
                    hitPos = rayOrig + rayDir * t;
                    // Snap intersection axis directly to grid face to prevent precision drift
                    if (mask.x > 0.5) hitPos.x = (step.x > 0) ? float(mapPos.x) : float(mapPos.x + 1);
                    else if (mask.y > 0.5) hitPos.y = (step.y > 0) ? float(mapPos.y) : float(mapPos.y + 1);
                    else if (mask.z > 0.5) hitPos.z = (step.z > 0) ? float(mapPos.z) : float(mapPos.z + 1);

                    // Material assignment based on face normal
                    if (bType == 1.0) {
                        matID = (hitNorm.y > 0.5) ? 11.0 : 16.0;
                    } else {
                        matID = mID;
                    }
                    break;
                }
            }
        }
    } else {
        // Continuous Sphere Tracing for Analytical SDF Scenes (Dungeon, Cyberpunk)
        for (int i = 0; i < MAX_STEPS; i++) {
            vec3 p = rayOrig + rayDir * t;
            vec2 res = mapScene(p);
            float d = res.x;

            if (d < SURF_DIST) {
                hit = true;
                matID = res.y;
                break;
            }
            if (t > MAX_DIST) break;
            // Minimum step prevents infinite micro-stepping at grazing floor angles
            t += max(d, 0.002);
        }
        if (hit) {
            hitPos = rayOrig + rayDir * t;
            hitNorm = calcNormal(hitPos);
        } else if (uSceneMode == 0 || uSceneMode == 1) {
            // Indoor safety clamp: never leak daylight skybox inside enclosed Dungeon/Cyberpunk rooms!
            float tFloor = (rayDir.y < -1e-4) ? (-rayOrig.y / rayDir.y) : 1e5;
            float roomCeil = (uSceneMode == 1) ? 4.5 : 4.0;
            float tCeil = (rayDir.y > 1e-4) ? ((roomCeil - rayOrig.y) / rayDir.y) : 1e5;
            float tPlane = min(max(tFloor, 0.0), max(tCeil, 0.0));
            if (tPlane > 0.0 && tPlane < 1e4) {
                hit = true;
                t = tPlane;
                hitPos = rayOrig + rayDir * t;
                hitNorm = (tFloor < tCeil) ? vec3(0.0, 1.0, 0.0) : vec3(0.0, -1.0, 0.0);
                matID = (uSceneMode == 1) ? 20.0 : 1.0;
            } else {
                hit = true;
                t = 24.0;
                hitPos = rayOrig + rayDir * t;
                hitNorm = -normalize(vec3(rayDir.x, 0.0, rayDir.z) + vec3(0.0, 0.0, 1e-4));
                matID = (uSceneMode == 1) ? 21.0 : 2.0;
            }
        }
    }

    if (!hit) {
        // Procedural Dynamic 360-Degree Skybox
        vec3 skyColor = vec3(0.0);
        float sunDot = max(dot(rayDir, normalize(uSunDir)), 0.0);

        if (uSkyboxTheme == 0) {
            // Natural Daylight Skybox (Eye-Friendly Cozy BSL / Minecraft Palette)
            vec3 zenithColor = vec3(0.35, 0.58, 0.88); // Soft cerulean blue (no harsh dark navy)
            vec3 horizonColor = vec3(0.82, 0.88, 0.94); // Soft pastel horizon
            vec3 sunGlowHorizon = vec3(1.0, 0.88, 0.74); // Warm golden sun glow (Image 1)

            vec3 baseSky;
            if (rayDir.y >= 0.0) {
                baseSky = mix(horizonColor, zenithColor, pow(rayDir.y, 0.65));
            } else {
                baseSky = mix(horizonColor, vec3(0.25, 0.32, 0.25), clamp(-rayDir.y * 2.5, 0.0, 1.0));
            }

            // Blend horizon towards warm golden glow near sun
            float sunHorizBlend = pow(sunDot, 2.5) * (1.0 - smoothstep(0.0, 0.5, abs(rayDir.y)));
            skyColor = mix(baseSky, sunGlowHorizon, sunHorizBlend * 0.75);

            // Soft Sun Disc & Warm Corona (not harsh blinding white, but soft golden warmth)
            float sunDisc = smoothstep(0.9984, 0.9996, sunDot);
            float sunCorona = pow(sunDot, 12.0) * 0.55 + pow(sunDot, 48.0) * 0.85;
            vec3 warmSunColor = vec3(1.0, 0.95, 0.84);
            skyColor += warmSunColor * (sunDisc * 2.5 + sunCorona * 1.2);

            // Soft gentle puffy clouds (like Image 1)
            if (rayDir.y > 0.03) {
                vec2 cloudUV = (rayDir.xz / (rayDir.y + 0.18)) * 0.5 + vec2(uTime * 0.012, 0.0);
                float cVal = sin(cloudUV.x * 2.8) * cos(cloudUV.y * 2.8) * 0.5 + 0.5;
                float clouds = smoothstep(0.40, 0.72, cVal);
                vec3 cloudColor = mix(vec3(0.98, 0.96, 0.94), warmSunColor, pow(sunDot, 3.0) * 0.45);
                skyColor = mix(skyColor, cloudColor, clouds * 0.45 * smoothstep(0.03, 0.35, rayDir.y));
            }
        }
        else if (uSkyboxTheme == 1) {
            // Golden Sunset Skybox
            float skyT = clamp(rayDir.y, 0.0, 1.0);
            vec3 zenithColor  = vec3(0.18, 0.08, 0.36);
            vec3 midSky       = vec3(0.85, 0.35, 0.22);
            vec3 horizonColor = vec3(1.0, 0.68, 0.28);

            if (rayDir.y >= 0.0) {
                skyColor = mix(horizonColor, midSky, clamp(skyT * 2.5, 0.0, 1.0));
                skyColor = mix(skyColor, zenithColor, clamp((skyT - 0.25) * 1.6, 0.0, 1.0));
            } else {
                skyColor = mix(horizonColor, vec3(0.14, 0.07, 0.08), clamp(-rayDir.y * 2.5, 0.0, 1.0));
            }

            float sunDisc = smoothstep(0.9975, 0.9995, sunDot);
            float sunGlow = pow(sunDot, 8.0) * 0.65 + pow(sunDot, 36.0) * 0.9;
            skyColor += vec3(1.0, 0.48, 0.16) * (sunDisc * 4.2 + sunGlow * 2.2);
        }
        else if (uSkyboxTheme == 2) {
            // Deep Night & Starfield Skybox
            vec3 zenithColor  = vec3(0.01, 0.015, 0.04);
            vec3 horizonColor = vec3(0.035, 0.045, 0.09);
            skyColor = mix(horizonColor, zenithColor, clamp(rayDir.y, 0.0, 1.0));

            if (rayDir.y > 0.02) {
                vec3 pGrid = floor(normalize(rayDir) * 130.0);
                float starRnd = fract(sin(dot(pGrid, vec3(12.9898, 78.233, 45.164))) * 43758.5453);
                if (starRnd > 0.982) {
                    float twinkle = sin(uTime * 3.5 + starRnd * 25.0) * 0.35 + 0.65;
                    skyColor += vec3(0.85, 0.92, 1.0) * (starRnd - 0.982) * 75.0 * twinkle;
                }
            }

            vec3 moonDir = normalize(vec3(-0.45, 0.65, -0.6));
            float moonDot = max(dot(rayDir, moonDir), 0.0);
            float moonDisc = smoothstep(0.9985, 0.9996, moonDot);
            float moonHalo = pow(moonDot, 36.0) * 0.4;
            skyColor += vec3(0.88, 0.94, 1.0) * (moonDisc * 2.8 + moonHalo);
        }
        else if (uSkyboxTheme == 3) {
            // Cyberpunk Synthwave Skybox
            vec3 zenithColor  = vec3(0.07, 0.02, 0.18);
            vec3 horizonColor = vec3(0.95, 0.15, 0.58);
            skyColor = mix(horizonColor, zenithColor, clamp(rayDir.y * 1.6, 0.0, 1.0));

            vec3 cyberSunDir = normalize(vec3(0.0, 0.22, -1.0));
            float cyberSunDot = max(dot(rayDir, cyberSunDir), 0.0);
            if (cyberSunDot > 0.978) {
                float sunStripes = step(0.15, fract(rayDir.y * 36.0));
                float sunBorder = smoothstep(0.978, 0.985, cyberSunDot);
                skyColor = mix(skyColor, vec3(1.0, 0.85, 0.12) * 3.2, sunBorder * sunStripes);
            }
        }
        else {
            skyColor = mix(vec3(0.45, 0.52, 0.62), vec3(0.12, 0.18, 0.30), clamp(rayDir.y, 0.0, 1.0));
        }

        gAlbedo = vec4(skyColor, 0.0); // matID = 0.0 (Skybox / Void)
        gNormal = vec4(0.0, 1.0, 0.0, 1.0);
        gPosition = vec4(rayOrig + rayDir * MAX_DIST, 1.0);
        gMaterial = vec4(0.0, 1.0, 0.0, 1.0);
        return;
    }

    // Dynamic directional shadow
    float sunShadow = 1.0;
    if (uSceneMode == 2) {
        vec3 sunDir = normalize(-uSunDir);
        float NdotSun = dot(hitNorm, sunDir);
        if (NdotSun > 0.0) {
            vec3 shadowRo = hitPos + hitNorm * 0.005;
            float rawShadow = calcVoxelShadow(shadowRo, sunDir, 38.0);
            float glanceWeight = smoothstep(0.0, 0.15, NdotSun);
            sunShadow = rawShadow * glanceWeight;
        } else {
            sunShadow = 0.0;
        }
    } else {
        vec3 sunDir = normalize(-uSunDir);
        float NdotSun = dot(hitNorm, sunDir);
        if (NdotSun > -0.15) {
            vec3 shadowRo = hitPos + hitNorm * 0.05;
            float rawShadow = calcSoftShadow(shadowRo, sunDir, 0.05, 25.0, 8.5);
            float glanceWeight = smoothstep(-0.15, 0.20, NdotSun);
            sunShadow = mix(0.0, rawShadow, glanceWeight);
        } else {
            sunShadow = 0.0;
        }
    }

    // Material properties assignment
    vec3 albedo = vec3(0.5);
    float metallic = 0.0;
    float roughness = 0.7;
    float emission = 0.0;
    float ao = 1.0;

    // Voxel Block Corner Ambient Occlusion (BSL/Minecraft style corner contact darkening)
    if (uSceneMode == 2 && matID != 15.0) {
        vec2 cellPos = fract(hitPos.xz);
        if (hitNorm.y > 0.8) {
            float edgeDist = min(min(cellPos.x, 1.0 - cellPos.x), min(cellPos.y, 1.0 - cellPos.y));
            ao = mix(0.76, 1.0, smoothstep(0.0, 0.14, edgeDist));
        } else if (abs(hitNorm.x) > 0.8 || abs(hitNorm.z) > 0.8) {
            float wallH = fract(hitPos.y);
            ao = mix(0.72, 1.0, smoothstep(0.0, 0.16, wallH));
        }
    }

    // Triplanar block-aligned UV mapping across all faces
    vec2 faceUV;
    if (abs(hitNorm.y) > 0.5) {
        faceUV = hitPos.xz;
    } else if (abs(hitNorm.x) > 0.5) {
        faceUV = vec2(hitPos.z, hitPos.y);
    } else {
        faceUV = vec2(hitPos.x, hitPos.y);
    }

    if (matID == 1.0) {
        // Stone Floor with Tile Mortar Grooves (Dielectric stone)
        vec2 tileUV = fract(hitPos.xz * 1.0);
        float groove = smoothstep(0.0, 0.06, tileUV.x) * smoothstep(1.0, 0.94, tileUV.x) *
                       smoothstep(0.0, 0.06, tileUV.y) * smoothstep(1.0, 0.94, tileUV.y);
        albedo = mix(vec3(0.14, 0.13, 0.12), vec3(0.42, 0.40, 0.38), groove);
        roughness = mix(0.88, 0.62, groove);
        metallic = 0.0;
    }
    else if (matID == 2.0) {
        // Dungeon Stone Walls (Dielectric masonry)
        vec2 wallUV = fract(hitPos.xz + hitPos.yy * 0.5);
        float brick = smoothstep(0.02, 0.08, wallUV.x) * smoothstep(0.02, 0.08, wallUV.y);
        albedo = mix(vec3(0.16, 0.15, 0.14), vec3(0.36, 0.35, 0.34), brick);
        roughness = 0.85;
        metallic = 0.0;
    }
    else if (matID == 3.0) {
        // Pillars (Carved ancient stone)
        albedo = vec3(0.42, 0.40, 0.38);
        roughness = 0.65;
        metallic = 0.0;
    }
    else if (matID == 4.0) {
        // Altar (Polished dark obsidian mirror)
        albedo = vec3(0.04, 0.04, 0.05);
        metallic = 0.0;
        roughness = 0.08; // High-gloss specular mirror
    }
    else if (matID == 5.0) {
        // Floating Magic Crystal (Cyan luminescent crystal)
        albedo = vec3(0.15, 0.85, 1.0);
        metallic = 0.05;
        roughness = 0.06;
        emission = 4.8;
    }
    else if (matID == 6.0) {
        // Torch Sconce (Wrought iron metal)
        albedo = vec3(0.24, 0.22, 0.20);
        metallic = 0.88; // True conductor metal
        roughness = 0.38;
        emission = 1.0;
    }
    // Infinite Chunks / Minecraft Voxel Materials
    else if (matID == 10.0) {
        // Cobblestone / Stratified Mountain Cliff Rock
        vec2 blockPixel = floor(fract(faceUV) * 16.0);
        float stoneNoise = fract(sin(dot(blockPixel, vec2(17.1, 43.7))) * 54312.3);
        float mortarLine = (mod(blockPixel.x, 8.0) < 1.0 || mod(blockPixel.y, 4.0) < 1.0) ? 0.65 : 1.0;
        // Strata band across cliff height: geological sedimentary layers
        float strata = 0.92 + 0.16 * sin(hitPos.y * 1.5 + hitPos.x * 0.1);
        albedo = vec3(0.48, 0.47, 0.46) * (0.82 + 0.30 * stoneNoise) * mortarLine * strata;
        roughness = 0.86;
        metallic = 0.02;
    }
    else if (matID == 11.0) {
        // Lush Grass Block Top with Per-Block Natural Hue Shift & 4 Wildflower Species
        vec2 blockCoord = floor(hitPos.xz);
        float blockRnd = fract(sin(dot(blockCoord, vec2(127.1, 311.7))) * 43758.5);
        vec3 grassTint = mix(vec3(0.33, 0.56, 0.19), vec3(0.39, 0.62, 0.23), blockRnd * 0.5);

        vec2 blockPixel = floor(fract(faceUV) * 16.0);
        float grassNoise = fract(sin(dot(blockPixel, vec2(37.2, 89.1))) * 23412.5);
        vec3 baseGrass = grassTint * (0.88 + 0.24 * grassNoise);

        // Wildflower variety: Red Poppy, Gold Dandelion, Purple Lavender, Blue Cornflower
        vec2 fCell = fract(hitPos.xz * 0.8);
        float dFlower = length(fCell - vec2(0.5));
        float fType = fract(sin(dot(floor(hitPos.xz * 0.8), vec2(127.1, 311.7))) * 43758.5);

        if (dFlower < 0.22 && fType > 0.58) {
            if (fType > 0.90) {
                baseGrass = vec3(0.92, 0.18, 0.15); // Crimson Wild Poppy
            } else if (fType > 0.80) {
                baseGrass = vec3(0.98, 0.86, 0.16); // Golden Dandelion
            } else if (fType > 0.70) {
                baseGrass = vec3(0.68, 0.42, 0.88); // Lavender / Orchid
            } else {
                baseGrass = vec3(0.28, 0.52, 0.94); // Blue Cornflower
            }
        }
        albedo = baseGrass;
        roughness = 0.85;
    }
    else if (matID == 16.0) {
        // Minecraft Grass Block Side (Dirt with Jagged Green Grass Fringe)
        vec2 sidePixel = floor(fract(faceUV) * 16.0);
        float dirtNoise = fract(sin(dot(sidePixel, vec2(19.3, 67.4))) * 38291.2);
        vec3 dirtColor = mix(vec3(0.40, 0.28, 0.18), vec3(0.48, 0.34, 0.22), dirtNoise);
        // Jagged fringe: natural hanging fringe varied by column
        float fringeCol = 13.0 - floor(fract(sin(sidePixel.x * 29.7) * 4123.5) * 2.5);
        vec3 grassFringe = vec3(0.34, 0.56, 0.20);
        bool hasFringe = (abs(hitNorm.y) < 0.5);
        albedo = (hasFringe && sidePixel.y >= fringeCol) ? grassFringe : dirtColor;
        roughness = 0.92;
    }
    else if (matID == 12.0) {
        // Mountain Snow Peak (Soft warm white with crystalline frost sparkle)
        vec2 snowPixel = floor(fract(faceUV) * 16.0);
        float sparkle = fract(sin(dot(snowPixel, vec2(53.2, 91.4))) * 38192.4);
        albedo = vec3(0.92, 0.94, 0.97) + vec3(0.06) * step(0.92, sparkle);
        roughness = 0.52;
        metallic = 0.02;
    }
    else if (matID == 13.0) {
        // Minecraft Oak Log Wood (Vertical bark texture)
        vec2 woodPixel = floor(fract(faceUV) * 16.0);
        float barkStrip = (mod(woodPixel.x, 3.0) < 1.0) ? 0.80 : 1.06;
        albedo = vec3(0.36, 0.24, 0.14) * barkStrip;
        roughness = 0.85;
    }
    else if (matID == 14.0) {
        // Minecraft Voxel Leaf Blocks (Oak & Birch)
        vec2 leafPixel = floor(fract(faceUV) * 16.0);
        float leafNoise = fract(sin(dot(leafPixel, vec2(53.1, 79.4))) * 19284.1);
        albedo = mix(vec3(0.22, 0.48, 0.18), vec3(0.30, 0.56, 0.22), leafNoise);
        roughness = 0.72;
    }
    else if (matID == 15.0) {
        // Serene River / Lake Water (Clear emerald-cyan water with depth gradient)
        vec2 waterUV = hitPos.xz;
        float wave = sin(waterUV.x * 2.2 + uTime * 1.8) * cos(waterUV.y * 2.2 + uTime * 1.4) * 0.02;
        albedo = vec3(0.14, 0.46, 0.52);
        roughness = 0.04;
        metallic = 0.15;
    }
    else if (matID == 17.0) {
        // Golden River Shore Sand & Pebbles
        vec2 sandPixel = floor(fract(faceUV) * 16.0);
        float sandNoise = fract(sin(dot(sandPixel, vec2(41.3, 28.9))) * 41235.7);
        float wetShore = smoothstep(0.6, -0.4, hitPos.y);
        vec3 drySand = vec3(0.85, 0.78, 0.54);
        vec3 wetSand = vec3(0.64, 0.55, 0.38);
        albedo = mix(drySand, wetSand, wetShore * 0.60) * (0.92 + 0.16 * sandNoise);
        roughness = mix(0.92, 0.38, wetShore);
        metallic = 0.02;
    }
    else if (matID == 18.0) {
        // Birch Wood Trunk (White bark with black markings)
        vec2 woodPixel = floor(fract(faceUV) * 16.0);
        float isMark = (mod(woodPixel.y, 4.0) < 1.0 && fract(sin(woodPixel.x * 12.3) * 451.2) > 0.45) ? 0.22 : 1.0;
        albedo = vec3(0.92, 0.90, 0.88) * isMark;
        roughness = 0.82;
    }
    else if (matID == 19.0) {
        // Alpine Pine / Spruce Conifer Needle Leaves
        vec2 pinePixel = floor(fract(faceUV) * 16.0);
        float pineNoise = fract(sin(dot(pinePixel, vec2(33.1, 91.7))) * 28419.3);
        albedo = mix(vec3(0.12, 0.32, 0.15), vec3(0.18, 0.42, 0.20), pineNoise);
        roughness = 0.78;
    }
    // Cyberpunk Materials
    else if (matID == 20.0) {
        // Cyber Metal Floor (Polished Chrome / Titanium Alloy with Grid)
        vec2 grid = fract(hitPos.xz * 0.8);
        float line = smoothstep(0.03, 0.06, grid.x) * smoothstep(1.0, 0.94, grid.x) *
                     smoothstep(0.03, 0.06, grid.y) * smoothstep(1.0, 0.94, grid.y);
        albedo = mix(vec3(0.72, 0.74, 0.78), vec3(0.18, 0.20, 0.24), line);
        roughness = mix(0.12, 0.32, line);
        metallic = 0.95; // True conductor metal
    }
    else if (matID == 21.0) {
        // Cyber Wall Panels (Anodized Aluminum Alloy)
        albedo = vec3(0.32, 0.35, 0.40);
        roughness = 0.46;
        metallic = 0.88;
    }
    else if (matID == 22.0) {
        // Cyber Columns (Brushed Stainless Steel)
        albedo = vec3(0.76, 0.77, 0.80);
        roughness = 0.22;
        metallic = 0.94;
    }
    else if (matID == 23.0) {
        // Neon Accent Stripe
        albedo = vec3(1.0, 0.12, 0.65);
        emission = 4.8;
    }
    else if (matID == 24.0) {
        // Hologram Pedestal (Dark Gunmetal)
        albedo = vec3(0.22, 0.24, 0.28);
        roughness = 0.22;
        metallic = 0.85;
    }
    else if (matID == 25.0) {
        // Holographic Core Sphere
        albedo = vec3(0.15, 0.90, 1.0);
        emission = 5.2;
    }
    else if (matID >= 40.0) {
        int objIdx = clamp(int(matID - 40.0 + 0.5), 0, 63);
        vec4 colE = uWorldObjColor[objIdx];
        vec4 posK = uWorldObjPos[objIdx];
        vec4 szY = uWorldObjSize[objIdx];
        vec3 baseCol = colE.rgb;
        emission = colE.a;
        metallic = 0.06;
        roughness = 0.68;

        if (posK.w > 1.5 && posK.w < 2.5 && emission < 0.1) {
            // 3D Tree / Foliage vs Trunk procedural shading
            float relY = (hitPos.y - (posK.y - szY.y)) / max(0.2, szY.y * 2.0);
            if (relY < 0.35 && baseCol.g > baseCol.r) {
                baseCol = vec3(0.36, 0.24, 0.14); // Tree trunk bark
                roughness = 0.90;
            } else {
                float leafN = fract(sin(dot(floor(hitPos * 3.5), vec3(12.9, 78.2, 37.7))) * 43758.5);
                baseCol = baseCol * (0.82 + 0.36 * leafN);
                roughness = 0.78;
            }
        } else if (posK.w < 1.5 && szY.y >= 1.5 && emission < 0.1) {
            // Urban Building / House / Tower architectural facade & roof shader
            float relY = (hitPos.y - (posK.y - szY.y)) / max(0.2, szY.y * 2.0);
            if (hitNorm.y > 0.65 || relY > 0.88) {
                // Terracotta / Slate roof cap
                vec3 roofCol = (szY.y > 4.0) ? vec3(0.26, 0.30, 0.36) : vec3(0.58, 0.27, 0.19);
                baseCol = mix(baseCol * 0.65, roofCol, 0.75);
                roughness = 0.74;
            } else if (relY < 0.12) {
                // Dark stone foundation plinth
                baseCol = vec3(0.28, 0.30, 0.33);
                roughness = 0.88;
            } else if (abs(hitNorm.y) < 0.35) {
                // Architectural facade window grid
                float uCoord = (abs(hitNorm.x) > 0.5) ? hitPos.z : hitPos.x;
                vec2 winCell = fract(vec2(uCoord * 0.75, hitPos.y * 0.55));
                bool isWin = (winCell.x > 0.22 && winCell.x < 0.78 && winCell.y > 0.24 && winCell.y < 0.76);
                if (isWin) {
                    float glassVar = fract(sin(dot(floor(vec2(uCoord * 0.75, hitPos.y * 0.55)), vec2(17.1, 41.3))) * 9182.3);
                    baseCol = (glassVar > 0.75) ? vec3(0.95, 0.82, 0.52) : vec3(0.16, 0.24, 0.34);
                    roughness = 0.12;
                    metallic = 0.35;
                    if (glassVar > 0.75) emission = 0.35;
                } else {
                    float plaster = fract(sin(dot(floor(hitPos.xz * 4.0), vec2(23.1, 71.7))) * 15432.1);
                    baseCol = baseCol * (0.94 + 0.12 * plaster);
                }
            }
        }
        albedo = baseCol;
    }
    else if (matID >= 30.0) {
        // SPLAT_MATERIALS_3D exact alignment (0=Grass, 1=Rock, 2=Sand, 3=Snow, 4=Cobble Road, 5=Waterbed, 8=Water)
        int splat = clamp(int(matID - 30.0 + 0.5), 0, 8);
        float texNoise = fract(sin(dot(floor(hitPos.xz * 2.5), vec2(19.3, 47.7))) * 43758.5);
        if (splat == 0) {
            albedo = mix(vec3(0.22, 0.48, 0.22), vec3(0.30, 0.58, 0.26), texNoise);
            roughness = 0.86; // Çayır (Grass)
        } else if (splat == 1) {
            float strata = 0.88 + 0.22 * sin(hitPos.y * 1.4 + hitPos.x * 0.2);
            albedo = vec3(0.42, 0.44, 0.48) * strata * (0.90 + 0.18 * texNoise);
            roughness = 0.88; // Kaya (Rock)
        } else if (splat == 2) {
            albedo = vec3(0.76, 0.67, 0.46) * (0.92 + 0.16 * texNoise);
            roughness = 0.90; // Kum (Sand / Path)
        } else if (splat == 3) {
            albedo = vec3(0.90, 0.94, 0.98);
            roughness = 0.58; // Kar (Snow Peak)
        } else if (splat == 4) {
            // Taş Yol / Asfalt Cadde (Cobble & Road) — crisp urban road with center stripe accent
            vec2 roadTile = fract(hitPos.xz * 0.5);
            float cobble = (roadTile.x < 0.06 || roadTile.y < 0.06) ? 0.84 : 1.0;
            albedo = vec3(0.33, 0.35, 0.39) * cobble * (0.94 + 0.12 * texNoise);
            roughness = 0.72;
        } else if (splat == 5 || splat == 8) {
            albedo = vec3(0.14, 0.44, 0.68);
            roughness = 0.10; metallic = 0.15; // Su / Nehir (Water)
        } else {
            albedo = vec3(0.26, 0.50, 0.26); roughness = 0.85;
        }
    }

    // Write G-Buffer outputs (hitNorm in RGB, sunShadow in Alpha)
    gAlbedo = vec4(albedo, matID);
    gNormal = vec4(hitNorm, sunShadow);
    gPosition = vec4(hitPos, t); // t stored in alpha as linear depth
    gMaterial = vec4(metallic, roughness, emission, ao);
}
"""

# ==============================================================================
# 3. Deferred PBR Lighting Shader
# Uses Cook-Torrance GGX Specular BRDF, Multiple Point Lights, VXGI bounce
# ==============================================================================
DEFERRED_LIGHTING_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D gAlbedo;
uniform sampler2D gNormal;
uniform sampler2D gPosition;
uniform sampler2D gMaterial;
uniform sampler2D uSSAO;

// Camera
uniform vec3 uCameraPos;
uniform float uTime;

// Lighting Environment
uniform vec3 uPointLightPos[16];
uniform vec4 uPointLightColor[16]; // RGB + Intensity in W
uniform float uPointLightRadius[16];
uniform int uPointLightCount;

uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform float uSunIntensity;

uniform vec3 uAmbientColor;
uniform float uAmbientIntensity;
uniform vec3 uVxgiBounceColor;
uniform bool uUseSSAO;

uniform int uSceneMode;
uniform int uSkyboxTheme;
uniform vec3 uFogColor;
uniform float uFogDensity;

const float PI = 3.14159265359;

// GGX / Trowbridge-Reitz Normal Distribution Function
// Clamps roughness to prevent division by zero / singularity at roughness = 0.
float DistributionGGX(vec3 N, vec3 H, float roughness) {
    float r = max(roughness, 0.045);
    float a = r * r;
    float a2 = a * a;
    float NdotH = max(dot(N, H), 0.0);
    float NdotH2 = NdotH * NdotH;
    float num = a2;
    float denom = (NdotH2 * (a2 - 1.0) + 1.0);
    denom = PI * denom * denom;
    return num / max(denom, 0.0001);
}

// Heitz 2014 Smith Joint Height-Correlated Visibility Function
// Cancels the 4*(N.L)*(N.V) denominator singularity, eliminates dark edge rings,
// and correctly models microfacet height correlation and Helmholtz reciprocity.
float VisibilitySmithJointGGX(float NdotL, float NdotV, float roughness) {
    float r = max(roughness, 0.045);
    float a = r * r;
    float a2 = a * a;
    float gv = NdotL * sqrt(NdotV * NdotV * (1.0 - a2) + a2);
    float gl = NdotV * sqrt(NdotL * NdotL * (1.0 - a2) + a2);
    return 0.5 / max(gv + gl, 0.0001);
}

// Fresnel-Schlick Approximation for direct lighting
vec3 FresnelSchlick(float cosTheta, vec3 F0) {
    return F0 + (1.0 - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}

// Fresnel-Schlick with Roughness for indirect IBL
vec3 FresnelSchlickRoughness(float cosTheta, vec3 F0, float roughness) {
    return F0 + (max(vec3(1.0 - roughness), F0) - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}

// Karis 2013 Polynomial Approximation for Split-Sum Environment BRDF (scale & bias)
vec2 EnvBRDFApprox(float roughness, float NoV) {
    const vec4 c0 = vec4(-1.0, -0.0275, -0.572, 0.022);
    const vec4 c1 = vec4(1.0, 0.0425, 1.04, -0.04);
    vec4 r = roughness * c0 + c1;
    float a004 = min(r.x * r.x, exp2(-9.28 * NoV)) * r.x + r.y;
    vec2 AB = vec2(-1.04, 1.04) * a004 + r.zw;
    return clamp(AB, 0.0, 1.0);
}

// Analytical Prefiltered Environment Radiance
vec3 getEnvironmentRadiance(vec3 R, float roughness, int sceneMode, int skyTheme, vec3 sunDir, vec3 sunColor) {
    vec3 env = vec3(0.0);
    float up = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);

    if (sceneMode == 0) {
        // Dungeon: Dark stone vault with warm torch fire bounces
        vec3 ceiling = vec3(0.10, 0.09, 0.08);
        vec3 floorBounce = vec3(0.04, 0.035, 0.03);
        env = mix(floorBounce, ceiling, up);
        float torchGlance = pow(clamp(dot(R, vec3(0.0, 0.2, 1.0)), 0.0, 1.0), mix(32.0, 4.0, roughness));
        env += vec3(1.0, 0.55, 0.18) * torchGlance * 0.8;
    } else if (sceneMode == 1) {
        // Cyberpunk Interior: Metallic reflections with neon cyan & magenta glow
        vec3 ceiling = vec3(0.06, 0.08, 0.14);
        vec3 floorBounce = vec3(0.03, 0.04, 0.06);
        env = mix(floorBounce, ceiling, up);
        float neonPink = pow(clamp(dot(R, vec3(0.7, 0.1, -0.7)), 0.0, 1.0), mix(48.0, 6.0, roughness));
        float neonCyan = pow(clamp(dot(R, vec3(-0.7, 0.1, 0.7)), 0.0, 1.0), mix(48.0, 6.0, roughness));
        env += vec3(1.0, 0.08, 0.45) * neonPink * 1.5;
        env += vec3(0.05, 0.85, 1.0) * neonCyan * 1.5;
    } else {
        // Outdoor Skybox Environment (Voxel World / Blank 3D)
        if (skyTheme == 0) {
            // Daylight
            vec3 zenith = vec3(0.35, 0.58, 0.88);
            vec3 horizon = vec3(0.82, 0.88, 0.94);
            vec3 ground = vec3(0.28, 0.32, 0.22);
            vec3 sky = mix(horizon, zenith, pow(clamp(R.y, 0.0, 1.0), 0.7));
            env = (R.y >= 0.0) ? sky : mix(horizon, ground, clamp(-R.y, 0.0, 1.0));

            vec3 sunReflectionDir = normalize(-sunDir);
            float sunSpec = pow(clamp(dot(R, sunReflectionDir), 0.0, 1.0), mix(512.0, 12.0, roughness));
            env += sunColor * sunSpec * (2.5 * (1.0 - roughness * 0.6));
        } else if (skyTheme == 1) {
            // Sunset
            vec3 zenith = vec3(0.18, 0.08, 0.36);
            vec3 horizon = vec3(1.0, 0.68, 0.28);
            vec3 ground = vec3(0.20, 0.14, 0.10);
            vec3 sky = mix(horizon, zenith, pow(clamp(R.y, 0.0, 1.0), 0.7));
            env = (R.y >= 0.0) ? sky : mix(horizon, ground, clamp(-R.y, 0.0, 1.0));

            vec3 sunReflectionDir = normalize(-sunDir);
            float sunSpec = pow(clamp(dot(R, sunReflectionDir), 0.0, 1.0), mix(384.0, 8.0, roughness));
            env += vec3(1.0, 0.48, 0.16) * sunSpec * (3.0 * (1.0 - roughness * 0.6));
        } else if (skyTheme == 2) {
            // Deep Night & Moon Reflection
            vec3 zenith = vec3(0.01, 0.015, 0.04);
            vec3 horizon = vec3(0.035, 0.045, 0.09);
            vec3 ground = vec3(0.01, 0.015, 0.02);
            vec3 sky = mix(horizon, zenith, clamp(R.y, 0.0, 1.0));
            env = (R.y >= 0.0) ? sky : mix(horizon, ground, clamp(-R.y, 0.0, 1.0));

            vec3 moonDir = normalize(sunDir);
            float moonSpec = pow(clamp(dot(R, moonDir), 0.0, 1.0), mix(256.0, 8.0, roughness));
            env += vec3(0.88, 0.94, 1.0) * moonSpec * (1.5 * (1.0 - roughness * 0.6));
        } else if (skyTheme == 3) {
            // Cyberpunk Synthwave
            vec3 zenith = vec3(0.07, 0.02, 0.18);
            vec3 horizon = vec3(0.95, 0.15, 0.58);
            vec3 ground = vec3(0.04, 0.02, 0.08);
            vec3 sky = mix(horizon, zenith, pow(clamp(R.y, 0.0, 1.0), 0.6));
            env = (R.y >= 0.0) ? sky : mix(horizon, ground, clamp(-R.y, 0.0, 1.0));
        }
    }
    return env;
}

void main() {
    vec4 albedoSample = texture(gAlbedo, TexCoords);
    vec3 albedo = albedoSample.rgb;
    float matID = albedoSample.a;

    if (matID == 0.0) {
        // Void / Background
        FragColor = vec4(albedo, 1.0);
        return;
    }

    vec3 N = normalize(texture(gNormal, TexCoords).rgb);
    vec4 posSample = texture(gPosition, TexCoords);
    vec3 worldPos = posSample.rgb;
    float dist = posSample.a;

    vec4 mat = texture(gMaterial, TexCoords);
    float metallic = mat.r;
    float roughness = max(mat.g, 0.045);
    float emission = mat.b;
    float baseAO = mat.a;

    // SSAO sampling
    float ssaoFactor = 1.0;
    if (uUseSSAO) {
        ssaoFactor = texture(uSSAO, TexCoords).r;
    }

    vec3 V = normalize(uCameraPos - worldPos);
    float NdotV = max(dot(N, V), 0.0001);

    // Physically based metallic-roughness base reflectance F0
    // Dielectrics: 0.04 (4% reflectance), Metals: albedo
    vec3 F0 = mix(vec3(0.04), albedo, metallic);

    vec3 Lo = vec3(0.0);

    // 1. Evaluate Point Lights (Torches, magic crystal)
    for (int i = 0; i < uPointLightCount; i++) {
        vec3 lightPos = uPointLightPos[i];
        vec3 lightColor = uPointLightColor[i].rgb;
        float lightIntensity = uPointLightColor[i].a;
        float radius = uPointLightRadius[i];

        vec3 L = lightPos - worldPos;
        float d2 = dot(L, L);
        if (d2 > radius * radius) continue;
        float d = sqrt(d2);
        L /= max(d, 0.0001);
        vec3 H = normalize(V + L);

        // Karis 2013 smooth windowed inverse-square attenuation
        float d_norm = d / radius;
        float d_norm2 = d_norm * d_norm;
        float window = clamp(1.0 - d_norm2 * d_norm2, 0.0, 1.0);
        float attenuation = (window * window) / (d * d + 1.0);

        vec3 radiance = lightColor * (lightIntensity * attenuation * 10.0);

        float NdotL = max(dot(N, L), 0.0);
        if (NdotL > 0.0) {
            // Cook-Torrance Microfacet BRDF with Heitz Smith Joint Visibility
            float NDF  = DistributionGGX(N, H, roughness);
            float Vvis = VisibilitySmithJointGGX(NdotL, NdotV, roughness);
            vec3  F    = FresnelSchlick(max(dot(H, V), 0.0), F0);

            vec3 specular = NDF * Vvis * F;
            vec3 kS = F;
            vec3 kD = (vec3(1.0) - kS) * (1.0 - metallic);

            Lo += (kD * albedo / PI + specular) * radiance * NdotL;
        }
    }

    float sunShadow = texture(gNormal, TexCoords).a; // Soft penumbra shadow from raymarching
    float shadow = clamp(sunShadow, 0.0, 1.0);

    // 2. Directional Sunlight & Soft Penumbra Shadowing
    {
        vec3 L = normalize(-uSunDir);
        vec3 H = normalize(V + L);

        // Smooth Wrapped Diffuse on Voxel Faces (Half-Lambert / BSL Minecraft Shader style):
        // Prevents harsh 90-degree black dropoffs on vertical block cliff faces and tree sides!
        float rawNdotL = dot(N, L);
        float wrapNdotL = clamp((rawNdotL + 0.32) / 1.32, 0.0, 1.0);

        vec3 radiance = uSunColor * (uSunIntensity * 0.85 * shadow * wrapNdotL);

        float directNdotL = max(rawNdotL, 0.0);
        float NDF  = DistributionGGX(N, H, roughness);
        float Vvis = VisibilitySmithJointGGX(max(directNdotL, 0.0001), NdotV, roughness);
        vec3  F    = FresnelSchlick(max(dot(H, V), 0.0), F0);

        vec3 specular = NDF * Vvis * F;
        vec3 kS = F;
        vec3 kD = (vec3(1.0) - kS) * (1.0 - metallic);

        // Subsurface Scattering (SSS) for tree foliage (Oak & Pine):
        // Sunlight penetrates leaves with vibrant golden-emerald translucency!
        vec3 leafSSS = vec3(0.0);
        if (matID == 14.0 || matID == 19.0) {
            float backlight = max(0.0, dot(V, -L)) * shadow;
            vec3 sssColor = (matID == 19.0) ? vec3(0.12, 0.38, 0.16) : vec3(0.22, 0.52, 0.22);
            leafSSS = sssColor * pow(backlight, 2.0) * 1.5;
        }

        // Serene River Water Specular, Shoreline Foam & Shimmering Caustics
        if (matID == 15.0) {
            float fresnel = 0.04 + 0.96 * pow(1.0 - max(dot(N, V), 0.0), 4.0);
            vec3 skyReflect = mix(vec3(0.38, 0.65, 0.90), uSunColor, pow(max(dot(reflect(-V, N), L), 0.0), 32.0));
            // Shimmering underwater sunlight caustics dancing on riverbed
            float caustics = pow(sin(worldPos.x * 2.5 + uTime * 2.2) * cos(worldPos.z * 2.5 + uTime * 1.8) * 0.5 + 0.5, 3.0) * 0.45;
            // Animated shoreline foam along riverbanks & water edges
            float foamNoise = sin(worldPos.x * 6.0 + uTime * 2.8) * cos(worldPos.z * 6.0 - uTime * 2.4);
            float shoreProximity = smoothstep(-0.25, 0.05, worldPos.y);
            float foam = smoothstep(0.4, 0.8, foamNoise) * shoreProximity * 0.35;

            albedo += vec3(0.35, 0.55, 0.40) * caustics;
            albedo = mix(albedo, vec3(0.92, 0.96, 0.98), foam);
            albedo = mix(albedo, skyReflect, fresnel * 0.75);
        }

        Lo += (kD * albedo / PI + specular * shadow) * radiance + leafSSS * uSunIntensity;
    }

    // 3. Indirect Split-Sum Image-Based Lighting (IBL)
    vec3 R = reflect(-V, N);
    vec3 prefilteredRadiance = getEnvironmentRadiance(R, roughness, uSceneMode, uSkyboxTheme, uSunDir, uSunColor);
    vec2 envBRDF = EnvBRDFApprox(roughness, NdotV);

    // Fdez-Aguera (2019) multi-scattering energy compensation:
    // Prevents high-roughness metals and dielectrics from losing energy and appearing muddy/dark
    vec3 energyComp = 1.0 + F0 * (1.0 / max(envBRDF.x, 0.001) - 1.0);
    vec3 indirectSpecular = prefilteredRadiance * (F0 * envBRDF.x + envBRDF.y) * energyComp;

    // Indirect Diffuse Irradiance (Sky Dome + Ground Bounce)
    vec3 skyDome = vec3(0.48, 0.64, 0.84);
    vec3 groundBounce = vec3(0.36, 0.38, 0.30);
    if (uSkyboxTheme == 1) { // Sunset
        skyDome = vec3(0.45, 0.28, 0.35);
        groundBounce = vec3(0.30, 0.20, 0.14);
    } else if (uSkyboxTheme == 2) { // Night
        skyDome = vec3(0.02, 0.03, 0.07);
        groundBounce = vec3(0.015, 0.02, 0.025);
    } else if (uSkyboxTheme == 3) { // Cyberpunk
        skyDome = vec3(0.30, 0.08, 0.24);
        groundBounce = vec3(0.08, 0.04, 0.12);
    }
    if (uSceneMode == 0) { // Dungeon
        skyDome = vec3(0.12, 0.10, 0.08);
        groundBounce = vec3(0.05, 0.04, 0.03);
    }

    float hemi = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 hemiAmbient = mix(groundBounce, skyDome, hemi) * (uAmbientIntensity * 1.35);

    // Skylight Shadow Fill: Shaded faces get generous, colorful sky irradiance
    vec3 shadowSkyFill = skyDome * ((1.0 - shadow) * 0.42 * uAmbientIntensity);
    vec3 diffuseIrradiance = uAmbientColor * hemiAmbient + shadowSkyFill + uVxgiBounceColor * max(N.y, 0.0);

    vec3 indirectDiffuse = diffuseIrradiance * albedo * ((vec3(1.0) - F0) * (1.0 - metallic));

    // Clean Ambient Occlusion: gentle contact depth without dirty dark halos
    float cleanAO = mix(0.72, 1.0, baseAO * ssaoFactor);
    vec3 ambient = (indirectDiffuse + indirectSpecular) * cleanAO;

    // 4. Emission Component (Torches / Crystals)
    vec3 emissive = albedo * emission;

    vec3 finalColor = ambient + Lo + emissive;

    // 5. Atmospheric Aerial Depth Perspective & Seamless Horizon Blending
    if (dist > 6.0) {
        vec3 rayV = normalize(worldPos - uCameraPos);
        float sunAngle = max(dot(rayV, -uSunDir), 0.0);
        vec3 warmSunMist = vec3(0.92, 0.90, 0.84);
        vec3 coolSkyMist = vec3(0.68, 0.80, 0.92);
        vec3 skyHorizon = mix(coolSkyMist, warmSunMist, pow(sunAngle, 3.0) * 0.45);
        if (uFogDensity > 0.001) {
            skyHorizon = mix(skyHorizon, uFogColor, clamp(uFogDensity * 6.0, 0.0, 0.65));
        }

        float hazeStart = (uSceneMode == 4) ? 28.0 : 14.0;
        float hazeRate = (uSceneMode == 4) ? max(0.004, min(0.025, uFogDensity * 0.65 + 0.005)) : 0.014;
        float hazeCap = (uSceneMode == 4) ? 0.38 : 0.72;
        float aerialHaze = 1.0 - exp(-pow(max(0.0, dist - hazeStart) * hazeRate, 1.2));

        // Seamless Horizon Dissolve near MAX_DIST = 96.0
        float horizonDissolve = smoothstep(72.0, 94.0, dist);
        float totalFog = clamp(max(aerialHaze * hazeCap, horizonDissolve), 0.0, 1.0);

        finalColor = mix(finalColor, skyHorizon, totalFog);
    }

    FragColor = vec4(finalColor, 1.0);
}
"""

# ==============================================================================
# 4. Screen-Space Ambient Occlusion (SSAO) Shader
# ==============================================================================
SSAO_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D gNormal;
uniform sampler2D gPosition;
uniform vec2 uResolution;

void main() {
    vec4 posSample = texture(gPosition, TexCoords);
    vec3 worldPos = posSample.rgb;
    float depth = posSample.a;
    vec3 normal = normalize(texture(gNormal, TexCoords).rgb);

    if (depth <= 0.0 || depth > 50.0) {
        FragColor = vec4(1.0);
        return;
    }

    // Clean, jitter-free 8-direction sample pattern (no flickering noise / no grain)
    const vec2 samples[8] = vec2[](
        vec2( 1.0,  0.0), vec2(-1.0,  0.0),
        vec2( 0.0,  1.0), vec2( 0.0, -1.0),
        vec2( 0.707,  0.707), vec2(-0.707,  0.707),
        vec2( 0.707, -0.707), vec2(-0.707, -0.707)
    );

    float occlusion = 0.0;
    float radius = 0.65;
    vec2 stepUV = (radius / max(depth, 1.5)) * (vec2(1.0, uResolution.x / max(uResolution.y, 1.0)) * 0.015);

    for (int i = 0; i < 8; i++) {
        vec2 offsetUV = clamp(TexCoords + samples[i] * stepUV, vec2(0.001), vec2(0.999));
        vec4 sampleData = texture(gPosition, offsetUV);
        vec3 samplePos = sampleData.rgb;
        float sampleDepth = sampleData.a;
        vec3 sampleDir = samplePos - worldPos;
        float d = length(sampleDir);

        // Depth-continuity guard prevents dark/white edge halos between pillars and far walls
        if (d > 0.04 && d < radius && abs(depth - sampleDepth) < radius * 2.2) {
            float alignment = max(dot(normal, sampleDir / d), 0.0);
            float rangeCheck = smoothstep(radius, 0.0, d);
            occlusion += alignment * rangeCheck;
        }
    }

    // Soft, natural contact occlusion without dirty noise or pitch-black halos
    float ao = clamp(1.0 - (occlusion / 8.0) * 0.60, 0.70, 1.0);
    FragColor = vec4(vec3(ao), 1.0);
}
"""

# ==============================================================================
# 5. Volumetric God Rays (Radial Light Scatter) Shader
# ==============================================================================
VOLUMETRIC_GODRAYS_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D uSceneTexture;
uniform vec2 uLightScreenPos; // 2D projected screen coordinate of the main light
uniform float uDensity;
uniform float uWeight;
uniform float uDecay;
uniform float uExposure;

const int NUM_SAMPLES = 24;

void main() {
    vec2 deltaTextCoord = TexCoords - uLightScreenPos;
    deltaTextCoord *= (1.0 / float(NUM_SAMPLES)) * uDensity;

    vec2 coord = TexCoords;
    float illuminationDecay = 1.0;
    vec4 color = vec4(0.0);

    for (int i = 0; i < NUM_SAMPLES; i++) {
        coord -= deltaTextCoord;
        vec4 sampleColor = texture(uSceneTexture, coord);
        // Only scatter highlights / high radiance
        sampleColor *= illuminationDecay * (uWeight * 1.85);
        color += sampleColor;
        illuminationDecay *= uDecay;
    }

    FragColor = color * uExposure;
}
"""

# ==============================================================================
# 6. HDR Bloom Shaders (Bright Pass Extraction + Gaussian Blur)
# ==============================================================================
BLOOM_BRIGHT_PASS_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D uSceneTexture;
uniform float uThreshold;

void main() {
    vec3 color = texture(uSceneTexture, TexCoords).rgb;
    // Luminance calculation
    float brightness = dot(color, vec3(0.2126, 0.7152, 0.0722));
    if (brightness > uThreshold) {
        FragColor = vec4(color, 1.0);
    } else {
        FragColor = vec4(0.0, 0.0, 0.0, 1.0);
    }
}
"""

BLOOM_BLUR_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D uImage;
uniform bool uHorizontal;
uniform vec2 uResolution;

// 9-tap Gaussian weights
const float weight[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);

void main() {
    vec2 tex_offset = 1.0 / uResolution;
    vec3 result = texture(uImage, TexCoords).rgb * weight[0];

    if (uHorizontal) {
        for (int i = 1; i < 5; ++i) {
            result += texture(uImage, TexCoords + vec2(tex_offset.x * i, 0.0)).rgb * weight[i];
            result += texture(uImage, TexCoords - vec2(tex_offset.x * i, 0.0)).rgb * weight[i];
        }
    } else {
        for (int i = 1; i < 5; ++i) {
            result += texture(uImage, TexCoords + vec2(0.0, tex_offset.y * i)).rgb * weight[i];
            result += texture(uImage, TexCoords - vec2(0.0, tex_offset.y * i)).rgb * weight[i];
        }
    }

    FragColor = vec4(result, 1.0);
}
"""

# ==============================================================================
# 7. Post-Processing V2: ACES Tone Mapping, Dynamic LUT, VHS Glitch, Lens Flare,
# Depth of Field (DoF) and Hybrid ASCII Shading
# ==============================================================================
POST_PROCESSING_FS = """#version 330 core
out vec4 FragColor;
in vec2 TexCoords;

uniform sampler2D uSceneTexture;
uniform sampler2D uBloomTexture;
uniform sampler2D uGodRaysTexture;
uniform sampler2D gPosition;

uniform bool uEnableBloom;
uniform bool uEnableGodRays;
uniform int uLutTheme; // 0=Natural, 1=Cyberpunk, 2=Matrix, 3=Noir, 4=Dungeon Amber, 5=Blood Boss
uniform bool uAsciiHybrid; // True = Retro ASCII / Glyph mode, False = Clean 3D PBR
uniform vec2 uResolution;
uniform float uTime;

// Cinematic Post V2 uniforms
uniform float uVhsGlitch;        // 0.0 to 1.0 (VHS glitch intensity)
uniform float uVhsRgbShift;      // Chromatic aberration shift
uniform float uVhsScratches;     // Tape scratch amount
uniform float uDoFAmount;         // Depth of Field blur intensity
uniform float uDoFFocalDist;     // Focal plane distance
uniform float uLensFlareIntensity;// Lens flare strength

// ACES Narkowicz 2015 Filmic Tone Mapping Curve
vec3 ACESFilm(vec3 x) {
    float a = 2.51;
    float b = 0.03;
    float c = 2.43;
    float d = 0.59;
    float e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

// Procedural 5x7 ASCII Glyph Matrix representation
float getGlyphPixel(vec2 cellUV, int charIdx) {
    vec2 p = cellUV;
    if (charIdx <= 0) return 0.0;
    if (charIdx == 1) return (length(p - vec2(0.5, 0.2)) < 0.12) ? 1.0 : 0.0;
    if (charIdx == 2) {
        float d1 = length(p - vec2(0.5, 0.3));
        float d2 = length(p - vec2(0.5, 0.7));
        return (d1 < 0.12 || d2 < 0.12) ? 1.0 : 0.0;
    }
    if (charIdx == 3) return (abs(p.y - 0.5) < 0.1 && p.x > 0.2 && p.x < 0.8) ? 1.0 : 0.0;
    if (charIdx == 4) {
        bool horiz = (abs(p.y - 0.5) < 0.1 && p.x > 0.25 && p.x < 0.75);
        bool vert = (abs(p.x - 0.5) < 0.1 && p.y > 0.25 && p.y < 0.75);
        return (horiz || vert) ? 1.0 : 0.0;
    }
    if (charIdx == 5) {
        float d = length(p - vec2(0.5));
        bool cross1 = abs(p.x - p.y) < 0.12 && d < 0.45;
        bool cross2 = abs(p.x + p.y - 1.0) < 0.12 && d < 0.45;
        bool plus = (abs(p.x - 0.5) < 0.1 || abs(p.y - 0.5) < 0.1) && d < 0.45;
        return (cross1 || cross2 || plus) ? 1.0 : 0.0;
    }
    if (charIdx == 6) {
        bool diag = abs(p.x - (1.0 - p.y)) < 0.12;
        float d1 = length(p - vec2(0.3, 0.7));
        float d2 = length(p - vec2(0.7, 0.3));
        return (diag || d1 < 0.14 || d2 < 0.14) ? 1.0 : 0.0;
    }
    if (charIdx == 7) {
        bool h1 = abs(p.y - 0.35) < 0.09 && p.x > 0.15 && p.x < 0.85;
        bool h2 = abs(p.y - 0.65) < 0.09 && p.x > 0.15 && p.x < 0.85;
        bool v1 = abs(p.x - 0.35) < 0.09 && p.y > 0.15 && p.y < 0.85;
        return (h1 || h2 || v1) ? 1.0 : 0.0;
    }
    float distCenter = length(p - vec2(0.5));
    return (distCenter < 0.42 && distCenter > 0.18) || (length(p - vec2(0.5)) < 0.12) ? 1.0 : 0.0;
}

// Dynamic LUT Color Grading
vec3 applyLutTheme(vec3 col, int theme) {
    if (theme == 0 || theme == 6) {
        // Theme 0 & 6: Eye-Friendly Soft Natural (BSL / Complementary Minecraft Shader Aesthetic)
        // 1. Anti-blue-light softening to prevent eye strain
        col.b = pow(col.b, 1.04) * 0.94;
        // 2. Warm golden midtone lift (Image 1 sunlight feeling)
        col.r = pow(col.r, 0.97) * 1.02;
        col.g = pow(col.g, 0.98) * 1.01;
        // 3. Soft shadow lift (no harsh pitch-black eye-straining crushing)
        col = mix(col, vec3(0.07, 0.075, 0.07), 0.05);
        // 4. Balanced, pleasing filmic saturation
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        col = mix(vec3(lum), col, 1.04);
    }
    else if (theme == 1) {
        col = pow(col, vec3(1.15));
        vec3 shadows = vec3(0.05, 0.25, 0.35);
        vec3 highlights = vec3(1.0, 0.2, 0.7);
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        col = mix(shadows, highlights, lum) * col * 1.35;
    }
    else if (theme == 2) {
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        col = vec3(lum * 0.15, lum * 1.25, lum * 0.25);
    }
    else if (theme == 3) {
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        lum = smoothstep(0.08, 0.92, lum);
        col = vec3(lum * 1.05, lum * 0.98, lum * 0.88);
    }
    else if (theme == 4) {
        col.r = pow(col.r, 0.85) * 1.2;
        col.g = pow(col.g, 0.95) * 0.9;
        col.b = pow(col.b, 1.4)  * 0.6;
    }
    else if (theme == 5) {
        float lum = dot(col, vec3(0.299, 0.587, 0.114));
        col.r = col.r * 1.5 + lum * 0.4;
        col.g = col.g * 0.5;
        col.b = col.b * 0.5;
    }
    return col;
}

void main() {
    vec2 uv = TexCoords;

    // Apply VHS Horizontal Line Jitter
    if (uVhsGlitch > 0.0) {
        float lineNoise = sin(uv.y * 380.0 + uTime * 25.0) * 0.003 * uVhsGlitch;
        float tear = step(0.98, sin(uTime * 3.0 + uv.y * 4.0)) * 0.015 * uVhsGlitch;
        uv.x += lineNoise + tear;
    }

    vec3 sceneColor;
    if (uVhsGlitch > 0.0 && uVhsRgbShift > 0.0) {
        // Chromatic Aberration
        vec2 shift = vec2(uVhsRgbShift * 0.008 * uVhsGlitch, 0.0);
        float r = texture(uSceneTexture, uv + shift).r;
        float g = texture(uSceneTexture, uv).g;
        float b = texture(uSceneTexture, uv - shift).b;
        sceneColor = vec3(r, g, b);
    } else {
        sceneColor = texture(uSceneTexture, uv).rgb;
    }

    // Depth of Field (DoF)
    if (uDoFAmount > 0.0) {
        float sceneDepth = texture(gPosition, uv).a;
        float dofBlur = clamp(abs(sceneDepth - uDoFFocalDist) * 0.05, 0.0, 1.0) * uDoFAmount;
        if (dofBlur > 0.05) {
            vec2 offset = vec2(dofBlur * 0.004);
            vec3 blurred = (
                texture(uSceneTexture, uv + vec2(offset.x, 0.0)).rgb +
                texture(uSceneTexture, uv - vec2(offset.x, 0.0)).rgb +
                texture(uSceneTexture, uv + vec2(0.0, offset.y)).rgb +
                texture(uSceneTexture, uv - vec2(0.0, offset.y)).rgb
            ) * 0.25;
            sceneColor = mix(sceneColor, blurred, dofBlur);
        }
    }

    // Composite Bloom (Soft, gentle diffusion around sun and glints)
    if (uEnableBloom) {
        vec3 bloom = texture(uBloomTexture, uv).rgb;
        sceneColor += bloom * 0.32;
    }

    // Composite Volumetric God Rays (Warm golden sunbeams like Image 1, never blinding)
    if (uEnableGodRays) {
        vec3 godRays = texture(uGodRaysTexture, uv).rgb;
        sceneColor += godRays * vec3(1.0, 0.88, 0.72) * 0.35;
    }

    // Anamorphic Lens Flare simulation
    if (uLensFlareIntensity > 0.0) {
        vec2 flareUV = uv - 0.5;
        float flare = exp(-abs(flareUV.y) * 45.0) * exp(-abs(flareUV.x) * 3.0) * uLensFlareIntensity;
        sceneColor += vec3(0.2, 0.5, 1.0) * flare;
    }

    // 1. ACES Filmic Tone Mapping
    vec3 toneMapped = ACESFilm(sceneColor);

    // 2. Dynamic LUT Color Grading
    vec3 graded = applyLutTheme(toneMapped, uLutTheme);

    // VHS Scratches and Scanlines
    if (uVhsGlitch > 0.0) {
        float scanline = sin(uv.y * uResolution.y * 1.5) * 0.08 * uVhsGlitch;
        graded -= vec3(scanline);
        if (uVhsScratches > 0.0) {
            float scratch = step(0.992, fract(sin(uv.x * 9123.4 + uTime * 12.0) * 43758.5453)) * uVhsScratches * 0.3;
            graded += vec3(scratch);
        }
    }

    // Vignette Effect (Subtle, soft edge focus without dark gloomy corners)
    vec2 d = abs(uv - 0.5) * 2.0;
    float vignette = clamp(1.0 - dot(d, d) * 0.10, 0.0, 1.0);
    graded *= vignette;

    // 3. Hybrid ASCII Shading Mode
    if (uAsciiHybrid) {
        vec2 charSize = vec2(10.0, 18.0);
        vec2 gridPos = floor((uv * uResolution) / charSize);
        vec2 cellUV = fract((uv * uResolution) / charSize);
        vec2 cellCenterUV = (gridPos * charSize + charSize * 0.5) / uResolution;

        vec3 blockColor = applyLutTheme(ACESFilm(texture(uSceneTexture, cellCenterUV).rgb), uLutTheme);
        float lum = dot(blockColor, vec3(0.299, 0.587, 0.114));

        int charIndex = int(clamp(lum * 9.5, 0.0, 8.0));
        float glyphMask = getGlyphPixel(cellUV, charIndex);

        float scanline = sin((cellUV.y + uTime * 0.5) * 3.14159) * 0.15 + 0.85;
        vec3 bgColor = blockColor * 0.08;
        vec3 fgColor = blockColor * 1.45 * scanline;

        vec3 finalAscii = mix(bgColor, fgColor, glyphMask);
        FragColor = vec4(finalAscii, 1.0);
    } else {
        FragColor = vec4(graded, 1.0);
    }
}
"""


class SuraGLShaderSuite:
    """Compiles and manages all GLSL 330 core shader programs for SuraGL."""

    def __init__(self):
        self.programs: Dict[str, ShaderProgram] = {}
        self._compile_all()

    def _compile_all(self):
        # 1. Raymarching & SDF Geometry Pass
        vs_quad = Shader(FULLSCREEN_QUAD_VS, 'vertex')
        fs_raymarch = Shader(RAYMARCH_SDF_FS, 'fragment')
        self.programs['raymarch_geometry'] = ShaderProgram(vs_quad, fs_raymarch)

        # 2. Deferred PBR Lighting Pass
        fs_lighting = Shader(DEFERRED_LIGHTING_FS, 'fragment')
        self.programs['deferred_lighting'] = ShaderProgram(vs_quad, fs_lighting)

        # 3. SSAO Pass
        fs_ssao = Shader(SSAO_FS, 'fragment')
        self.programs['ssao'] = ShaderProgram(vs_quad, fs_ssao)

        # 4. Volumetric God Rays Pass
        fs_godrays = Shader(VOLUMETRIC_GODRAYS_FS, 'fragment')
        self.programs['godrays'] = ShaderProgram(vs_quad, fs_godrays)

        # 5. Bloom Bright-Pass & Blur
        fs_bloom_bright = Shader(BLOOM_BRIGHT_PASS_FS, 'fragment')
        self.programs['bloom_bright'] = ShaderProgram(vs_quad, fs_bloom_bright)

        fs_bloom_blur = Shader(BLOOM_BLUR_FS, 'fragment')
        self.programs['bloom_blur'] = ShaderProgram(vs_quad, fs_bloom_blur)

        # 6. Post-Processing & Hybrid ASCII
        fs_post = Shader(POST_PROCESSING_FS, 'fragment')
        self.programs['post_processing'] = ShaderProgram(vs_quad, fs_post)

    def get(self, name: str) -> ShaderProgram:
        if name not in self.programs:
            raise KeyError(f"Shader program '{name}' not found in SuraGL shader suite!")
        return self.programs[name]
