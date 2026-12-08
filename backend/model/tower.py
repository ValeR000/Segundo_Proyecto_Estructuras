# Defense tower: it is built on a candidate of GE and keeps its soldiers.

from backend.errors import InvalidOperationError, NotFoundError

MAX_CAPACITY = 3

class Tower:  # A tower with up to 3 places: soldiers present + soldiers on the way
    def __init__(self, vertex_id):
        """Creates an empty tower on the vertex vertex_id of GE (its height is read from that vertex).
        Front: soldiers are the ones inside (they shoot) and reserved are the ones on the way."""
        self.vertex_id = vertex_id
        self.soldiers = [] # ids of the soldiers inside the tower (present)
        self.reserved = [] # ids of the soldiers that are on the way to the tower

    def free_slots(self):
        """Returns how many places are still free: 3 - present - reserved."""
        return MAX_CAPACITY - len(self.soldiers) - len(self.reserved) # the places that are left

    def reserve(self, soldier_id):
        """Keeps a place for a soldier that is on the way.
        Error if that soldier already has a place here, or if the tower is full."""

        if soldier_id in self.reserved or soldier_id in self.soldiers: # before keeping a place, checks the soldier is not already here
            raise InvalidOperationError(soldier_id)

        if self.free_slots() == 0: # the tower is full: the 3 places are taken
            raise InvalidOperationError(self.vertex_id)

        self.reserved.append(soldier_id)

    def cancel_reservation(self, soldier_id):
        """Frees the place of a soldier that was on the way. If it had no place, raises NotFoundError."""

        if soldier_id not in self.reserved: # it is not in the reserved list: not found
            raise NotFoundError(soldier_id)

        self.reserved.remove(soldier_id)

    def arrive(self, soldier_id):
        """A soldier on the way arrives: it moves from reserved to soldiers (now it can shoot).
        If it had no reserved place, raises InvalidOperationError."""

        if soldier_id not in self.reserved: # a soldier arrived without a reserved place
            raise InvalidOperationError(soldier_id)

        self.reserved.remove(soldier_id) # it is no longer on the way because it arrived
        self.soldiers.append(soldier_id) # now it is inside the tower

    def remove_soldier(self, soldier_id):
        """Takes a present soldier out of the tower. If it is not inside, raises NotFoundError."""

        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)

        self.soldiers.remove(soldier_id)
