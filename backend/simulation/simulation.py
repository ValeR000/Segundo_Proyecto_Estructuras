# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError
from backend.loader.loader import (build_scenario, build_elevated_vertex, build_elevated_edge,
                                   build_maze_vertex, build_maze_edge)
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
        self.route_outdated = False  # True si GM se editó: la ruta del convoy se recalcula al iniciar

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
        self.route_outdated = False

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
            raise InvalidOperationError("scenario")

        base_id = self.elevated_graph.get_base().id
        label = prim(self.elevated_graph, base_id, mst_weight)
        selection = select_towers(self.elevated_graph, self.maze_graph, label,
                                  self.parameters["max_towers"], self.parameters["d0"])

        # Torres que desaparecen: se cancelan sus órdenes y sus soldados presentes vuelven a la base
        removed = []
        for vertex_id in self.towers:
            if vertex_id not in selection["towers"]:
                removed.append(vertex_id)

        for vertex_id in removed:
            self._remove_tower(vertex_id)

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
        if self.route_outdated:
            maze_graph = self.maze_graph
            if maze_graph.entrance_id is None:
                raise InvalidOperationError("entrance")
            if maze_graph.exit_id is None:
                raise InvalidOperationError("exit")

            label = dijkstra(maze_graph, maze_graph.entrance_id, convoy_weight)
            self.convoy_route = path(maze_graph, label, maze_graph.exit_id, convoy_weight)
            self.convoy.current_vertex_id = maze_graph.entrance_id
            self.convoy.previous_vertex_id = None
            self.route_outdated = False

        if self.proposal is None or self.proposal_outdated:
            self.plan_defense()

        if len(self.towers) == 0:
            raise InvalidOperationError("towers")

    # --- Grafo dinámico: solo antes de iniciar ---

    def _check_editable(self):
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.started:
            raise InvalidOperationError("started")

    def _pending_orders(self):  # ids de los soldados con orden pendiente (reservados en alguna torre)
        result = []
        for tower in self.towers.values():
            for soldier_id in tower.reserved:
                result.append(soldier_id)
        return result

    def _cancel_orders(self, tower):
        # Antes de iniciar nadie se ha movido: se cancela la reserva y el soldado se queda donde estaba
        soldier_ids = []
        for soldier_id in tower.reserved:
            soldier_ids.append(soldier_id)

        for soldier_id in soldier_ids:
            tower.cancel_reservation(soldier_id)

    def _remove_tower(self, vertex_id):  # cancela sus órdenes, manda a la base a sus presentes y la borra
        tower = self.towers[vertex_id]
        base_id = self.elevated_graph.base_id

        self._cancel_orders(tower)

        for soldier_id in tower.soldiers:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id

        del self.towers[vertex_id]

    def _after_edit(self, removed_vertex_id=None):  # se llama solo si la edición salió bien
        for tower in self.towers.values():
            self._cancel_orders(tower)

        if removed_vertex_id in self.towers:
            self._remove_tower(removed_vertex_id)

        self.proposal_outdated = True
        self.route_outdated = True

    def preview_edit(self, vertex_id=None):
        back_to_base = []
        if vertex_id in self.towers:
            for soldier_id in self.towers[vertex_id].soldiers:
                back_to_base.append(soldier_id)

        return {"cancelled_orders": self._pending_orders(), "back_to_base": back_to_base}

    def add_elevated_vertex(self, data):
        self._check_editable()
        self.elevated_graph.add_vertex(build_elevated_vertex(data))
        self._after_edit()

    def add_elevated_edge(self, data):
        self._check_editable()
        self.elevated_graph.add_edge(build_elevated_edge(data))
        self._after_edit()

    def add_maze_vertex(self, data):
        self._check_editable()
        self.maze_graph.add_vertex(build_maze_vertex(data))
        self._after_edit()

    def add_maze_edge(self, data):
        self._check_editable()
        self.maze_graph.add_edge(build_maze_edge(data))
        self._after_edit()

    def remove_elevated_vertex(self, vertex_id):
        self._check_editable()
        self.elevated_graph.remove_vertex(vertex_id)
        self._after_edit(vertex_id)

    def remove_elevated_edge(self, edge_id):
        self._check_editable()
        self.elevated_graph.remove_edge(edge_id)
        self._after_edit()

    def remove_maze_vertex(self, vertex_id):
        self._check_editable()
        self.maze_graph.remove_vertex(vertex_id)
        self._after_edit()

    def remove_maze_edge(self, edge_id):
        self._check_editable()
        self.maze_graph.remove_edge(edge_id)
        self._after_edit()
