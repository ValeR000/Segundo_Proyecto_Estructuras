# Fixed tables with the stats of the soldiers and the machines (values from the project statement).
# They are completely FIXED: the scenario JSON can not change them.

SOLDIER_STATS = {
    "infantry": {"cost": 100, "damage": 10, "base_range": 5, "frequency": 1},     # frequency = attacks per second
    "sniper": {"cost": 300, "damage": 50, "base_range": 20, "frequency": 0.5},
    "artillery": {"cost": 500, "damage": 100, "base_range": 15, "frequency": 0.2},  # hits every machine in range
}

MACHINE_STATS = {
    "tank": {"max_health": 200, "reward": 150},   # reward = money we get when we destroy it
    "truck": {"max_health": 100, "reward": 100},
    "robot": {"max_health": 50, "reward": 50},
}


# --- Fab: effective range of a soldier (Fab, task 3). Agreement with Valery (D73): do not change its name or parameters ---

import math
from backend.errors import InvalidDataError


def _is_number(value):
    """Fab. Checks that the value is a real, finite number (not text, not None, not True/False)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def effective_range(base_range, beta, height):
    """Fab. Returns the effective range of a soldier in a tower: Ref = Rbase * (1 + beta * z) (PDF, section 5).
    base_range is the base range of the soldier (Rbase), beta comes from the scenario and height is the
    height z of the tower. So a higher tower lets the soldier shoot farther.
    The three values must be numbers >= 0; if not, raises InvalidDataError with the bad value.
    It is used by the combat (Fab) and by the danger of the corridors (Valery)."""
    for value in (base_range, beta, height):
        if not _is_number(value) or value < 0:
            raise InvalidDataError(value)

    return base_range * (1 + beta * height)
