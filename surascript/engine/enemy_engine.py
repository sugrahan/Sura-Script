"""
Enemy AI and Pathfinding Engine for SuraScript.
Implements optimized A* (A-Star) grid pathfinding, Finite State Machine (FSM),
line-of-sight raycasting, and tactical enemy behavior (Patrol, Chase, Attack, Flee).
"""

import heapq
import math
from enum import Enum
from typing import Dict, List, Tuple, Set, Optional, Callable


class EnemyAIState(Enum):
    IDLE = "IDLE"
    PATROL = "PATROL"
    ALERT = "ALERT"
    CHASE = "CHASE"
    ATTACK = "ATTACK"
    FLEE = "FLEE"


def a_star_pathfind(start: Tuple[int, int], goal: Tuple[int, int],
                      obstacles: Set[Tuple[int, int]],
                      max_depth: int = 150) -> List[Tuple[int, int]]:
    """
    A* algorithm on a 2D integer grid.
    Returns list of coordinates from next step to goal inclusive.
    """
    if start == goal:
        return []

    def heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    # Priority queue holds: (f_score, counter, current_node)
    counter = 0
    open_set = []
    heapq.heappush(open_set, (heuristic(start, goal), counter, start))

    came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
    g_score: Dict[Tuple[int, int], int] = {start: 0}

    iterations = 0
    # 4 orthogonal directions
    neighbors = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    while open_set and iterations < max_depth:
        iterations += 1
        _, _, current = heapq.heappop(open_set)

        if current == goal:
            # Reconstruct path
            path = []
            curr = current
            while curr in came_from:
                path.append(curr)
                curr = came_from[curr]
            path.reverse()
            return path

        for dx, dy in neighbors:
            neighbor = (current[0] + dx, current[1] + dy)
            # Cannot walk into obstacles unless it is the goal itself
            if neighbor in obstacles and neighbor != goal:
                continue

            tentative_g = g_score[current] + 1
            if tentative_g < g_score.get(neighbor, float('inf')):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f = tentative_g + heuristic(neighbor, goal)
                counter += 1
                heapq.heappush(open_set, (f, counter, neighbor))

    return []


class Enemy:
    """Enemy entity with FSM AI and combat stats."""

    def __init__(self, entity_id: str, name: str, x: int, y: int,
                 char: str = "E", color: str = "bright_red",
                 hp: int = 30, attack: int = 5,
                 aggro_radius: int = 8, attack_range: int = 1,
                 ai_type: str = "CHASE", speed_cooldown: int = 2):
        self.id = entity_id
        self.name = name
        self.x = x
        self.y = y
        self.char = char
        self.color = color
        self.hp = hp
        self.max_hp = hp
        self.attack_power = attack
        self.aggro_radius = aggro_radius
        self.attack_range = attack_range
        self.state = EnemyAIState.IDLE if ai_type == "IDLE" else EnemyAIState.PATROL
        self.ai_type = ai_type
        self.speed_cooldown = speed_cooldown
        self.cooldown_counter = 0

        self.patrol_waypoints: List[Tuple[int, int]] = [(x, y)]
        self.current_waypoint_idx: int = 0
        self.last_known_target_pos: Optional[Tuple[int, int]] = None

    def distance_to(self, target_pos: Tuple[int, int]) -> float:
        return math.hypot(self.x - target_pos[0], self.y - target_pos[1])

    def take_damage(self, amount: int) -> bool:
        """Apply damage and return True if enemy died."""
        self.hp = max(0, self.hp - amount)
        return self.hp <= 0


