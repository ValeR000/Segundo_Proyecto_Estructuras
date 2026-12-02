# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError
from backend.loader.loader import build_scenario
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.algorithms.danger import convoy_weight


class Simulation:
    def __init__(self):
        self.elevated_graph = None
        self.maze_graph = None

        self.towers = {}       # vertex_id → Tower
        self.soldiers = {}     # id → Soldier
        self.helicopters = {}  # id → Helicopter
        self.convoy = None
        self.parameters = None  # dict con los "parameters" del JSON
        self.convoy_route = None  # (vertices, edges, cost): ruta inicial de menor costo entrada -> salida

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

    def get_convoy_route(self):
        return self.convoy_route

    # --- Acciones ---

    def load_scenario(self, data):
        if self.started:
            raise InvalidOperationError("scenario")

        scenario = build_scenario(data)  # si falla, lanza el error y aquí nada cambia (J6)

        # Si no hay camino entrada -> salida, path lanza NotFoundError(exit_id) y aquí nada cambia
        maze_graph = scenario["maze_graph"]
        label = dijkstra(maze_graph, maze_graph.entrance_id, convoy_weight)
        route = path(maze_graph, label, maze_graph.exit_id, convoy_weight)

        self.elevated_graph = scenario["elevated_graph"]
        self.maze_graph = scenario["maze_graph"]
        self.convoy = scenario["convoy"]
        self.soldiers = scenario["soldiers"]
        self.helicopters = scenario["helicopters"]
        self.parameters = scenario["parameters"]
        self.towers = {}
        self.convoy_route = route

        self.budget_available = self.parameters["initial_budget"]
        self.budget_reserved = 0
        self.clock = 0
        self.started = False
        self.result = None

    def set_rebuild_soldiers(self, n):
        if self.started:
            raise InvalidOperationError(n)

        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise InvalidDataError(n)

        self.rebuild_soldiers = n
