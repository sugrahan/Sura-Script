"""
SuraScript Mini-War & Parody Survival Multiplayer Engine.
Provides comprehensive subsystem management for:
1. Needs & Survival (.needs: hunger, sleep, toilet, warmth/radiator, morale, penalties)
2. Room Draft & Bottle Spinning (.room: spin bottle, room claims, radiator bonuses)
3. Miniature Soldier Autonomous Swarm AI (.unit: strict_orders, keko_corridor, looter, spawn timers)
4. Diplomacy Summits & Chaos Raids (.diplomacy: meetings, kaka/urine raids, muting)
5. Global News Feed & Propaganda (.news: broadcasts, profanity filtering)
6. Absurd Biological Actions (.action: payload throwing - kaka, water, trash, flying slipper)
7. Multiplayer Network Architecture (.network: lobby, matchmaking, RPC, transform sync, voice channels)
"""

import time
import math
import random
from typing import Dict, Any, List, Optional, Tuple, Set


# ==============================================================================
# 1. PROFANITY & SLUR FILTER DICTIONARY (Comedic Sanitizer)
# ==============================================================================
CENSORED_WORDS = {
    # Turkish & English profanity stems
    "amk", "aq", "orospu", "piç", "pic", "siktir", "sik", "yarrak", "yarak",
    "göt", "got", "ibne", "kahpe", "bok", "kaltak", "mal", "gerizekalı",
    "fuck", "shit", "bitch", "asshole", "bastard", "cunt", "dick"
}

COMIC_REPLACEMENTS = [
    "[BİİİP]",
    "[KUŞ SESİ 🐦]",
    "[DÜT DÜT 🎺]",
    "[ÇİÇEK BÖCEK 🌸]",
    "[SANSÜR]",
    "[GULÜ GULÜ 🦃]"
]


