"""
SuraScript: Pure Python 2D Text-Based Game Engine & Scripting Language.
Designed for flicker-free ANSI rendering, non-blocking input, integrated 8-bit audio,
A* pathfinding, FSM enemy patrol behavior, and modular command execution.
"""

__version__ = "2027.01"
__author__ = "Supra"

from surascript.engine.commands import commands_hub, SuraScriptCommands
from surascript.engine.renderer import ANSIRenderer, Color
from surascript.engine.input_engine import InputEngine
from surascript.engine.audio_engine import AudioEngine
from surascript.engine.asset_engine import AssetEngine
from surascript.engine.enemy_engine import EnemyEngine, EnemyAIState
from surascript.engine.gameplay_engine import GameplayEngine
from surascript.engine.runner import SuraScriptRunner

__all__ = [
    "commands_hub",
    "SuraScriptCommands",
    "ANSIRenderer",
    "Color",
    "InputEngine",
    "AudioEngine",
    "AssetEngine",
    "EnemyEngine",
    "EnemyAIState",
    "GameplayEngine",
    "SuraScriptRunner",
]
