# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from backend.loader.loader import (build_scenario, build_elevated_vertex, build_elevated_edge,
                                   build_maze_vertex, build_maze_edge)
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.algorithms.danger import edge_danger
from backend.algorithms.navigation import choose_next_edge, planned_route
from backend.algorithms.prim import prim, mst_weight
from backend.algorithms.towers import select_towers
from backend.model.tower import Tower

import math  # Fab: para validar dt en update (isfinite)
from backend.model.stats import SOLDIER_STATS, effective_range  # Fab: costos (tarea 2) y alcance Ref (tarea 3)
from backend.model.soldier import Soldier      # Fab: crear soldados comprados (tarea 2)
from backend.model.transport import Foot, Motorcycle  # Fab: capacidad de cada medio terrestre (tarea 7)

# --- Constantes del reloj lógico (Fab, tarea 1) ---
TIME_STEP = 0.1     # duración de cada paso interno en segundos (F5)
TIME_LIMIT = 300    # segundos para la victoria por resistencia (PDF, sección 11)
EPSILON = 1e-9      # margen para errores de redondeo al sumar decimales (F5)


# --- Funciones de peso para los soldados en GE (Fab, tarea 7) ---

def walk_weight(edge):
    """Peso de una arista de GE para ir a pie: su walk_time. Si la arista no permite ir a pie
    (walk_time en None) devuelve infinito, así una ruta que la use cuesta infinito (F46)."""
    if edge.walk_time is None:
        return math.inf
    return edge.walk_time


