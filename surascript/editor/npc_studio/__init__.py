# -*- coding: utf-8 -*-
"""
Sura Professional NPC & Behavior Studio Package
Lead Architect: Supra | © 2026 Sura Project
"""

from .npc_studio import SuraNPCStudioGUI, launch_npc_studio
from .vroid_tab import VRoidStudioTab

# Alias for dedicated Behavior Studio
AdvancedBehaviorStudioGUI = SuraNPCStudioGUI

__all__ = ["SuraNPCStudioGUI", "AdvancedBehaviorStudioGUI", "launch_npc_studio", "VRoidStudioTab"]
