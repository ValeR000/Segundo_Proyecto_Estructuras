# Enemy machine of the convoy: its type and its current life

from backend.errors import InvalidDataError, InvalidOperationError
from backend.model.stats import MACHINE_STATS


class Machine:  # One machine; its max life and its reward come from the table, by its type
    def __init__(self, id, machine_type):
        """Creates a machine (tank, truck or robot) with full life.
        If the type does not exist, raises InvalidDataError(id).
        Front: current_hp and max_hp can be used to draw a life bar."""
        if machine_type not in MACHINE_STATS: # if the type is not in the table, error
            raise InvalidDataError(id)

        stats = MACHINE_STATS[machine_type]

        self.id = id
        self.machine_type = machine_type
        self.max_hp = stats["max_health"]
        self.reward = stats["reward"] # money we get when we destroy it
        self.current_hp = self.max_hp

    def is_alive(self):
        """Returns True if the machine still has life."""
        return self.current_hp > 0

    def take_damage(self, amount):
        """Takes 'amount' of life from the machine (never below 0).
        Returns True only in the hit that kills it, so the reward is paid only once."""
        if amount <= 0: # damage of 0 or less is an error
            raise InvalidDataError(self.id)

        if not self.is_alive():
            raise InvalidOperationError(self.id) # a dead machine can not be attacked again: no wasted shots and no double reward

        self.current_hp = max(0, self.current_hp - amount) # amount is the life it loses

        return not self.is_alive()
