# -*- coding: utf-8 -*-
"""
SuraScript Studio — World Building & Map Maker Core (2D + 3D).
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides headless, deterministic data structures, editing tools, procedural
generators, pathfinding validation, and multi-format exporters for:
  1. 2D Multi-Layer Tilemap, IntGrid & Entity Level Builder (`World2DProject`)
     - Inspired by LDtk & Tiled workflows: Tile/IntGrid/Entity layers,
       parallax factors, camera bounds, 16-tile & 47-blob autotiling
       (`BitmaskAutotiler`), Flood Fill, Line (Bresenham), Rect, Stamp, Undo/Redo,
       BSP Dungeon / Cellular Automata Cave / Island Biome / Platformer procgen,
       and A* connectivity checks (`Pathfinding2D`).
  2. 3D Heightmap Terrain, Biome Splat, Foliage Scatter & Grid-Snap Scene Builder (`World3DProject`)
     - Inspired by Unity Terrain, Unreal Landscape/Foliage & Godot GridMap:
       Raise/Lower/Flatten/Smooth/Noise/Terrace/Erosion/Ramp/Hole sculpting,
       multi-material splat painting & slope/height auto-biome painting,
       foliage scatter brush, 3D prop/model/NPC/light placement,
       SuraGL skybox/LUT/fog/water/chunk synchronization,
       Wavefront `.obj` mesh export, heightmap `.png` export,
       and verified SuraScript `.ss` code generation.
"""

from __future__ import annotations

import os
import json
import math
import copy
import random
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple, Optional, Any, Set

from surascript.engine.engine2d_pro.world_core import (
    BitmaskAutotiler,
    CellularAutomataCave,
    BSPDungeonGenerator,
    Pathfinding2D,
)


# ==============================================================================
# 1. 2D TILE & ENTITY CATALOG
# ==============================================================================

@dataclass(frozen=True)
class TileDef2D:
    tile_id: int
    glyph: str
    name: str
    color: str
    is_solid: bool
    category: str  # "terrain", "wall", "hazard", "decor"
    autotile: bool = False


TILE_CATALOG_2D: List[TileDef2D] = [
    TileDef2D(0,  " ", "Boşluk (Sil)",   "#0d1117", False, "empty",   False),
    TileDef2D(1,  "#", "Taş Duvar",      "#4c567a", True,  "wall",    True),
    TileDef2D(2,  ".", "Taş Zemin",      "#25293d", False, "terrain", False),
    TileDef2D(3,  ",", "Çimen / Ova",    "#2d6a4f", False, "terrain", True),
    TileDef2D(4,  "~", "Su / Göl",       "#1d6fa5", True,  "hazard",  True),
    TileDef2D(5,  "=", "Ahşap Köprü",    "#8b5a2b", False, "decor",   False),
    TileDef2D(6,  "+", "Kapı (Kilitli)", "#c8963e", True,  "decor",   False),
    TileDef2D(7,  "/", "Açık Kapı",      "#7a5824", False, "decor",   False),
    TileDef2D(8,  ":", "Kum / Patika",   "#c2a878", False, "terrain", True),
    TileDef2D(9,  "^", "Kaya / Dağ",     "#6b705c", True,  "wall",    True),
    TileDef2D(10, "!", "Lav / Tuzak",    "#d62828", False, "hazard",  False),
    TileDef2D(11, "T", "Ağaç / Engel",   "#1b4332", True,  "wall",    False),
    TileDef2D(12, "B", "Tuğla Duvar",    "#9b2226", True,  "wall",    True),
    TileDef2D(13, "I", "Buz Zemin",      "#72efdd", False, "terrain", False),
    TileDef2D(14, "-", "Platform",       "#adb5bd", True,  "wall",    False),
]

TILE_BY_ID: Dict[int, TileDef2D] = {t.tile_id: t for t in TILE_CATALOG_2D}
TILE_BY_GLYPH: Dict[str, TileDef2D] = {t.glyph: t for t in TILE_CATALOG_2D}


@dataclass(frozen=True)
class EntityTypeDef2D:
    kind: str
    glyph: str
    label: str
    color: str
    default_props: Dict[str, Any]
    singleton: bool = False


ENTITY_CATALOG_2D: List[EntityTypeDef2D] = [
    EntityTypeDef2D("PlayerStart", "@", "Oyuncu Başlangıç", "#ffbe0b", {"char": "@", "color": "bright_yellow"}, singleton=True),
    EntityTypeDef2D("EnemySpawn",  "g", "Düşman Doğuş",     "#f85149", {"id": "enemy_1", "name": "Muhafız", "hp": 50, "atk": 10, "behavior": "Guard"}),
    EntityTypeDef2D("NPCSpawn",    "N", "NPC Karakter",     "#3fb950", {"id": "npc_1", "name": "Köylü", "template": "Civilian", "behavior": "Civilian"}),
    EntityTypeDef2D("Chest",       "$", "Hazine Sandığı",   "#ffd700", {"gold": 100, "item": "POTION"}),
    EntityTypeDef2D("Light2D",     "*", "2D Işık Kaynağı",  "#ff9f1c", {"radius": 180, "color": "#ffaa44", "intensity": 1.0, "flicker": True}),
    EntityTypeDef2D("TriggerZone", "Z", "Olay Tetikleyici", "#bc8cff", {"event": "zone_enter", "width": 2, "height": 2}),
    EntityTypeDef2D("Potion",      "H", "Can İksiri",       "#ff4d6d", {"heal": 35}),
    EntityTypeDef2D("Checkpoint",  "C", "Kayıt Noktası",    "#38bdf8", {"checkpoint_id": "cp_1"}),
]

ENTITY_BY_KIND: Dict[str, EntityTypeDef2D] = {e.kind: e for e in ENTITY_CATALOG_2D}


# ==============================================================================
# 2. 2D WORLD DATA STRUCTURES & EDITING OPERATIONS
# ==============================================================================

@dataclass
class MapEntity2D:
    entity_id: str
    kind: str
    col: int
    row: int
    props: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "kind": self.kind,
            "col": self.col,
            "row": self.row,
            "props": dict(self.props),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MapEntity2D":
        return cls(
            entity_id=str(data.get("entity_id", "ent_1")),
            kind=str(data.get("kind", "Chest")),
            col=int(data.get("col", 0)),
            row=int(data.get("row", 0)),
            props=dict(data.get("props", {})),
        )


