# Elevated graph (GE): paths and bridges of the soldiers. The towers go here.

# Both child classes (GE and GM) inherit from Graph and first do their own checks.
# If everything is fine, they call Graph, which checks repeated ids and that the vertices exist.
# Only when Graph added the vertex, they save its special type (base, entrance, exit).
# If any check fails, the graph stays exactly as it was.

# WHAT IS THE BASE:
# A vertex of GE with vertex_type = "base", and there is only one.
# It is the starting point: the bought soldiers appear there, and the MST and the distances used to
# choose the towers are measured from there.
# It is also where the soldiers go back when the helicopter could not leave them in any tower.

import math

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from backend.graphs.graph import Graph

VERTEX_TYPES = ("base", "tower_candidate", "transit", "helipad") # vertex types allowed in GE


def _is_number(value):
    """Checks that the value is a real, finite number:
    isinstance only accepts int or float (it rejects text and None),
    True/False are left out, and isfinite rejects infinity and NaN."""

    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class ElevatedGraph(Graph):  # Graph with the GE rules: only one base, valid times and bridges
    def __init__(self):
        """Creates an empty GE. base_id stays None until the base is added."""
        super().__init__() # super() means "call the parent version", so it calls Graph
        self.base_id = None
        # GE checks its own rules,
        # and then with super().add_vertex(vertex) it gives the vertex to the parent for the general part (repeated id and saving it)



    def add_vertex(self, vertex):
        """Adds a vertex to GE after checking the GE rules:
        coordinates are numbers >= 0, the type is valid, a tower candidate has watch_radius > 0
        and height >= 0 (the other vertices must have them in None), and there is only one base."""
        if not (_is_number(vertex.x) and _is_number(vertex.y)) or vertex.x < 0 or vertex.y < 0: # x and y must be numbers and not negative (with only _is_number, x = -5 would pass)
            raise InvalidDataError(vertex.id)

        if vertex.vertex_type not in VERTEX_TYPES: # if the type is not in the list, error
            raise InvalidDataError(vertex.id)

        # IF IT IS A TOWER CANDIDATE
        if vertex.vertex_type == "tower_candidate":

            # checks the watch radius (RV)
            if not _is_number(vertex.watch_radius) or vertex.watch_radius <= 0:
                raise InvalidDataError(vertex.id)

            # checks the height of the tower
            if not _is_number(vertex.height) or vertex.height < 0:
                raise InvalidDataError(vertex.id)

        elif vertex.watch_radius is not None or vertex.height is not None: # a vertex that is not a candidate but has radius or height is an error
            raise InvalidDataError(vertex.id)

        if vertex.vertex_type == "base" and self.base_id is not None: # there is already a base: error
            raise InvalidOperationError(vertex.id)

        super().add_vertex(vertex) # gives the vertex to Graph, which checks the id is not repeated

        if vertex.vertex_type == "base": # only now that it was added, it is saved as the base
            self.base_id = vertex.id



    def add_edge(self, edge):
        """Adds a path of GE after checking: it has at least walk_time or moto_time, the times are
        numbers > 0, and if it is a bridge its max_resistance is an integer > 0."""
        if edge.walk_time is None and edge.moto_time is None: # a path that nobody can use
            raise InvalidDataError(edge.id)

        for time in (edge.walk_time, edge.moto_time): # checks walk_time and moto_time one by one

            if time is not None and (not _is_number(time) or time <= 0): # if there is a time but it is not a valid number, error
                raise InvalidDataError(edge.id)

        if edge.is_bridge: # if it is a bridge, it checks the resistance
            resistance = edge.max_resistance

            if not isinstance(resistance, int) or isinstance(resistance, bool) or resistance <= 0:
                raise InvalidDataError(edge.id) # it must be an integer > 0 (not a decimal, True/False, text or None)

        super().add_edge(edge) # if everything is fine, gives the edge to the parent Graph



    def remove_vertex(self, vertex_id):
        """Takes a vertex out of GE. The base can not be removed (InvalidOperationError)."""

        if vertex_id == self.base_id: # the base can not be removed: the soldiers live there
            raise InvalidOperationError(vertex_id)

        super().remove_vertex(vertex_id)



    def get_base(self):
        """Returns the base vertex. If there is no base, raises NotFoundError("base")."""

        if self.base_id is None:
            raise NotFoundError("base")

        return self.vertices[self.base_id]



# Both get methods walk the dict of vertices (with .values) and keep the ones of one type
    def get_candidates(self):
        """Returns a list with the vertices that can have a tower (tower_candidate).
        The tower proposal chooses among these."""

        candidates = []

        for vertex in self.vertices.values():

            if vertex.vertex_type == "tower_candidate":
                candidates.append(vertex)

        return candidates


    def get_helipads(self):
        """Returns a list with the helipad vertices (where helicopters can land and wait)."""

        helipads = []

        for vertex in self.vertices.values():

            if vertex.vertex_type == "helipad":
                helipads.append(vertex)

        return helipads