# ==============================================================================
# 2. NEEDS & SURVIVAL MANAGER
# ==============================================================================
class NeedsManager:
    """Manages player survival stats: hunger, sleep, toilet, warmth, morale."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        # player_id -> dict of needs
        self.player_needs: Dict[str, Dict[str, float]] = {}
        # room_type -> {need_type: multiplier}
        self.drain_rates: Dict[str, Dict[str, float]] = {
            "toilet": {"toilet": -5.0, "hunger": 1.5, "sleep": 1.4, "warmth": 0.8},
            "kitchen": {"hunger": -4.0, "toilet": 2.0, "sleep": 1.0, "warmth": 1.2},
            "bedroom": {"sleep": -5.0, "hunger": 0.8, "toilet": 0.6, "warmth": 1.5},
            "boiler_room": {"warmth": -6.0, "hunger": 1.2, "sleep": 0.9, "toilet": 1.0},
            "corridor": {"warmth": 1.8, "sleep": 1.3, "hunger": 1.2, "morale": 0.8},
            "general": {"hunger": 1.0, "sleep": 1.0, "toilet": 1.0, "warmth": 1.0, "morale": 1.0}
        }
        # Penalty thresholds and applied debuffs
        self.active_penalties: Dict[str, Set[str]] = {}

    def get_player(self, player_id: str) -> Dict[str, float]:
        if player_id not in self.player_needs:
            # Default healthy status
            self.player_needs[player_id] = {
                "aclik": 100.0,    # 100 = full, 0 = starving
                "hunger": 100.0,
                "uyku": 100.0,     # 100 = rested, 0 = exhausted
                "sleep": 100.0,
                "tuvalet": 0.0,    # 0 = empty bladder, 100 = bursting
                "toilet": 0.0,
                "sicaklik": 100.0, # 100 = cozy, 0 = freezing
                "warmth": 100.0,
                "morale": 100.0    # 100 = high spirits, 0 = broken
            }
            self.active_penalties[player_id] = set()
        return self.player_needs[player_id]

    def set_need(self, player_id: str, need_type: str, value: float) -> float:
        """Sets a specific need value for a player."""
        p = self.get_player(player_id)
        norm_need = need_type.strip().lower()
        val = max(0.0, min(100.0, float(value)))
        p[norm_need] = val

        # Sync aliases
        if norm_need in ("aclik", "hunger"):
            p["aclik"] = val
            p["hunger"] = val
        elif norm_need in ("uyku", "sleep"):
            p["uyku"] = val
            p["sleep"] = val
        elif norm_need in ("tuvalet", "toilet"):
            p["tuvalet"] = val
            p["toilet"] = val
        elif norm_need in ("sicaklik", "warmth", "isitma", "kalorifer"):
            p["sicaklik"] = val
            p["warmth"] = val
        elif norm_need in ("moral", "morale"):
            p["moral"] = val
            p["morale"] = val

        return val

    def set_drain_rate(self, room_type: str, need_type: str, multiplier: float):
        """Configures how fast a need drains or fills inside a specific room type."""
        r_type = room_type.strip().lower()
        n_type = need_type.strip().lower()
        if r_type not in self.drain_rates:
            self.drain_rates[r_type] = {}
        self.drain_rates[r_type][n_type] = float(multiplier)

    def check_penalty(self, player_id: str, need_type: str, target_label: Optional[str] = None) -> Tuple[bool, str]:
        """
        Evaluates whether a player's need has reached critical threshold.
        Applies runtime debuffs and optionally branches execution to a SuraScript label.
        """
        p = self.get_player(player_id)
        norm_need = need_type.strip().lower()
        val = p.get(norm_need, 50.0)
        penalized = False
        penalty_msg = ""

        # Critical threshold checks
        if norm_need in ("aclik", "hunger") and val <= 15.0:
            penalized = True
            penalty_msg = f"{player_id} açlıktan bayılmak üzere! Hız %50 düştü, HP eriyor."
            self.active_penalties[player_id].add("starving")
        elif norm_need in ("uyku", "sleep") and val <= 15.0:
            penalized = True
            penalty_msg = f"{player_id} uykusuzluktan ayakta uyuyor! İsabet oranı ve görüş kısıtlandı."
            self.active_penalties[player_id].add("exhausted")
        elif norm_need in ("tuvalet", "toilet") and val >= 85.0:
            penalized = True
            penalty_msg = f"{player_id} tuvaletini tutamıyor! Altına kaçırma paniği ile askerlerini yönetemiyor."
            self.active_penalties[player_id].add("bursting")
        elif norm_need in ("sicaklik", "warmth", "isitma", "kalorifer") and val <= 20.0:
            penalized = True
            penalty_msg = f"{player_id} tir tir titriyor (Kalorifer kapalı)! Donma hasarı başladı."
            self.active_penalties[player_id].add("freezing")
        elif norm_need in ("moral", "morale") and val <= 20.0:
            penalized = True
            penalty_msg = f"{player_id} askerlerinin morali sıfırlandı! İsyan riski yüksek."
            self.active_penalties[player_id].add("mutiny")

        if penalized and target_label:
            # Trigger jump in SuraScript runner if available
            runner = self.engine.context.get("runner")
            if runner and hasattr(runner, "jump_to_label"):
                runner.jump_to_label(str(target_label).strip())

        return penalized, penalty_msg

    def update_cycle(self, player_id: str, current_room_type: str = "general", delta_sec: float = 1.0):
        """Simulates time passage and need drains according to room environment."""
        p = self.get_player(player_id)
        rates = self.drain_rates.get(current_room_type.lower(), self.drain_rates["general"])

        # Hunger drains over time
        h_mult = rates.get("hunger", rates.get("aclik", 1.0))
        p["hunger"] = max(0.0, min(100.0, p["hunger"] - (0.5 * h_mult * delta_sec)))
        p["aclik"] = p["hunger"]

        # Sleep drains over time
        s_mult = rates.get("sleep", rates.get("uyku", 1.0))
        p["sleep"] = max(0.0, min(100.0, p["sleep"] - (0.4 * s_mult * delta_sec)))
        p["uyku"] = p["sleep"]

        # Toilet fills up over time
        t_mult = rates.get("toilet", rates.get("tuvalet", 1.0))
        p["toilet"] = max(0.0, min(100.0, p["toilet"] + (0.6 * t_mult * delta_sec)))
        p["tuvalet"] = p["toilet"]

        # Warmth depends on room heating
        w_mult = rates.get("warmth", rates.get("sicaklik", 1.0))
        p["warmth"] = max(0.0, min(100.0, p["warmth"] - (0.3 * w_mult * delta_sec)))
        p["sicaklik"] = p["warmth"]


# ==============================================================================
# 3. ROOM SELECTION, RADIATORS & BOTTLE SPIN DRAFT
# ==============================================================================
class RoomManager:
    """Manages house rooms, radiator heat allocation, room bonuses, and draft bottle spinning."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        # room_name -> dict(owner, room_type, radiator_level, bonus_summary, claimed)
        self.rooms: Dict[str, Dict[str, Any]] = {
            "mutfak": {
                "owner": None,
                "room_type": "kitchen",
                "heat": 80,
                "bonus": "Açlık tüketimi %70 daha yavaş, sandviç stoğu",
                "spawn_rate": 1.2
            },
            "banyo": {
                "owner": None,
                "room_type": "toilet",
                "heat": 70,
                "bonus": "Anında tuvalet ihtiyacı giderme, sabun mühimmatı",
                "spawn_rate": 1.0
            },
            "yatak_odasi": {
                "owner": None,
                "room_type": "bedroom",
                "heat": 90,
                "bonus": "Mükemmel uyku ve dinlenme, yastık kalkanı",
                "spawn_rate": 1.1
            },
            "kazan_dairesi": {
                "owner": None,
                "room_type": "boiler_room",
                "heat": 100,
                "bonus": "Tüm evin kalorifer vanalarını kontrol eder! Rakipleri dondurabilir.",
                "spawn_rate": 1.4
            },
            "salon": {
                "owner": None,
                "room_type": "living_room",
                "heat": 85,
                "bonus": "Televizyon ve propaganda yayını yapabilme",
                "spawn_rate": 1.3
            },
            "koridor_bunker": {
                "owner": None,
                "room_type": "corridor",
                "heat": 40,
                "bonus": "Keko askerlerin en hızlı intikal ettiği stratejik dar boğaz",
                "spawn_rate": 1.6
            }
        }
        self.last_spun_player: Optional[str] = None

    def spin_bottle(self, player_candidates: List[str], target_var: Optional[str] = None) -> str:
        """
        Simulates spinning a bottle on the floor/table to randomly pick a player for the room draft.
        Stores the winning player in SuraScript variables.
        """
        if not player_candidates:
            selected = "player1"
        else:
            selected = random.choice(player_candidates).strip()

        self.last_spun_player = selected

        if target_var:
            v_name = target_var.replace("$", "").strip()
            self.engine.context.setdefault("variables", {})[v_name] = selected

        return selected

    def claim_room(self, player_id: str, room_name: str) -> bool:
        """Assigns room ownership to a player and registers immediate environmental bonuses."""
        r_name = room_name.strip().lower()
        if r_name not in self.rooms:
            # Dynamically register custom room
            self.rooms[r_name] = {
                "owner": player_id,
                "room_type": r_name,
                "heat": 75,
                "bonus": f"Özel {room_name} Sığınağı",
                "spawn_rate": 1.0
            }
        else:
            self.rooms[r_name]["owner"] = player_id

        # Boost player warmth based on room radiator
        heat = self.rooms[r_name].get("heat", 75)
        self.engine.needs.set_need(player_id, "warmth", heat)

        return True

    def set_radiator_level(self, room_name: str, heat_level: int):
        """Adjusts the radiator heat level in a room."""
        r_name = room_name.strip().lower()
        if r_name in self.rooms:
            self.rooms[r_name]["heat"] = max(0, min(100, int(heat_level)))


