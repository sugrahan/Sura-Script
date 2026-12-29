# -*- coding: utf-8 -*-
"""
Sura Asset Pipeline — Procedural 3D Assets & PBR Texture Synthesis.
Generates ready-to-load `.obj` + `.mtl` meshes paired with PBR texture maps
(albedo, normal, roughness, metallic PNGs) for buildings, roads/sidewalks,
vehicles, and street environment props without external paid tools.
"""

from __future__ import annotations

import math
import os
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image


def generate_pbr_texture_set(
    output_dir: str,
    stem: str,
    base_rgb: Tuple[int, int, int] = (140, 130, 120),
    roughness_val: float = 0.65,
    metallic_val: float = 0.05,
    size: int = 128,
    pattern: str = "grid",
) -> Dict[str, str]:
    """Synthesizes deterministic POT PBR texture maps (albedo, normal, roughness, metallic)."""
    os.makedirs(output_dir, exist_ok=True)
    y_idx, x_idx = np.mgrid[0:size, 0:size]
    if pattern == "brick":
        mortar = ((y_idx % 16) < 2) | (((x_idx + (y_idx // 16 % 2) * 16) % 32) < 2)
        noise = np.where(mortar, -28.0, ((x_idx * 13 + y_idx * 7) % 19) - 9.0)
    elif pattern == "asphalt":
        noise = (((x_idx * 37 ^ y_idx * 91) % 29) - 14).astype(np.float32)
    else:  # "grid" / metal panel
        seam = ((x_idx % 32) == 0) | ((y_idx % 32) == 0)
        noise = np.where(seam, -18.0, 4.0)

    albedo_arr = np.zeros((size, size, 3), dtype=np.uint8)
    for c in range(3):
        albedo_arr[:, :, c] = np.clip(base_rgb[c] + noise, 0, 255).astype(np.uint8)

    # Normal map from height gradient
    h = noise.astype(np.float32)
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    nz = np.ones_like(h) * 12.0
    length = np.sqrt(dx * dx + dy * dy + nz * nz) + 1e-6
    nrm_arr = np.stack([
        np.clip(((-dx / length) * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip(((-dy / length) * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip(((nz / length) * 0.5 + 0.5) * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)

    r_base = int(max(0, min(255, round(roughness_val * 255))))
    m_base = int(max(0, min(255, round(metallic_val * 255))))
    rough_arr = np.clip(r_base + noise * 0.4, 0, 255).astype(np.uint8)
    metal_arr = np.full((size, size), m_base, dtype=np.uint8)

    paths = {
        "diffuse": os.path.join(output_dir, f"{stem}_albedo.png"),
        "normal": os.path.join(output_dir, f"{stem}_normal.png"),
        "roughness": os.path.join(output_dir, f"{stem}_roughness.png"),
        "metallic": os.path.join(output_dir, f"{stem}_metallic.png"),
    }
    Image.fromarray(albedo_arr, "RGB").save(paths["diffuse"])
    Image.fromarray(nrm_arr, "RGB").save(paths["normal"])
    Image.fromarray(rough_arr, "L").save(paths["roughness"])
    Image.fromarray(metal_arr, "L").save(paths["metallic"])
    return paths


def _write_box_parts_obj(
    obj_path: str,
    mtl_name: str,
    parts: List[Tuple[str, Tuple[float, float, float], Tuple[float, float, float], str]],
    materials: Dict[str, Tuple[Tuple[float, float, float], str]],
) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(obj_path)), exist_ok=True)
    mtl_path = os.path.join(os.path.dirname(os.path.abspath(obj_path)), mtl_name)
    with open(mtl_path, "w", encoding="utf-8") as mf:
        mf.write("# Sura Asset Pipeline PBR Material Library\n")
        for mat_id, (kd, tex_file) in materials.items():
            mf.write(f"newmtl {mat_id}\n")
            mf.write(f"Kd {kd[0]:.3f} {kd[1]:.3f} {kd[2]:.3f}\n")
            mf.write("Ks 0.25 0.25 0.25\nNs 48.0\n")
            if tex_file:
                mf.write(f"map_Kd {os.path.basename(tex_file)}\n")
            mf.write("\n")

    lines = [f"mtllib {mtl_name}"]
    v_off = 1
    uv_off = 1
    for part_name, (cx, cy, cz), (sx, sy, sz), mat_id in parts:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        corners = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        lines.append(f"o {part_name}")
        for vx, vy, vz in corners:
            lines.append(f"v {vx:.4f} {vy:.4f} {vz:.4f}")
        lines.extend(["vt 0 0", "vt 1 0", "vt 1 1", "vt 0 1"])
        lines.append(f"usemtl {mat_id}")
        b, t = v_off, uv_off
        quads = [
            (b + 0, b + 1, b + 2, b + 3),
            (b + 4, b + 7, b + 6, b + 5),
            (b + 0, b + 4, b + 5, b + 1),
            (b + 1, b + 5, b + 6, b + 2),
            (b + 2, b + 6, b + 7, b + 3),
            (b + 3, b + 7, b + 4, b + 0),
        ]
        for a, b_i, c, d in quads:
            lines.append(f"f {a}/{t} {b_i}/{t + 1} {c}/{t + 2}")
            lines.append(f"f {a}/{t} {c}/{t + 2} {d}/{t + 3}")
        v_off += 8
        uv_off += 4

    with open(obj_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return os.path.abspath(obj_path)


def export_procedural_building(output_dir: str, name: str = "building_block", floors: int = 3) -> Dict[str, object]:
    """Exports a multi-part building mesh (.obj + .mtl + PBR maps)."""
    tex = generate_pbr_texture_set(output_dir, f"{name}_wall", base_rgb=(175, 145, 120), roughness_val=0.8, pattern="brick")
    h = max(3.0, floors * 3.2)
    parts = [
        ("plinth", (0.0, 0.4, 0.0), (10.4, 0.8, 8.4), "mat_roof"),
        ("facade", (0.0, 0.8 + h * 0.5, 0.0), (10.0, h, 8.0), "mat_wall"),
        ("roof_parapet", (0.0, 0.8 + h + 0.25, 0.0), (10.3, 0.5, 8.3), "mat_roof"),
    ]
    mats = {
        "mat_wall": ((0.75, 0.65, 0.55), tex["diffuse"]),
        "mat_roof": ((0.35, 0.36, 0.38), tex["diffuse"]),
    }
    obj_path = _write_box_parts_obj(os.path.join(output_dir, f"{name}.obj"), f"{name}.mtl", parts, mats)
    return {"obj_path": obj_path, "textures": tex, "bounds": (10.4, h + 1.3, 8.4)}


def export_procedural_vehicle(output_dir: str, name: str = "sedan_car", body_rgb: Tuple[int, int, int] = (35, 110, 210)) -> Dict[str, object]:
    """Exports a stylized 4-wheel modular vehicle chassis + cabin + wheels (.obj + .mtl + PBR maps)."""
    tex_body = generate_pbr_texture_set(output_dir, f"{name}_paint", base_rgb=body_rgb, roughness_val=0.22, metallic_val=0.75, pattern="grid")
    tex_tire = generate_pbr_texture_set(output_dir, f"{name}_tire", base_rgb=(32, 34, 36), roughness_val=0.85, metallic_val=0.05, pattern="asphalt")
    parts = [
        ("chassis_lower", (0.0, 0.55, 0.0), (1.85, 0.62, 4.4), "mat_paint"),
        ("cabin_upper", (0.0, 1.15, -0.15), (1.58, 0.58, 2.2), "mat_paint"),
        ("wheel_fl", (-0.95, 0.36, 1.38), (0.28, 0.72, 0.72), "mat_tire"),
        ("wheel_fr", (0.95, 0.36, 1.38), (0.28, 0.72, 0.72), "mat_tire"),
        ("wheel_rl", (-0.95, 0.36, -1.38), (0.28, 0.72, 0.72), "mat_tire"),
        ("wheel_rr", (0.95, 0.36, -1.38), (0.28, 0.72, 0.72), "mat_tire"),
    ]
    mats = {
        "mat_paint": ((body_rgb[0] / 255.0, body_rgb[1] / 255.0, body_rgb[2] / 255.0), tex_body["diffuse"]),
        "mat_tire": ((0.14, 0.14, 0.15), tex_tire["diffuse"]),
    }
    obj_path = _write_box_parts_obj(os.path.join(output_dir, f"{name}.obj"), f"{name}.mtl", parts, mats)
    return {"obj_path": obj_path, "textures": {"paint": tex_body, "tire": tex_tire}, "bounds": (2.18, 1.44, 4.4)}


def export_procedural_road_module(output_dir: str, name: str = "road_tile_10m", length_m: float = 10.0) -> Dict[str, object]:
    """Exports a modular asphalt road segment with dual sidewalks."""
    tex_road = generate_pbr_texture_set(output_dir, f"{name}_asphalt", base_rgb=(48, 50, 56), roughness_val=0.82, pattern="asphalt")
    parts = [
        ("asphalt_deck", (0.0, 0.05, 0.0), (7.0, 0.10, length_m), "mat_road"),
        ("sidewalk_l", (-4.3, 0.12, 0.0), (1.6, 0.24, length_m), "mat_curb"),
        ("sidewalk_r", (4.3, 0.12, 0.0), (1.6, 0.24, length_m), "mat_curb"),
    ]
    mats = {
        "mat_road": ((0.2, 0.21, 0.23), tex_road["diffuse"]),
        "mat_curb": ((0.65, 0.65, 0.67), tex_road["diffuse"]),
    }
    obj_path = _write_box_parts_obj(os.path.join(output_dir, f"{name}.obj"), f"{name}.mtl", parts, mats)
    return {"obj_path": obj_path, "textures": tex_road, "bounds": (10.2, 0.24, length_m)}


def export_procedural_prop(output_dir: str, prop_kind: str = "streetlamp") -> Dict[str, object]:
    """Exports environment props (streetlamp, traffic_light, bench, hydrant)."""
    tex = generate_pbr_texture_set(output_dir, f"prop_{prop_kind}", base_rgb=(90, 95, 105), roughness_val=0.45, metallic_val=0.7)
    if prop_kind == "bench":
        parts = [
            ("seat", (0.0, 0.45, 0.0), (1.8, 0.1, 0.55), "mat_prop"),
            ("back", (0.0, 0.78, -0.22), (1.8, 0.45, 0.08), "mat_prop"),
            ("leg_l", (-0.75, 0.22, 0.0), (0.1, 0.44, 0.5), "mat_prop"),
            ("leg_r", (0.75, 0.22, 0.0), (0.1, 0.44, 0.5), "mat_prop"),
        ]
    else:  # streetlamp / traffic_light
        parts = [
            ("pole", (0.0, 2.2, 0.0), (0.18, 4.4, 0.18), "mat_prop"),
            ("arm", (0.45, 4.35, 0.0), (1.0, 0.14, 0.18), "mat_prop"),
            ("lamp_head", (0.85, 4.22, 0.0), (0.35, 0.18, 0.28), "mat_prop"),
        ]
    mats = {"mat_prop": ((0.35, 0.37, 0.42), tex["diffuse"])}
    obj_path = _write_box_parts_obj(os.path.join(output_dir, f"{prop_kind}.obj"), f"{prop_kind}.mtl", parts, mats)
    return {"obj_path": obj_path, "textures": tex}