class EnemyEngine:
    """Manages enemies, AI state evaluation, and movement arbitration."""

    def __init__(self):
        self.enemies: Dict[str, Enemy] = {}
        self.on_attack_callback: Optional[Callable[[Enemy, int], None]] = None

    def spawn(self, entity_id: str, name: str, x: int, y: int,
              char: str = "g", color: str = "bright_green",
              hp: int = 25, attack: int = 5,
              aggro_radius: int = 8, ai_type: str = "CHASE") -> Enemy:
        enemy = Enemy(entity_id, name, int(x), int(y), char, color,
                      int(hp), int(attack), int(aggro_radius), ai_type=ai_type)
        self.enemies[entity_id] = enemy
        return enemy

    def remove(self, entity_id: str):
        self.enemies.pop(entity_id, None)

    def get_enemy(self, entity_id: str) -> Optional[Enemy]:
        return self.enemies.get(entity_id)

    def set_waypoints(self, entity_id: str, waypoints: List[Tuple[int, int]]):
        enemy = self.get_enemy(entity_id)
        if enemy:
            enemy.patrol_waypoints = waypoints
            enemy.current_waypoint_idx = 0

    def update(self, player_pos: Tuple[int, int], obstacles: Set[Tuple[int, int]]):
        """
        Runs one step of AI FSM for all active enemies.
        Updates positions towards target or patrol waypoints.
        """
        # Collect occupied enemy positions so enemies do not stack on each other
        enemy_positions = {(e.x, e.y) for e in self.enemies.values()}

        for enemy in list(self.enemies.values()):
            if enemy.hp <= 0:
                continue

            # Speed cooldown check
            enemy.cooldown_counter += 1
            if enemy.cooldown_counter < enemy.speed_cooldown:
                continue
            enemy.cooldown_counter = 0

            dist = enemy.distance_to(player_pos)

            # 1. State Evaluation (FSM Transitions)
            if enemy.hp <= (enemy.max_hp * 0.2) and enemy.ai_type == "FLEE":
                enemy.state = EnemyAIState.FLEE
            elif dist <= enemy.attack_range:
                enemy.state = EnemyAIState.ATTACK
            elif dist <= enemy.aggro_radius:
                enemy.state = EnemyAIState.CHASE
                enemy.last_known_target_pos = player_pos
            else:
                if enemy.patrol_waypoints and len(enemy.patrol_waypoints) > 1:
                    enemy.state = EnemyAIState.PATROL
                else:
                    enemy.state = EnemyAIState.IDLE

            # 2. State Actions
            if enemy.state == EnemyAIState.ATTACK:
                if self.on_attack_callback:
                    self.on_attack_callback(enemy, enemy.attack_power)

            elif enemy.state == EnemyAIState.CHASE:
                # Calculate A* path to player
                current_obstacles = obstacles | (enemy_positions - {(enemy.x, enemy.y)})
                path = a_star_pathfind((enemy.x, enemy.y), player_pos, current_obstacles)
                if path and path[0] != player_pos:
                    # Move to next tile if not player's tile
                    enemy_positions.remove((enemy.x, enemy.y))
                    enemy.x, enemy.y = path[0]
                    enemy_positions.add((enemy.x, enemy.y))

            elif enemy.state == EnemyAIState.PATROL:
                target_wp = enemy.patrol_waypoints[enemy.current_waypoint_idx]
                if (enemy.x, enemy.y) == target_wp:
                    enemy.current_waypoint_idx = (enemy.current_waypoint_idx + 1) % len(enemy.patrol_waypoints)
                    target_wp = enemy.patrol_waypoints[enemy.current_waypoint_idx]

                current_obstacles = obstacles | (enemy_positions - {(enemy.x, enemy.y)})
                path = a_star_pathfind((enemy.x, enemy.y), target_wp, current_obstacles)
                if path:
                    enemy_positions.remove((enemy.x, enemy.y))
                    enemy.x, enemy.y = path[0]
                    enemy_positions.add((enemy.x, enemy.y))

            elif enemy.state == EnemyAIState.FLEE:
                # Step in direction opposite to player
                dx = -1 if player_pos[0] > enemy.x else (1 if player_pos[0] < enemy.x else 0)
                dy = -1 if player_pos[1] > enemy.y else (1 if player_pos[1] < enemy.y else 0)
                candidate = (enemy.x + dx, enemy.y + dy)
                if candidate not in obstacles and candidate not in enemy_positions:
                    enemy_positions.remove((enemy.x, enemy.y))
                    enemy.x, enemy.y = candidate
                    enemy_positions.add((enemy.x, enemy.y))
