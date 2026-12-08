# Maze graph (GM): corridors where the enemy convoy moves, from the entrance to the exit

import math

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from backend.graphs.graph import Graph

VERTEX_TYPES = ("entrance", "exit", None) # None is a normal intersection


def _is_number(value):
    """Checks that the value is a real, finite number (not text, None, True/False, infinity or NaN).
    It is the same function as in EG.py (it is copied on purpose, D25)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class MazeGraph(Graph):  # Graph with the GM rules: one entrance, one exit and valid corridors
    def __init__(self):
        """Creates an empty GM. entrance_id and exit_id stay None until they are added."""
        super().__init__()
        self.entrance_id = None
        self.exit_id = None

    def add_vertex(self, vertex):
        """Adds an intersection to GM after checking: coordinates are numbers, the type is valid,
        and there is only one entrance and only one exit."""

        if not (_is_number(vertex.x) and _is_number(vertex.y)): # the position must be valid numbers
            raise InvalidDataError(vertex.id)

        if vertex.vertex_type not in VERTEX_TYPES:
            raise InvalidDataError(vertex.id)

        if vertex.vertex_type == "entrance" and self.entrance_id is not None: # only one entrance and one exit
            raise InvalidOperationError(vertex.id)

        if vertex.vertex_type == "exit" and self.exit_id is not None:
            raise InvalidOperationError(vertex.id)

        super().add_vertex(vertex)

        # only now that Graph added it, it is saved as the entrance or the exit
        if vertex.vertex_type == "entrance":
            self.entrance_id = vertex.id

        elif vertex.vertex_type == "exit":
            self.exit_id = vertex.id

    def add_edge(self, edge):
        """Adds a corridor to GM. Its length and speed must be numbers > 0
        (the convoy needs them to know how long it takes: length / speed)."""

        for value in (edge.length, edge.speed):

            if not _is_number(value) or value <= 0:
                raise InvalidDataError(edge.id)

        super().add_edge(edge)

    def remove_vertex(self, vertex_id):
        """Takes an intersection out of GM. If it was the entrance or the exit, that id goes back to None
        (the graph can be edited like that, but the game asks for both before it starts)."""

        super().remove_vertex(vertex_id) # if it fails, the error comes before touching entrance_id / exit_id

        if vertex_id == self.entrance_id: # without entrance or exit it can be edited; they are required at the start
            self.entrance_id = None

        elif vertex_id == self.exit_id:
            self.exit_id = None

    def get_entrance(self):
        """Returns the entrance vertex. If there is none, raises NotFoundError("entrance")."""

        if self.entrance_id is None:
            raise NotFoundError("entrance")

        return self.vertices[self.entrance_id]

    def get_exit(self):
        """Returns the exit vertex. If there is none, raises NotFoundError("exit")."""

        if self.exit_id is None:
            raise NotFoundError("exit")

        return self.vertices[self.exit_id]
