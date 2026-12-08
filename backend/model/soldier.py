# Soldier of the resistance: its type, its status and where it is
from backend.errors import InvalidDataError
from backend.model.stats import SOLDIER_STATS

STATUSES = ("base", "tower", "transit", "rebuilding", "helipad") # where the soldier can be / what it is doing


class Soldier:  # One soldier: its cost, damage, range and frequency come from the table, by its type
    def __init__(self, id, soldier_type, location_id, status="base"):
        """Creates a soldier of a type (infantry, sniper or artillery).
        If the type or the status do not exist, raises InvalidDataError(id).
        Front: status says what to draw (in the base, in a tower, traveling, rebuilding a bridge or
        waiting at a helipad) and location_id says in which vertex."""

        # these ifs check that what comes in exists in stats.py
        if soldier_type not in SOLDIER_STATS: # unknown type: error
            raise InvalidDataError(id)

        if status not in STATUSES:
            raise InvalidDataError(id)

        stats = SOLDIER_STATS[soldier_type]

        self.id = id
        self.soldier_type = soldier_type
        self.status = status
        self.location_id = location_id

    # all of this comes from stats
        self.cost = stats["cost"]
        self.damage = stats["damage"]
        self.base_range = stats["base_range"]
        self.frequency = stats["frequency"]

# IMPORTANT:
# There is only one Soldier class, with a soldier_type that can be one of the 3 types of the statement.
# What changes between types (cost, damage, range, frequency) is read from the table in stats.py.
# The machines work the same way: only one Machine class with machine_type. A MACHINE IS THE ENEMY.
