# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError
from backend.loader.loader import build_scenario
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.algorithms.danger import convoy_weight

import math  # Fab: para validar dt en update (isfinite)
from backend.model.stats import SOLDIER_STATS  # Fab: costos de los soldados (tarea 2)
from backend.model.soldier import Soldier      # Fab: crear soldados comprados (tarea 2)

# --- Constantes del reloj lógico (Fab, tarea 1) ---
TIME_STEP = 0.1     # duración de cada paso interno en segundos (F5)
TIME_LIMIT = 300    # segundos para la victoria por resistencia (PDF, sección 11)
EPSILON = 1e-9      # margen para errores de redondeo al sumar decimales (F5)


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

    # =====================================================================
    # --- Parte de Fab (rama backendF) ---
    # =====================================================================

    # --- Reloj lógico (tarea 1) ---

    def reset_fab_state(self):
        """Deja en su estado inicial todo lo que agrega Fab (contrato D79).
        Hoy reinicia el reloj interno: los pasos ya simulados y el tiempo pendiente.
        Se llama desde __init__; Valery lo llamará también desde load_scenario.
        Cada atributo nuevo de Fab debe reiniciarse aquí."""
        self.ticks = 0             # pasos de TIME_STEP ya simulados (entero, sin errores de redondeo)
        self.pending_time = 0.0    # segundos recibidos en update que todavía no completan un paso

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

        # VAL: aquí va la validación y recálculo previos al inicio (grafo dinámico)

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
        en el orden del PDF (sección 11): primero movimientos, luego ataques, después
        máquinas vivas en la salida y por último el límite de tiempo (F8).
        Si una etapa termina el juego, las siguientes ya no se ejecutan."""
        self.ticks = self.ticks + 1
        self.clock = round(self.ticks * TIME_STEP, 1)  # se calcula desde ticks para no acumular error

        self._advance_movements()

        self._resolve_attacks()
        if self.result is not None:
            return

        self._check_exit()
        if self.result is not None:
            return

        self._check_time_limit()

    def _advance_movements(self):
        """Mueve lo que se desplaza con el reloj (convoy, soldados, vuelos, reconstrucciones).
        Vacío por ahora: se llena en las tareas 5, 6, 7 y 8."""
        pass

    def _resolve_attacks(self):
        """Ataques de los soldados en las torres y victoria por eliminación.
        Vacío por ahora: se llena en las tareas 3 y 4."""
        pass

    def _check_exit(self):
        """Derrota si una máquina viva llega a la salida.
        Vacío por ahora: se llena en la tarea 4."""
        pass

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