def moto_weight(edge):
    """Peso de una arista de GE para ir en moto: su moto_time. Si no permite moto devuelve infinito (F46)."""
    if edge.moto_time is None:
        return math.inf
    return edge.moto_time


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
        self.current_convoy_route = None  # ruta planeada en la última intersección; None antes de la primera
        self.proposal = None  # propuesta de defensa: aristas del árbol, torres y cobertura
        self.proposal_outdated = False  # True si el grafo se editó después de la propuesta
        self.route_outdated = False  # True si GM se editó: la ruta del convoy se recalcula al iniciar

        self.budget_available = 0
        self.budget_reserved = 0

        self.clock = 0
        self.rebuild_soldiers = None
        self.started = False
        self.result = None

        self.reset_fab_state()  # Fab: crea los atributos de Fab en su estado inicial (F6)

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

    def get_current_convoy_route(self):  # antes de la primera decisión es la ruta inicial
        if self.current_convoy_route is None:
            return self.convoy_route
        return self.current_convoy_route

    def get_proposal(self):
        return self.proposal

    def get_time_limit(self):
        return TIME_LIMIT

    def get_edge_dangers(self):  # {id del corredor de GM: P(e)} con los soldados presentes en torres ahora
        dangers = {}
        if self.maze_graph is None:
            return dangers
        for edge in self.maze_graph.edges.values():
            dangers[edge.id] = edge_danger(edge, self.maze_graph, self.towers, self.soldiers,
                                           self.elevated_graph, self.parameters["beta"])
        return dangers

    # --- Peso del convoy ---

    def convoy_weight(self, edge):  # w(e) = t(e) + alpha·P(e); a Dijkstra se le pasa self.convoy_weight
        danger = edge_danger(edge, self.maze_graph, self.towers, self.soldiers,
                             self.elevated_graph, self.parameters["beta"])
        return edge.travel_time() + self.parameters["alpha"] * danger

    # --- Acciones ---

    def load_scenario(self, data):
        if self.started:
            raise InvalidOperationError("scenario")

        scenario = build_scenario(data)  # si falla, lanza el error y aquí nada cambia (J6)

        # convoy_weight lee el estado de la simulación: se pone el escenario nuevo (sin torres) para calcular
        # la ruta. Si no hay camino entrada -> salida, path lanza NotFoundError(exit_id), se devuelve el
        # estado anterior y aquí nada cambia
        old_state = (self.elevated_graph, self.maze_graph, self.soldiers, self.towers, self.parameters)
        self.elevated_graph = scenario["elevated_graph"]
        self.maze_graph = scenario["maze_graph"]
        self.soldiers = scenario["soldiers"]
        self.towers = {}
        self.parameters = scenario["parameters"]
        try:
            label = dijkstra(self.maze_graph, self.maze_graph.entrance_id, self.convoy_weight)
            route = path(self.maze_graph, label, self.maze_graph.exit_id, self.convoy_weight)
        except Exception:
            self.elevated_graph, self.maze_graph, self.soldiers, self.towers, self.parameters = old_state
            raise

        self.convoy = scenario["convoy"]
        self.helicopters = scenario["helicopters"]
        for helicopter in self.helicopters.values():
            helicopter.location_id = self._helicopter_home()
        self.convoy_route = route
        self.current_convoy_route = None
        self.proposal = None
        self.proposal_outdated = False
        self.route_outdated = False

        self.budget_available = self.parameters["initial_budget"]
        self.budget_reserved = 0
        self.clock = 0
        self.started = False
        self.result = None
        self.reset_fab_state()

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

        self._cancel_trips_and_flights(removed)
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

    def nearest_helipad(self, x, y):  # id del helipuerto más cercano a (x, y); empate: id menor. None si no hay
        best = None
        best_key = None
        for vertex in self.elevated_graph.vertices.values():
            if vertex.vertex_type != "helipad":
                continue
            dx = vertex.x - x
            dy = vertex.y - y
            key = (math.sqrt(dx * dx + dy * dy), vertex.id)
            if best_key is None or key < best_key:
                best = vertex.id
                best_key = key
        return best

    def _helicopter_home(self):  # helipuerto más cercano a la base; sin helipuertos, la base
        base = self.elevated_graph.get_base()
        helipad_id = self.nearest_helipad(base.x, base.y)
        if helipad_id is None:
            return base.id
        return helipad_id

    def prepare_start(self):  # chequeo previo al inicio; lo llama la línea "# VAL:" del start() de Fab
        if self.route_outdated:
            maze_graph = self.maze_graph
            if maze_graph.entrance_id is None:
                raise InvalidOperationError("entrance")
            if maze_graph.exit_id is None:
                raise InvalidOperationError("exit")

            label = dijkstra(maze_graph, maze_graph.entrance_id, self.convoy_weight)
            self.convoy_route = path(maze_graph, label, maze_graph.exit_id, self.convoy_weight)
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

    def _pending_orders(self):  # ids de los soldados con orden pendiente: reservas, traslados y vuelos
        result = []
        for tower in self.towers.values():
            for soldier_id in tower.reserved:
                result.append(soldier_id)

        groups = []
        for trip in self.trips.values():
            groups.append(trip["soldiers"])
        for flight in self.flights.values():
            groups.append(flight["soldiers"])

        for soldier_ids in groups:
            for soldier_id in soldier_ids:
                if soldier_id not in result:
                    result.append(soldier_id)
        return result

    def _cancel_trips_and_flights(self, tower_ids=None):
        # D104: deshace lo que hicieron send_on_foot, send_by_motorcycle y send_helicopter.
        # Solo pasa antes de iniciar: nadie se ha movido. None = todos; si no, los que van a esas torres.
        returning = []  # (soldier_ids, origen)

        trip_ids = list(self.trips.keys())
        trip_ids.sort()
        for trip_id in trip_ids:
            trip = self.trips[trip_id]
            if tower_ids is None or trip["destination"] in tower_ids:
                self._release_seats(trip["destination"], trip["soldiers"])
                returning.append((trip["soldiers"], trip["vertices"][0]))
                del self.trips[trip_id]

        helicopter_ids = list(self.flights.keys())
        helicopter_ids.sort()
        for helicopter_id in helicopter_ids:
            flight = self.flights[helicopter_id]
            if tower_ids is None or flight["destination"] in tower_ids:
                self._release_seats(flight["destination"], flight["reserved"])
                self.budget_available = self.budget_available + flight["cost"]
                self.budget_reserved = self.budget_reserved - flight["cost"]
                helicopter = self.helicopters[helicopter_id]
                helicopter.uses = helicopter.uses - 1  # el uso no se gasta
                helicopter.available = True  # nunca despegó: sigue donde estaba
                returning.append((flight["soldiers"], flight["pickup"]))
                del self.flights[helicopter_id]

        # Se devuelven después de liberar todos los cupos, para que quepan en su torre de origen
        for soldier_ids, origin_id in returning:
            for soldier_id in soldier_ids:
                self._return_soldier(soldier_id, origin_id)

    def _release_seats(self, vertex_id, soldier_ids):
        if vertex_id not in self.towers:
            return
        tower = self.towers[vertex_id]
        for soldier_id in soldier_ids:
            if soldier_id in tower.reserved:
                tower.cancel_reservation(soldier_id)

    def _return_soldier(self, soldier_id, origin_id):
        # A su torre si sigue existiendo y tiene cupo; a su helipuerto si sigue existiendo; si no, a la base
        soldier = self.soldiers[soldier_id]
        base_id = self.elevated_graph.base_id
        exists = origin_id in self.elevated_graph.vertices

        if exists and origin_id in self.towers and self.towers[origin_id].free_slots() > 0:
            self.towers[origin_id].reserve(soldier_id)
            self._arrive_at_tower(soldier_id, origin_id)  # de Fab: deja status, location y next_attack
            return

        if exists and self.elevated_graph.get_vertex(origin_id).vertex_type == "helipad":
            soldier.status = "helipad"
            soldier.location_id = origin_id
            return

        soldier.status = "base"
        soldier.location_id = base_id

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
        self._cancel_trips_and_flights()
        for tower in self.towers.values():
            self._cancel_orders(tower)

        if removed_vertex_id in self.towers:
            self._remove_tower(removed_vertex_id)

        for soldier_id in self._standing_at_helipad(removed_vertex_id):
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = self.elevated_graph.base_id

        for helicopter in self.helicopters.values():
            if removed_vertex_id is not None and helicopter.location_id == removed_vertex_id:
                helicopter.location_id = self._helicopter_home()

        self.proposal_outdated = True
        self.route_outdated = True

    def _standing_at_helipad(self, vertex_id):  # soldados parados en ese helipuerto
        result = []
        for soldier in self.soldiers.values():
            if soldier.status == "helipad" and soldier.location_id == vertex_id:
                result.append(soldier.id)
        return result

    def preview_edit(self, vertex_id=None):
        back_to_base = []
        if vertex_id in self.towers:
            for soldier_id in self.towers[vertex_id].soldiers:
                back_to_base.append(soldier_id)

        for soldier_id in self._standing_at_helipad(vertex_id):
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

    # =====================================================================
    # --- Parte de Fab (rama backendF) ---
    # =====================================================================

    # --- Reloj lógico (tarea 1) ---

    def reset_fab_state(self):
        """Deja en su estado inicial todo lo que agrega Fab (contrato D79).
        Reinicia el reloj interno, los turnos de ataque, el movimiento del convoy, los vuelos,
        los traslados terrestres y las reconstrucciones de puentes.
        Se llama desde __init__; Valery lo llamará también desde load_scenario.
        Cada atributo nuevo de Fab debe reiniciarse aquí."""
        self.ticks = 0             # pasos de TIME_STEP ya simulados (entero, sin errores de redondeo)
        self.pending_time = 0.0    # segundos recibidos en update que todavía no completan un paso
        self.next_attack = {}      # soldier_id -> paso (tick) desde el que puede volver a atacar (F18)
        self.convoy_edge_id = None     # id del corredor de GM que recorre el convoy (None si está parado en un vértice)
        self.convoy_target_id = None   # vértice al que llega al terminar ese corredor
        self.convoy_progress = 0.0     # segundos que lleva dentro del corredor actual
        self.flights = {}              # helicopter_id -> dict con el vuelo en curso (F40)
        self.trips = {}                # trip_id -> dict con el traslado terrestre en curso (F49)
        self.trip_counter = 0          # para generar los ids trip_1, trip_2...
        self.rebuilds = {}             # edge_id -> {"soldiers": [...], "time_left": segundos} (F54)
        self.rebuild_queue = []        # ids de puentes destruidos que esperan N soldados libres (F53)

    def start(self):
        """Inicia la simulación. Desde aquí el reloj avanza con update(dt).
        Falla y no cambia nada si: no hay escenario, ya se había iniciado
        o no se ha fijado cuántos soldados reconstruyen un puente (F7)."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.started:
            raise InvalidOperationError("started")

        if self.rebuild_soldiers is None:
            raise InvalidOperationError("rebuild_soldiers")

        self.prepare_start()  # grafo dinámico: ruta, propuesta y torres (D95)

        self.started = True

    def is_running(self):
        """Dice si la simulación está corriendo: ya inició y todavía no tiene resultado."""
        return self.started and self.result is None

    def update(self, dt):
        """El front la llama en cada frame con los segundos reales que pasaron (dt).
        Guarda dt en pending_time y ejecuta tantos pasos fijos de TIME_STEP como
        quepan; lo que sobra queda para el siguiente frame. Así el resultado no
        depende de los FPS (F5). Antes de iniciar o con el juego terminado no hace nada.
        Un dt que no sea un número finito >= 0 lanza InvalidDataError(dt)."""
        if not isinstance(dt, (int, float)) or isinstance(dt, bool):
            raise InvalidDataError(dt)

        if not math.isfinite(dt) or dt < 0:
            raise InvalidDataError(dt)

        if not self.is_running():
            return

        self.pending_time = self.pending_time + dt

        while self.pending_time + EPSILON >= TIME_STEP and self.is_running():
            self.pending_time = self.pending_time - TIME_STEP
            self._step()

        if self.pending_time < 0:  # el EPSILON puede dejar un negativo diminuto
            self.pending_time = 0.0

    def _step(self):
        """Avanza el reloj un paso de TIME_STEP y resuelve lo que pasa en ese instante,
        en el orden del PDF (sección 11): primero movimientos, luego ataques (y victoria por
        eliminación), después máquinas vivas en la salida y por último el límite de tiempo (F8).
        Si una etapa termina el juego, las siguientes ya no se ejecutan. Por ese orden, si la
        última máquina muere justo al llegar a la salida, gana la resistencia (F26)."""
        self.ticks = self.ticks + 1
        self.clock = round(self.ticks * TIME_STEP, 1)  # se calcula desde ticks para no acumular error

        self._advance_movements()

        self._resolve_attacks()
        self._check_elimination()
        if self.result is not None:
            return

        self._check_exit()
        if self.result is not None:
            return

        self._check_time_limit()

    def _advance_movements(self):
        """Mueve en este paso todo lo que se desplaza con el reloj: primero el convoy (tarea 5)
        y luego soldados, vuelos y reconstrucciones (tareas 6, 7 y 8)."""
        self._move_convoy(TIME_STEP)
        self._advance_units()

    def _advance_units(self):
        """Mueve lo que no es el convoy, en este orden: vuelos de helicóptero (tarea 6), traslados a
        pie y en moto con su desgaste de puentes (tareas 7 y 8) y reconstrucción de puentes (tarea 8)."""
        self._move_helicopters(TIME_STEP)
        self._move_trips(TIME_STEP)
        self._advance_rebuilds(TIME_STEP)

    def _resolve_attacks(self):
        """Ataques de todos los soldados presentes en torres durante este paso (tarea 3).
        Atacan uno por uno, ordenados por id de soldado (F21): cada uno ve la vida ya
        actualizada por el anterior, así nadie le dispara a una máquina recién destruida.
        Un soldado ataca si ya le llegó su turno y hay máquinas vivas a su alcance; si no
        hay ninguna, queda listo y dispara en cuanto el convoy entre en su alcance (F19).
        La victoria por eliminación se revisa después, en _check_elimination."""
        if self.convoy is None:
            return

        present = []  # tuplas (soldier_id, vertex_id de su torre)
        for tower in self.towers.values():
            for soldier_id in tower.soldiers:
                present.append((soldier_id, tower.vertex_id))
        present.sort()  # ordena por id de soldado

        for soldier_id, vertex_id in present:
            if self.convoy.is_destroyed():
                return

            if self.ticks < self.next_attack[soldier_id]:
                continue  # todavía no le toca

            soldier = self.soldiers[soldier_id]
            targets = self._targets_in_range(soldier, vertex_id)
            if len(targets) == 0:
                continue  # sin blancos: queda listo para el siguiente paso

            self._attack(soldier, targets)
            self.next_attack[soldier_id] = self.ticks + self._attack_period(soldier)

    def _check_elimination(self):
        """Victoria por eliminación: todas las máquinas del convoy están destruidas (F24).
        Se revisa justo después de los ataques, antes que la salida y el tiempo."""
        if self.convoy is not None and self.convoy.is_destroyed():
            self._finish("victory_elimination")

    def _check_exit(self):
        """Derrota si el convoy, con al menos una máquina viva, está en el vértice de salida (F25).
        Cuenta cuando termina el último corredor y queda parado en la salida, no al entrar al
        corredor. Como las máquinas viajan juntas, basta con mirar la posición del convoy."""
        if self.convoy is None or self.convoy.is_destroyed():
            return

        if self.convoy.current_vertex_id == self.maze_graph.exit_id:
            self._finish("defeat")

    def _check_time_limit(self):
        """Victoria por resistencia al llegar a TIME_LIMIT segundos sin llegada enemiga."""
        if self.clock >= TIME_LIMIT:
            self._finish("victory_resistance")

    def _finish(self, result):
        """Termina la simulación guardando el resultado. Desde aquí update no avanza más.
        started sigue en True: para jugar otro escenario el front crea otro Simulation() (D43)."""
        self.result = result

    # --- Compra de soldados y presupuesto (tarea 2) ---

    def buy_soldier(self, soldier_type):
        """Compra un soldado del tipo pedido y lo deja en la base (PDF, sección 7).
        Se puede comprar antes y durante la batalla, pero no con el juego terminado (F11).
        Revisa todo antes de cambiar algo: si falla, no se crea el soldado ni se cobra.
        Descuenta su costo del presupuesto disponible y devuelve el id del nuevo soldado."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.result is not None:
            raise InvalidOperationError("result")

        if not isinstance(soldier_type, str) or soldier_type not in SOLDIER_STATS:
            raise InvalidDataError(soldier_type)

        cost = SOLDIER_STATS[soldier_type]["cost"]
        if cost > self.budget_available:  # nunca saldo negativo (PDF, sección 10)
            raise InvalidOperationError(soldier_type)

        soldier_id = self._next_soldier_id(soldier_type)
        self.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, self.elevated_graph.base_id)
        self.budget_available = self.budget_available - cost
        return soldier_id

    def _next_soldier_id(self, soldier_type):
        """Busca el primer id libre del tipo, con la misma forma que usa el loader:
        si ya existen infantry_1 e infantry_2, devuelve infantry_3 (F13)."""
        number = 1
        while soldier_type + "_" + str(number) in self.soldiers:
            number = number + 1
        return soldier_type + "_" + str(number)

    def _reserve_money(self, amount):
        """Pasa dinero de disponible a reservado (F12). Lo usará el helicóptero (tarea 6):
        al autorizar un vuelo se reserva su costo para que nadie más lo gaste.
        Si no alcanza el disponible lanza InvalidOperationError("budget") y no cambia nada."""
        if amount > self.budget_available:
            raise InvalidOperationError("budget")

        self.budget_available = self.budget_available - amount
        self.budget_reserved = self.budget_reserved + amount

    def _spend_reserved(self, amount):
        """Gasta dinero que ya estaba reservado (F12): sale del reservado y no vuelve al disponible.
        Lo usará el helicóptero (tarea 6) cuando termine el vuelo."""
        self.budget_reserved = self.budget_reserved - amount

    def _collect_reward(self, machine):
        """Suma la recompensa de una máquina destruida al presupuesto disponible (F14).
        El combate (tarea 3) la llama solo cuando take_damage devuelve True, y eso pasa
        una sola vez por máquina (D39): así cada recompensa entra una sola vez."""
        self.budget_available = self.budget_available + machine.reward

    # --- Combate (tarea 3) ---

    def _arrive_at_tower(self, soldier_id, vertex_id):
        """Deja a un soldado presente en la torre de vertex_id (F22). Lo usarán los
        helicópteros y traslados (tareas 6 y 7) cuando un soldado llegue a su destino.
        El soldado debía tener un cupo reservado en esa torre (Tower.arrive lo revisa).
        Puede atacar desde el paso siguiente, no en el mismo en que llega (PDF, sección 5).
        Si la torre o el soldado no existen lanza NotFoundError; si falla, nada cambia."""
        if vertex_id not in self.towers:
            raise NotFoundError(vertex_id)

        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)

        self.towers[vertex_id].arrive(soldier_id)  # InvalidOperationError si no tenía reserva

        soldier = self.soldiers[soldier_id]
        soldier.status = "tower"
        soldier.location_id = vertex_id
        self.next_attack[soldier_id] = self.ticks + 1

    def _attack_period(self, soldier):
        """Cuántos pasos espera un soldado entre ataques: 1 / frecuencia, en pasos de 0,1 s.
        Infantería 10 pasos (1 s), francotirador 20 (2 s), artillero 50 (5 s)."""
        return round(1 / (soldier.frequency * TIME_STEP))

    def _convoy_position(self):
        """Devuelve (x, y) del convoy; todas sus máquinas comparten esa posición (PDF, sección 6).
        Parado en un vértice: las coordenadas de ese vértice. Dentro de un corredor: un punto en
        línea recta entre sus dos extremos, según la parte del tiempo que ya recorrió (F33).
        Por ejemplo, a la mitad del tiempo del corredor está en su punto medio."""
        start = self.maze_graph.get_vertex(self.convoy.current_vertex_id)
        if self.convoy_edge_id is None:
            return start.x, start.y

        end = self.maze_graph.get_vertex(self.convoy_target_id)
        edge = self.maze_graph.get_edge(self.convoy_edge_id)
        fraction = self.convoy_progress / edge.travel_time()  # 0 al empezar, 1 al terminar
        x = start.x + (end.x - start.x) * fraction
        y = start.y + (end.y - start.y) * fraction
        return x, y

    def _targets_in_range(self, soldier, vertex_id):
        """Devuelve las máquinas vivas al alcance del soldado que está en la torre vertex_id.
        Alcance: effective_range con la altura de la torre y el beta del escenario.
        Distancia en 2D (D42) desde la torre hasta el convoy; cuenta si es <= Ref (F17).
        Como todas las máquinas comparten posición, o están todas al alcance o ninguna."""
        tower_vertex = self.elevated_graph.get_vertex(vertex_id)
        reach = effective_range(soldier.base_range, self.parameters["beta"], tower_vertex.height)

        convoy_x, convoy_y = self._convoy_position()
        dx = convoy_x - tower_vertex.x
        dy = convoy_y - tower_vertex.y
        distance = math.sqrt(dx * dx + dy * dy)

        if distance > reach:
            return []
        return self.convoy.alive_machines()

    def _attack(self, soldier, targets):
        """Aplica un ataque del soldado sobre la lista de máquinas vivas a su alcance.
        Artillero: daña a todas. Infantería y francotirador: solo a la de menor vida
        actual; si empatan, a la de menor id en orden de texto (F20)."""
        if soldier.soldier_type == "artillery":
            for machine in targets:
                self._hit(machine, soldier.damage)
            return

        target = targets[0]
        for machine in targets:
            # compara primero la vida y, si empatan, el id
            if (machine.current_hp, machine.id) < (target.current_hp, target.id):
                target = machine
        self._hit(target, soldier.damage)

    def _hit(self, machine, damage):
        """Resta daño a una máquina. Si ese golpe la destruye (take_damage devuelve True,
        solo una vez por máquina, D39), suma su recompensa al presupuesto (F14)."""
        killed = machine.take_damage(damage)
        if killed:
            self._collect_reward(machine)

    # --- Movimiento del convoy (tarea 5) ---

    def get_convoy_position(self):
        """Lectura para el front: (x, y) del convoy en este momento, también en medio de un
        corredor. None si no hay escenario cargado."""
        if self.convoy is None:
            return None
        return self._convoy_position()

    def _move_convoy(self, seconds):
        """Avanza el convoy 'seconds' segundos por GM (F32).
        Si termina un corredor, llama a convoy.move_to(destino) (el actual pasa a ser el anterior)
        y, si no está en la salida, elige en ese instante el siguiente corredor; el tiempo que
        sobró se usa en el corredor nuevo (F31). Nunca cambia de dirección dentro de un corredor.
        No se mueve si no hay convoy, si está destruido o si ya está parado en la salida."""
        if self.convoy is None or self.convoy.is_destroyed():
            return

        remaining = seconds
        while remaining > EPSILON:
            if self.convoy_edge_id is None:
                if self.convoy.current_vertex_id == self.maze_graph.exit_id:
                    return  # llegó: la derrota la decide _check_exit (F25)
                self._start_next_convoy_edge()

            edge = self.maze_graph.get_edge(self.convoy_edge_id)
            time_left = edge.travel_time() - self.convoy_progress

            if remaining + EPSILON < time_left:  # no alcanza a terminar el corredor en este paso
                self.convoy_progress = self.convoy_progress + remaining
                return

            # termina el corredor: llega al vértice destino y guarda lo que sobró del paso
            remaining = remaining - time_left
            self.convoy.move_to(self.convoy_target_id)
            self.convoy_edge_id = None
            self.convoy_target_id = None
            self.convoy_progress = 0.0

    def _start_next_convoy_edge(self):
        """Pone al convoy a recorrer el siguiente corredor, desde el vértice donde está parado.
        El destino es el otro extremo del corredor elegido."""
        edge_id = self._choose_next_convoy_edge()
        edge = self.maze_graph.get_edge(edge_id)
        self.convoy_edge_id = edge_id
        self.convoy_target_id = edge.other_end(self.convoy.current_vertex_id)
        self.convoy_progress = 0.0

    def _choose_next_convoy_edge(self):
        """Único lugar donde se decide el siguiente corredor del convoy (D72).
        Navegación reactiva de Val (Parte 12): choose_next_edge con el peso actual del convoy."""
        current_id = self.convoy.current_vertex_id
        edge_id = choose_next_edge(self.maze_graph, current_id, self.convoy.previous_vertex_id,
                                   self.convoy_weight)
        self.current_convoy_route = planned_route(self.maze_graph, current_id, edge_id, self.convoy_weight)
        return edge_id

    # --- Helicópteros (tarea 6) ---

    def send_helicopter(self, helicopter_id, soldier_ids, pickup_id, destination_id):
        """Ordena un vuelo: el helicóptero recoge 1 a 4 soldados en pickup_id y los lleva a destination_id
        (PDF, sección 9). Recogida válida: base, torre construida o helipuerto. Destino válido: torre
        construida o helipuerto (F36). Primero revisa todo; si algo falla lanza el error y nada cambia.
        Si todo está bien: reserva el costo (F12), gasta un uso, deja el helicóptero ocupado, sube a los
        soldados (quedan en tránsito, F39) y reserva en la torre destino los cupos libres que haya (F38).
        El vuelo avanza solo con el reloj; los que no quepan se reparten al llegar."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.result is not None:
            raise InvalidOperationError("result")

        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)

        helicopter = self.helicopters[helicopter_id]
        if helicopter_id in self.flights or not helicopter.can_fly():
            raise InvalidOperationError(helicopter_id)

        if not isinstance(soldier_ids, (list, tuple)):
            raise InvalidDataError(soldier_ids)
        helicopter.check_load(len(soldier_ids))  # InvalidDataError si no son de 1 a 4
        if len(set(soldier_ids)) != len(soldier_ids):
            raise InvalidDataError(len(soldier_ids))  # soldados repetidos

        self._check_flight_point(pickup_id, True)
        self._check_flight_point(destination_id, False)
        if pickup_id == destination_id:
            raise InvalidOperationError(destination_id)

        for soldier_id in soldier_ids:
            if soldier_id not in self.soldiers:
                raise NotFoundError(soldier_id)
            soldier = self.soldiers[soldier_id]
            if soldier.location_id != pickup_id or soldier.status not in ("base", "tower", "helipad"):
                raise InvalidOperationError(soldier_id)  # no está en la recogida o no está libre

        if helicopter.cost > self.budget_available:
            raise InvalidOperationError("budget")

        # --- todo está bien: desde aquí se cambia el estado ---
        self._reserve_money(helicopter.cost)
        helicopter.use()
        helicopter.available = False

        for soldier_id in soldier_ids:
            self._board(soldier_id)

        if helicopter.location_id == pickup_id:
            phase = "to_destination"
            target = destination_id
        else:
            phase = "to_pickup"  # primero vuela vacío hasta la recogida (F35)
            target = pickup_id

        self.flights[helicopter_id] = {
            "soldiers": list(soldier_ids),  # soldados a bordo
            "reserved": self._reserve_seats(destination_id, list(soldier_ids)),  # bajan en la próxima torre
            "pickup": pickup_id,
            "destination": destination_id,
            "phase": phase,          # to_pickup, to_destination, distributing o returning
            "from": helicopter.location_id,
            "to": target,
            "progress": 0.0,         # segundos dentro del tramo actual
            "cost": helicopter.cost,
        }

    def get_helicopter_position(self, helicopter_id):
        """Lectura para el front: (x, y) del helicóptero ahora mismo, en línea recta entre los
        extremos del tramo que esté volando. NotFoundError si el helicóptero no existe."""
        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)

        helicopter = self.helicopters[helicopter_id]
        if helicopter_id not in self.flights:
            vertex = self.elevated_graph.get_vertex(helicopter.location_id)
            return vertex.x, vertex.y

        flight = self.flights[helicopter_id]
        start = self.elevated_graph.get_vertex(flight["from"])
        end = self.elevated_graph.get_vertex(flight["to"])
        duration = helicopter.duration(start, end)
        if duration == 0:
            return end.x, end.y
        fraction = flight["progress"] / duration
        return start.x + (end.x - start.x) * fraction, start.y + (end.y - start.y) * fraction

    def get_helicopter_passengers(self, helicopter_id):
        """Lectura para el front: lista de ids de los soldados a bordo ([] si no está volando)."""
        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)
        if helicopter_id not in self.flights:
            return []
        return list(self.flights[helicopter_id]["soldiers"])

    def _check_flight_point(self, vertex_id, is_pickup):
        """Revisa que un vértice sirva para el vuelo (F36). Debe existir en GE (si no, NotFoundError).
        Torres construidas y helipuertos sirven siempre; la base solo como recogida.
        Cualquier otro vértice (tránsito, candidato sin torre) lanza InvalidOperationError."""
        vertex = self.elevated_graph.get_vertex(vertex_id)  # NotFoundError si no existe

        if vertex_id in self.towers or vertex.vertex_type == "helipad":
            return
        if is_pickup and vertex.vertex_type == "base":
            return
        raise InvalidOperationError(vertex_id)

    def _board(self, soldier_id):
        """Saca a un soldado de su lugar para viajar (en helicóptero o por tierra): si estaba en una
        torre, libera su cupo y deja de atacar. Queda en tránsito, sin vértice (D36)."""
        soldier = self.soldiers[soldier_id]
        if soldier.status == "tower":
            self.towers[soldier.location_id].remove_soldier(soldier_id)
            if soldier_id in self.next_attack:
                del self.next_attack[soldier_id]
        soldier.status = "transit"
        soldier.location_id = None

    def _reserve_seats(self, vertex_id, soldier_ids):
        """Reserva en la torre vertex_id un cupo para cada soldado mientras haya cupos libres (F38)
        y devuelve la lista de los que quedaron reservados. Un helipuerto no tiene límite (F37):
        devuelve a todos sin reservar nada."""
        if vertex_id not in self.towers:
            return list(soldier_ids)

        tower = self.towers[vertex_id]
        reserved = []
        for soldier_id in soldier_ids:
            if tower.free_slots() == 0:
                break
            tower.reserve(soldier_id)
            reserved.append(soldier_id)
        return reserved

    def _move_helicopters(self, seconds):
        """Avanza 'seconds' segundos todos los vuelos en curso, en orden de id de helicóptero.
        Cada vuelo va por tramos; al terminar un tramo, el tiempo que sobra se usa en el
        siguiente (igual que el convoy, F31)."""
        helicopter_ids = list(self.flights.keys())
        helicopter_ids.sort()

        for helicopter_id in helicopter_ids:
            helicopter = self.helicopters[helicopter_id]
            remaining = seconds

            while remaining > EPSILON and helicopter_id in self.flights:
                flight = self.flights[helicopter_id]
                start = self.elevated_graph.get_vertex(flight["from"])
                end = self.elevated_graph.get_vertex(flight["to"])
                time_left = helicopter.duration(start, end) - flight["progress"]

                if remaining + EPSILON < time_left:  # no alcanza a terminar el tramo
                    flight["progress"] = flight["progress"] + remaining
                    break

                remaining = remaining - time_left
                helicopter.location_id = flight["to"]
                flight["progress"] = 0.0
                self._helicopter_arrived(helicopter_id)

    def _helicopter_arrived(self, helicopter_id):
        """Decide qué hace el helicóptero al terminar un tramo, según la fase del vuelo:
        - to_pickup: ya recogió (los soldados subieron al autorizar); sigue al destino.
        - to_destination / distributing: baja a los que tenían cupo ahí y reparte el resto (F38).
        - returning: llegó a su helipuerto final (o a la base si no hay helipuertos); los que no
          cupieron caminan a la base, o el helicóptero los lleva volando si no hay camino a pie.
        - to_base: dejó en la base a los que no podían caminar; va al helipuerto más cercano a la base.
        Todo es un solo uso; queda libre al llegar a su helipuerto final (modifica F41)."""
        flight = self.flights[helicopter_id]
        here = self.helicopters[helicopter_id].location_id

        if flight["phase"] == "to_pickup":
            flight["phase"] = "to_destination"
            flight["from"] = here
            flight["to"] = flight["destination"]
            return

        if flight["phase"] == "returning":
            self._finish_return(helicopter_id, here)
            return

        if flight["phase"] == "to_base":
            self._end_flight_at_base(helicopter_id)
            return

        self._drop_soldiers(flight, here)

        next_tower = None
        if len(flight["soldiers"]) > 0:
            next_tower = self._nearest_tower_with_space(here)

        flight["from"] = here
        if next_tower is None:  # ya no lleva a nadie o no caben en ninguna torre: va a su helipuerto
            vertex = self.elevated_graph.get_vertex(here)
            home = self.nearest_helipad(vertex.x, vertex.y)
            if home is None:
                home = self.elevated_graph.base_id
            flight["phase"] = "returning"
            flight["to"] = home
            flight["reserved"] = []
            if home == here:  # ya está en su helipuerto final
                self._finish_return(helicopter_id, here)
        else:
            flight["phase"] = "distributing"
            flight["to"] = next_tower
            flight["reserved"] = self._reserve_seats(next_tower, flight["soldiers"])

    def _drop_soldiers(self, flight, vertex_id):
        """Baja en vertex_id a los soldados que tenían cupo ahí. En una torre usan su reserva y
        quedan presentes (atacan desde el paso siguiente, F22). En un helipuerto bajan todos y
        quedan con estado "helipad" (F36)."""
        is_tower = vertex_id in self.towers
        for soldier_id in flight["reserved"]:
            if is_tower:
                self._arrive_at_tower(soldier_id, vertex_id)
            else:
                soldier = self.soldiers[soldier_id]
                soldier.status = "helipad"
                soldier.location_id = vertex_id
            flight["soldiers"].remove(soldier_id)

    def _nearest_tower_with_space(self, vertex_id):
        """Busca la torre con cupos libres más cercana (en línea recta) a vertex_id, sin contar
        vertex_id. Empate de distancia: menor id (PDF, sección 9). None si no hay ninguna."""
        here = self.elevated_graph.get_vertex(vertex_id)
        best = None
        best_key = None

        for tower in self.towers.values():
            if tower.vertex_id == vertex_id or tower.free_slots() == 0:
                continue
            vertex = self.elevated_graph.get_vertex(tower.vertex_id)
            dx = vertex.x - here.x
            dy = vertex.y - here.y
            key = (math.sqrt(dx * dx + dy * dy), tower.vertex_id)  # distancia y, si empatan, id
            if best_key is None or key < best_key:
                best = tower.vertex_id
                best_key = key

        return best

    def _finish_return(self, helicopter_id, here):
        """Llegó a su helipuerto final. Si lleva soldados que no cupieron, bajan y caminan a la base
        (un traslado a pie por soldado). Si no hay camino a pie, siguen a bordo y el helicóptero los
        lleva a la base (fase to_base). En la base (sin helipuertos) bajan ahí, como antes."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        if len(flight["soldiers"]) > 0 and here != base_id:
            try:
                vertices, edges = self._ground_route(here, base_id, walk_weight)
            except NotFoundError:
                flight["phase"] = "to_base"
                flight["from"] = here
                flight["to"] = base_id
                return

            for soldier_id in flight["soldiers"]:
                self._create_trip([soldier_id], "foot", vertices, edges, base_id)
            flight["soldiers"] = []

        self._end_flight(helicopter_id)

    def _end_flight_at_base(self, helicopter_id):
        """Dejó en la base a los que no podían caminar; ahora va vacío al helipuerto más cercano a la base."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        for soldier_id in flight["soldiers"]:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id
        flight["soldiers"] = []

        home = self._helicopter_home()
        if home == base_id:
            self._end_flight(helicopter_id)
            return
        flight["phase"] = "returning"
        flight["from"] = base_id
        flight["to"] = home

    def _end_flight(self, helicopter_id):
        """Termina la operación donde está el helicóptero: si quedan soldados a bordo (solo pasa en la
        base, sin helipuertos) bajan en la base; se gasta el dinero reservado y el helicóptero queda
        disponible otra vez (F41, modificada: ya no siempre termina en la base)."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        for soldier_id in flight["soldiers"]:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id

        self._spend_reserved(flight["cost"])
        self.helicopters[helicopter_id].available = True
        del self.flights[helicopter_id]

    # --- Traslados terrestres (tarea 7) ---

    def send_on_foot(self, soldier_id, destination_id):
        """Manda a UN soldado a pie desde donde está hasta destination_id (PDF, sección 7).
        Devuelve el id del traslado (trip_1, trip_2...). Si algo falla, lanza el error y nada cambia."""
        return self._send_by_ground([soldier_id], "foot", destination_id)

    def send_by_motorcycle(self, soldier_ids, destination_id):
        """Manda a uno o dos soldados juntos en moto (lista de ids) hasta destination_id.
        Los dos deben estar en el mismo lugar. Devuelve el id del traslado."""
        if not isinstance(soldier_ids, (list, tuple)):
            raise InvalidDataError(soldier_ids)
        return self._send_by_ground(list(soldier_ids), "moto", destination_id)

    def get_soldier_position(self, soldier_id):
        """Lectura para el front: (x, y) del soldado ahora mismo. Si va por tierra, un punto en línea
        recta dentro del camino que recorre; si va en helicóptero, la posición del helicóptero;
        si está quieto, la de su vértice. NotFoundError si el soldado no existe."""
        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)

        for trip in self.trips.values():
            if soldier_id in trip["soldiers"]:
                if trip["index"] == len(trip["edges"]):  # detenido esperando en un vértice (F55)
                    vertex = self.elevated_graph.get_vertex(trip["vertices"][trip["index"]])
                    return vertex.x, vertex.y
                start = self.elevated_graph.get_vertex(trip["vertices"][trip["index"]])
                end = self.elevated_graph.get_vertex(trip["vertices"][trip["index"] + 1])
                edge = self.elevated_graph.get_edge(trip["edges"][trip["index"]])
                fraction = trip["progress"] / self._ground_time(edge, trip["mode"])
                return start.x + (end.x - start.x) * fraction, start.y + (end.y - start.y) * fraction

        for helicopter_id in self.flights:
            if soldier_id in self.flights[helicopter_id]["soldiers"]:
                return self.get_helicopter_position(helicopter_id)

        vertex = self.elevated_graph.get_vertex(self.soldiers[soldier_id].location_id)
        return vertex.x, vertex.y

    def _send_by_ground(self, soldier_ids, mode, destination_id):
        """Hace todo el trabajo de send_on_foot y send_by_motorcycle (F44).
        1) Revisa: partida en juego, cantidad (a pie 1, en moto 1 o 2, sin repetidos), soldados libres
           en un mismo lugar (el origen), destino válido (base, torre o helipuerto, distinto del origen),
           ruta con dijkstra + path usando el peso del medio (F46) y cupo en la torre destino (F47).
        2) Si todo está bien: saca a los soldados de su lugar, reserva los cupos y crea el traslado."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.result is not None:
            raise InvalidOperationError("result")

        if mode == "foot":
            transport = Foot()
            weight = walk_weight
        else:
            transport = Motorcycle()
            weight = moto_weight
        transport.check_load(len(soldier_ids))  # InvalidDataError: a pie 1, en moto 1 o 2
        if len(set(soldier_ids)) != len(soldier_ids):
            raise InvalidDataError(len(soldier_ids))  # soldados repetidos

        origin_id = None
        for soldier_id in soldier_ids:
            if soldier_id not in self.soldiers:
                raise NotFoundError(soldier_id)
            soldier = self.soldiers[soldier_id]
            if soldier.status not in ("base", "tower", "helipad"):
                raise InvalidOperationError(soldier_id)  # va en camino o está reconstruyendo
            if origin_id is None:
                origin_id = soldier.location_id
            elif soldier.location_id != origin_id:
                raise InvalidOperationError(soldier_id)  # en moto deben salir del mismo lugar

        destination = self.elevated_graph.get_vertex(destination_id)  # NotFoundError si no existe
        is_valid = destination_id in self.towers
        if destination.vertex_type == "base" or destination.vertex_type == "helipad":
            is_valid = True
        if not is_valid or destination_id == origin_id:
            raise InvalidOperationError(destination_id)

        vertices, edges = self._ground_route(origin_id, destination_id, weight)

        if destination_id in self.towers and self.towers[destination_id].free_slots() < len(soldier_ids):
            raise InvalidOperationError(destination_id)  # la torre no tiene cupo para todos

        # --- todo está bien: desde aquí se cambia el estado ---
        return self._create_trip(soldier_ids, mode, vertices, edges, destination_id)

    def _ground_route(self, origin_id, destination_id, weight):
        """Camino más corto por tierra con el peso del medio (F46): (vertices, edges).
        NotFoundError(destination_id) si no hay camino o solo hay caminos que no permiten este medio."""
        label = dijkstra(self.elevated_graph, origin_id, weight)
        vertices, edges, cost = path(self.elevated_graph, label, destination_id, weight)  # NotFoundError sin camino
        if cost == math.inf:
            raise NotFoundError(destination_id)
        return vertices, edges

    def _create_trip(self, soldier_ids, mode, vertices, edges, destination_id):
        """Crea el traslado ya revisado: saca a los soldados de su lugar, reserva los cupos y
        devuelve el id del traslado. La usan _send_by_ground y el regreso a pie desde un helipuerto."""
        for soldier_id in soldier_ids:
            self._board(soldier_id)
        self._reserve_seats(destination_id, soldier_ids)

        edge_ids = []
        for edge in edges:
            edge_ids.append(edge.id)

        self.trip_counter = self.trip_counter + 1
        trip_id = "trip_" + str(self.trip_counter)
        self.trips[trip_id] = {
            "soldiers": list(soldier_ids),
            "mode": mode,               # "foot" o "moto"
            "vertices": vertices,       # ids de los vértices del camino, en orden
            "edges": edge_ids,          # ids de las aristas del camino, en orden
            "index": 0,                 # posición de la arista que está recorriendo
            "progress": 0.0,            # segundos dentro de esa arista
            "destination": destination_id,
            "stopped": False,           # True si se quedó sin ruta y espera en un vértice (F55)
        }
        return trip_id

    def _ground_time(self, edge, mode):
        """Segundos que tarda un traslado en recorrer una arista según su medio: walk_time o moto_time."""
        if mode == "foot":
            return edge.walk_time
        return edge.moto_time

    def _move_trips(self, seconds):
        """Avanza 'seconds' segundos todos los traslados terrestres, en orden de id. Van arista por
        arista; el tiempo que sobra al terminar una se usa en la siguiente (como el convoy, F31).
        Al terminar cada arista avisa a _on_edge_crossed; al terminar el camino, llegan (F48).
        Un traslado detenido (sin ruta) se queda quieto en su vértice hasta que se le encuentre ruta (F55)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()

        for trip_id in trip_ids:
            remaining = seconds
            while remaining > EPSILON and trip_id in self.trips:
                trip = self.trips[trip_id]
                if trip["index"] == len(trip["edges"]):
                    break  # detenido en un vértice, esperando ruta
                edge = self.elevated_graph.get_edge(trip["edges"][trip["index"]])
                time_left = self._ground_time(edge, trip["mode"]) - trip["progress"]

                if remaining + EPSILON < time_left:  # no alcanza a terminar la arista
                    trip["progress"] = trip["progress"] + remaining
                    break

                remaining = remaining - time_left
                trip["progress"] = 0.0
                self._on_edge_crossed(trip, edge)
                trip["index"] = trip["index"] + 1
                if trip["index"] == len(trip["edges"]) and not trip["stopped"]:
                    self._end_trip(trip_id)

    def _on_edge_crossed(self, trip, edge):
        """Se llama cada vez que un traslado termina de recorrer una arista (PDF, sección 8).
        Si es una moto y la arista es un puente habilitado, le resta 1 de resistencia (una vez por
        moto, lleve 1 o 2 soldados). En 0 el puente se destruye. A pie no desgasta. Si el puente ya
        estaba destruido (la moto había empezado a cruzar antes), no resta más: nunca baja de 0 (F51)."""
        if trip["mode"] != "moto" or not edge.is_bridge or not edge.enabled:
            return

        edge.current_resistance = edge.current_resistance - 1
        if edge.current_resistance == 0:
            self._destroy_bridge(edge.id)

    def _end_trip(self, trip_id):
        """Los soldados llegan a su destino (F48): en una torre quedan presentes (usan su reserva y
        atacan desde el paso siguiente); en la base quedan "base"; en un helipuerto quedan "helipad"."""
        trip = self.trips[trip_id]
        destination_id = trip["destination"]

        for soldier_id in trip["soldiers"]:
            if destination_id in self.towers:
                self._arrive_at_tower(soldier_id, destination_id)
            else:
                soldier = self.soldiers[soldier_id]
                soldier.location_id = destination_id
                if destination_id == self.elevated_graph.base_id:
                    soldier.status = "base"
                else:
                    soldier.status = "helipad"

        del self.trips[trip_id]

    # --- Puentes dinámicos (tarea 8) ---

    def get_rebuilds(self):
        """Lectura para el front: puentes que se están reconstruyendo, ordenados por id. Cada uno es un
        dict con "edge_id", "time_left" (segundos que faltan) y "soldiers" (ids de quienes reconstruyen)."""
        edge_ids = list(self.rebuilds.keys())
        edge_ids.sort()
        result = []
        for edge_id in edge_ids:
            rebuild = self.rebuilds[edge_id]
            result.append({"edge_id": edge_id, "time_left": rebuild["time_left"],
                           "soldiers": list(rebuild["soldiers"])})
        return result

    def get_rebuild_queue(self):
        """Lectura para el front: ids de los puentes destruidos que esperan N soldados libres, en orden."""
        return list(self.rebuild_queue)

    def get_stopped_soldiers(self):
        """Lectura para el front: lista de tuplas (soldier_id, vertex_id) de los soldados detenidos por
        falta de ruta y el vértice donde esperan (o donde van a esperar al terminar su tramo actual)."""
        result = []
        for trip in self.trips.values():
            if trip["stopped"]:
                for soldier_id in trip["soldiers"]:
                    result.append((soldier_id, trip["vertices"][-1]))
        result.sort()
        return result

    def _destroy_bridge(self, edge_id):
        """Destruye un puente (F51): queda deshabilitado (deja de usarse en las búsquedas, D11), entra a la
        cola de reconstrucción (F53) y los traslados que lo iban a usar recalculan su ruta (F55)."""
        self.elevated_graph.disable_edge(edge_id)
        self.rebuild_queue.append(edge_id)
        self._reroute_blocked_trips()

    def _reroute_blocked_trips(self):
        """Busca los traslados cuyo camino PENDIENTE usa una arista deshabilitada (la que recorren ahora ya
        "entró" y la terminan) y les recalcula la ruta desde el siguiente vértice (PDF, sección 7)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()

        for trip_id in trip_ids:
            trip = self.trips[trip_id]
            blocked = False
            for edge_id in trip["edges"][trip["index"] + 1:]:
                if not self.elevated_graph.get_edge(edge_id).enabled:
                    blocked = True
            if blocked:
                self._reroute(trip)

    def _reroute(self, trip):
        """Recalcula el resto del camino de un traslado desde su siguiente vértice hasta su destino, con
        dijkstra + path y el peso de su medio (F46). Si encuentra ruta, reemplaza lo que faltaba y el
        traslado sigue (stopped = False). Si no, el camino termina en ese vértice y el traslado queda
        detenido ahí (stopped = True), conservando su reserva en la torre destino (F55)."""
        if trip["index"] < len(trip["edges"]):
            keep = trip["index"] + 1   # termina la arista que está recorriendo
        else:
            keep = trip["index"]       # ya está quieto en el último vértice
        start_id = trip["vertices"][keep]

        if trip["mode"] == "foot":
            weight = walk_weight
        else:
            weight = moto_weight

        new_vertices = None
        new_edges = None
        label = dijkstra(self.elevated_graph, start_id, weight)
        if trip["destination"] in label:
            vertices, edges, cost = path(self.elevated_graph, label, trip["destination"], weight)
            if cost != math.inf:
                new_vertices = vertices
                new_edges = edges

        kept_vertices = trip["vertices"][:keep + 1]
        kept_edges = trip["edges"][:keep]
        if new_vertices is None:  # sin ruta: se detiene en start_id
            trip["vertices"] = kept_vertices
            trip["edges"] = kept_edges
            trip["stopped"] = True
            return

        for vertex_id in new_vertices[1:]:
            kept_vertices.append(vertex_id)
        for edge in new_edges:
            kept_edges.append(edge.id)
        trip["vertices"] = kept_vertices
        trip["edges"] = kept_edges
        trip["stopped"] = False

    def _retry_stopped_trips(self):
        """Cuando cambia la conectividad (se reconstruye un puente), los traslados detenidos vuelven a
        buscar ruta desde donde están (PDF, sección 8). Si la encuentran, siguen (F56)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()
        for trip_id in trip_ids:
            if self.trips[trip_id]["stopped"]:
                self._reroute(self.trips[trip_id])

    def _free_base_soldiers(self):
        """Ids (ordenados) de los soldados libres en la base: estado "base" y ubicados en la base."""
        result = []
        for soldier in self.soldiers.values():
            if soldier.status == "base" and soldier.location_id == self.elevated_graph.base_id:
                result.append(soldier.id)
        result.sort()
        return result

    def _advance_rebuilds(self, seconds):
        """Avanza 'seconds' segundos las reconstrucciones en curso y termina las que llegan a 0.
        Después intenta empezar las que esperan en la cola (F53, F54)."""
        edge_ids = list(self.rebuilds.keys())
        edge_ids.sort()
        for edge_id in edge_ids:
            rebuild = self.rebuilds[edge_id]
            rebuild["time_left"] = rebuild["time_left"] - seconds
            if rebuild["time_left"] <= EPSILON:
                self._finish_rebuild(edge_id)

        self._start_queued_rebuilds()

    def _start_queued_rebuilds(self):
        """Empieza, en orden de la cola, las reconstrucciones para las que haya N soldados libres en la
        base (D34). Toma los N primeros por id; quedan en "rebuilding" sin moverse de la base. El tiempo
        es rebuild_base_time / N y empieza a correr ahora, no cuando se destruyó el puente (F54)."""
        n = self.rebuild_soldiers
        while len(self.rebuild_queue) > 0:
            free = self._free_base_soldiers()
            if len(free) < n:
                return  # el primero de la cola sigue esperando (F53)

            edge_id = self.rebuild_queue.pop(0)
            chosen = free[:n]
            for soldier_id in chosen:
                self.soldiers[soldier_id].status = "rebuilding"
            self.rebuilds[edge_id] = {
                "soldiers": chosen,
                "time_left": self.parameters["rebuild_base_time"] / n,
            }

    def _finish_rebuild(self, edge_id):
        """Termina una reconstrucción: el puente recupera su resistencia máxima y vuelve a estar
        habilitado, los soldados quedan libres en la base y los traslados detenidos reintentan (F56)."""
        edge = self.elevated_graph.get_edge(edge_id)
        edge.current_resistance = edge.max_resistance
        self.elevated_graph.enable_edge(edge_id)

        for soldier_id in self.rebuilds[edge_id]["soldiers"]:
            self.soldiers[soldier_id].status = "base"
        del self.rebuilds[edge_id]

        self._retry_stopped_trips()
