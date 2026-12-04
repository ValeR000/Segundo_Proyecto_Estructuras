# Único punto de entrada del front al backend (S2). Por ahora solo estado y lecturas (S3).

from backend.errors import InvalidDataError, InvalidOperationError
from backend.loader.loader import build_scenario
from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.algorithms.danger import convoy_weight

import math  # Fab: para validar dt en update (isfinite)
from backend.model.stats import SOLDIER_STATS  # Fab: costos de los soldados (tarea 2)
from backend.model.soldier import Soldier      # Fab: crear soldados comprados (tarea 2)
from backend.model.stats import effective_range  # Fab: alcance Ref de los soldados (tarea 3)
from backend.errors import NotFoundError           # Fab: torre o soldado inexistente (tarea 3)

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
        self.next_attack = {}      # soldier_id -> paso (tick) desde el que puede volver a atacar (F18)
        self.convoy_edge_id = None     # id del corredor de GM que recorre el convoy (None si está parado en un vértice)
        self.convoy_target_id = None   # vértice al que llega al terminar ese corredor
        self.convoy_progress = 0.0     # segundos que lleva dentro del corredor actual
        self.convoy_route_index = 0    # siguiente corredor de la ruta inicial a usar (F29, provisional)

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
        """Traslados de soldados, vuelos de helicóptero y reconstrucción de puentes.
        Vacío por ahora: se llena en las tareas 6, 7 y 8."""
        pass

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
        Por ahora sigue la ruta inicial; Valery lo cambia por su navegación reactiva."""
        # VAL: reemplazar por choose_next_edge(gm, current_id, previous_id, weight)
        return self._next_route_edge()

    def _next_route_edge(self):
        """Provisional (F29): devuelve el id del siguiente corredor de la ruta inicial
        (get_convoy_route) y avanza el contador. Deja de usarse cuando exista choose_next_edge."""
        edges = self.convoy_route[1]
        edge_id = edges[self.convoy_route_index].id
        self.convoy_route_index = self.convoy_route_index + 1
        return edge_id
