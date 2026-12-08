# Ways the soldiers can travel: on foot, by motorcycle and by helicopter

import math
from backend.errors import InvalidDataError, InvalidOperationError


def _is_number(value):
    """Checks that the value is a real, finite number (not text, None, True/False, infinity or NaN).
    It is copied in several files on purpose."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class Transport:  # Parent class: capacity, cost and the check of how many soldiers travel
    def __init__(self, capacity, cost):
        """Saves how many soldiers fit (capacity) and how much one trip costs."""

        self.capacity = capacity
        self.cost = cost
        self.wears_bridges = False # the simulation can ask any transport if it wears bridges without checking its class. Only the motorcycle changes it to True

    def check_load(self, amount):
        """Checks how many soldiers go in the trip.
        If it is an integer between 1 and the capacity, nothing happens.
        If it is 0, more than the capacity or not an integer, raises InvalidDataError(amount)."""

        if not isinstance(amount, int) or isinstance(amount, bool):
            raise InvalidDataError(amount)

        if amount < 1 or amount > self.capacity:
            raise InvalidDataError(amount)


class Foot(Transport):  # On foot: 1 soldier, free, uses the walk_time of the edge
    def __init__(self):
        """On foot: capacity 1 and cost 0."""
        super().__init__(1, 0) # capacity 1, cost 0

    def duration(self, edge):
        """Returns the seconds needed to cross the edge on foot (its walk_time).
        If the edge can not be walked (walk_time is None), raises InvalidOperationError."""
        if edge.walk_time is None: # the edge is only for motorcycles: error
            raise InvalidOperationError(edge.id)

        return edge.walk_time


class Motorcycle(Transport):  # By motorcycle: 2 soldiers, free, uses moto_time and wears the bridges
    def __init__(self):
        """By motorcycle: capacity 2, cost 0, and it wears the bridges it crosses."""
        super().__init__(2, 0) # capacity 2, cost 0
        self.wears_bridges = True

    def duration(self, edge):
        """Returns the seconds needed to cross the edge by motorcycle (its moto_time).
        Same as Foot, but with moto_time."""

        if edge.moto_time is None:
            raise InvalidOperationError(edge.id)

        return edge.moto_time


class Helicopter(Transport):  # Helicopter: 4 soldiers, flies straight between vertices and has limited uses
    def __init__(self, id, cost, speed, max_uses, location_id):

        """Creates a helicopter.
        The cost must be a number >= 0, the speed a number > 0 and max_uses an integer >= 1.
        If something is wrong, raises InvalidDataError with the id and the helicopter is not created.
        Front: location_id is where it is parked; uses and max_uses show how many flights are left."""

        if not _is_number(cost) or cost < 0:
            raise InvalidDataError(id)

        if not _is_number(speed) or speed <= 0:
            raise InvalidDataError(id)

        if not isinstance(max_uses, int) or isinstance(max_uses, bool) or max_uses < 1:
            raise InvalidDataError(id)

        super().__init__(4, cost) # capacity 4
        self.id = id
        self.speed = speed
        self.max_uses = max_uses
        self.uses = 0 # flights already made
        self.available = True # False while it is flying
        self.location_id = location_id

    def duration(self, origin_vertex, destination_vertex):
        """Receives two vertices and returns the seconds of the flight: the straight-line distance
        between their x, y coordinates, divided by the speed.
        It does not use edges because it flies straight."""

        dx = destination_vertex.x - origin_vertex.x
        dy = destination_vertex.y - origin_vertex.y
        distance = math.sqrt(dx * dx + dy * dy) # straight-line (Euclidean) distance in 2D

        return distance / self.speed

    def can_fly(self):
        """Returns True if it is free (not flying) and it still has uses left."""
        return self.available and self.uses < self.max_uses

    def use(self):
        """Adds one use. If it can not fly (no uses left or busy), raises InvalidOperationError."""
        if not self.can_fly():
            raise InvalidOperationError(self.id)
        self.uses = self.uses + 1