# ==============================================================================
# 4. MINIATURE SOLDIER KEKO & SWARM AI (.unit)
# ==============================================================================
class UnitBehaviorManager:
    """Manages miniature soldiers, keko corridor harassers, and autonomous spawn timers."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        # unit_id -> dict
        self.units: Dict[str, Dict[str, Any]] = {}
        # room_id -> dict(interval, count, last_spawn, owner)
        self.spawn_timers: Dict[str, Dict[str, Any]] = {}
        self.unit_counter = 0

    def spawn_unit(self, unit_id: str, owner_id: str, room_id: str, behavior: str = "keko_corridor") -> Dict[str, Any]:
        """Spawns an autonomous miniature soldier with assigned AI personality."""
        u_id = str(unit_id)
        unit = {
            "id": u_id,
            "owner": str(owner_id),
            "room": str(room_id),
            "behavior": str(behavior).lower(),
            "hp": 50,
            "morale": 100,
            "x": 0.0,
            "y": 0.0,
            "target": None,
            "taunts": [
                "Hayırdır birader kime baktın?",
                "Tespihime basma kafanı gözünü kırarım!",
                "Bu koridorun haracını verdin mi sen?",
                "Hop bilader sağdan devam et!"
            ]
        }
        self.units[u_id] = unit
        return unit

    def set_behavior(self, unit_id: str, behavior_type: str) -> bool:
        """Sets miniature soldier AI state: strict_orders, keko_corridor, looter, guard."""
        u_id = str(unit_id)
        if u_id in self.units:
            self.units[u_id]["behavior"] = behavior_type.strip().lower()
            return True
        return False

    def setup_spawn_timer(self, room_id: str, interval_sec: float, count: int, owner_id: str = "player1"):
        """Configures automated periodic miniature soldier production from a room."""
        self.spawn_timers[str(room_id).lower()] = {
            "interval": max(0.5, float(interval_sec)),
            "count": max(1, int(count)),
            "last_spawn": time.time(),
            "owner": str(owner_id)
        }

    def update_timers(self, current_time: Optional[float] = None) -> List[Dict[str, Any]]:
        """Checks and executes active spawn timers."""
        now = current_time or time.time()
        spawned = []
        for r_id, timer in self.spawn_timers.items():
            if now - timer["last_spawn"] >= timer["interval"]:
                timer["last_spawn"] = now
                for _ in range(timer["count"]):
                    self.unit_counter += 1
                    u_id = f"unit_{r_id}_{self.unit_counter}"
                    u = self.spawn_unit(u_id, timer["owner"], r_id, "keko_corridor")
                    spawned.append(u)
        return spawned


# ==============================================================================
# 5. DIPLOMACY MEETINGS & CHAOS RAIDS (.diplomacy)
# ==============================================================================
class DiplomacyManager:
    """Manages peaceful diplomatic summits and hilarious disruptive raids."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        # room_id -> dict(active, host, attendees, channel_muted, raid_history)
        self.active_meetings: Dict[str, Dict[str, Any]] = {}

    def start_meeting(self, room_id: str, host_id: str = "player1", attendees: Optional[List[str]] = None) -> bool:
        """Convenes a diplomatic summit in a designated room and opens local communication."""
        r_id = room_id.strip().lower()
        att = attendees or [host_id]
        self.active_meetings[r_id] = {
            "active": True,
            "host": host_id,
            "attendees": att,
            "muted": False,
            "raid_history": []
        }
        # Open network voice channel for the room
        self.engine.network.create_voice_channel(f"meeting_{r_id}")
        return True

    def raid_meeting(self, raider_id: str, target_room_id: str, action_type: str = "kaka_firlat") -> Tuple[bool, str]:
        """
        Raids an ongoing diplomatic meeting with comedic or biological disruption.
        action_type: kaka_firlat, iseyerek_bas, megafon_troll, ses_kes
        """
        r_id = target_room_id.strip().lower()
        if r_id not in self.active_meetings or not self.active_meetings[r_id]["active"]:
            return False, f"Odada ({r_id}) devam eden bir toplantı bulunamadı!"

        meet = self.active_meetings[r_id]
        act = action_type.strip().lower()
        raid_desc = ""

        if act in ("kaka_firlat", "poop_throw"):
            meet["muted"] = True
            raid_desc = f"BASKIN! {raider_id} toplantı masasına dev bir KAKA fırlattı! Diplomatlar çığlık atarak kaçıştı, ses kanalı kilitlendi!"
            # Morale debuff for all attendees
            for att in meet["attendees"]:
                p = self.engine.needs.get_player(att)
                p["morale"] = max(0.0, p["morale"] - 45.0)
        elif act in ("iseyerek_bas", "urine_flood"):
            meet["active"] = False
            raid_desc = f"KAOS! {raider_id} odaya baskın yapıp ortalığı batırdı! Toplantı resmen iptal edildi, herkes sırılsıklam!"
            for att in meet["attendees"]:
                p = self.engine.needs.get_player(att)
                p["warmth"] = max(0.0, p["warmth"] - 40.0)
        else: # Megaphone / noise sabotage
            meet["muted"] = True
            raid_desc = f"SABOTAJ! {raider_id} son ses vuvuzela ve megafon ile toplantıyı bastı! Kimse birbirini duyamıyor!"

        meet["raid_history"].append({"raider": raider_id, "action": act, "time": time.time()})
        # Sabotage voice network stream
        self.engine.network.sabotage_voice_channel(raider_id, f"meeting_{r_id}")

        return True, raid_desc

    def end_meeting(self, room_id: str):
        """Ends the diplomatic summit peacefully."""
        r_id = room_id.strip().lower()
        if r_id in self.active_meetings:
            self.active_meetings[r_id]["active"] = False


