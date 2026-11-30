# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError


class Simulation:
    def __init__(self):
        self.elevated_graph = None
        self.maze_graph = None

        self.towers = {}       # vertex_id → Tower
        self.soldiers = {}     # id → Soldier
        self.helicopters = {}  # id → Helicopter
        self.convoy = None

        self.budget_available = 0
        self.budget_reserved = 0

        self.clock = 0
        self.rebuild_soldiers = None
        self.started = False
        self.result = None

    # --- Lecturas para el front: no cambian nada ---

    def get_elevated_vertices(self):
        if self.elevated_graph is None:
            return []
        return list(self.elevated_graph.vertices.values())

    def get_elevated_edges(self):
        if self.elevated_graph is None:
            return []
        return list(self.elevated_graph.edges.values())

    def get_maze_vertices(self):
        if self.maze_graph is None:
            return []
        return list(self.maze_graph.vertices.values())

    def get_maze_edges(self):
        if self.maze_graph is None:
            return []
        return list(self.maze_graph.edges.values())

    def get_towers(self):
        return list(self.towers.values())

    def get_soldiers(self):
        return list(self.soldiers.values())

    def get_helicopters(self):
        return list(self.helicopters.values())

    def get_convoy(self):
        return self.convoy

    def get_budget(self):
        return {"available": self.budget_available, "reserved": self.budget_reserved}

    def get_clock(self):
        return self.clock

    def get_result(self):
        return self.result

    # --- Acciones ---

    def set_rebuild_soldiers(self, n):
        if self.started:
            raise InvalidOperationError(n)

        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise InvalidDataError(n)

        self.rebuild_soldiers = n
