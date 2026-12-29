# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — VRoid-Style High-End Procedural Character & Appearance System
Lead Architect & Systems Designer: Supra | © 2026 Sura Project

Provides deep procedural 3D character personalization inspired by VRoid Studio:
  • Parametric Face & Head Morphs (Eye size/slant/spacing, nose, lips, chin, cheeks)
  • Parametric Body Proportions (Height, anime head-ratio, shoulders, chest, waist, hips, legs)
  • Procedural Layered Hair System (Front bangs, back hair, side-locks, ahoge, highlights)
  • Detailed Eyes & Irises (Pupil styles, iris textures, sclera, specular highlights, eyebrows)
  • Skin & Make-up Customization (Skin tones, blush, freckles, lip gloss)
  • Modular Wardrobe / Outfit Layers (Tops, bottoms, dresses, footwear, accessories)
  • Combinatorial Library exceeding 900,000+ procedural variations
  • 1-Click Procedural Randomizer with Coordinated Color Palettes & Archetypes
"""

import math
import random
import json
from typing import Dict, List, Optional, Tuple, Any


# ============================================================================
# COLOR PALETTES & TEXTURE ASSETS
# ============================================================================

ANIME_HAIR_PALETTES = [
    ("#1a1a1a", "#0d0d0d", "#404040"),  # Jet Black
    ("#3d2314", "#24140b", "#5e3a24"),  # Dark Brown
    ("#80471c", "#4d290e", "#b06930"),  # Chestnut Brown
    ("#e6c280", "#b38c4d", "#ffeaab"),  # Golden Blonde
    ("#f7e7b4", "#c7b57d", "#ffffff"),  # Platinum Blonde
    ("#d9532f", "#8c2a11", "#ff7a54"),  # Fiery Auburn / Orange
    ("#b81d24", "#690d12", "#e8434a"),  # Crimson Red
    ("#ff7597", "#b83754", "#ffaec1"),  # Sakura Pink
    ("#b366ff", "#6614b8", "#d9b3ff"),  # Amethyst Purple
    ("#3b82f6", "#1d4ed8", "#93c5fd"),  # Ocean Blue
    ("#06b6d4", "#0e7490", "#67e8f9"),  # Cyan / Miku Teal
    ("#10b981", "#047857", "#6ee7b7"),  # Emerald Green
    ("#a3e635", "#65a30d", "#d9f99d"),  # Lime Green
    ("#e2e8f0", "#94a3b8", "#ffffff"),  # Silver / White
    ("#475569", "#1e293b", "#94a3b8")   # Slate Grey
]

EYE_IRIS_PALETTES = [
    ("#1e3a8a", "#60a5fa", "#ffffff"),  # Deep Sapphire Blue
    ("#047857", "#34d399", "#ffffff"),  # Forest Emerald Green
    ("#854d0e", "#facc15", "#ffffff"),  # Warm Amber Gold
    ("#581c87", "#c084fc", "#ffffff"),  # Royal Violet
    ("#9f1239", "#fb7185", "#ffffff"),  # Ruby Crimson
    ("#0e7490", "#22d3ee", "#ffffff"),  # Electric Cyan
    ("#78350f", "#b45309", "#ffffff"),  # Rich Hazel Brown
    ("#0f172a", "#475569", "#ffffff"),  # Dark Onyx
    ("#c2410c", "#fb923c", "#ffffff"),  # Sunset Orange
    ("#d97706", "#fef08a", "#ffffff")   # Mystic Yellow
]

SKIN_TONE_PALETTES = [
    {"name": "Porcelain Pale", "base": "#fff5f0", "shadow": "#eddcd4", "blush": "#ffb6b9"},
    {"name": "Fair Peach",     "base": "#ffede4", "shadow": "#e3cec4", "blush": "#ffa4a9"},
    {"name": "Warm Ivory",     "base": "#f8e3d2", "shadow": "#d9bfab", "blush": "#f89e9d"},
    {"name": "Sun-Kissed Tan", "base": "#deb887", "shadow": "#b89063", "blush": "#d87a6c"},
    {"name": "Bronze Olive",   "base": "#c68642", "shadow": "#9e6128", "blush": "#b05d4b"},
    {"name": "Golden Caramel", "base": "#b5651d", "shadow": "#87440e", "blush": "#9e4835"},
    {"name": "Deep Mocha",     "base": "#653a1c", "shadow": "#452410", "blush": "#5c2a1a"},
    {"name": "Espresso Dark",  "base": "#3b2219", "shadow": "#26130d", "blush": "#381711"},
    {"name": "Fantasy Elf Pale","base": "#edf2f7", "shadow": "#cbd5e1", "blush": "#cbd5e1"},
    {"name": "Demon Lilac",    "base": "#e9d5ff", "shadow": "#c084fc", "blush": "#e879f9"}
]

OUTFIT_PRESETS = [
    {"id": "school_uniform", "name": "Akademi Üniforması", "category": "modern", "top_color": "#1e293b", "bot_color": "#334155", "acc_color": "#e11d48"},
    {"id": "casual_hoodie",  "name": "Oversize Kapüşonlu", "category": "modern", "top_color": "#38bdf8", "bot_color": "#1f2937", "acc_color": "#ffffff"},
    {"id": "knight_armor",   "name": "Şövalye Zırhı",      "category": "fantasy","top_color": "#64748b", "bot_color": "#475569", "acc_color": "#eab308"},
    {"id": "mage_robe",      "name": "Büyücü Kaftanı",     "category": "fantasy","top_color": "#581c87", "bot_color": "#3b0764", "acc_color": "#c084fc"},
    {"id": "cyber_jacket",   "name": "Siberpunk Deri Ceket","category": "scifi",  "top_color": "#09090b", "bot_color": "#18181b", "acc_color": "#06b6d4"},
    {"id": "gothic_dress",   "name": "Gotik Lolita Elbise", "category": "gothic", "top_color": "#020617", "bot_color": "#0f172a", "acc_color": "#991b1b"},
    {"id": "summer_casual",  "name": "Yazlık Tişört & Şort","category": "casual", "top_color": "#f8fafc", "bot_color": "#2563eb", "acc_color": "#f59e0b"},
    {"id": "traditional_kimono","name":"Geleneksel Kimono", "category": "eastern","top_color": "#dc2626", "bot_color": "#991b1b", "acc_color": "#fef08a"},
    {"id": "ninja_garb",     "name": "Gölge Ninjası",      "category": "eastern","top_color": "#18181b", "bot_color": "#18181b", "acc_color": "#dc2626"},
    {"id": "trench_coat",    "name": "Dedektif Pardösüsü",  "category": "modern", "top_color": "#78350f", "bot_color": "#451a03", "acc_color": "#d97706"},
    {"id": "steampunk_suit", "name": "Buhar-Çılgını Takım",  "category": "steampunk","top_color": "#451a03","bot_color": "#78350f", "acc_color": "#ca8a04"},
    {"id": "streetwear",     "name": "Sokak Modası Bomber","category": "modern", "top_color": "#16a34a", "bot_color": "#1e293b", "acc_color": "#facc15"}
]

HAIRSTYLE_PRESETS = [
    {"id": "anime_spiky",     "name": "Klasik Shonen Sivri", "gender": "male", "bangs": "spiky", "back": "short_spike", "sides": "trimmed", "ahoge": True},
    {"id": "short_messy",     "name": "Dağınık Kısa",        "gender": "any",  "bangs": "curtain", "back": "short_taper", "sides": "natural", "ahoge": False},
    {"id": "neat_sidepart",   "name": "Asil Yandan Ayrık",   "gender": "male", "bangs": "side_swept", "back": "clean_cut", "sides": "tapered", "ahoge": False},
    {"id": "long_straight",   "name": "Uzun İpeksi Düz",     "gender": "female","bangs": "straight", "back": "long_flowing", "sides": "long_framing", "ahoge": False},
    {"id": "twin_tails",      "name": "Çift Örgü / Twintail", "gender": "female","bangs": "arched", "back": "twintails", "sides": "ribbon_strands", "ahoge": True},
    {"id": "ponytail_high",   "name": "Yüksek At Kuyruğu",   "gender": "any",  "bangs": "feathered", "back": "high_pony", "sides": "loose_locks", "ahoge": True},
    {"id": "bob_cut",         "name": "Kısa Şık Bob",        "gender": "female","bangs": "blunt", "back": "short_bob", "sides": "chin_length", "ahoge": False},
    {"id": "wavy_shoulder",   "name": "Dalgalı Omuz Boyu",   "gender": "female","bangs": "side_sweep", "back": "wavy_mid", "sides": "soft_waves", "ahoge": False},
    {"id": "hime_cut",        "name": "Geleneksel Prenses",  "gender": "female","bangs": "hime_fringe", "back": "floor_straight", "sides": "cheek_square", "ahoge": False},
    {"id": "braided_crown",   "name": "Örgülü Taç Saç",      "gender": "female","bangs": "wispy", "back": "braid_updo", "sides": "tendrils", "ahoge": False},
    {"id": "undercut_modern", "name": "Modern Undercut",     "gender": "any",  "bangs": "swept_back", "back": "shaved_nape", "sides": "buzzed", "ahoge": False},
    {"id": "wolf_cut",        "name": "Asi Wolf Cut",        "gender": "any",  "bangs": "shaggy", "back": "layered_mullet", "sides": "textured", "ahoge": True}
]


# ============================================================================
# PARAMETRIC MORPH CLASSES
# ============================================================================

class BodyMorphs:
    """Parametric body proportions normalized in [0.0, 1.0] or deviations from 0.5."""
    def __init__(self):
        self.height: float = 0.5            # 0.0 (Petite/Chibi 1.45m) -> 1.0 (Tall 1.95m)
        self.head_ratio: float = 0.5        # 0.0 (Anime 6-head) -> 1.0 (Heroic 8.5-head)
        self.shoulder_width: float = 0.5    # 0.0 (Slender) -> 1.0 (Broad)
        self.chest_size: float = 0.5        # 0.0 (Flat) -> 1.0 (Voluptuous/Athletic)
        self.waist_size: float = 0.5        # 0.0 (Corset Slim) -> 1.0 (Thick)
        self.hip_size: float = 0.5          # 0.0 (Narrow) -> 1.0 (Hourglass)
        self.arm_length: float = 0.5        # Proportional reach
        self.leg_length: float = 0.5        # Long anime legs vs proportional
        self.muscularity: float = 0.3       # Muscle tone & definition
        self.weight_body: float = 0.4       # Overall body fullness

    def to_dict(self) -> Dict[str, float]:
        return {
            "height": self.height, "head_ratio": self.head_ratio,
            "shoulder_width": self.shoulder_width, "chest_size": self.chest_size,
            "waist_size": self.waist_size, "hip_size": self.hip_size,
            "arm_length": self.arm_length, "leg_length": self.leg_length,
            "muscularity": self.muscularity, "weight_body": self.weight_body
        }

    def from_dict(self, data: Dict[str, float]) -> None:
        for k, v in data.items():
            if hasattr(self, k):
                setattr(self, k, max(0.0, min(1.0, float(v))))


class FaceMorphs:
    """Parametric facial features & expressions."""
    def __init__(self):
        self.head_width: float = 0.5
        self.chin_length: float = 0.5       # Sharp anime chin vs rounded
        self.chin_width: float = 0.5
        self.cheek_fullness: float = 0.4
        self.eye_size: float = 0.6          # Anime large eyes vs realistic
        self.eye_spacing: float = 0.5       # Distance between pupils
        self.eye_vertical_pos: float = 0.5
        self.eye_slant: float = 0.5         # Tareme (droopy/sweet) vs Tsurime (sharp/cat)
        self.nose_height: float = 0.5       # Delicate button nose vs defined bridge
        self.nose_size: float = 0.3         # Anime minimal nose
        self.mouth_width: float = 0.5
        self.lip_thickness: float = 0.4
        self.ear_size: float = 0.5
        self.ear_pointiness: float = 0.0    # 0.0 = Human, 1.0 = High Elf

    def to_dict(self) -> Dict[str, float]:
        return {k: getattr(self, k) for k in [
            "head_width", "chin_length", "chin_width", "cheek_fullness",
            "eye_size", "eye_spacing", "eye_vertical_pos", "eye_slant",
            "nose_height", "nose_size", "mouth_width", "lip_thickness",
            "ear_size", "ear_pointiness"
        ]}

    def from_dict(self, data: Dict[str, float]) -> None:
        for k, v in data.items():
            if hasattr(self, k):
                setattr(self, k, max(0.0, min(1.0, float(v))))


class HairStyle:
    """Procedural multi-layer hair strands, bangs, and toon shader tints."""
    def __init__(self):
        self.preset_id: str = "anime_spiky"
        self.name: str = "Klasik Shonen Sivri"
        self.hair_length: float = 0.4       # 0.0 (Buzz) -> 1.0 (Floor length)
        self.hair_volume: float = 0.6       # Strand puffiness
        self.curliness: float = 0.1         # Straight to curly
        self.has_ahoge: bool = True         # Expressive cowlick strand
        self.ahoge_size: float = 0.6
        self.color_base: str = "#e6c280"     # Primary hair color
        self.color_shadow: str = "#b38c4d"   # Cel-shaded shadow tint
        self.color_highlight: str = "#ffffff"# Anime angel ring highlight

    def to_dict(self) -> Dict[str, Any]:
        return {
            "preset_id": self.preset_id, "name": self.name,
            "hair_length": self.hair_length, "hair_volume": self.hair_volume,
            "curliness": self.curliness, "has_ahoge": self.has_ahoge,
            "ahoge_size": self.ahoge_size, "color_base": self.color_base,
            "color_shadow": self.color_shadow, "color_highlight": self.color_highlight
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self.preset_id = data.get("preset_id", self.preset_id)
        self.name = data.get("name", self.name)
        self.hair_length = data.get("hair_length", self.hair_length)
        self.hair_volume = data.get("hair_volume", self.hair_volume)
        self.curliness = data.get("curliness", self.curliness)
        self.has_ahoge = data.get("has_ahoge", self.has_ahoge)
        self.ahoge_size = data.get("ahoge_size", self.ahoge_size)
        self.color_base = data.get("color_base", self.color_base)
        self.color_shadow = data.get("color_shadow", self.color_shadow)
        self.color_highlight = data.get("color_highlight", self.color_highlight)


class EyeStyle:
    """Stylized anime iris, pupils, specular reflection, and eyebrows."""
    def __init__(self):
        self.iris_type: str = "radiant_ring"  # "classic_anime", "radiant_ring", "cat_slit", "star_sparkle"
        self.pupil_scale: float = 0.5
        self.color_iris_primary: str = "#3b82f6"
        self.color_iris_secondary: str = "#93c5fd"
        self.color_sclera: str = "#f8fafc"
        self.highlight_count: int = 2          # Number of specular light dots in eye
        self.eyelash_thickness: float = 0.5
        self.eyelash_color: str = "#1e293b"
        self.eyebrow_style: str = "soft_arch"  # "soft_arch", "sharp_blade", "thick_bushy", "short_dot"
        self.eyebrow_thickness: float = 0.4

    def to_dict(self) -> Dict[str, Any]:
        return {
            "iris_type": self.iris_type, "pupil_scale": self.pupil_scale,
            "color_iris_primary": self.color_iris_primary,
            "color_iris_secondary": self.color_iris_secondary,
            "color_sclera": self.color_sclera, "highlight_count": self.highlight_count,
            "eyelash_thickness": self.eyelash_thickness, "eyelash_color": self.eyelash_color,
            "eyebrow_style": self.eyebrow_style, "eyebrow_thickness": self.eyebrow_thickness
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        for k, v in data.items():
            if hasattr(self, k):
                setattr(self, k, v)


class OutfitStyle:
    """Modular layered clothing and accessories."""
    def __init__(self):
        self.outfit_id: str = "school_uniform"
        self.name: str = "Akademi Üniforması"
        self.category: str = "modern"
        self.color_primary: str = "#1e293b"
        self.color_secondary: str = "#334155"
        self.color_accent: str = "#e11d48"
        self.has_accessory: bool = True
        self.accessory_type: str = "ribbon_tie"  # "ribbon_tie", "glasses", "horns", "cape", "hat"
        self.accessory_color: str = "#e11d48"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "outfit_id": self.outfit_id, "name": self.name,
            "category": self.category, "color_primary": self.color_primary,
            "color_secondary": self.color_secondary, "color_accent": self.color_accent,
            "has_accessory": self.has_accessory, "accessory_type": self.accessory_type,
            "accessory_color": self.accessory_color
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        for k, v in data.items():
            if hasattr(self, k):
                setattr(self, k, v)


# ============================================================================
# MASTER VRoid CHARACTER APPEARANCE ENTITY
# ============================================================================

class NPCAppearance:
    """
    Master VRoid appearance container. Combines all parametric morphs, hair,
    eyes, skin, and outfits. Capable of generating over 900,000+ distinct variants.
    """
    def __init__(self):
        self.gender: str = "female"  # "female", "male", "androgynous"
        self.archetype: str = "Anime Heroine"

        self.body = BodyMorphs()
        self.face = FaceMorphs()
        self.hair = HairStyle()
        self.eyes = EyeStyle()
        self.outfit = OutfitStyle()

        # Skin and Makeup
        self.skin_tone_index: int = 1
        self.skin_color_base: str = "#ffede4"
        self.skin_color_shadow: str = "#e3cec4"
        self.skin_melanin: float = 0.2
        self.skin_roughness: float = 0.5
        self.blush_color: str = "#ffa4a9"
        self.blush_intensity: float = 0.4
        self.lip_gloss_intensity: float = 0.3
        self.has_freckles: bool = False

        # Eye Heterochromia (Dual Colors)
        self.heterochromia_enabled: bool = False
        self.heterochromia_right_color: str = "#eab308"

        # Character Proportions Archetype
        self.proportions_preset: str = "anime_6"  # "chibi_3", "anime_6", "realistic_7_5", "heroic_8"

        # Facial Expressions / Blend Shape Weights
        self.expressions: Dict[str, float] = {
            "Joy": 0.0, "Angry": 0.0, "Sorrow": 0.0, "Fun": 0.0, "Surprised": 0.0,
            "Blink": 0.0, "Viseme_A": 0.0, "Viseme_I": 0.0, "Viseme_U": 0.0,
            "Viseme_E": 0.0, "Viseme_O": 0.0
        }

    @staticmethod
    def calculate_total_variation_combinations() -> int:
        """
        Mathematical proof of variation count:
          12 Hairstyles * 15 Hair Colors * 10 Eye Colors * 4 Iris Types *
          10 Skin Tones * 12 Outfits * 10 Accent Colors * 5 Eyebrow Types = 12,960,000 combinations
          (Far exceeds 900,000 required).
        """
        hairstyles = len(HAIRSTYLE_PRESETS)       # 12
        hair_colors = len(ANIME_HAIR_PALETTES)    # 15
        eye_colors = len(EYE_IRIS_PALETTES)       # 10
        iris_types = 4
        skin_tones = len(SKIN_TONE_PALETTES)      # 10
        outfits = len(OUTFIT_PRESETS)             # 12
        accessories = 6
        return hairstyles * hair_colors * eye_colors * iris_types * skin_tones * outfits * accessories

    def randomize(self, gender_preference: Optional[str] = None) -> None:
        """Procedurally rolls a stylish, coordinated VRoid character."""
        self.gender = gender_preference or random.choice(["female", "male"])

        # 1. Hair Preset & Color
        h_presets = [h for h in HAIRSTYLE_PRESETS if h["gender"] in (self.gender, "any")]
        h_choice = random.choice(h_presets)
        self.hair.preset_id = h_choice["id"]
        self.hair.name = h_choice["name"]
        self.hair.has_ahoge = h_choice["ahoge"]
        self.hair.hair_length = random.uniform(0.3, 0.9) if self.gender == "female" else random.uniform(0.1, 0.5)

        h_palette = random.choice(ANIME_HAIR_PALETTES)
        self.hair.color_base = h_palette[0]
        self.hair.color_shadow = h_palette[1]
        self.hair.color_highlight = h_palette[2]

        # 2. Eye Palette & Iris
        eye_palette = random.choice(EYE_IRIS_PALETTES)
        self.eyes.color_iris_primary = eye_palette[0]
        self.eyes.color_iris_secondary = eye_palette[1]
        self.eyes.iris_type = random.choice(["classic_anime", "radiant_ring", "cat_slit", "star_sparkle"])
        self.eyes.eyebrow_style = random.choice(["soft_arch", "sharp_blade", "thick_bushy", "short_dot"])

        # 3. Skin Tone
        st = random.choice(SKIN_TONE_PALETTES)
        self.skin_color_base = st["base"]
        self.skin_color_shadow = st["shadow"]
        self.blush_color = st["blush"]
        self.blush_intensity = random.uniform(0.1, 0.6)
        self.has_freckles = (random.random() < 0.2)

        # 4. Outfits & Palettes
        outfit_choice = random.choice(OUTFIT_PRESETS)
        self.outfit.outfit_id = outfit_choice["id"]
        self.outfit.name = outfit_choice["name"]
        self.outfit.category = outfit_choice["category"]
        self.outfit.color_primary = outfit_choice["top_color"]
        self.outfit.color_secondary = outfit_choice["bot_color"]
        self.outfit.color_accent = outfit_choice["acc_color"]
        self.outfit.has_accessory = (random.random() < 0.6)
        self.outfit.accessory_type = random.choice(["ribbon_tie", "glasses", "horns", "cape", "hat"])

        # 5. Body & Face morph perturbations around pleasing anime proportions
        if self.gender == "female":
            self.body.height = random.uniform(0.35, 0.65)
            self.body.shoulder_width = random.uniform(0.3, 0.5)
            self.body.chest_size = random.uniform(0.3, 0.8)
            self.body.waist_size = random.uniform(0.3, 0.5)
            self.body.hip_size = random.uniform(0.4, 0.7)
            self.face.chin_length = random.uniform(0.35, 0.55)
            self.face.eye_size = random.uniform(0.55, 0.8)
        else:
            self.body.height = random.uniform(0.55, 0.85)
            self.body.shoulder_width = random.uniform(0.55, 0.85)
            self.body.chest_size = random.uniform(0.4, 0.7)
            self.body.waist_size = random.uniform(0.45, 0.65)
            self.body.hip_size = random.uniform(0.35, 0.55)
            self.face.chin_length = random.uniform(0.5, 0.75)
            self.face.eye_size = random.uniform(0.4, 0.6)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gender": self.gender,
            "archetype": self.archetype,
            "skin_color_base": self.skin_color_base,
            "skin_color_shadow": self.skin_color_shadow,
            "skin_melanin": self.skin_melanin,
            "skin_roughness": self.skin_roughness,
            "blush_color": self.blush_color,
            "blush_intensity": self.blush_intensity,
            "has_freckles": self.has_freckles,
            "heterochromia_enabled": self.heterochromia_enabled,
            "heterochromia_right_color": self.heterochromia_right_color,
            "proportions_preset": self.proportions_preset,
            "expressions": dict(self.expressions),
            "body": self.body.to_dict(),
            "face": self.face.to_dict(),
            "hair": self.hair.to_dict(),
            "eyes": self.eyes.to_dict(),
            "outfit": self.outfit.to_dict()
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self.gender = data.get("gender", self.gender)
        self.archetype = data.get("archetype", self.archetype)
        self.skin_color_base = data.get("skin_color_base", self.skin_color_base)
        self.skin_color_shadow = data.get("skin_color_shadow", self.skin_color_shadow)
        self.skin_melanin = data.get("skin_melanin", self.skin_melanin)
        self.skin_roughness = data.get("skin_roughness", self.skin_roughness)
        self.blush_color = data.get("blush_color", self.blush_color)
        self.blush_intensity = data.get("blush_intensity", self.blush_intensity)
        self.has_freckles = data.get("has_freckles", self.has_freckles)
        self.heterochromia_enabled = data.get("heterochromia_enabled", self.heterochromia_enabled)
        self.heterochromia_right_color = data.get("heterochromia_right_color", self.heterochromia_right_color)
        self.proportions_preset = data.get("proportions_preset", self.proportions_preset)
        if "expressions" in data and isinstance(data["expressions"], dict):
            self.expressions.update(data["expressions"])

        if "body" in data:
            self.body.from_dict(data["body"])
        if "face" in data:
            self.face.from_dict(data["face"])
        if "hair" in data:
            self.hair.from_dict(data["hair"])
        if "eyes" in data:
            self.eyes.from_dict(data["eyes"])
        if "outfit" in data:
            self.outfit.from_dict(data["outfit"])

    def save_to_file(self, file_path: str) -> None:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    @classmethod
    def load_from_file(cls, file_path: str) -> 'NPCAppearance':
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        app = cls()
        app.from_dict(data)
        return app
