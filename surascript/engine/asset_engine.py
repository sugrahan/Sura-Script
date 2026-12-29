"""
Sprite and Asset Management Engine for SuraScript.
Handles multi-line ASCII sprites, transparency masking, color palettes,
animations, and tilemap level generation with collision masks.
"""

from typing import Dict, List, Optional, Tuple, Set


class ASCIISprite:
    """Represents a 2D ASCII art sprite with transparency and coloring."""

    def __init__(self, name: str, lines: List[str], transparent_char: str = ' ', default_color: str = "white"):
        self.name = name
        self.lines = lines
        self.transparent_char = transparent_char
        self.default_color = default_color
        self.height = len(lines)
        self.width = max((len(line) for line in lines), default=0)
        # Custom color map per (local_x, local_y) or per character
        self.char_colors: Dict[str, str] = {}

    def set_char_color(self, char: str, color_name: str):
        """Map specific character inside sprite to a color."""
        self.char_colors[char] = color_name


class ASCIIAnimation:
    """Sequence of ASCII sprite frames with frame duration and loop state."""

    def __init__(self, name: str, frames: List[ASCIISprite], frame_rate_ticks: int = 10):
        self.name = name
        self.frames = frames
        self.frame_rate_ticks = frame_rate_ticks
        self.current_frame_idx = 0
        self.tick_counter = 0

    def update(self) -> ASCIISprite:
        """Advance animation frame based on ticks."""
        if not self.frames:
            return None
        self.tick_counter += 1
        if self.tick_counter >= self.frame_rate_ticks:
            self.tick_counter = 0
            self.current_frame_idx = (self.current_frame_idx + 1) % len(self.frames)
        return self.frames[self.current_frame_idx]

    def current_sprite(self) -> Optional[ASCIISprite]:
        if not self.frames:
            return None
        return self.frames[self.current_frame_idx]


class AssetEngine:
    """
    Asset and Tilemap Manager.
    Stores registered sprites, tilemaps, animations, and color definitions.
    """

    def __init__(self):
        self.sprites: Dict[str, ASCIISprite] = {}
        self.animations: Dict[str, ASCIIAnimation] = {}
        self.tile_properties: Dict[str, Dict] = {
            '#': {"solid": True, "color": "bright_black", "desc": "Stone Wall"},
            '·': {"solid": False, "color": "dark_gray", "desc": "Floor"},
            '.': {"solid": False, "color": "dark_gray", "desc": "Floor"},
            ' ': {"solid": False, "color": "black", "desc": "Void"},
            '+': {"solid": True, "color": "yellow", "desc": "Closed Door"},
            '/': {"solid": False, "color": "yellow", "desc": "Open Door"},
            '~': {"solid": True, "color": "bright_blue", "desc": "Deep Water"},
            '=': {"solid": False, "color": "brown", "desc": "Wooden Bridge"},
            '$': {"solid": False, "color": "gold", "desc": "Treasure Chest"},
            '!': {"solid": False, "color": "bright_cyan", "desc": "Magic Altar"},
            'H': {"solid": False, "color": "bright_red", "desc": "Health Potion"},
            'M': {"solid": False, "color": "bright_blue", "desc": "Mana Potion"},
        }
        self.maps: Dict[str, List[str]] = {}

        # Register standard default sprites
        self.register_sprite("HERO", ["@"], transparent_char=' ', color="bright_yellow")
        self.register_sprite("GOBLIN", ["g"], transparent_char=' ', color="bright_green")
        self.register_sprite("SKELETON", ["S"], transparent_char=' ', color="bright_white")
        self.register_sprite("BOSS", ["/o\\", "|X|", "/ \\"], transparent_char=' ', color="bright_red")
        self.register_sprite("CHEST", ["[$]"], transparent_char=' ', color="gold")
        self.register_sprite("POTION", ["(h)"], transparent_char=' ', color="bright_red")

    def register_sprite(self, name: str, lines: List[str], transparent_char: str = ' ', color: str = "white") -> ASCIISprite:
        """Register a new ASCII sprite."""
        sprite = ASCIISprite(name, lines, transparent_char=transparent_char, default_color=color)
        self.sprites[name] = sprite
        return sprite

    def get_sprite(self, name: str) -> Optional[ASCIISprite]:
        return self.sprites.get(name)

    def register_animation(self, name: str, frames: List[ASCIISprite], frame_rate_ticks: int = 10) -> ASCIIAnimation:
        """Register a new multi-frame ASCII animation."""
        anim = ASCIIAnimation(name, frames, frame_rate_ticks=frame_rate_ticks)
        self.animations[name] = anim
        return anim

    def get_animation(self, name: str) -> Optional[ASCIIAnimation]:
        return self.animations.get(name)

    def register_map(self, name: str, map_text: str):
        """Register a multi-line ASCII text map."""
        lines = [line.rstrip('\r\n') for line in map_text.strip('\n').splitlines()]
        self.maps[name] = lines

    def parse_map(self, name: str) -> Tuple[Dict[Tuple[int, int], str], Set[Tuple[int, int]], Dict[str, List[Tuple[int, int]]]]:
        """
        Parse registered map into:
        1. tile_grid: (x, y) -> char
        2. solid_tiles: set of (x, y) collision points
        3. entity_spawns: entity_type -> list of (x, y) positions
        """
        lines = self.maps.get(name, [])
        tile_grid = {}
        solid_tiles = set()
        spawns: Dict[str, List[Tuple[int, int]]] = {
            "player": [],
            "goblin": [],
            "skeleton": [],
            "chest": [],
            "potion": [],
            "door": [],
        }

        for y, line in enumerate(lines):
            for x, ch in enumerate(line):
                # Check entity markers
                if ch == '@':
                    spawns["player"].append((x, y))
                    tile_grid[(x, y)] = '·'
                elif ch == 'g':
                    spawns["goblin"].append((x, y))
                    tile_grid[(x, y)] = '·'
                elif ch == 'S':
                    spawns["skeleton"].append((x, y))
                    tile_grid[(x, y)] = '·'
                elif ch == '$':
                    spawns["chest"].append((x, y))
                    tile_grid[(x, y)] = '$'
                elif ch == 'H':
                    spawns["potion"].append((x, y))
                    tile_grid[(x, y)] = 'H'
                elif ch == '+':
                    spawns["door"].append((x, y))
                    tile_grid[(x, y)] = '+'
                    solid_tiles.add((x, y))
                else:
                    tile_grid[(x, y)] = ch
                    # Determine solidity
                    prop = self.tile_properties.get(ch, {})
                    if prop.get("solid", False):
                        solid_tiles.add((x, y))

        return tile_grid, solid_tiles, spawns
