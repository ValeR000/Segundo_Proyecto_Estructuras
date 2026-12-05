# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from backend.loader.loader import build_scenario
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.algorithms.danger import convoy_weight
from backend.algorithms.prim import prim, mst_weight
from backend.algorithms.towers import select_towers
from backend.model.tower import Tower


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
        self.proposal = None  # propuesta de defensa: aristas del árbol, torres y cobertura
        self.proposal_outdated = False  # True si el grafo se editó después de la propuesta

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

    def get_proposal(self):
        return self.proposal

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
        self.proposal = None
        self.proposal_outdated = False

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

    def plan_defense(self):
        if self.started:
            raise InvalidOperationError("defense")

        if self.elevated_graph is None:
            raise NotFoundError("scenario")

        base_id = self.elevated_graph.get_base().id
        label = prim(self.elevated_graph, base_id, mst_weight)
        selection = select_towers(self.elevated_graph, self.maze_graph, label,
                                  self.parameters["max_towers"], self.parameters["d0"])

        # Primero se revisa todo: si una torre que desaparece tiene soldados en camino, no cambia nada
        removed = []
        for vertex_id in self.towers:
            if vertex_id not in selection["towers"]:
                if len(self.towers[vertex_id].reserved) > 0:
                    raise InvalidOperationError(vertex_id)
                removed.append(vertex_id)

        for vertex_id in removed:
            for soldier_id in self.towers[vertex_id].soldiers:
                soldier = self.soldiers[soldier_id]
                soldier.status = "base"
                soldier.location_id = base_id
            del self.towers[vertex_id]

        for vertex_id in selection["towers"]:
            if vertex_id not in self.towers:
                self.towers[vertex_id] = Tower(vertex_id)

        tree_edges = []
        for previous, edge_id, weight in label.values():
            if edge_id is not None:
                tree_edges.append(edge_id)

        self.proposal = {
            "tree_edges": tree_edges,
            "towers": selection["towers"],
            "covered_edges": selection["covered_edges"],
            "total_coverage": selection["total_coverage"],
        }
        self.proposal_outdated = False

    def prepare_start(self):  # chequeo previo al inicio; lo llama la línea "# VAL:" del start() de Fab
        if self.proposal is None or self.proposal_outdated:
            self.plan_defense()

        if len(self.towers) == 0:
            raise InvalidOperationError("towers")