# ==============================================================================
# 6. GLOBAL NEWS FEED & PROPAGANDA (.news)
# ==============================================================================
class NewsFeedManager:
    """Manages player announcements, propaganda broadcasts, and profanity filtering."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        self.broadcasts: List[Dict[str, Any]] = []
        self.filter_profanity_enabled = True

    def sanitize_text(self, text: str) -> str:
        """Sanitizes text with hilarious comedic sound effect replacements."""
        if not self.filter_profanity_enabled:
            return text
        words = text.split()
        sanitized = []
        for w in words:
            clean = "".join(ch for ch in w if ch.isalnum()).lower()
            if clean in CENSORED_WORDS:
                rep = random.choice(COMIC_REPLACEMENTS)
                sanitized.append(rep)
            else:
                sanitized.append(w)
        return " ".join(sanitized)

    def broadcast(self, author_id: str, raw_text: str) -> Dict[str, Any]:
        """Publishes a news alert or propaganda notice to all players."""
        clean_text = self.sanitize_text(raw_text)
        entry = {
            "author": author_id,
            "text": clean_text,
            "timestamp": time.time(),
            "formatted": f"📢 [HABER AJANSI - {author_id}]: {clean_text}"
        }
        self.broadcasts.append(entry)
        # Also trigger RPC broadcast to sync news ticker across network
        self.engine.network.rpc_broadcast("NEW_TICKER", author_id, clean_text)
        return entry

    def set_filter(self, enabled: bool):
        self.filter_profanity_enabled = bool(enabled)


# ==============================================================================
# 7. ABSURD BIOLOGICAL ACTIONS (.action)
# ==============================================================================
class ActionPayloadManager:
    """Manages throwing hilarious biological and environmental projectiles."""

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        self.action_history: List[Dict[str, Any]] = []

    def throw_payload(self, source_id: str, target_id: str, payload_type: str) -> Tuple[bool, str]:
        """
        Throws an absurd payload at a rival player or unit.
        payloads: kaka (poop), su (cold water), cop (garbage), terlik (flying slipper)
        """
        ptype = payload_type.strip().lower()
        success = True
        desc = ""

        target_needs = self.engine.needs.get_player(target_id)

        if ptype in ("kaka", "poop"):
            target_needs["morale"] = max(0.0, target_needs["morale"] - 35.0)
            target_needs["toilet"] = max(0.0, target_needs["toilet"] - 30.0)
            desc = f"💩 BİYOLOJİK SALDIRI! {source_id}, {target_id}'nin kafasına tam isabet kaka fırlattı! Hedefin morali çöktü."
        elif ptype in ("su", "water"):
            target_needs["warmth"] = max(0.0, target_needs["warmth"] - 50.0)
            desc = f"💧 SOĞUK DUŞ! {source_id}, {target_id}'ye bir kova buz gibi su boca etti! Hedef üşüyor ve tir tir titriyor."
        elif ptype in ("cop", "trash", "garbage"):
            target_needs["morale"] = max(0.0, target_needs["morale"] - 20.0)
            desc = f"🗑️ ÇÖP BOMBARDIMANI! {source_id}, {target_id}'yi çöp torbasıyla sersemletti!"
        elif ptype in ("terlik", "slipper"):
            target_needs["morale"] = max(0.0, target_needs["morale"] - 40.0)
            desc = f"🩴 ANNE TERLİĞİ! {source_id} tarafından fırlatılan terlik güdümlü füze gibi {target_id}'ye çarptı!"
        else:
            desc = f"🎯 {source_id}, {target_id}'ye {ptype} fırlattı!"

        self.action_history.append({
            "source": source_id,
            "target": target_id,
            "type": ptype,
            "time": time.time()
        })

        # Trigger RPC animation
        self.engine.network.rpc_broadcast("PLAYLOAD_EFFECT", source_id, target_id, ptype)
        return success, desc


# ==============================================================================
# 8. MULTIPLAYER NETWORK PROTOCOL MANAGER (.network)
# ==============================================================================
class MultiplayerNetworkManager:
    """
    High-performance network simulation managing:
    - Lobby rooms & slot assignment
    - Remote Procedure Calls (RPC send & broadcast)
    - Compressed transform position sync (up to 60Hz)
    - Dynamic room/unit network authority transfer
    - Abstract localized voice channels & sabotage
    """

    def __init__(self, engine: "MiniWarEngine"):
        self.engine = engine
        # Lobby state
        self.active_lobby: Optional[Dict[str, Any]] = None
        # RPC packet backlog: list of packets
        self.rpc_packet_queue: List[Dict[str, Any]] = []
        # Transform sync registry: object_id -> dict(x, y, z, hz, last_update, owner)
        self.sync_transforms: Dict[str, Dict[str, Any]] = {}
        # Voice channels: channel_id -> dict(listeners, muted, sabotaged)
        self.voice_channels: Dict[str, Dict[str, Any]] = {}

    # --- 8.1 LOBBY & MATCHMAKING ---
    def create_lobby(self, lobby_name: str, max_players: int = 8, port: int = 7777) -> Dict[str, Any]:
        """Creates an authoritative multiplayer lobby for the tabletop room draft."""
        self.active_lobby = {
            "name": str(lobby_name),
            "max_players": int(max_players),
            "port": int(port),
            "slots": {},  # player_id -> room_type
            "draft_active": False,
            "draft_duration": 30,
            "state": "WAITING_FOR_PLAYERS"
        }
        return self.active_lobby

    def set_slot(self, player_id: str, chosen_room_type: str) -> bool:
        """Locks in a player's starting room type during the lobby phase."""
        if not self.active_lobby:
            self.create_lobby("MainLobby")
        self.active_lobby["slots"][str(player_id)] = str(chosen_room_type).lower()
        self.rpc_broadcast("SLOT_UPDATE", str(player_id), str(chosen_room_type))
        return True

    def start_draft(self, duration_sec: float = 30.0) -> bool:
        """Synchronizes and starts the bottle-spinning draft phase across all clients."""
        if not self.active_lobby:
            self.create_lobby("MainLobby")
        self.active_lobby["draft_active"] = True
        self.active_lobby["draft_duration"] = float(duration_sec)
        self.active_lobby["state"] = "DRAFTING"
        self.rpc_broadcast("DRAFT_STARTED", float(duration_sec))
        return True

    # --- 8.2 RPC COMMANDS ---
    def rpc_send(self, target_client_id: str, command_name: str, *params) -> Dict[str, Any]:
        """Directs a remote procedure call specifically to a single client."""
        packet = {
            "type": "RPC_DIRECT",
            "target": str(target_client_id),
            "cmd": str(command_name),
            "params": list(params),
            "seq": len(self.rpc_packet_queue) + 1,
            "timestamp": time.time()
        }
        self.rpc_packet_queue.append(packet)
        return packet

    def rpc_broadcast(self, command_name: str, *params) -> Dict[str, Any]:
        """Broadcasts an authoritative event packet to all connected clients."""
        packet = {
            "type": "RPC_BROADCAST",
            "target": "*",
            "cmd": str(command_name),
            "params": list(params),
            "seq": len(self.rpc_packet_queue) + 1,
            "timestamp": time.time()
        }
        self.rpc_packet_queue.append(packet)
        return packet

    # --- 8.3 TRANSFORM & AUTHORITY SYNC ---
    def sync_transform(self, object_id: str, update_hz: float, x: float, y: float, z: float = 0.0) -> Dict[str, Any]:
        """Compresses and synchronizes unit/object transform data at designated frequency."""
        obj_key = str(object_id)
        sync_data = {
            "id": obj_key,
            "hz": max(1.0, min(120.0, float(update_hz))),
            "x": round(float(x), 3),
            "y": round(float(y), 3),
            "z": round(float(z), 3),
            "last_update": time.time()
        }
        self.sync_transforms[obj_key] = sync_data
        return sync_data

    def transfer_authority(self, object_or_room_id: str, new_owner_id: str) -> bool:
        """Transfers network master authority of a conquered room or unit."""
        key = str(object_or_room_id).lower()
        if key in self.engine.rooms.rooms:
            self.engine.rooms.rooms[key]["owner"] = str(new_owner_id)
        if key in self.sync_transforms:
            self.sync_transforms[key]["owner"] = str(new_owner_id)
        self.rpc_broadcast("AUTHORITY_TRANSFERRED", key, str(new_owner_id))
        return True

    # --- 8.4 VOICE CHANNELS & SABOTAGE ---
    def create_voice_channel(self, channel_id: str) -> Dict[str, Any]:
        """Establishes an isolated virtual voice communication channel."""
        c_id = str(channel_id).lower()
        ch = {
            "id": c_id,
            "active": True,
            "muted": False,
            "sabotaged_by": None
        }
        self.voice_channels[c_id] = ch
        return ch

    def sabotage_voice_channel(self, raider_id: str, channel_id: str) -> bool:
        """Injects static noise, muting, and disruptions into a voice stream."""
        c_id = str(channel_id).lower()
        if c_id not in self.voice_channels:
            self.create_voice_channel(c_id)
        ch = self.voice_channels[c_id]
        ch["muted"] = True
        ch["sabotaged_by"] = str(raider_id)
        self.rpc_broadcast("VOICE_SABOTAGE", c_id, str(raider_id))
        return True


# ==============================================================================
# 9. INTEGRATED MASTER MINI-WAR ENGINE CLASS
# ==============================================================================
class MiniWarEngine:
    """
    Central Coordinator for the Mini-War, Survival Needs, Room Draft,
    and Multiplayer Network system in SuraScript.
    """

    def __init__(self, context: Optional[Dict[str, Any]] = None):
        self.context: Dict[str, Any] = context if context is not None else {}
        self.needs = NeedsManager(self)
        self.rooms = RoomManager(self)
        self.units = UnitBehaviorManager(self)
        self.diplomacy = DiplomacyManager(self)
        self.news = NewsFeedManager(self)
        self.actions = ActionPayloadManager(self)
        self.network = MultiplayerNetworkManager(self)

    def update(self, dt: float = 1.0):
        """Ticks active timers, needs, and unit behaviors."""
        self.units.update_timers()
