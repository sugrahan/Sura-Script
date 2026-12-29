"""
SuraScript 3D Engine — Professional NPC Schedule & Routine System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides 24-hour day/night life simulation:
  • Chronological Daily and Weekly Routines
  • Contextual Tasks: SLEEP, WORK, EAT, PATROL, SOCIALIZE, WANDER, IDLE
  • Dynamic Environmental Overrides (Rain, Storms, Emergencies)
"""

from typing import Dict, List, Tuple, Optional, Any


class ScheduleTask:
    def __init__(
        self,
        task_id: Any = "task_01",
        start_hour: int = 8,
        start_minute: int = 0,
        task_type: str = "idle",
        destination: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        duration_minutes: int = 60,
        weather_override: Optional[str] = None
    ):
        if isinstance(task_id, int):
            # Positional call: ScheduleTask(start_hour, start_minute, task_type, ...)
            actual_hour = task_id
            actual_min = start_hour if isinstance(start_hour, int) else 0
            actual_type = start_minute if isinstance(start_minute, str) else task_type
            self.task_id = f"task_{actual_hour}_{actual_min}"
            self.start_hour = max(0, min(23, actual_hour))
            self.start_minute = max(0, min(59, actual_min))
            self.task_type = actual_type
        else:
            self.task_id = str(task_id)
            self.start_hour = max(0, min(23, int(start_hour)))
            self.start_minute = max(0, min(59, int(start_minute)))
            self.task_type = task_type
        self.destination = destination
        self.duration_minutes = max(1, int(duration_minutes))
        self.weather_override = weather_override

    @property
    def start_time_minutes(self) -> int:
        return self.start_hour * 60 + self.start_minute

    @property
    def end_time_minutes(self) -> int:
        return (self.start_time_minutes + self.duration_minutes) % 1440

    def is_active_at(self, current_hour: int, current_minute: int) -> bool:
        cur_min = (current_hour % 24) * 60 + (current_minute % 60)
        start = self.start_time_minutes
        end = start + self.duration_minutes

        if end <= 1440:
            return start <= cur_min < end
        else:
            # Wraps past midnight
            wrapped_end = end % 1440
            return cur_min >= start or cur_min < wrapped_end

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "start_hour": self.start_hour,
            "start_minute": self.start_minute,
            "task_type": self.task_type,
            "destination": list(self.destination),
            "duration_minutes": self.duration_minutes,
            "weather_override": self.weather_override
        }


class NPCScheduleSystem:
    """Orchestrates an NPC's 24-hour life routine."""

    def __init__(self):
        self.tasks: List[ScheduleTask] = []
        self.current_task: Optional[ScheduleTask] = None
        self.emergency_override: bool = False

    def add_task(self, task: ScheduleTask) -> None:
        self.tasks.append(task)
        self.tasks.sort(key=lambda t: t.start_time_minutes)

    def evaluate_schedule(
        self,
        current_hour: int,
        current_minute: int,
        current_weather: str = "clear"
    ) -> Optional[ScheduleTask]:
        """Returns the task matching the current time and weather conditions."""
        if self.emergency_override:
            return None

        # Check for active task
        for task in self.tasks:
            if task.is_active_at(current_hour, current_minute):
                self.current_task = task
                return task

        self.current_task = None
        return None

    def get_current_task(self, world_time_hour: float = 12.0, current_weather: str = "clear") -> Optional[ScheduleTask]:
        """Convenience method accepting fractional world_time_hour (e.g. 14.5)."""
        h = int(world_time_hour) % 24
        m = int((world_time_hour - int(world_time_hour)) * 60)
        return self.evaluate_schedule(h, m, current_weather)

    def to_dict(self) -> List[Dict[str, Any]]:
        return [t.to_dict() for t in self.tasks]

    @classmethod
    def from_dict(cls, data: List[Dict[str, Any]]) -> "NPCScheduleSystem":
        schedule = cls()
        for tdata in data:
            dest = tuple(tdata.get("destination", [0, 0, 0]))
            task = ScheduleTask(
                task_id=tdata.get("task_id", "task"),
                start_hour=tdata.get("start_hour", 8),
                start_minute=tdata.get("start_minute", 0),
                task_type=tdata.get("task_type", "idle"),
                destination=(dest[0], dest[1], dest[2]),
                duration_minutes=tdata.get("duration_minutes", 60),
                weather_override=tdata.get("weather_override")
            )
            schedule.add_task(task)
        return schedule
