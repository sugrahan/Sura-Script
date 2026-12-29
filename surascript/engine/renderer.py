"""
Double-Buffering 2D ANSI/ASCII Renderer for SuraScript.
Provides flicker-free, 60 FPS terminal rendering with 24-bit TrueColor,
multi-layer drawing, camera viewport scrolling, and Windows VT100 support.
"""

import sys
import os
import ctypes
from typing import Optional, Tuple, List, Dict

# Windows Console Constants
STD_OUTPUT_HANDLE = -11
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004


def enable_windows_vt_mode() -> bool:
    """Enables ANSI escape code processing and UTF-8 on Windows Console."""
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if hasattr(sys.stderr, 'reconfigure'):
        try:
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    if os.name != 'nt':
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        # Set UTF-8 code page (65001)
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)

        h_out = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        if h_out == -1 or h_out == 0:
            return False

        mode = ctypes.c_ulong()
        if not kernel32.GetConsoleMode(h_out, ctypes.byref(mode)):
            return False

        mode.value |= ENABLE_VIRTUAL_TERMINAL_PROCESSING
        if not kernel32.SetConsoleMode(h_out, mode):
            return False
        return True
    except Exception:
        return False


class Color:
    """ANSI color codes, 256-color palette and 24-bit TrueColor generator."""
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    DIM = "\x1b[2m"
    UNDERLINE = "\x1b[4m"
    REVERSE = "\x1b[7m"

    # Standard Foreground
    BLACK = "\x1b[30m"
    RED = "\x1b[31m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE = "\x1b[34m"
    MAGENTA = "\x1b[35m"
    CYAN = "\x1b[36m"
    WHITE = "\x1b[37m"

    # Bright Foreground
    BRIGHT_BLACK = "\x1b[90m"     # Dark Gray
    BRIGHT_RED = "\x1b[91m"
    BRIGHT_GREEN = "\x1b[92m"
    BRIGHT_YELLOW = "\x1b[93m"
    BRIGHT_BLUE = "\x1b[94m"
    BRIGHT_MAGENTA = "\x1b[95m"
    BRIGHT_CYAN = "\x1b[96m"
    BRIGHT_WHITE = "\x1b[97m"

    # Background Colors
    BG_BLACK = "\x1b[40m"
    BG_RED = "\x1b[41m"
    BG_GREEN = "\x1b[42m"
    BG_YELLOW = "\x1b[43m"
    BG_BLUE = "\x1b[44m"
    BG_MAGENTA = "\x1b[45m"
    BG_CYAN = "\x1b[46m"
    BG_WHITE = "\x1b[47m"
    BG_DARK_GRAY = "\x1b[100m"

    # Color Name Mapping
    PALETTE: Dict[str, str] = {
        "black": "\x1b[30m",
        "red": "\x1b[31m",
        "green": "\x1b[32m",
        "yellow": "\x1b[33m",
        "blue": "\x1b[34m",
        "magenta": "\x1b[35m",
        "purple": "\x1b[35m",
        "cyan": "\x1b[36m",
        "white": "\x1b[37m",
        "gray": "\x1b[90m",
        "dark_gray": "\x1b[90m",
        "bright_black": "\x1b[90m",
        "bright_red": "\x1b[91m",
        "bright_green": "\x1b[92m",
        "bright_yellow": "\x1b[93m",
        "gold": "\x1b[93m",
        "bright_blue": "\x1b[94m",
        "bright_magenta": "\x1b[95m",
        "bright_cyan": "\x1b[96m",
        "bright_white": "\x1b[97m",
        "orange": "\x1b[38;5;208m",
        "brown": "\x1b[38;5;130m",
        "lime": "\x1b[38;5;118m",
        "pink": "\x1b[38;5;213m",
    }

    BG_PALETTE: Dict[str, str] = {
        "black": "\x1b[40m",
        "red": "\x1b[41m",
        "green": "\x1b[42m",
        "yellow": "\x1b[43m",
        "blue": "\x1b[44m",
        "magenta": "\x1b[45m",
        "cyan": "\x1b[46m",
        "white": "\x1b[47m",
        "gray": "\x1b[100m",
        "dark_gray": "\x1b[100m",
        "navy": "\x1b[48;5;18m",
        "dark_green": "\x1b[48;5;22m",
    }

    @staticmethod
    def rgb_fg(r: int, g: int, b: int) -> str:
        """24-bit TrueColor Foreground."""
        return f"\x1b[38;2;{r};{g};{b}m"

    @staticmethod
    def rgb_bg(r: int, g: int, b: int) -> str:
        """24-bit TrueColor Background."""
        return f"\x1b[48;2;{r};{g};{b}m"

    @classmethod
    def get_fg(cls, name: Optional[str]) -> str:
        if not name:
            return ""
        name_lower = name.lower().strip()
        if name_lower in cls.PALETTE:
            return cls.PALETTE[name_lower]
        if name.startswith("\x1b["):
            return name
        return cls.WHITE

    @classmethod
    def get_bg(cls, name: Optional[str]) -> str:
        if not name:
            return ""
        name_lower = name.lower().strip()
        if name_lower in cls.BG_PALETTE:
            return cls.BG_PALETTE[name_lower]
        if name.startswith("\x1b["):
            return name
        return ""


class Cell:
    __slots__ = ('char', 'fg', 'bg')

    def __init__(self, char: str = ' ', fg: str = '', bg: str = ''):
        self.char = char
        self.fg = fg
        self.bg = bg

    def equals(self, other: 'Cell') -> bool:
        return self.char == other.char and self.fg == other.fg and self.bg == other.bg


class ANSIRenderer:
    """
    High performance 60 FPS Double-Buffering ANSI Renderer.
    Maintains back and front buffers to write only differential changes.
    """

    def __init__(self, width: int = 80, height: int = 24):
        self.width = width
        self.height = height
        self.camera_x = 0
        self.camera_y = 0
        self.vt_enabled = enable_windows_vt_mode()

        # Initialize front and back buffer grids
        self.back_buffer: List[List[Cell]] = [
            [Cell() for _ in range(self.width)] for _ in range(self.height)
        ]
        self.front_buffer: List[List[Cell]] = [
            [Cell(char='\x00') for _ in range(self.width)] for _ in range(self.height)
        ]

        # Hide cursor on startup
        sys.stdout.write("\x1b[?25l")
        sys.stdout.flush()

    def resize(self, width: int, height: int):
        """Resize renderer viewport and reallocate buffers."""
        self.width = width
        self.height = height
        self.back_buffer = [
            [Cell() for _ in range(self.width)] for _ in range(self.height)
        ]
        self.front_buffer = [
            [Cell(char='\x00') for _ in range(self.width)] for _ in range(self.height)
        ]
        self.clear_screen()

    def clear_buffer(self, clear_char: str = ' ', default_bg: str = ''):
        """Clear back buffer with blank cells."""
        for y in range(self.height):
            for x in range(self.width):
                cell = self.back_buffer[y][x]
                cell.char = clear_char
                cell.fg = ''
                cell.bg = default_bg

    def clear_screen(self):
        """Force complete screen clear and cursor reset."""
        sys.stdout.write("\x1b[2J\x1b[H")
        sys.stdout.flush()
        # Invalidate front buffer so next render draws everything
        for y in range(self.height):
            for x in range(self.width):
                self.front_buffer[y][x].char = '\x00'

    def set_cell(self, x: int, y: int, char: str, fg: Optional[str] = None, bg: Optional[str] = None):
        """Set a single cell on the back buffer (screen coordinates)."""
        if 0 <= x < self.width and 0 <= y < self.height:
            cell = self.back_buffer[y][x]
            cell.char = char[0] if char else ' '
            if fg is not None:
                cell.fg = Color.get_fg(fg)
            if bg is not None:
                cell.bg = Color.get_bg(bg)

    def set_world_cell(self, world_x: int, world_y: int, char: str, fg: Optional[str] = None, bg: Optional[str] = None):
        """Set a cell in world coordinates, transformed by camera viewport."""
        screen_x = world_x - self.camera_x
        screen_y = world_y - self.camera_y
        self.set_cell(screen_x, screen_y, char, fg, bg)

    def draw_text(self, x: int, y: int, text: str, fg: Optional[str] = None, bg: Optional[str] = None):
        """Draw a text string horizontally on screen."""
        if y < 0 or y >= self.height:
            return
        fg_str = Color.get_fg(fg) if fg else ''
        bg_str = Color.get_bg(bg) if bg else ''

        for i, ch in enumerate(text):
            cx = x + i
            if ch in ('\n', '\r', '\t'):
                ch = ' '
            if 0 <= cx < self.width:
                cell = self.back_buffer[y][cx]
                cell.char = ch
                cell.fg = fg_str
                cell.bg = bg_str

    def draw_box(self, x: int, y: int, w: int, h: int, title: str = "", fg: Optional[str] = None, bg: Optional[str] = None, double: bool = False):
        """Draw a decorated border box with optional title."""
        if double:
            tl, tr, bl, br, hz, vt = '╔', '╗', '╚', '╝', '═', '║'
        else:
            tl, tr, bl, br, hz, vt = '┌', '┐', '└', '┘', '─', '│'

        fg_code = Color.get_fg(fg)
        bg_code = Color.get_bg(bg)

        # Top border
        self.set_cell(x, y, tl, fg_code, bg_code)
        for cx in range(x + 1, x + w - 1):
            self.set_cell(cx, y, hz, fg_code, bg_code)
        self.set_cell(x + w - 1, y, tr, fg_code, bg_code)

        # Middle lines
        for cy in range(y + 1, y + h - 1):
            self.set_cell(x, cy, vt, fg_code, bg_code)
            for cx in range(x + 1, x + w - 1):
                self.set_cell(cx, cy, ' ', fg_code, bg_code)
            self.set_cell(x + w - 1, cy, vt, fg_code, bg_code)

        # Bottom border
        self.set_cell(x, y + h - 1, bl, fg_code, bg_code)
        for cx in range(x + 1, x + w - 1):
            self.set_cell(cx, y + h - 1, hz, fg_code, bg_code)
        self.set_cell(x + w - 1, y + h - 1, br, fg_code, bg_code)

        # Title
        if title:
            title_display = f" {title[:w - 4]} "
            start_x = x + (w - len(title_display)) // 2
            self.draw_text(start_x, y, title_display, fg=fg, bg=bg)

    def draw_bar(self, x: int, y: int, width: int, current: int, maximum: int,
                 fill_fg: str = "bright_green", empty_fg: str = "dark_gray",
                 label: str = ""):
        """Draw a visual progress / health / mana bar."""
        if maximum <= 0:
            pct = 0.0
        else:
            pct = max(0.0, min(1.0, current / maximum))

        fill_width = int(pct * width)
        empty_width = width - fill_width

        bar_str = "█" * fill_width
        self.draw_text(x, y, bar_str, fg=fill_fg)
        if empty_width > 0:
            self.draw_text(x + fill_width, y, "░" * empty_width, fg=empty_fg)

        if label:
            val_text = f" {current}/{maximum}"
            self.draw_text(x + width + 1, y, label + val_text, fg="white")

    def draw_sprite(self, x: int, y: int, sprite_lines: List[str],
                    fg: Optional[str] = None, transparent_char: str = ' '):
        """Draw a multi-line ASCII sprite with transparency masking."""
        for row_idx, line in enumerate(sprite_lines):
            target_y = y + row_idx
            if 0 <= target_y < self.height:
                for col_idx, ch in enumerate(line):
                    target_x = x + col_idx
                    if 0 <= target_x < self.width and ch != transparent_char:
                        self.set_cell(target_x, target_y, ch, fg=fg)

    def render(self, force_full: bool = False):
        """
        Flush back buffer to terminal using differential double-buffering.
        Guarantees flicker-free output at 60 FPS.
        """
        output_chunks = []
        last_fg = None
        last_bg = None

        if force_full:
            # Full screen sweep
            output_chunks.append("\x1b[H")
            for y in range(self.height):
                for x in range(self.width):
                    back_cell = self.back_buffer[y][x]
                    front_cell = self.front_buffer[y][x]

                    if back_cell.fg != last_fg:
                        output_chunks.append(back_cell.fg if back_cell.fg else Color.RESET)
                        last_fg = back_cell.fg
                    if back_cell.bg != last_bg:
                        output_chunks.append(back_cell.bg if back_cell.bg else "")
                        last_bg = back_cell.bg

                    output_chunks.append(back_cell.char)
                    # Sync front buffer
                    front_cell.char = back_cell.char
                    front_cell.fg = back_cell.fg
                    front_cell.bg = back_cell.bg

                if y < self.height - 1:
                    output_chunks.append("\n")
        else:
            # Differential scan
            for y in range(self.height):
                row_dirty = False
                for x in range(self.width):
                    back_cell = self.back_buffer[y][x]
                    front_cell = self.front_buffer[y][x]

                    if not back_cell.equals(front_cell):
                        # Move cursor to 1-indexed (y+1, x+1)
                        output_chunks.append(f"\x1b[{y+1};{x+1}H")

                        if back_cell.fg != last_fg:
                            output_chunks.append(back_cell.fg if back_cell.fg else Color.RESET)
                            last_fg = back_cell.fg
                        if back_cell.bg != last_bg:
                            output_chunks.append(back_cell.bg if back_cell.bg else "")
                            last_bg = back_cell.bg

                        output_chunks.append(back_cell.char)

                        # Update front buffer cell
                        front_cell.char = back_cell.char
                        front_cell.fg = back_cell.fg
                        front_cell.bg = back_cell.bg

        if output_chunks:
            output_chunks.append(Color.RESET)
            sys.stdout.write("".join(output_chunks))
            sys.stdout.flush()

    def cleanup(self):
        """Restore terminal cursor and reset colors on exit."""
        sys.stdout.write(Color.RESET + "\x1b[?25h\n")
        sys.stdout.flush()