@dataclass
class MapLayer2D:
    name: str
    layer_type: str = "tile"  # "tile" | "collision" | "decor"
    visible: bool = True
    locked: bool = False
    opacity: float = 1.0
    parallax_x: float = 1.0
    parallax_y: float = 1.0
    autotile: bool = True
    grid: Dict[Tuple[int, int], int] = field(default_factory=dict)

    def set_cell(self, col: int, row: int, tile_id: int) -> None:
        if tile_id <= 0:
            self.grid.pop((col, row), None)
        else:
            self.grid[(col, row)] = int(tile_id)

    def get_cell(self, col: int, row: int) -> int:
        return self.grid.get((col, row), 0)

    def to_dict(self) -> Dict[str, Any]:
        cells = [[c, r, tid] for (c, r), tid in sorted(self.grid.items())]
        return {
            "name": self.name,
            "layer_type": self.layer_type,
            "visible": self.visible,
            "locked": self.locked,
            "opacity": self.opacity,
            "parallax_x": self.parallax_x,
            "parallax_y": self.parallax_y,
            "autotile": self.autotile,
            "cells": cells,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MapLayer2D":
        layer = cls(
            name=str(data.get("name", "main")),
            layer_type=str(data.get("layer_type", "tile")),
            visible=bool(data.get("visible", True)),
            locked=bool(data.get("locked", False)),
            opacity=float(data.get("opacity", 1.0)),
            parallax_x=float(data.get("parallax_x", 1.0)),
            parallax_y=float(data.get("parallax_y", 1.0)),
            autotile=bool(data.get("autotile", True)),
        )
        for item in data.get("cells", []):
            if len(item) >= 3:
                layer.set_cell(int(item[0]), int(item[1]), int(item[2]))
        return layer


@dataclass
class Level2D:
    level_id: str
    name: str
    cols: int = 36
    rows: int = 22
    tile_size: int = 32
    world_x: int = 0
    world_y: int = 0
    ambient_color: str = "#141824"
    ambient_alpha: float = 0.25
    layers: List[MapLayer2D] = field(default_factory=list)
    entities: List[MapEntity2D] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.layers:
            self.layers = [
                MapLayer2D(name="Ground", layer_type="tile", parallax_x=1.0, parallax_y=1.0, autotile=True),
                MapLayer2D(name="Walls", layer_type="collision", parallax_x=1.0, parallax_y=1.0, autotile=True),
                MapLayer2D(name="Decor", layer_type="decor", parallax_x=1.0, parallax_y=1.0, autotile=False),
            ]

    def get_layer(self, name: str) -> Optional[MapLayer2D]:
        for lyr in self.layers:
            if lyr.name == name:
                return lyr
        return self.layers[0] if self.layers else None

    def is_solid_at(self, col: int, row: int) -> bool:
        for lyr in self.layers:
            if not lyr.visible:
                continue
            tid = lyr.get_cell(col, row)
            tdef = TILE_BY_ID.get(tid)
            if tdef and tdef.is_solid:
                return True
        return False

    def get_solid_map(self) -> Dict[Tuple[int, int], bool]:
        solids: Dict[Tuple[int, int], bool] = {}
        for r in range(self.rows):
            for c in range(self.cols):
                solids[(c, r)] = self.is_solid_at(c, r)
        return solids

    def to_ascii_lines(self, include_entities: bool = True) -> List[str]:
        """Flattens visible layers + entities into SuraScript ASCII dungeon lines."""
        canvas = [[" " for _ in range(self.cols)] for _ in range(self.rows)]
        for lyr in self.layers:
            if not lyr.visible:
                continue
            for (c, r), tid in lyr.grid.items():
                if 0 <= c < self.cols and 0 <= r < self.rows and tid > 0:
                    tdef = TILE_BY_ID.get(tid)
                    if tdef:
                        canvas[r][c] = tdef.glyph
        if include_entities:
            for ent in self.entities:
                if 0 <= ent.col < self.cols and 0 <= ent.row < self.rows:
                    edef = ENTITY_BY_KIND.get(ent.kind)
                    if edef:
                        canvas[ent.row][ent.col] = edef.glyph
        return ["".join(row) for row in canvas]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "level_id": self.level_id,
            "name": self.name,
            "cols": self.cols,
            "rows": self.rows,
            "tile_size": self.tile_size,
            "world_x": self.world_x,
            "world_y": self.world_y,
            "ambient_color": self.ambient_color,
            "ambient_alpha": self.ambient_alpha,
            "layers": [l.to_dict() for l in self.layers],
            "entities": [e.to_dict() for e in self.entities],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Level2D":
        lvl = cls(
            level_id=str(data.get("level_id", "level_1")),
            name=str(data.get("name", "Ana Harita")),
            cols=int(data.get("cols", 36)),
            rows=int(data.get("rows", 22)),
            tile_size=int(data.get("tile_size", 32)),
            world_x=int(data.get("world_x", 0)),
            world_y=int(data.get("world_y", 0)),
            ambient_color=str(data.get("ambient_color", "#141824")),
            ambient_alpha=float(data.get("ambient_alpha", 0.25)),
            layers=[MapLayer2D.from_dict(ld) for ld in data.get("layers", [])],
            entities=[MapEntity2D.from_dict(ed) for ed in data.get("entities", [])],
        )
        return lvl


def bresenham_cells(c0: int, r0: int, c1: int, r1: int) -> List[Tuple[int, int]]:
    """Returns integer grid cells along line (c0, r0) -> (c1, r1)."""
    pts: List[Tuple[int, int]] = []
    dc = abs(c1 - c0)
    dr = abs(r1 - r0)
    sc = 1 if c0 < c1 else -1
    sr = 1 if r0 < r1 else -1
    err = dc - dr
    while True:
        pts.append((c0, r0))
        if c0 == c1 and r0 == r1:
            break
        e2 = 2 * err
        if e2 > -dr:
            err -= dr
            c0 += sc
        if e2 < dc:
            err += dc
            r0 += sr
    return pts


class World2DProject:
    """
    Complete multi-level 2D World Builder project with Undo/Redo, painting tools,
    BitmaskAutotiler support, procedural generators, A* connectivity check, and
    SuraScript / JSON / PNG / Tilemap2D export.
    """

    def __init__(self, name: str = "Yeni 2D Dünya", layout_mode: str = "gridvania"):
        self.name = name
        self.layout_mode = layout_mode  # "gridvania" | "free" | "linear"
        self.levels: List[Level2D] = [Level2D("level_1", "Bölüm 1 — Başlangıç")]
        self.active_level_idx: int = 0
        self._undo_stack: List[str] = []
        self._redo_stack: List[str] = []
        self._max_history = 40

    @property
    def active_level(self) -> Level2D:
        self.active_level_idx = max(0, min(self.active_level_idx, len(self.levels) - 1))
        return self.levels[self.active_level_idx]

    @active_level.setter
    def active_level(self, level: Level2D) -> None:
        if not self.levels:
            self.levels = [level]
            self.active_level_idx = 0
        else:
            self.active_level_idx = max(0, min(self.active_level_idx, len(self.levels) - 1))
            self.levels[self.active_level_idx] = level

    # --- Undo / Redo ---
    def push_undo(self) -> None:
        snap = json.dumps(self.to_dict(), ensure_ascii=False)
        if self._undo_stack and self._undo_stack[-1] == snap:
            return
        self._undo_stack.append(snap)
        if len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        cur = json.dumps(self.to_dict(), ensure_ascii=False)
        self._redo_stack.append(cur)
        prev = json.loads(self._undo_stack.pop())
        self._restore_from_dict(prev)
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        cur = json.dumps(self.to_dict(), ensure_ascii=False)
        self._undo_stack.append(cur)
        nxt = json.loads(self._redo_stack.pop())
        self._restore_from_dict(nxt)
        return True

    # --- Painting Tools ---
    def paint_cell(self, layer_name: str, col: int, row: int, tile_id: int, brush_size: int = 1) -> int:
        lvl = self.active_level
        lyr = lvl.get_layer(layer_name)
        if not lyr or lyr.locked:
            return 0
        changed = 0
        half = brush_size // 2
        for dr in range(-half, brush_size - half):
            for dc in range(-half, brush_size - half):
                nc, nr = col + dc, row + dr
                if 0 <= nc < lvl.cols and 0 <= nr < lvl.rows:
                    if lyr.get_cell(nc, nr) != tile_id:
                        lyr.set_cell(nc, nr, tile_id)
                        changed += 1
        return changed

    def paint_line(self, layer_name: str, c0: int, r0: int, c1: int, r1: int, tile_id: int) -> int:
        changed = 0
        for c, r in bresenham_cells(c0, r0, c1, r1):
            changed += self.paint_cell(layer_name, c, r, tile_id, brush_size=1)
        return changed

    def paint_rect(self, layer_name: str, c0: int, r0: int, c1: int, r1: int, tile_id: int, filled: bool = True) -> int:
        lvl = self.active_level
        lyr = lvl.get_layer(layer_name)
        if not lyr or lyr.locked:
            return 0
        min_c, max_c = max(0, min(c0, c1)), min(lvl.cols - 1, max(c0, c1))
        min_r, max_r = max(0, min(r0, r1)), min(lvl.rows - 1, max(r0, r1))
        changed = 0
        for r in range(min_r, max_r + 1):
            for c in range(min_c, max_c + 1):
                if filled or r in (min_r, max_r) or c in (min_c, max_c):
                    if lyr.get_cell(c, r) != tile_id:
                        lyr.set_cell(c, r, tile_id)
                        changed += 1
        return changed

    def flood_fill(self, layer_name: str, col: int, row: int, tile_id: int, contiguous: bool = True) -> int:
        lvl = self.active_level
        lyr = lvl.get_layer(layer_name)
        if not lyr or lyr.locked:
            return 0
        if not (0 <= col < lvl.cols and 0 <= row < lvl.rows):
            return 0
        target = lyr.get_cell(col, row)
        if target == tile_id:
            return 0

        changed = 0
        if not contiguous:
            for r in range(lvl.rows):
                for c in range(lvl.cols):
                    if lyr.get_cell(c, r) == target:
                        lyr.set_cell(c, r, tile_id)
                        changed += 1
            return changed

        queue = [(col, row)]
        visited: Set[Tuple[int, int]] = {(col, row)}
        while queue:
            cc, rr = queue.pop(0)
            lyr.set_cell(cc, rr, tile_id)
            changed += 1
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nc, nr = cc + dc, rr + dr
                if 0 <= nc < lvl.cols and 0 <= nr < lvl.rows and (nc, nr) not in visited:
                    if lyr.get_cell(nc, nr) == target:
                        visited.add((nc, nr))
                        queue.append((nc, nr))
        return changed

    def compute_autotile_mask(self, layer_name: str, col: int, row: int, mode: str = "blob47") -> int:
        lyr = self.active_level.get_layer(layer_name)
        if not lyr:
            return 0
        tid = lyr.get_cell(col, row)
        if tid <= 0:
            return 0
        if mode == "mask16":
            return BitmaskAutotiler.get_4_neighbor_mask(lyr.grid, col, row, tid)
        return BitmaskAutotiler.get_8_neighbor_blob47(lyr.grid, col, row, tid)

    # --- Entities ---
    def place_entity(self, kind: str, col: int, row: int, props: Optional[Dict[str, Any]] = None) -> MapEntity2D:
        lvl = self.active_level
        edef = ENTITY_BY_KIND.get(kind)
        if edef and edef.singleton:
            lvl.entities = [e for e in lvl.entities if e.kind != kind]
        else:
            lvl.entities = [e for e in lvl.entities if not (e.col == col and e.row == row and e.kind == kind)]

        merged = copy.deepcopy(edef.default_props) if edef else {}
        if props:
            merged.update(props)

        idx = len([e for e in lvl.entities if e.kind == kind]) + 1
        eid = f"{kind.lower()}_{idx}"
        if "id" in merged and not props:
            merged["id"] = eid

        ent = MapEntity2D(entity_id=eid, kind=kind, col=col, row=row, props=merged)
        lvl.entities.append(ent)
        return ent

    def remove_entity_at(self, col: int, row: int) -> bool:
        lvl = self.active_level
        before = len(lvl.entities)
        lvl.entities = [e for e in lvl.entities if not (e.col == col and e.row == row)]
        return len(lvl.entities) < before

    # --- Procedural Map Generators ---
    def generate_procedural(self, preset: str, seed: Optional[int] = None) -> None:
        self.push_undo()
        lvl = self.active_level
        w, h = lvl.cols, lvl.rows
        rng = random.Random(seed)

        ground = lvl.get_layer("Ground") or lvl.layers[0]
        walls = lvl.get_layer("Walls") or lvl.layers[min(1, len(lvl.layers) - 1)]
        decor = lvl.get_layer("Decor") or lvl.layers[-1]
        ground.grid.clear()
        walls.grid.clear()
        decor.grid.clear()
        lvl.entities.clear()

        p = preset.lower().strip()
        walkable_cells: List[Tuple[int, int]] = []

        if p in ("bsp_dungeon", "dungeon", "zindan"):
            raw = BSPDungeonGenerator.generate(w, h, min_room_size=5, max_leaf_size=14)
            for r in range(h):
                for c in range(w):
                    ground.set_cell(c, r, 2)  # floor
                    if raw[r][c] == 1:
                        walls.set_cell(c, r, 1)  # stone wall
                    else:
                        walkable_cells.append((c, r))
        elif p in ("cave", "magara", "mağara", "ca"):
            raw = CellularAutomataCave.generate(w, h, fill_prob=0.44, steps=4, seed=seed)
            for r in range(h):
                for c in range(w):
                    ground.set_cell(c, r, 2)
                    if raw[r][c] == 1:
                        walls.set_cell(c, r, 9)  # rock
                    else:
                        walkable_cells.append((c, r))
        elif p in ("island", "ada", "biome", "biyom"):
            cx, cy = w / 2.0, h / 2.0
            rx, ry = max(1.0, w * 0.42), max(1.0, h * 0.42)
            p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
            for r in range(h):
                for c in range(w):
                    dx = (c - cx) / rx
                    dy = (r - cy) / ry
                    dist = math.hypot(dx, dy)
                    noise = 0.18 * math.sin(c * 0.35 + p1) * math.cos(r * 0.35 + p2)
                    val = 1.0 - dist + noise
                    if val < 0.05:
                        ground.set_cell(c, r, 4)  # water
                    elif val < 0.22:
                        ground.set_cell(c, r, 8)  # sand
                        walkable_cells.append((c, r))
                    elif val < 0.70:
                        ground.set_cell(c, r, 3)  # grass
                        walkable_cells.append((c, r))
                        if rng.random() < 0.09:
                            walls.set_cell(c, r, 11)  # tree
                    else:
                        ground.set_cell(c, r, 3)
                        walls.set_cell(c, r, 9)  # mountain rock
        elif p in ("platformer", "platform"):
            ground_y = max(3, h - 3)
            for c in range(w):
                for r in range(ground_y, h):
                    walls.set_cell(c, r, 12 if r == ground_y else 1)
                walkable_cells.append((c, ground_y - 1))
            # Floating platforms
            for _ in range(max(4, w // 7)):
                pw = rng.randint(3, 6)
                px = rng.randint(2, max(2, w - pw - 2))
                py = rng.randint(max(3, ground_y - 9), max(4, ground_y - 3))
                for dx in range(pw):
                    walls.set_cell(px + dx, py, 14)
                walkable_cells.append((px + pw // 2, py - 1))

        # Place starter entities safely on walkable cells
        if walkable_cells:
            start = walkable_cells[0]
            self.place_entity("PlayerStart", start[0], start[1])
            if len(walkable_cells) > 8:
                far = walkable_cells[-1]
                self.place_entity("Chest", far[0], far[1])
                mid = walkable_cells[len(walkable_cells) // 2]
                self.place_entity("EnemySpawn", mid[0], mid[1], {"id": "enemy_1", "name": "Muhafız", "hp": 60, "atk": 12})
                if len(walkable_cells) > 16:
                    qtr = walkable_cells[len(walkable_cells) // 4]
                    self.place_entity("Light2D", qtr[0], qtr[1])

    def validate_astar_connectivity(self) -> Dict[str, Any]:
        """Checks A* reachability from PlayerStart to enemies & chests."""
        lvl = self.active_level
        player = next((e for e in lvl.entities if e.kind == "PlayerStart"), None)
        if not player:
            return {"ok": False, "message": "PlayerStart (@) yerleştirilmedi.", "paths": []}
        solid_grid = lvl.get_solid_map()
        start = (player.col, player.row)
        targets = [e for e in lvl.entities if e.kind in ("Chest", "EnemySpawn", "NPCSpawn", "Checkpoint")]
        if not targets:
            return {"ok": True, "message": "PlayerStart hazır (hedef varlık eklenmedi).", "paths": []}

        paths: List[List[Tuple[int, int]]] = []
        unreachable: List[str] = []
        for t in targets:
            goal = (t.col, t.row)
            path = Pathfinding2D.find_path(solid_grid, start, goal)
            if path:
                paths.append(path)
            elif start != goal:
                unreachable.append(f"{t.kind}({t.col},{t.row})")

        if unreachable:
            return {
                "ok": False,
                "message": f"Ulaşılamayan hedef(ler): {', '.join(unreachable)}",
                "paths": paths,
            }
        return {
            "ok": True,
            "message": f"Tüm hedefler ({len(paths)}) A* ile erişilebilir.",
            "paths": paths,
        }

    # --- Serialization & Exports ---
    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "surascript.world2d.v1",
            "name": self.name,
            "layout_mode": self.layout_mode,
            "active_level_idx": self.active_level_idx,
            "levels": [l.to_dict() for l in self.levels],
        }

    def _restore_from_dict(self, data: Dict[str, Any]) -> None:
        self.name = str(data.get("name", self.name))
        self.layout_mode = str(data.get("layout_mode", "gridvania"))
        lvls = [Level2D.from_dict(ld) for ld in data.get("levels", [])]
        if lvls:
            self.levels = lvls
        self.active_level_idx = max(0, min(int(data.get("active_level_idx", 0)), len(self.levels) - 1))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "World2DProject":
        proj = cls(name=str(data.get("name", "Dünya")), layout_mode=str(data.get("layout_mode", "gridvania")))
        proj._restore_from_dict(data)
        return proj

    def save_json(self, path: str) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        return os.path.abspath(path)

    @classmethod
    def load_json(cls, path: str) -> "World2DProject":
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def build_runtime_tilemap(self) -> Any:
        """Builds a real runtime `Tilemap2D` instance from active level."""
        from surascript.engine.engine_2d import Tilemap2D
        lvl = self.active_level
        ascii_str = "\n".join(lvl.to_ascii_lines(include_entities=False))
        tm = Tilemap2D.from_ascii(ascii_str, tile_size=lvl.tile_size)
        return tm

    def export_surascript(self, level_idx: Optional[int] = None) -> str:
        """Generates verified, ready-to-run SuraScript dot-notation code."""
        lvl = self.levels[level_idx] if level_idx is not None else self.active_level
        safe_id = "".join(c if c.isalnum() or c == "_" else "_" for c in lvl.level_id.lower()) or "world_map"
        width_px = lvl.cols * lvl.tile_size
        height_px = lvl.rows * lvl.tile_size
        ascii_lines = lvl.to_ascii_lines(include_entities=False)
        escaped_ascii = "\\n".join(ascii_lines)

        lines = [
            "// ==============================================================================",
            f"// SuraScript 2D World Builder Çıktısı: {self.name} — {lvl.name}",
            f"// Boyut: {lvl.cols}x{lvl.rows} karo ({lvl.tile_size}px) | Katmanlar: {len(lvl.layers)}",
            "// ==============================================================================",
            "",
            f'.engine2d.init/1280/720/"{self.name} - {lvl.name}"',
            f".engine2d.clear/{lvl.ambient_color}",
            f".camera2d.bounds/0/0/{width_px}/{height_px}",
            "",
            "// 1. Harita Karoları & Çarpışma Verisi",
            f'.tilemap.from_ascii/{safe_id}/"{escaped_ascii}"/{lvl.tile_size}',
            f'.assets.register.map/{safe_id}/"{escaped_ascii}"',
        ]

        # Ambient 2D Light
        lines.append(f".light2d.ambient/{lvl.ambient_color}/{lvl.ambient_alpha:.2f}")

        # Entities
        lines.append("")
        lines.append("// 2. Yerleştirilen Varlıklar, Işıklar, Düşmanlar & NPC'ler")
        player_ent = next((e for e in lvl.entities if e.kind == "PlayerStart"), None)
        if player_ent:
            p_color = player_ent.props.get("color", "bright_yellow")
            lines.append(f".surascriptengine.spawn.moveable.player2d/{player_ent.col}/{player_ent.row}/@/{p_color}")
            lines.append(f".camera2d.pos/{player_ent.col * lvl.tile_size}/{player_ent.row * lvl.tile_size}")
        else:
            lines.append(".surascriptengine.spawn.moveable.player2d/2/2/@/bright_yellow")

        for ent in lvl.entities:
            if ent.kind == "PlayerStart":
                continue
            wx = ent.col * lvl.tile_size + lvl.tile_size // 2
            wy = ent.row * lvl.tile_size + lvl.tile_size // 2
            if ent.kind == "EnemySpawn":
                eid = ent.props.get("id", ent.entity_id)
                ename = ent.props.get("name", "Muhafız")
                hp = int(ent.props.get("hp", 50))
                atk = int(ent.props.get("atk", 10))
                bt = ent.props.get("behavior", "")
                lines.append(f'.enemy.spawn/{eid}/"{ename}"/{ent.col}/{ent.row}/{hp}/{atk}')
                if bt:
                    lines.append(f".behavior.tree.bind/{eid}/{bt}")
            elif ent.kind == "NPCSpawn":
                nid = ent.props.get("id", ent.entity_id)
                nname = ent.props.get("name", "Köylü")
                tpl = ent.props.get("template", "Civilian")
                bt = ent.props.get("behavior", "")
                lines.append(f'.npc.create/{nid}/"{nname}"/{tpl}')
                if bt:
                    lines.append(f".behavior.tree.bind/{nid}/{bt}")
            elif ent.kind == "Light2D":
                rad = int(ent.props.get("radius", 180))
                col = ent.props.get("color", "#ffaa44")
                inten = float(ent.props.get("intensity", 1.0))
                flk = str(bool(ent.props.get("flicker", True))).lower()
                lines.append(f".light2d.point/{wx}/{wy}/{rad}/{col}/{inten}/{flk}")
            elif ent.kind == "Chest":
                gold = int(ent.props.get("gold", 100))
                lines.append(f"// Sandık ({ent.col}, {ent.row}) -> Ödül: {gold} Altın")

        lines.extend([
            "",
            "// 3. Sahneyi ve Tilemap Haritasını Çiz",
            f".tilemap.draw/{safe_id}",
            ".engine2d.render",
            f'.gameplay.log/"2D Dünya yüklendi: {lvl.name} ({lvl.cols}x{lvl.rows})"',
        ])
        return "\n".join(lines)

    def export_png(self, path: str, scale: int = 16) -> str:
        """Exports active 2D level top-down render to a PNG image."""
        from PIL import Image, ImageDraw
        lvl = self.active_level
        img = Image.new("RGB", (lvl.cols * scale, lvl.rows * scale), "#0d1117")
        draw = ImageDraw.Draw(img)
        for lyr in lvl.layers:
            if not lyr.visible:
                continue
            for (c, r), tid in lyr.grid.items():
                tdef = TILE_BY_ID.get(tid)
                if tdef and tid > 0:
                    x0, y0 = c * scale, r * scale
                    draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=tdef.color)
        for ent in lvl.entities:
            edef = ENTITY_BY_KIND.get(ent.kind)
            col = edef.color if edef else "#ffffff"
            x0, y0 = ent.col * scale + 2, ent.row * scale + 2
            draw.ellipse([x0, y0, x0 + scale - 5, y0 + scale - 5], fill=col)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        img.save(path)
        return os.path.abspath(path)


# ==============================================================================
# 3. 3D WORLD, HEIGHTMAP TERRAIN, SPLAT, FOLIAGE & PROP SCENE MODEL
# ==============================================================================

SPLAT_MATERIALS_3D: List[Tuple[int, str, str]] = [
    (0, "Çayır (Grass)",      "#3a7d44"),
    (1, "Kaya (Rock)",        "#6c757d"),
    (2, "Kum (Sand)",         "#d4a373"),
    (3, "Kar (Snow)",         "#e9ecef"),
    (4, "Taş Yol (Cobble)",   "#8d6e63"),
    (5, "Su Yatağı (Bed)",    "#1d4e89"),
]

OBJECT_3D_CATALOG: List[Tuple[str, str, str, float]] = [
    ("tree_pine",   "🌲 Çam Ağacı",      "#2d6a4f", 1.0),
    ("tree_oak",    "🌳 Meşe Ağacı",     "#40916c", 1.0),
    ("rock",        "🪨 Kaya / Taş",     "#7f8c8d", 1.0),
    ("bush",        "🌿 Çalı / Bitki",   "#52b788", 0.7),
    ("house",       "🏠 Ev / Kulübe",    "#bc6c25", 1.5),
    ("tower",       "🗼 Gözetleme Kulesi","#adb5bd", 2.0),
    ("pillar",      "🏛️ Antik Sütun",    "#ced4da", 1.2),
    ("crate",       "📦 Sandık / Kutu",  "#dda15e", 0.8),
    ("torch",       "🔥 Meşale + Işık",  "#ff9f1c", 1.0),
    ("light_point", "💡 3D PBR Işık",    "#ffe066", 1.0),
    ("player_spawn","🧭 Oyuncu Başlangıç","#00e5ff", 1.0),
    ("npc_spawn",   "🧑 3D NPC",         "#3fb950", 1.0),
    ("enemy_spawn", "👹 3D Düşman",      "#f85149", 1.0),
    ("custom_model","🧊 Özel 3D Model",  "#a371f7", 1.0),
]


def _value_noise_2d(x: float, z: float, seed: int = 42) -> float:
    """Deterministic smooth 2D value noise in [-1, 1] without external deps."""
    xi = math.floor(x)
    zi = math.floor(z)
    xf = x - xi
    zf = z - zi

    def h(ix: int, iz: int) -> float:
        n = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0x7FFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF
        return ((n & 0xFFFF) / 32767.5) - 1.0

    def smooth(t: float) -> float:
        return t * t * (3.0 - 2.0 * t)

    u = smooth(xf)
    v = smooth(zf)
    a = h(xi, zi)
    b = h(xi + 1, zi)
    c = h(xi, zi + 1)
    d = h(xi + 1, zi + 1)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def _fbm_noise_2d(x: float, z: float, octaves: int = 4, seed: int = 42) -> float:
    total = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for _ in range(octaves):
        total += _value_noise_2d(x * freq, z * freq, seed) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return total / max(1e-6, norm)


@dataclass
class World3DObject:
    obj_id: str
    kind: str
    x: float
    y: float
    z: float
    yaw: float = 0.0
    scale: float = 1.0
    model_path: str = ""
    color: str = "#ffffff"
    props: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "World3DObject":
        return cls(
            obj_id=str(data.get("obj_id", "obj_1")),
            kind=str(data.get("kind", "rock")),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            z=float(data.get("z", 0.0)),
            yaw=float(data.get("yaw", 0.0)),
            scale=float(data.get("scale", 1.0)),
            model_path=str(data.get("model_path", "")),
            color=str(data.get("color", "#ffffff")),
            props=dict(data.get("props", {})),
        )


class TerrainHeightmap3D:
    """Heightmap terrain grid supporting Unity/Unreal-style sculpting, holes & biome splats."""

    def __init__(self, cols: int = 40, rows: int = 40, cell_size: float = 2.0):
        self.cols = max(8, int(cols))
        self.rows = max(8, int(rows))
        self.cell_size = max(0.5, float(cell_size))
        self.heights: List[List[float]] = [[0.0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.splats: List[List[int]] = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.holes: List[List[bool]] = [[False for _ in range(self.cols)] for _ in range(self.rows)]

    @property
    def world_width(self) -> float:
        return (self.cols - 1) * self.cell_size

    @property
    def world_depth(self) -> float:
        return (self.rows - 1) * self.cell_size

    def grid_to_world(self, gx: int, gz: int) -> Tuple[float, float]:
        wx = (gx - (self.cols - 1) * 0.5) * self.cell_size
        wz = (gz - (self.rows - 1) * 0.5) * self.cell_size
        return wx, wz

    def world_to_grid_float(self, wx: float, wz: float) -> Tuple[float, float]:
        gx = wx / self.cell_size + (self.cols - 1) * 0.5
        gz = wz / self.cell_size + (self.rows - 1) * 0.5
        return gx, gz

    def get_height_at(self, wx: float, wz: float) -> float:
        gx, gz = self.world_to_grid_float(wx, wz)
        x0 = max(0, min(self.cols - 2, int(math.floor(gx))))
        z0 = max(0, min(self.rows - 2, int(math.floor(gz))))
        tx = max(0.0, min(1.0, gx - x0))
        tz = max(0.0, min(1.0, gz - z0))
        h00 = self.heights[z0][x0]
        h10 = self.heights[z0][x0 + 1]
        h01 = self.heights[z0 + 1][x0]
        h11 = self.heights[z0 + 1][x0 + 1]
        return (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz

    def get_slope_at(self, gx: int, gz: int) -> float:
        gx = max(1, min(self.cols - 2, gx))
        gz = max(1, min(self.rows - 2, gz))
        dx = (self.heights[gz][gx + 1] - self.heights[gz][gx - 1]) / (2.0 * self.cell_size)
        dz = (self.heights[gz + 1][gx] - self.heights[gz - 1][gx]) / (2.0 * self.cell_size)
        return math.hypot(dx, dz)

    @staticmethod
    def _falloff_weight(dist: float, radius: float, falloff: str) -> float:
        if dist >= radius or radius <= 1e-6:
            return 0.0
        t = 1.0 - (dist / radius)
        if falloff == "linear":
            return t
        if falloff == "constant":
            return 1.0
        return t * t * (3.0 - 2.0 * t)  # smoothstep

    def apply_brush(
        self,
        wx: float,
        wz: float,
        brush_type: str,
        radius: float = 8.0,
        strength: float = 0.8,
        falloff: str = "smooth",
        target_height: Optional[float] = None,
        splat_id: int = 0,
        ramp_start: Optional[Tuple[float, float, float]] = None,
    ) -> int:
        """Applies sculpt, splat, or hole painting around world position (wx, wz)."""
        cx, cz = self.world_to_grid_float(wx, wz)
        rad_cells = max(1.0, radius / self.cell_size)
        min_x = max(0, int(math.floor(cx - rad_cells)))
        max_x = min(self.cols - 1, int(math.ceil(cx + rad_cells)))
        min_z = max(0, int(math.floor(cz - rad_cells)))
        max_z = min(self.rows - 1, int(math.ceil(cz + rad_cells)))

        if target_height is None:
            target_height = self.get_height_at(wx, wz)

        modified = 0
        smooth_copy = [row[:] for row in self.heights] if brush_type in ("smooth", "erosion") else None

        for gz in range(min_z, max_z + 1):
            for gx in range(min_x, max_x + 1):
                px, pz = self.grid_to_world(gx, gz)
                dist = math.hypot(px - wx, pz - wz)
                w = self._falloff_weight(dist, radius, falloff)
                if w <= 0.0:
                    continue

                if brush_type == "raise":
                    self.heights[gz][gx] += strength * w
                elif brush_type == "lower":
                    self.heights[gz][gx] -= strength * w
                elif brush_type == "flatten":
                    cur = self.heights[gz][gx]
                    alpha = min(1.0, strength * w * 0.5)
                    self.heights[gz][gx] = cur + (target_height - cur) * alpha
                elif brush_type == "smooth" and smooth_copy is not None:
                    acc, cnt = 0.0, 0
                    for nz in range(max(0, gz - 1), min(self.rows, gz + 2)):
                        for nx in range(max(0, gx - 1), min(self.cols, gx + 2)):
                            acc += smooth_copy[nz][nx]
                            cnt += 1
                    avg = acc / max(1, cnt)
                    alpha = min(1.0, strength * w * 0.6)
                    self.heights[gz][gx] += (avg - self.heights[gz][gx]) * alpha
                elif brush_type == "noise":
                    nval = _fbm_noise_2d(px * 0.14, pz * 0.14, octaves=4)
                    self.heights[gz][gx] += nval * strength * w * 1.4
                elif brush_type == "terrace":
                    step = max(0.5, 1.5)
                    snapped = round(self.heights[gz][gx] / step) * step
                    alpha = min(1.0, strength * w * 0.55)
                    self.heights[gz][gx] += (snapped - self.heights[gz][gx]) * alpha
                elif brush_type == "erosion" and smooth_copy is not None:
                    # Simple thermal/talus erosion: slide excess steep height to lower neighbors
                    h_here = smooth_copy[gz][gx]
                    min_n = h_here
                    for nz in range(max(0, gz - 1), min(self.rows, gz + 2)):
                        for nx in range(max(0, gx - 1), min(self.cols, gx + 2)):
                            if smooth_copy[nz][nx] < min_n:
                                min_n = smooth_copy[nz][nx]
                    diff = h_here - min_n
                    if diff > 0.35:
                        self.heights[gz][gx] -= diff * 0.25 * min(1.0, strength) * w
                elif brush_type == "ramp" and ramp_start is not None:
                    sx, sz, sh = ramp_start
                    dx, dz = wx - sx, wz - sz
                    seg_len2 = dx * dx + dz * dz
                    if seg_len2 > 1e-4:
                        t = max(0.0, min(1.0, ((px - sx) * dx + (pz - sz) * dz) / seg_len2))
                        ramp_h = sh + (target_height - sh) * t
                        alpha = min(1.0, strength * w * 0.7)
                        self.heights[gz][gx] += (ramp_h - self.heights[gz][gx]) * alpha
                elif brush_type == "splat":
                    self.splats[gz][gx] = int(splat_id)
                elif brush_type == "hole":
                    self.holes[gz][gx] = True
                elif brush_type == "unhole":
                    self.holes[gz][gx] = False
                modified += 1
        return modified

    def auto_paint_biomes(self, water_level: float = 0.0) -> None:
        """Automatically paints grass, rock, sand, snow & water-bed splats from elevation & slope."""
        for gz in range(self.rows):
            for gx in range(self.cols):
                h = self.heights[gz][gx]
                slope = self.get_slope_at(gx, gz)
                if h < water_level - 0.3:
                    self.splats[gz][gx] = 5  # water bed
                elif h < water_level + 0.7:
                    self.splats[gz][gx] = 2  # sand / shore
                elif slope > 0.75:
                    self.splats[gz][gx] = 1  # cliff rock
                elif h > 9.0:
                    self.splats[gz][gx] = 3  # snow peak
                else:
                    self.splats[gz][gx] = 0  # grass

    def generate_preset(self, preset: str, water_level: float = 0.0, seed: int = 42) -> None:
        p = preset.lower().strip()
        for gz in range(self.rows):
            for gx in range(self.cols):
                self.holes[gz][gx] = False
                wx, wz = self.grid_to_world(gx, gz)
                n1 = _fbm_noise_2d(wx * 0.055, wz * 0.055, octaves=4, seed=seed)
                n2 = _fbm_noise_2d(wx * 0.12, wz * 0.12, octaves=3, seed=seed + 17)
                if p in ("alpine_peaks", "mountain", "daglar", "dağlar"):
                    ridge = 1.0 - abs(n1)
                    self.heights[gz][gx] = ridge * 13.0 + n2 * 2.5 - 2.0
                elif p in ("archipelago_island", "island", "ada"):
                    dist = math.hypot(wx / max(1.0, self.world_width * 0.48), wz / max(1.0, self.world_depth * 0.48))
                    falloff = max(0.0, 1.0 - dist * dist)
                    self.heights[gz][gx] = falloff * (7.5 + n1 * 5.0) - 2.2
                elif p in ("canyon_valley", "canyon", "kanyon"):
                    river = abs(wz + math.sin(wx * 0.09) * 8.0)
                    canyon_wall = min(1.0, river / 10.0)
                    stepped = round((canyon_wall * 10.0 + n2 * 1.5) * 0.6) / 0.6
                    self.heights[gz][gx] = stepped - 1.5
                elif p in ("flat", "duz", "düz"):
                    self.heights[gz][gx] = 0.0
                else:  # rolling_meadow
                    self.heights[gz][gx] = n1 * 4.5 + n2 * 1.2 + 1.0
        self.auto_paint_biomes(water_level=water_level)

    def export_obj(self, path: str) -> str:
        """Exports the 3D terrain mesh as a real Wavefront .obj file (respecting painted holes)."""
        lines = [
            f"# SuraScript World Builder 3D Terrain ({self.cols}x{self.rows})",
            "o SuraTerrain3D",
        ]
        # Vertices & UVs
        for gz in range(self.rows):
            for gx in range(self.cols):
                wx, wz = self.grid_to_world(gx, gz)
                wy = self.heights[gz][gx]
                lines.append(f"v {wx:.4f} {wy:.4f} {wz:.4f}")
                u = gx / max(1, self.cols - 1)
                v = gz / max(1, self.rows - 1)
                lines.append(f"vt {u:.4f} {v:.4f}")

        # Faces (2 triangles per quad, skipping cave holes)
        for gz in range(self.rows - 1):
            for gx in range(self.cols - 1):
                if (
                    self.holes[gz][gx] or self.holes[gz][gx + 1]
                    or self.holes[gz + 1][gx] or self.holes[gz + 1][gx + 1]
                ):
                    continue
                i0 = gz * self.cols + gx + 1
                i1 = i0 + 1
                i2 = (gz + 1) * self.cols + gx + 1
                i3 = i2 + 1
                lines.append(f"f {i0}/{i0} {i2}/{i2} {i1}/{i1}")
                lines.append(f"f {i1}/{i1} {i2}/{i2} {i3}/{i3}")

        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return os.path.abspath(path)

    def export_heightmap_png(self, path: str) -> str:
        """Exports terrain heightmap as grayscale PNG."""
        from PIL import Image
        flat = [h for row in self.heights for h in row]
        mn, mx = min(flat), max(flat)
        span = max(1e-5, mx - mn)
        img = Image.new("L", (self.cols, self.rows))
        pixels = img.load()
        for gz in range(self.rows):
            for gx in range(self.cols):
                val = int(((self.heights[gz][gx] - mn) / span) * 255)
                pixels[gx, gz] = max(0, min(255, val))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        img.save(path)
        return os.path.abspath(path)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cols": self.cols,
            "rows": self.rows,
            "cell_size": self.cell_size,
            "heights": [[round(h, 4) for h in row] for row in self.heights],
            "splats": [row[:] for row in self.splats],
            "holes": [row[:] for row in self.holes],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TerrainHeightmap3D":
        t = cls(
            cols=int(data.get("cols", 40)),
            rows=int(data.get("rows", 40)),
            cell_size=float(data.get("cell_size", 2.0)),
        )
        if "heights" in data and len(data["heights"]) == t.rows:
            t.heights = [[float(v) for v in row] for row in data["heights"]]
        if "splats" in data and len(data["splats"]) == t.rows:
            t.splats = [[int(v) for v in row] for row in data["splats"]]
        if "holes" in data and len(data["holes"]) == t.rows:
            t.holes = [[bool(v) for v in row] for row in data["holes"]]
        return t


class World3DProject:
    """Complete 3D World, Terrain, Foliage Scatter, Chunk & SuraGL Scene Project."""

    def __init__(self, name: str = "Yeni 3D Dünya", cols: int = 40, rows: int = 40):
        self.name = name
        self.biome = "meadow"        # meadow | alpine | autumn | canyon
        self.skybox = "day"          # day | sunset | night | cyberpunk
        self.lut = "natural"         # natural | dungeon_amber | cyberpunk | matrix | noir
        self.water_level = 0.0
        self.render_distance = 64
        self.fog_color = [0.64, 0.78, 0.92]
        self.fog_density = 0.006
        self.grid_snap = 2.0
        self.terrain = TerrainHeightmap3D(cols=cols, rows=rows, cell_size=2.0)
        self.terrain.generate_preset("rolling_meadow", water_level=self.water_level)
        self.objects: List[World3DObject] = []
        self._undo_stack: List[str] = []
        self._redo_stack: List[str] = []
        self._max_history = 30

    def push_undo(self) -> None:
        snap = json.dumps(self.to_dict(), ensure_ascii=False)
        if self._undo_stack and self._undo_stack[-1] == snap:
            return
        self._undo_stack.append(snap)
        if len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append(json.dumps(self.to_dict(), ensure_ascii=False))
        self._restore_from_dict(json.loads(self._undo_stack.pop()))
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append(json.dumps(self.to_dict(), ensure_ascii=False))
        self._restore_from_dict(json.loads(self._redo_stack.pop()))
        return True

    def place_object(
        self,
        kind: str,
        wx: float,
        wz: float,
        snap: bool = True,
        yaw: float = 0.0,
        scale: Optional[float] = None,
        model_path: str = "",
        props: Optional[Dict[str, Any]] = None,
    ) -> World3DObject:
        if snap and self.grid_snap > 0:
            wx = round(wx / self.grid_snap) * self.grid_snap
            wz = round(wz / self.grid_snap) * self.grid_snap
        wy = self.terrain.get_height_at(wx, wz)

        cat = next((c for c in OBJECT_3D_CATALOG if c[0] == kind), None)
        def_color = cat[2] if cat else "#ffffff"
        def_scale = scale if scale is not None else (cat[3] if cat else 1.0)

        if kind == "player_spawn":
            self.objects = [o for o in self.objects if o.kind != "player_spawn"]

        idx = len(self.objects) + 1
        obj = World3DObject(
            obj_id=f"{kind}_{idx}",
            kind=kind,
            x=round(wx, 3),
            y=round(wy, 3),
            z=round(wz, 3),
            yaw=round(yaw, 2),
            scale=round(def_scale, 3),
            model_path=model_path,
            color=def_color,
            props=dict(props or {}),
        )
        self.objects.append(obj)
        return obj

    def scatter_foliage(
        self,
        wx: float,
        wz: float,
        radius: float = 10.0,
        kind: str = "tree_pine",
        count: int = 8,
        max_slope: float = 0.85,
        avoid_water: bool = True,
        seed: Optional[int] = None,
    ) -> List[World3DObject]:
        """Unreal/Unity-style Foliage Scatter brush respecting water level and slope."""
        rng = random.Random(seed)
        added: List[World3DObject] = []
        for _ in range(count * 2):
            if len(added) >= count:
                break
            ang = rng.uniform(0.0, math.tau)
            dist = radius * math.sqrt(rng.random())
            px = wx + math.cos(ang) * dist
            pz = wz + math.sin(ang) * dist
            gx_f, gz_f = self.terrain.world_to_grid_float(px, pz)
            gx, gz = int(round(gx_f)), int(round(gz_f))
            if not (0 <= gx < self.terrain.cols and 0 <= gz < self.terrain.rows):
                continue
            if self.terrain.holes[gz][gx]:
                continue
            py = self.terrain.get_height_at(px, pz)
            if avoid_water and py < self.water_level + 0.15:
                continue
            if self.terrain.get_slope_at(gx, gz) > max_slope:
                continue
            obj = self.place_object(
                kind=kind,
                wx=px,
                wz=pz,
                snap=False,
                yaw=rng.uniform(0.0, 360.0),
                scale=rng.uniform(0.75, 1.35),
            )
            added.append(obj)
        return added

    def remove_objects_near(self, wx: float, wz: float, radius: float = 2.5) -> int:
        before = len(self.objects)
        self.objects = [o for o in self.objects if math.hypot(o.x - wx, o.z - wz) > radius]
        return before - len(self.objects)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "surascript.world3d.v1",
            "name": self.name,
            "biome": self.biome,
            "skybox": self.skybox,
            "lut": self.lut,
            "water_level": self.water_level,
            "render_distance": self.render_distance,
            "fog_color": list(self.fog_color),
            "fog_density": self.fog_density,
            "grid_snap": self.grid_snap,
            "terrain": self.terrain.to_dict(),
            "objects": [o.to_dict() for o in self.objects],
        }

    def _restore_from_dict(self, data: Dict[str, Any]) -> None:
        self.name = str(data.get("name", self.name))
        self.biome = str(data.get("biome", "meadow"))
        self.skybox = str(data.get("skybox", "day"))
        self.lut = str(data.get("lut", "natural"))
        self.water_level = float(data.get("water_level", 0.0))
        self.render_distance = int(data.get("render_distance", 64))
        self.fog_color = [float(c) for c in data.get("fog_color", [0.45, 0.58, 0.72])]
        self.fog_density = float(data.get("fog_density", 0.015))
        self.grid_snap = float(data.get("grid_snap", 2.0))
        if "terrain" in data:
            self.terrain = TerrainHeightmap3D.from_dict(data["terrain"])
        self.objects = [World3DObject.from_dict(od) for od in data.get("objects", [])]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "World3DProject":
        p = cls(name=str(data.get("name", "3D Dünya")))
        p._restore_from_dict(data)
        return p

    def save_json(self, path: str) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        return os.path.abspath(path)

    @classmethod
    def load_json(cls, path: str) -> "World3DProject":
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def export_surascript(self, terrain_obj_path: Optional[str] = None) -> str:
        """Generates verified SuraGL 3D World Building script."""
        import base64
        import zlib

        chunk_id = "".join(c if c.isalnum() or c == "_" else "_" for c in self.name.lower()) or "world_3d"
        fc = f"{self.fog_color[0]:.2f},{self.fog_color[1]:.2f},{self.fog_color[2]:.2f}"
        player = next((o for o in self.objects if o.kind == "player_spawn"), None)
        cam_x = player.x if player else 0.0
        ground_h = self.terrain.get_height_at(cam_x, (player.z + 10.0) if player else 14.0)
        cam_y = max((player.y if player else 0.0), ground_h) + 12.0
        cam_z = (player.z + 16.0) if player else 18.0

        # Pack terrain heightmap + splat palette safely into base64 for GPU custom_world renderer
        t_rows = len(self.terrain.heights)
        t_cols = len(self.terrain.heights[0]) if t_rows > 0 else 0
        flat_h = [round(float(v), 2) for row in self.terrain.heights for v in row]
        flat_s = [int(v) for row in self.terrain.splats for v in row]
        payload = json.dumps({"h": flat_h, "s": flat_s}, separators=(",", ":")).encode("utf-8")
        b64_terrain = base64.urlsafe_b64encode(zlib.compress(payload, level=6)).decode("ascii")

        lines = [
            "// ==============================================================================",
            f"// SuraScript 3D World Builder Çıktısı: {self.name}",
            f"// Biyom: {self.biome} | Gökyüzü: {self.skybox} | Obje Sayısı: {len(self.objects)}",
            "// ==============================================================================",
            "",
            f'.suragl.init/1280/720/"{self.name}"',
            ".suragl.set.scene_mode/custom_world",
            f".suragl.set.skybox/{self.skybox}",
            f".suragl.set.lut/{self.lut}",
            f".suragl.set.fog/{fc}/{self.fog_density:.3f}",
            f".suragl.set.camera/{cam_x:.2f}/{cam_y:.2f}/{cam_z:.2f}/-22.0/-90.0",
            "",
            "// 1. Gerçek Arazi Yükseklik & Materyal Verisi (Custom World GPU Shader)",
            f".suragl.world.set_terrain/{t_cols}/{t_rows}/{self.terrain.world_width:.1f}/{self.terrain.world_depth:.1f}/{self.water_level:.2f}/{b64_terrain}",
        ]

        if terrain_obj_path:
            clean_obj = terrain_obj_path.replace("\\", "/")
            lines.extend([
                "",
                "// 2. Özel Yontulmuş Arazi Mesh'i (Terrain .OBJ)",
                f'.model.import/terrain_mesh/"{clean_obj}"',
                ".model.spawn/world_terrain/terrain_mesh/0.0/0.0/0.0",
            ])

        lines.extend([
            "",
            "// 3. Sahne Işıkları, Nesneler, NPC & Düşmanlar",
            ".suragl.add.light/sun_main/15.0/30.0/12.0/1.0/0.96/0.88/4.5/80.0",
        ])

        for o in self.objects:
            if o.kind == "player_spawn":
                lines.append(f".surascriptengine.spawn.moveable.player3d/{o.x:.2f}/{o.y + 1.8:.2f}/{o.z:.2f}")
            elif o.kind in ("light_point", "torch"):
                lines.append(f".suragl.add.light/{o.obj_id}/{o.x:.2f}/{o.y + 1.5:.2f}/{o.z:.2f}/1.0/0.68/0.25/3.5/14.0")
            elif o.kind == "npc_spawn":
                tpl = o.props.get("template", "Civilian")
                nname = o.props.get("name", o.obj_id)
                lines.append(f'.npc.create/{o.obj_id}/"{nname}"/{tpl}')
                bt = o.props.get("behavior", "")
                if bt:
                    lines.append(f".behavior.tree.bind/{o.obj_id}/{bt}")
            elif o.kind == "enemy_spawn":
                ename = o.props.get("name", o.obj_id)
                hp = int(o.props.get("hp", 60))
                atk = int(o.props.get("atk", 12))
                lines.append(f'.enemy.spawn/{o.obj_id}/"{ename}"/{int(o.x)}/{int(o.z)}/{hp}/{atk}')
            elif o.kind == "custom_model" and o.model_path:
                clean_m = o.model_path.replace("\\", "/")
                lines.append(f'.model.spawn/{o.obj_id}/"{clean_m}"/{o.x:.2f}/{o.y:.2f}/{o.z:.2f}')
                if abs(o.yaw) > 0.01:
                    lines.append(f".model.rotate/{o.obj_id}/{o.yaw:.1f}/0.0/0.0")
                if abs(o.scale - 1.0) > 0.01:
                    lines.append(f".model.scale/{o.obj_id}/{o.scale:.2f}")
            else:
                lines.append(f".model.spawn/{o.obj_id}/{o.kind}/{o.x:.2f}/{o.y:.2f}/{o.z:.2f}")
                if abs(o.yaw) > 0.01:
                    lines.append(f".model.rotate/{o.obj_id}/{o.yaw:.1f}/0.0/0.0")
                if abs(o.scale - 1.0) > 0.01:
                    lines.append(f".model.scale/{o.obj_id}/{o.scale:.2f}")

        lines.extend([
            "",
            f'.gameplay.log/"3D Dünya hazır: {self.name} ({self.biome} / {self.skybox})"',
            ".suragl.run.loop",
        ])
        return "\n".join(lines)
