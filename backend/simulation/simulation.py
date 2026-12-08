# SIMULATION: the only door from the front to the backend (S2).
# The front creates its own game = Simulation() and only talks to this class.
# The first part of the file is Valery's (scenario, defense proposal, danger, dynamic graph).
# The second part, marked "Fab", was made by Fab (clock, combat, convoy movement, helicopters,
# ground trips, bridges and end of the game).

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

import math  # Fab: to check dt in update (isfinite)
from backend.model.stats import SOLDIER_STATS, effective_range  # Fab: costs (task 2) and range Ref (task 3)
from backend.model.soldier import Soldier      # Fab: to create bought soldiers (task 2)
from backend.model.transport import Foot, Motorcycle  # Fab: capacity of each ground transport (task 7)

# --- Fab: constants of the logical clock (Fab, task 1) ---
TIME_STEP = 0.1     # length of each inner step, in seconds (F5)
TIME_LIMIT = 300    # seconds the resistance must hold to win (PDF, section 11)
EPSILON = 1e-9      # small margin for rounding errors when adding decimals (F5)


# --- Fab: weight functions for the soldiers in GE (Fab, task 7) ---

def walk_weight(edge):
    """Fab. Weight of a GE edge to go on foot: its walk_time. If the edge can not be walked
    (walk_time is None) it returns infinity, so a route that uses it costs infinity (F46).
    It is given to Dijkstra to find the route of a soldier on foot."""
    if edge.walk_time is None:
        return math.inf
    return edge.walk_time


def moto_weight(edge):
    """Fab. Weight of a GE edge to go by motorcycle: its moto_time. If the motorcycle can not use it,
    it returns infinity (F46). It is given to Dijkstra to find the route by motorcycle."""
    if edge.moto_time is None:
        return math.inf
    return edge.moto_time


class Simulation:
    def __init__(self):
        """Creates an empty game, without scenario. Everything is filled by load_scenario.
        Front: the front creates one with game = Simulation() and then calls game.load_scenario(data)."""
        self.elevated_graph = None
        self.maze_graph = None

        self.towers = {}       # vertex_id -> Tower
        self.soldiers = {}     # id -> Soldier
        self.helicopters = {}  # id -> Helicopter
        self.convoy = None
        self.parameters = None  # dict with the "parameters" of the JSON
        self.convoy_route = None  # (vertices, edges, cost): first cheapest route entrance -> exit
        self.current_convoy_route = None  # route planned in the last intersection; None before the first one
        self.proposal = None  # defense proposal: edges of the tree, towers and coverage
        self.proposal_outdated = False  # True if the graph was edited after the proposal
        self.route_outdated = False  # True if GM was edited: the route of the convoy is calculated again at the start

        self.budget_available = 0
        self.budget_reserved = 0 # money kept for orders that are not finished yet (for example a flight)

        self.clock = 0
        self.rebuild_soldiers = None # how many soldiers rebuild a bridge (the user chooses it)
        self.started = False
        self.result = None

        self.reset_fab_state()  # Fab: creates Fab's attributes in their first state (F6)

    # --- Reading methods for the front: they do not change anything ---

    def get_elevated_vertices(self):
        """Returns a list with the vertices of GE ([] without scenario).
        Front: to draw the base, the candidates, the helipads and the other points of GE."""
        if self.elevated_graph is None:
            return []
        return list(self.elevated_graph.vertices.values())

    def get_elevated_edges(self):
        """Returns a list with the edges of GE: paths and bridges ([] without scenario).
        Front: to draw the paths and the bridges (enabled = False is a destroyed bridge)."""
        if self.elevated_graph is None:
            return []
        return list(self.elevated_graph.edges.values())

    def get_maze_vertices(self):
        """Returns a list with the intersections of GM, entrance and exit included ([] without scenario).
        Front: to draw the maze."""
        if self.maze_graph is None:
            return []
        return list(self.maze_graph.vertices.values())

    def get_maze_edges(self):
        """Returns a list with the corridors of GM ([] without scenario).
        Front: to draw the corridors of the maze."""
        if self.maze_graph is None:
            return []
        return list(self.maze_graph.edges.values())

    def get_towers(self):
        """Returns a list with the built towers.
        Front: to draw the towers and how many soldiers each one has."""
        return list(self.towers.values())

    def get_soldiers(self):
        """Returns a list with all our soldiers.
        Front: to draw the soldiers and show their status."""
        return list(self.soldiers.values())

    def get_helicopters(self):
        """Returns a list with the helicopters.
        Front: to draw them and show how many uses they have left."""
        return list(self.helicopters.values())

    def get_convoy(self):
        """Returns the Convoy, or None if there is no scenario.
        Front: to show the machines and their life."""
        return self.convoy

    def get_budget(self):
        """Returns {"available": money we can spend, "reserved": money kept for orders in progress}.
        Front: to show the money."""
        return {"available": self.budget_available, "reserved": self.budget_reserved}

    def get_clock(self):
        """Returns the seconds of the logical clock (it starts at 0).
        Front: to show the time of the battle."""
        return self.clock

    def get_result(self):
        """Returns None while the game goes on; at the end "victory_elimination", "victory_resistance" or "defeat".
        Front: when it is not None, show the end screen."""
        return self.result

    def get_convoy_route(self):
        """Returns the FIRST route of the convoy (vertices, edges, cost), entrance -> exit, or None.
        It is calculated when the scenario is loaded (and again at the start if GM was edited).
        Front: to draw the expected route before the battle."""
        return self.convoy_route

    def get_current_convoy_route(self):
        """Returns the route the convoy plans to follow NOW, from where it is to the exit.
        Before the first decision it is the first route (get_convoy_route).
        Front: this is the route to draw during the battle; it changes in every intersection."""
        if self.current_convoy_route is None: # the convoy has not decided anything yet
            return self.convoy_route
        return self.current_convoy_route

    def get_proposal(self):
        """Returns the defense proposal (tree edges, towers, covered corridors, total coverage) or None.
        Front: to draw the tree of Prim and the corridors the towers watch."""
        return self.proposal

    def get_time_limit(self):
        """Returns how many seconds the game lasts (TIME_LIMIT).
        Front: use this instead of writing 300 in the front."""
        return TIME_LIMIT

    def get_edge_dangers(self):
        """Returns {id of the GM corridor: P(e)} with the soldiers that are present in towers right now
        ({} without scenario). 0 means no tower shoots at that corridor.
        Front: to paint the corridors that are watched."""
        dangers = {}
        if self.maze_graph is None:
            return dangers
        for edge in self.maze_graph.edges.values():
            dangers[edge.id] = edge_danger(edge, self.maze_graph, self.towers, self.soldiers,
                                           self.elevated_graph, self.parameters["beta"])
        return dangers

    # --- Weight of the convoy ---

    def convoy_weight(self, edge):
        """Returns the weight of a corridor for the convoy: w(e) = t(e) + alpha * P(e).
        t(e) is the time to cross it and P(e) its danger; alpha says how much the danger matters.
        It is a method because it needs the current state (towers, soldiers, alpha, beta):
        Dijkstra and the navigation receive self.convoy_weight."""
        danger = edge_danger(edge, self.maze_graph, self.towers, self.soldiers,
                             self.elevated_graph, self.parameters["beta"])
        return edge.travel_time() + self.parameters["alpha"] * danger

    # --- Actions ---

    def load_scenario(self, data):
        """Loads a scenario from the dict of the JSON and replaces everything: graphs, convoy, soldiers,
        helicopters, parameters, money, clock. It also calculates the first route of the convoy.
        If something is wrong (bad data or no path entrance -> exit), it raises the error and the current
        scenario does not change. It can only be used before the game starts.
        Front: the front opens the file, reads the JSON and gives the dict here."""
        if self.started:
            raise InvalidOperationError("scenario")

        scenario = build_scenario(data)  # if it fails, it raises the error and nothing changes here (J6)

        # convoy_weight reads the state of the simulation: the new scenario (without towers) is put in place
        # to calculate the route. If there is no path entrance -> exit, path raises NotFoundError(exit_id),
        # the old state is put back and nothing changes here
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

        # From here nothing can fail: the rest of the new scenario is saved
        self.convoy = scenario["convoy"]
        self.helicopters = scenario["helicopters"]
        for helicopter in self.helicopters.values(): # each helicopter starts at the helipad closest to the base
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
        self.reset_fab_state() # Fab's attributes back to their first state

    def set_rebuild_soldiers(self, n):
        """Saves how many soldiers (n, integer >= 1) are needed to rebuild a destroyed bridge.
        Only before the game starts.
        Front: the user writes this number before starting."""
        if self.started:
            raise InvalidOperationError(n)

        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise InvalidDataError(n)

        self.rebuild_soldiers = n

    def plan_defense(self):
        """Makes the defense proposal: Prim from the base (tree of paths on foot) and the choice of
        towers with S(p). It creates the chosen towers and removes the ones that are no longer chosen.
        Only before the game starts.
        Front: the "propose defense" button calls this, then reads get_proposal()."""
        if self.started:
            raise InvalidOperationError("defense")

        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        base_id = self.elevated_graph.get_base().id
        label = prim(self.elevated_graph, base_id, mst_weight) # tree of paths on foot from the base
        selection = select_towers(self.elevated_graph, self.maze_graph, label,
                                  self.parameters["max_towers"], self.parameters["d0"])

        # Towers that disappear: their orders are cancelled and their present soldiers go back to the base
        removed = []
        for vertex_id in self.towers:
            if vertex_id not in selection["towers"]:
                removed.append(vertex_id)

        self._cancel_trips_and_flights(removed)
        for vertex_id in removed:
            self._remove_tower(vertex_id)

        for vertex_id in selection["towers"]: # new towers are created; the ones that stay keep their soldiers
            if vertex_id not in self.towers:
                self.towers[vertex_id] = Tower(vertex_id)

        tree_edges = [] # the edges of the tree are the edge ids of the label that are not None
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

    def nearest_helipad(self, x, y):
        """Returns the id of the helipad closest to (x, y) in a straight line; if two tie, the smaller id.
        None if there are no helipads."""
        best = None
        best_key = None
        for vertex in self.elevated_graph.vertices.values():
            if vertex.vertex_type != "helipad":
                continue
            dx = vertex.x - x
            dy = vertex.y - y
            key = (math.sqrt(dx * dx + dy * dy), vertex.id) # comparing (distance, id) breaks the ties by id
            if best_key is None or key < best_key:
                best = vertex.id
                best_key = key
        return best

    def _helicopter_home(self):
        """Returns where the helicopters live: the helipad closest to the base; without helipads, the base."""
        base = self.elevated_graph.get_base()
        helipad_id = self.nearest_helipad(base.x, base.y)
        if helipad_id is None:
            return base.id
        return helipad_id

    def prepare_start(self):
        """Last check before the battle (start() calls it).
        If GM was edited, it asks for an entrance and an exit and calculates the route again.
        If there is no proposal or it is old, it makes it again. Without any tower the game can not start."""
        if self.route_outdated:
            maze_graph = self.maze_graph
            if maze_graph.entrance_id is None:
                raise InvalidOperationError("entrance")
            if maze_graph.exit_id is None:
                raise InvalidOperationError("exit")

            label = dijkstra(maze_graph, maze_graph.entrance_id, self.convoy_weight)
            self.convoy_route = path(maze_graph, label, maze_graph.exit_id, self.convoy_weight)
            self.convoy.current_vertex_id = maze_graph.entrance_id # the entrance could have changed
            self.convoy.previous_vertex_id = None
            self.route_outdated = False

        if self.proposal is None or self.proposal_outdated:
            self.plan_defense()

        if len(self.towers) == 0:
            raise InvalidOperationError("towers")

    # --- Dynamic graph: only before the game starts ---

    def _check_editable(self):
        """Raises InvalidOperationError if there is no scenario or if the game already started."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.started:
            raise InvalidOperationError("started")

    def _pending_orders(self):
        """Returns the ids of the soldiers with an order in progress: reserved places, trips and flights."""
        result = []
        for tower in self.towers.values():
            for soldier_id in tower.reserved:
                result.append(soldier_id)

        groups = [] # the soldiers of each trip and of each flight
        for trip in self.trips.values():
            groups.append(trip["soldiers"])
        for flight in self.flights.values():
            groups.append(flight["soldiers"])

        for soldier_ids in groups:
            for soldier_id in soldier_ids:
                if soldier_id not in result: # without repeating
                    result.append(soldier_id)
        return result

    def _cancel_trips_and_flights(self, tower_ids=None):
        """Undoes what send_on_foot, send_by_motorcycle and send_helicopter did (D104, D111).
        It only happens before the start, so nobody has moved yet.
        tower_ids None = all the orders; if not, only the ones that go to those towers.
        The money and the use of the helicopter are given back, and each soldier goes back to where it was."""
        returning = []  # (soldier_ids, origin)

        trip_ids = list(self.trips.keys())
        trip_ids.sort() # always in the same order
        for trip_id in trip_ids:
            trip = self.trips[trip_id]
            if tower_ids is None or trip["destination"] in tower_ids:
                self._release_seats(trip["destination"], trip["soldiers"])
                returning.append((trip["soldiers"], trip["vertices"][0])) # the first vertex of the trip is where they were
                del self.trips[trip_id]

        helicopter_ids = list(self.flights.keys())
        helicopter_ids.sort()
        for helicopter_id in helicopter_ids:
            flight = self.flights[helicopter_id]
            if tower_ids is None or flight["destination"] in tower_ids:
                self._release_seats(flight["destination"], flight["reserved"])
                self.budget_available = self.budget_available + flight["cost"] # the money comes back
                self.budget_reserved = self.budget_reserved - flight["cost"]
                helicopter = self.helicopters[helicopter_id]
                helicopter.uses = helicopter.uses - 1  # the use is not spent
                helicopter.available = True  # it never took off: it stays where it was
                returning.append((flight["soldiers"], flight["pickup"]))
                del self.flights[helicopter_id]

        # They go back after all the places are freed, so they fit in their first tower
        for soldier_ids, origin_id in returning:
            for soldier_id in soldier_ids:
                self._return_soldier(soldier_id, origin_id)

    def _release_seats(self, vertex_id, soldier_ids):
        """Cancels the reserved places of those soldiers in the tower vertex_id (if the tower exists)."""
        if vertex_id not in self.towers:
            return
        tower = self.towers[vertex_id]
        for soldier_id in soldier_ids:
            if soldier_id in tower.reserved:
                tower.cancel_reservation(soldier_id)

    def _return_soldier(self, soldier_id, origin_id):
        """Puts a soldier back where it was before its order was cancelled:
        in its tower if it still exists and has a free place; at its helipad if it still exists; if not, at the base."""
        soldier = self.soldiers[soldier_id]
        base_id = self.elevated_graph.base_id
        exists = origin_id in self.elevated_graph.vertices

        if exists and origin_id in self.towers and self.towers[origin_id].free_slots() > 0:
            self.towers[origin_id].reserve(soldier_id)
            self._arrive_at_tower(soldier_id, origin_id)  # Fab's: sets status, location and next_attack
            return

        if exists and self.elevated_graph.get_vertex(origin_id).vertex_type == "helipad":
            soldier.status = "helipad"
            soldier.location_id = origin_id
            return

        soldier.status = "base"
        soldier.location_id = base_id

    def _cancel_orders(self, tower):
        """Cancels every reserved place of the tower. Before the start nobody has moved,
        so the soldier stays where it was."""
        soldier_ids = [] # a copy, because cancel_reservation changes tower.reserved while we walk it
        for soldier_id in tower.reserved:
            soldier_ids.append(soldier_id)

        for soldier_id in soldier_ids:
            tower.cancel_reservation(soldier_id)

    def _remove_tower(self, vertex_id):
        """Removes a tower: cancels its orders, sends its present soldiers to the base and deletes it."""
        tower = self.towers[vertex_id]
        base_id = self.elevated_graph.base_id

        self._cancel_orders(tower)

        for soldier_id in tower.soldiers:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id

        del self.towers[vertex_id]

    def _after_edit(self, removed_vertex_id=None):
        """What happens after every edit of the graph (only if the edit worked):
        all the orders are cancelled; if a vertex was removed, its tower is removed, its soldiers at a helipad
        go to the base and its helicopters move to the helipad closest to the base.
        The proposal and the route are marked as old, so they are calculated again at the start."""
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

    def _standing_at_helipad(self, vertex_id):
        """Returns the ids of the soldiers that are waiting at that helipad."""
        result = []
        for soldier in self.soldiers.values():
            if soldier.status == "helipad" and soldier.location_id == vertex_id:
                result.append(soldier.id)
        return result

    def preview_edit(self, vertex_id=None):
        """Says, BEFORE an edit, who would be affected, without changing anything:
        {"cancelled_orders": soldiers whose order would be cancelled, "back_to_base": soldiers that would go
        back to the base because the vertex vertex_id is removed}.
        Front: to ask the user "are you sure?" before editing the graph."""
        back_to_base = []
        if vertex_id in self.towers:
            for soldier_id in self.towers[vertex_id].soldiers:
                back_to_base.append(soldier_id)

        for soldier_id in self._standing_at_helipad(vertex_id):
            back_to_base.append(soldier_id)

        return {"cancelled_orders": self._pending_orders(), "back_to_base": back_to_base}

    # The 8 edit methods: each one checks that the graph can be edited, makes the change in the graph
    # (if it fails, the error comes out and nothing changes) and then calls _after_edit.
    # Front: the graph editor uses them; the data dicts have the same keys as the JSON.

    def add_elevated_vertex(self, data):
        """Adds a vertex to GE from a dict like the ones of the JSON."""
        self._check_editable()
        self.elevated_graph.add_vertex(build_elevated_vertex(data))
        self._after_edit()

    def add_elevated_edge(self, data):
        """Adds a path or a bridge to GE from a dict like the ones of the JSON."""
        self._check_editable()
        self.elevated_graph.add_edge(build_elevated_edge(data))
        self._after_edit()

    def add_maze_vertex(self, data):
        """Adds an intersection to GM from a dict like the ones of the JSON."""
        self._check_editable()
        self.maze_graph.add_vertex(build_maze_vertex(data))
        self._after_edit()

    def add_maze_edge(self, data):
        """Adds a corridor to GM from a dict like the ones of the JSON."""
        self._check_editable()
        self.maze_graph.add_edge(build_maze_edge(data))
        self._after_edit()

    def remove_elevated_vertex(self, vertex_id):
        """Removes a vertex of GE with its edges (the base can not be removed)."""
        self._check_editable()
        self.elevated_graph.remove_vertex(vertex_id)
        self._after_edit(vertex_id)

    def remove_elevated_edge(self, edge_id):
        """Removes a path or a bridge of GE."""
        self._check_editable()
        self.elevated_graph.remove_edge(edge_id)
        self._after_edit()

    def remove_maze_vertex(self, vertex_id):
        """Removes an intersection of GM with its corridors."""
        self._check_editable()
        self.maze_graph.remove_vertex(vertex_id)
        self._after_edit()

    def remove_maze_edge(self, edge_id):
        """Removes a corridor of GM."""
        self._check_editable()
        self.maze_graph.remove_edge(edge_id)
        self._after_edit()

    # =====================================================================
    # --- Fab: Fab's part (branch backendF) ---
    # Everything from here to the end of the file was made by Fab, except the lines marked as Valery's.
    # =====================================================================

    # --- Fab: logical clock (task 1) ---

    def reset_fab_state(self):
        """Fab. Puts everything Fab adds back to its first state (agreement D79).
        It resets the inner clock, the attack turns, the movement of the convoy, the flights,
        the ground trips and the rebuilding of bridges.
        It is called from __init__ and from load_scenario.
        Every new attribute of Fab must be reset here."""
        self.ticks = 0             # steps of TIME_STEP already simulated (an integer, so no rounding errors)
        self.pending_time = 0.0    # seconds received in update that do not make a full step yet
        self.next_attack = {}      # soldier_id -> step (tick) from which it can attack again (F18)
        self.convoy_edge_id = None     # id of the GM corridor the convoy is crossing (None if it is stopped at a vertex)
        self.convoy_target_id = None   # vertex it gets to when it finishes that corridor
        self.convoy_progress = 0.0     # seconds it has been inside the current corridor
        self.flights = {}              # helicopter_id -> dict with the flight in progress (F40)
        self.trips = {}                # trip_id -> dict with the ground trip in progress (F49)
        self.trip_counter = 0          # to make the ids trip_1, trip_2...
        self.rebuilds = {}             # edge_id -> {"soldiers": [...], "time_left": seconds} (F54)
        self.rebuild_queue = []        # ids of destroyed bridges that wait for N free soldiers (F53)

    def start(self):
        """Fab. Starts the battle. From here the clock moves with update(dt).
        It fails and changes nothing if: there is no scenario, it already started,
        or the number of soldiers that rebuild a bridge was not set (F7).
        Before starting it calls prepare_start (Valery's): route, proposal and towers.
        Front: the "start" button calls this."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.started:
            raise InvalidOperationError("started")

        if self.rebuild_soldiers is None:
            raise InvalidOperationError("rebuild_soldiers")

        self.prepare_start()  # Valery's: dynamic graph, route, proposal and towers (D95)

        self.started = True

    def is_running(self):
        """Fab. Says if the battle is running: it already started and it has no result yet."""
        return self.started and self.result is None

    def update(self, dt):
        """Fab. Moves the game forward dt seconds.
        It keeps dt in pending_time and runs as many fixed steps of TIME_STEP as fit; what is left waits for
        the next frame. Like this the result does not depend on the FPS (F5). Before the start or when the game
        is over it does nothing. A dt that is not a finite number >= 0 raises InvalidDataError(dt).
        Front: the front calls it in every frame with the real seconds that passed."""
        if not isinstance(dt, (int, float)) or isinstance(dt, bool):
            raise InvalidDataError(dt)

        if not math.isfinite(dt) or dt < 0:
            raise InvalidDataError(dt)

        if not self.is_running():
            return

        self.pending_time = self.pending_time + dt

        while self.pending_time + EPSILON >= TIME_STEP and self.is_running(): # one step for each full TIME_STEP
            self.pending_time = self.pending_time - TIME_STEP
            self._step()

        if self.pending_time < 0:  # EPSILON can leave a tiny negative number
            self.pending_time = 0.0

    def _step(self):
        """Fab. Moves the clock one step of TIME_STEP and solves what happens in that moment,
        in the order of the PDF (section 11): first movements, then attacks (and victory by elimination),
        then live machines at the exit, and last the time limit (F8).
        If one stage ends the game, the next ones are not run. Because of this order, if the last machine
        dies just when it gets to the exit, the resistance wins (F26)."""
        self.ticks = self.ticks + 1
        self.clock = round(self.ticks * TIME_STEP, 1)  # calculated from ticks so the error does not add up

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
        """Fab. Moves in this step everything that moves with the clock: first the convoy (task 5)
        and then soldiers, flights and rebuilding (tasks 6, 7 and 8)."""
        self._move_convoy(TIME_STEP)
        self._advance_units()

    def _advance_units(self):
        """Fab. Moves what is not the convoy, in this order: helicopter flights (task 6), trips on foot and
        by motorcycle with the wear of the bridges (tasks 7 and 8), and rebuilding of bridges (task 8)."""
        self._move_helicopters(TIME_STEP)
        self._move_trips(TIME_STEP)
        self._advance_rebuilds(TIME_STEP)

    def _resolve_attacks(self):
        """Fab. Attacks of all the soldiers present in towers during this step (task 3).
        They attack one by one, sorted by soldier id (F21): each one sees the life already
        updated by the one before, so nobody shoots a machine that was just destroyed.
        A soldier attacks if its turn already came and there are live machines in its range; if there are
        none, it stays ready and shoots as soon as the convoy enters its range (F19).
        The victory by elimination is checked later, in _check_elimination."""
        if self.convoy is None:
            return

        present = []  # tuples (soldier_id, vertex_id of its tower)
        for tower in self.towers.values():
            for soldier_id in tower.soldiers:
                present.append((soldier_id, tower.vertex_id))
        present.sort()  # sorted by soldier id

        for soldier_id, vertex_id in present:
            if self.convoy.is_destroyed():
                return

            if self.ticks < self.next_attack[soldier_id]:
                continue  # it is not its turn yet

            soldier = self.soldiers[soldier_id]
            targets = self._targets_in_range(soldier, vertex_id)
            if len(targets) == 0:
                continue  # no targets: it stays ready for the next step

            self._attack(soldier, targets)
            self.next_attack[soldier_id] = self.ticks + self._attack_period(soldier) # its next turn

    def _check_elimination(self):
        """Fab. Victory by elimination: all the machines of the convoy are destroyed (F24).
        It is checked right after the attacks, before the exit and the time."""
        if self.convoy is not None and self.convoy.is_destroyed():
            self._finish("victory_elimination")

    def _check_exit(self):
        """Fab. Defeat if the convoy, with at least one live machine, is at the exit vertex (F25).
        It counts when it finishes the last corridor and stops at the exit, not when it enters the corridor.
        Since the machines travel together, it is enough to look at the position of the convoy."""
        if self.convoy is None or self.convoy.is_destroyed():
            return

        if self.convoy.current_vertex_id == self.maze_graph.exit_id:
            self._finish("defeat")

    def _check_time_limit(self):
        """Fab. Victory by resistance when TIME_LIMIT seconds pass and the enemy did not get out."""
        if self.clock >= TIME_LIMIT:
            self._finish("victory_resistance")

    def _finish(self, result):
        """Fab. Ends the battle and saves the result. From here update does not move anymore.
        started stays True: to play another scenario the front creates another Simulation() (D43)."""
        self.result = result

    # --- Fab: buying soldiers and budget (task 2) ---

    def buy_soldier(self, soldier_type):
        """Fab. Buys a soldier of the type asked for and leaves it at the base (PDF, section 7).
        It can be bought before and during the battle, but not when the game is over (F11).
        It checks everything before changing anything: if it fails, the soldier is not created and nothing is paid.
        It takes its cost from the available money and returns the id of the new soldier.
        Front: the buy buttons call this."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.result is not None:
            raise InvalidOperationError("result")

        if not isinstance(soldier_type, str) or soldier_type not in SOLDIER_STATS:
            raise InvalidDataError(soldier_type)

        cost = SOLDIER_STATS[soldier_type]["cost"]
        if cost > self.budget_available:  # the money can never be negative (PDF, section 10)
            raise InvalidOperationError(soldier_type)

        soldier_id = self._next_soldier_id(soldier_type)
        self.soldiers[soldier_id] = Soldier(soldier_id, soldier_type, self.elevated_graph.base_id)
        self.budget_available = self.budget_available - cost
        return soldier_id

    def _next_soldier_id(self, soldier_type):
        """Fab. Looks for the first free id of the type, with the same shape the loader uses:
        if infantry_1 and infantry_2 already exist, it returns infantry_3 (F13)."""
        number = 1
        while soldier_type + "_" + str(number) in self.soldiers:
            number = number + 1
        return soldier_type + "_" + str(number)

    def _reserve_money(self, amount):
        """Fab. Moves money from available to reserved (F12). The helicopter uses it (task 6):
        when a flight is ordered, its cost is reserved so nobody else spends it.
        If there is not enough available money, raises InvalidOperationError("budget") and nothing changes."""
        if amount > self.budget_available:
            raise InvalidOperationError("budget")

        self.budget_available = self.budget_available - amount
        self.budget_reserved = self.budget_reserved + amount

    def _spend_reserved(self, amount):
        """Fab. Spends money that was already reserved (F12): it leaves the reserved money and does not go back
        to the available money. The helicopter uses it (task 6) when the flight ends."""
        self.budget_reserved = self.budget_reserved - amount

    def _collect_reward(self, machine):
        """Fab. Adds the reward of a destroyed machine to the available money (F14).
        The combat (task 3) calls it only when take_damage returns True, and that happens
        only once per machine (D39): so each reward comes in only once."""
        self.budget_available = self.budget_available + machine.reward

    # --- Fab: combat (task 3) ---

    def _arrive_at_tower(self, soldier_id, vertex_id):
        """Fab. Makes a soldier present in the tower of vertex_id (F22). Helicopters and trips (tasks 6 and 7)
        use it when a soldier gets to its destination.
        The soldier must have a reserved place in that tower (Tower.arrive checks it).
        It can attack from the next step, not in the same step it arrives (PDF, section 5).
        If the tower or the soldier do not exist, raises NotFoundError; if it fails, nothing changes."""
        if vertex_id not in self.towers:
            raise NotFoundError(vertex_id)

        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)

        self.towers[vertex_id].arrive(soldier_id)  # InvalidOperationError if it had no reserved place

        soldier = self.soldiers[soldier_id]
        soldier.status = "tower"
        soldier.location_id = vertex_id
        self.next_attack[soldier_id] = self.ticks + 1 # it can shoot from the next step

    def _attack_period(self, soldier):
        """Fab. How many steps a soldier waits between attacks: 1 / frequency, in steps of 0.1 s.
        Infantry 10 steps (1 s), sniper 20 (2 s), artillery 50 (5 s)."""
        return round(1 / (soldier.frequency * TIME_STEP))

    def _convoy_position(self):
        """Fab. Returns (x, y) of the convoy; all its machines share that position (PDF, section 6).
        Stopped at a vertex: the coordinates of that vertex. Inside a corridor: a point on the straight line
        between its two ends, by the part of the time it already traveled (F33).
        For example, at half of the time of the corridor it is at its middle point."""
        start = self.maze_graph.get_vertex(self.convoy.current_vertex_id)
        if self.convoy_edge_id is None:
            return start.x, start.y

        end = self.maze_graph.get_vertex(self.convoy_target_id)
        edge = self.maze_graph.get_edge(self.convoy_edge_id)
        fraction = self.convoy_progress / edge.travel_time()  # 0 at the start, 1 at the end
        x = start.x + (end.x - start.x) * fraction
        y = start.y + (end.y - start.y) * fraction
        return x, y

    def _targets_in_range(self, soldier, vertex_id):
        """Fab. Returns the live machines in range of the soldier that is in the tower vertex_id.
        Range: effective_range with the height of the tower and the beta of the scenario.
        Distance in 2D (D42) from the tower to the convoy; it counts if it is <= Ref (F17).
        Since all the machines share the position, either all of them are in range or none."""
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
        """Fab. Makes one attack of the soldier on the list of live machines in its range.
        Artillery: hurts all of them. Infantry and sniper: only the one with the least life right now;
        if they tie, the one with the smaller id in text order (F20)."""
        if soldier.soldier_type == "artillery":
            for machine in targets:
                self._hit(machine, soldier.damage)
            return

        target = targets[0]
        for machine in targets:
            # compares the life first and, if they tie, the id
            if (machine.current_hp, machine.id) < (target.current_hp, target.id):
                target = machine
        self._hit(target, soldier.damage)

    def _hit(self, machine, damage):
        """Fab. Takes damage from a machine. If that hit destroys it (take_damage returns True,
        only once per machine, D39), it adds its reward to the money (F14)."""
        killed = machine.take_damage(damage)
        if killed:
            self._collect_reward(machine)

    # --- Fab: movement of the convoy (task 5) ---

    def get_convoy_position(self):
        """Fab. Returns (x, y) of the convoy right now, also in the middle of a corridor.
        None if no scenario is loaded.
        Front: to draw the convoy in every frame."""
        if self.convoy is None:
            return None
        return self._convoy_position()

    def _move_convoy(self, seconds):
        """Fab. Moves the convoy 'seconds' seconds through GM (F32).
        If it finishes a corridor, it calls convoy.move_to(destination) (the current one becomes the previous one)
        and, if it is not at the exit, it chooses the next corridor in that moment; the time that was left
        is used in the new corridor (F31). It never changes direction inside a corridor.
        It does not move if there is no convoy, if it is destroyed or if it is already stopped at the exit."""
        if self.convoy is None or self.convoy.is_destroyed():
            return

        remaining = seconds
        while remaining > EPSILON:
            if self.convoy_edge_id is None: # it is stopped at a vertex: it must choose a corridor
                if self.convoy.current_vertex_id == self.maze_graph.exit_id:
                    return  # it arrived: the defeat is decided by _check_exit (F25)
                self._start_next_convoy_edge()

            edge = self.maze_graph.get_edge(self.convoy_edge_id)
            time_left = edge.travel_time() - self.convoy_progress

            if remaining + EPSILON < time_left:  # it can not finish the corridor in this step
                self.convoy_progress = self.convoy_progress + remaining
                return

            # it finishes the corridor: it gets to the destination vertex and keeps what was left of the step
            remaining = remaining - time_left
            self.convoy.move_to(self.convoy_target_id)
            self.convoy_edge_id = None
            self.convoy_target_id = None
            self.convoy_progress = 0.0

    def _start_next_convoy_edge(self):
        """Fab. Makes the convoy start the next corridor, from the vertex where it is stopped.
        The destination is the other end of the chosen corridor."""
        edge_id = self._choose_next_convoy_edge()
        edge = self.maze_graph.get_edge(edge_id)
        self.convoy_edge_id = edge_id
        self.convoy_target_id = edge.other_end(self.convoy.current_vertex_id)
        self.convoy_progress = 0.0

    def _choose_next_convoy_edge(self):
        """The only place where the next corridor of the convoy is decided (D72).
        The method is Fab's, but what it does inside is Valery's reactive navigation (Part 12):
        choose_next_edge with the current weight of the convoy, and it saves the planned route."""
        current_id = self.convoy.current_vertex_id
        edge_id = choose_next_edge(self.maze_graph, current_id, self.convoy.previous_vertex_id,
                                   self.convoy_weight)
        self.current_convoy_route = planned_route(self.maze_graph, current_id, edge_id, self.convoy_weight)
        return edge_id

    # --- Fab: helicopters (task 6) ---

    def send_helicopter(self, helicopter_id, soldier_ids, pickup_id, destination_id):
        """Fab. Orders a flight: the helicopter picks up 1 to 4 soldiers at pickup_id and takes them to destination_id
        (PDF, section 9). Valid pickup: base, built tower or helipad. Valid destination: built tower
        or helipad (F36). First it checks everything; if something fails it raises the error and nothing changes.
        If everything is fine: it reserves the cost (F12), spends one use, marks the helicopter as busy, gets the
        soldiers on board (they are in transit, F39) and reserves the free places of the destination tower (F38).
        The flight moves only with the clock; the ones that do not fit are shared out when it arrives.
        Front: the helicopter order (choose helicopter, soldiers, pickup and destination) calls this."""
        if self.elevated_graph is None:
            raise InvalidOperationError("scenario")

        if self.result is not None:
            raise InvalidOperationError("result")

        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)

        helicopter = self.helicopters[helicopter_id]
        if helicopter_id in self.flights or not helicopter.can_fly(): # it is already flying or it has no uses left
            raise InvalidOperationError(helicopter_id)

        if not isinstance(soldier_ids, (list, tuple)):
            raise InvalidDataError(soldier_ids)
        helicopter.check_load(len(soldier_ids))  # InvalidDataError if they are not 1 to 4
        if len(set(soldier_ids)) != len(soldier_ids):
            raise InvalidDataError(len(soldier_ids))  # repeated soldiers

        self._check_flight_point(pickup_id, True)
        self._check_flight_point(destination_id, False)
        if pickup_id == destination_id:
            raise InvalidOperationError(destination_id)

        for soldier_id in soldier_ids:
            if soldier_id not in self.soldiers:
                raise NotFoundError(soldier_id)
            soldier = self.soldiers[soldier_id]
            if soldier.location_id != pickup_id or soldier.status not in ("base", "tower", "helipad"):
                raise InvalidOperationError(soldier_id)  # it is not at the pickup or it is not free

        if helicopter.cost > self.budget_available:
            raise InvalidOperationError("budget")

        # --- everything is fine: from here the state changes ---
        self._reserve_money(helicopter.cost)
        helicopter.use()
        helicopter.available = False

        for soldier_id in soldier_ids:
            self._board(soldier_id)

        if helicopter.location_id == pickup_id:
            phase = "to_destination"
            target = destination_id
        else:
            phase = "to_pickup"  # first it flies empty to the pickup (F35)
            target = pickup_id

        self.flights[helicopter_id] = {
            "soldiers": list(soldier_ids),  # soldiers on board
            "reserved": self._reserve_seats(destination_id, list(soldier_ids)),  # they get off at the next tower
            "pickup": pickup_id,
            "destination": destination_id,
            "phase": phase,          # to_pickup, to_destination, distributing, returning or to_base
            "from": helicopter.location_id,
            "to": target,
            "progress": 0.0,         # seconds inside the current part of the flight
            "cost": helicopter.cost,
        }

    def get_helicopter_position(self, helicopter_id):
        """Fab. Returns (x, y) of the helicopter right now, on the straight line between the ends of the part
        it is flying. NotFoundError if the helicopter does not exist.
        Front: to draw the helicopter in every frame."""
        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)

        helicopter = self.helicopters[helicopter_id]
        if helicopter_id not in self.flights: # not flying: it is at its vertex
            vertex = self.elevated_graph.get_vertex(helicopter.location_id)
            return vertex.x, vertex.y

        flight = self.flights[helicopter_id]
        start = self.elevated_graph.get_vertex(flight["from"])
        end = self.elevated_graph.get_vertex(flight["to"])
        duration = helicopter.duration(start, end)
        if duration == 0:
            return end.x, end.y
        fraction = flight["progress"] / duration # 0 at the start of this part, 1 at the end
        return start.x + (end.x - start.x) * fraction, start.y + (end.y - start.y) * fraction

    def get_helicopter_passengers(self, helicopter_id):
        """Fab. Returns the list of ids of the soldiers on board ([] if it is not flying).
        Front: to show who goes in the helicopter."""
        if helicopter_id not in self.helicopters:
            raise NotFoundError(helicopter_id)
        if helicopter_id not in self.flights:
            return []
        return list(self.flights[helicopter_id]["soldiers"])

    def _check_flight_point(self, vertex_id, is_pickup):
        """Fab. Checks that a vertex can be used in a flight (F36). It must exist in GE (if not, NotFoundError).
        Built towers and helipads are always fine; the base only as a pickup.
        Any other vertex (transit, candidate without tower) raises InvalidOperationError."""
        vertex = self.elevated_graph.get_vertex(vertex_id)  # NotFoundError if it does not exist

        if vertex_id in self.towers or vertex.vertex_type == "helipad":
            return
        if is_pickup and vertex.vertex_type == "base":
            return
        raise InvalidOperationError(vertex_id)

    def _board(self, soldier_id):
        """Fab. Takes a soldier out of its place to travel (by helicopter or by ground): if it was in a
        tower, it frees its place and stops attacking. It stays in transit, without vertex (D36)."""
        soldier = self.soldiers[soldier_id]
        if soldier.status == "tower":
            self.towers[soldier.location_id].remove_soldier(soldier_id)
            if soldier_id in self.next_attack:
                del self.next_attack[soldier_id]
        soldier.status = "transit"
        soldier.location_id = None

    def _reserve_seats(self, vertex_id, soldier_ids):
        """Fab. Reserves in the tower vertex_id one place for each soldier while there are free places (F38)
        and returns the list of the ones that got a place. A helipad has no limit (F37):
        it returns all of them without reserving anything."""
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
        """Fab. Moves all the flights in progress 'seconds' seconds, in order of helicopter id.
        Each flight goes by parts; when a part ends, the time that is left is used in the
        next one (the same as the convoy, F31)."""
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

                if remaining + EPSILON < time_left:  # it can not finish this part in this step
                    flight["progress"] = flight["progress"] + remaining
                    break

                remaining = remaining - time_left # it finishes the part and keeps the time that is left
                helicopter.location_id = flight["to"]
                flight["progress"] = 0.0
                self._helicopter_arrived(helicopter_id)

    def _helicopter_arrived(self, helicopter_id):
        """Fab (changed by Valery for the helipads, D119-D121). Decides what the helicopter does when it
        finishes a part of the flight, by the phase of the flight:
        - to_pickup: it already picked them up (the soldiers got on when the flight was ordered); it goes on to the destination.
        - to_destination / distributing: it drops the ones that had a place there and shares out the rest (F38).
        - returning: it got to its final helipad (or to the base if there are no helipads); the ones that did not
          fit walk to the base, or the helicopter flies them there if there is no path on foot.
        - to_base: it left at the base the ones that could not walk; it goes to the helipad closest to the base.
        Everything is only one use; it becomes free when it gets to its final helipad (changes F41)."""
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
        if len(flight["soldiers"]) > 0: # there are soldiers left on board: look for another tower with space
            next_tower = self._nearest_tower_with_space(here)

        flight["from"] = here
        if next_tower is None:  # nobody on board, or they do not fit in any tower: it goes to its helipad
            vertex = self.elevated_graph.get_vertex(here)
            home = self.nearest_helipad(vertex.x, vertex.y)
            if home is None:
                home = self.elevated_graph.base_id
            flight["phase"] = "returning"
            flight["to"] = home
            flight["reserved"] = []
            if home == here:  # it is already at its final helipad
                self._finish_return(helicopter_id, here)
        else:
            flight["phase"] = "distributing"
            flight["to"] = next_tower
            flight["reserved"] = self._reserve_seats(next_tower, flight["soldiers"])

    def _drop_soldiers(self, flight, vertex_id):
        """Fab. Drops at vertex_id the soldiers that had a place there. In a tower they use their reserved place and
        become present (they attack from the next step, F22). At a helipad all of them get off and
        stay with status "helipad" (F36)."""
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
        """Fab. Looks for the tower with free places closest (in a straight line) to vertex_id, without counting
        vertex_id. If the distance ties: the smaller id (PDF, section 9). None if there is none."""
        here = self.elevated_graph.get_vertex(vertex_id)
        best = None
        best_key = None

        for tower in self.towers.values():
            if tower.vertex_id == vertex_id or tower.free_slots() == 0:
                continue
            vertex = self.elevated_graph.get_vertex(tower.vertex_id)
            dx = vertex.x - here.x
            dy = vertex.y - here.y
            key = (math.sqrt(dx * dx + dy * dy), tower.vertex_id)  # distance and, if they tie, the id
            if best_key is None or key < best_key:
                best = tower.vertex_id
                best_key = key

        return best

    def _finish_return(self, helicopter_id, here):
        """Valery (D120). It got to its final helipad. If it has soldiers that did not fit, they get off and walk
        to the base (one trip on foot per soldier). If there is no path on foot, they stay on board and the
        helicopter takes them to the base (phase to_base). At the base (without helipads) they get off there."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        if len(flight["soldiers"]) > 0 and here != base_id:
            try:
                vertices, edges = self._ground_route(here, base_id, walk_weight)
            except NotFoundError: # no path on foot from here to the base: fly them
                flight["phase"] = "to_base"
                flight["from"] = here
                flight["to"] = base_id
                return

            for soldier_id in flight["soldiers"]:
                self._create_trip([soldier_id], "foot", vertices, edges, base_id)
            flight["soldiers"] = []

        self._end_flight(helicopter_id)

    def _end_flight_at_base(self, helicopter_id):
        """Valery (D120). It left at the base the ones that could not walk; now it goes empty to the helipad
        closest to the base."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        for soldier_id in flight["soldiers"]:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id
        flight["soldiers"] = []

        home = self._helicopter_home()
        if home == base_id: # there are no helipads: the flight ends here
            self._end_flight(helicopter_id)
            return
        flight["phase"] = "returning"
        flight["from"] = base_id
        flight["to"] = home

    def _end_flight(self, helicopter_id):
        """Fab. Ends the flight where the helicopter is: if there are soldiers left on board (it only happens at the
        base, without helipads) they get off at the base; the reserved money is spent and the helicopter is
        free again (F41, changed: it does not always end at the base anymore)."""
        flight = self.flights[helicopter_id]
        base_id = self.elevated_graph.base_id

        for soldier_id in flight["soldiers"]:
            soldier = self.soldiers[soldier_id]
            soldier.status = "base"
            soldier.location_id = base_id

        self._spend_reserved(flight["cost"])
        self.helicopters[helicopter_id].available = True
        del self.flights[helicopter_id]

    # --- Fab: ground trips (task 7) ---

    def send_on_foot(self, soldier_id, destination_id):
        """Fab. Sends ONE soldier on foot from where it is to destination_id (PDF, section 7).
        Returns the id of the trip (trip_1, trip_2...). If something fails, it raises the error and nothing changes.
        Front: the "send on foot" order calls this."""
        return self._send_by_ground([soldier_id], "foot", destination_id)

    def send_by_motorcycle(self, soldier_ids, destination_id):
        """Fab. Sends one or two soldiers together by motorcycle (list of ids) to destination_id.
        Both must be in the same place. Returns the id of the trip.
        Front: the "send by motorcycle" order calls this."""
        if not isinstance(soldier_ids, (list, tuple)):
            raise InvalidDataError(soldier_ids)
        return self._send_by_ground(list(soldier_ids), "moto", destination_id)

    def get_soldier_position(self, soldier_id):
        """Fab. Returns (x, y) of the soldier right now. If it goes by ground, a point on the straight line
        inside the path it is crossing; if it goes by helicopter, the position of the helicopter;
        if it is not moving, the position of its vertex. NotFoundError if the soldier does not exist.
        Front: to draw each soldier in every frame."""
        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)

        for trip in self.trips.values(): # is it in a ground trip?
            if soldier_id in trip["soldiers"]:
                if trip["index"] == len(trip["edges"]):  # stopped, waiting at a vertex (F55)
                    vertex = self.elevated_graph.get_vertex(trip["vertices"][trip["index"]])
                    return vertex.x, vertex.y
                start = self.elevated_graph.get_vertex(trip["vertices"][trip["index"]])
                end = self.elevated_graph.get_vertex(trip["vertices"][trip["index"] + 1])
                edge = self.elevated_graph.get_edge(trip["edges"][trip["index"]])
                fraction = trip["progress"] / self._ground_time(edge, trip["mode"]) # part of the edge already crossed
                return start.x + (end.x - start.x) * fraction, start.y + (end.y - start.y) * fraction

        for helicopter_id in self.flights: # is it flying?
            if soldier_id in self.flights[helicopter_id]["soldiers"]:
                return self.get_helicopter_position(helicopter_id)

        vertex = self.elevated_graph.get_vertex(self.soldiers[soldier_id].location_id) # it is not moving
        return vertex.x, vertex.y

    def _send_by_ground(self, soldier_ids, mode, destination_id):
        """Fab. Does all the work of send_on_foot and send_by_motorcycle (F44).
        1) Checks: game in progress, number of soldiers (on foot 1, by motorcycle 1 or 2, no repeated ones), free soldiers
           in the same place (the origin), valid destination (base, tower or helipad, not the origin),
           route with dijkstra + path using the weight of the transport (F46), and places in the destination tower (F47).
        2) If everything is fine: takes the soldiers out of their place, reserves the places and creates the trip."""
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
        transport.check_load(len(soldier_ids))  # InvalidDataError: on foot 1, by motorcycle 1 or 2
        if len(set(soldier_ids)) != len(soldier_ids):
            raise InvalidDataError(len(soldier_ids))  # repeated soldiers

        origin_id = None
        for soldier_id in soldier_ids:
            if soldier_id not in self.soldiers:
                raise NotFoundError(soldier_id)
            soldier = self.soldiers[soldier_id]
            if soldier.status not in ("base", "tower", "helipad"):
                raise InvalidOperationError(soldier_id)  # it is on the way or rebuilding a bridge
            if origin_id is None:
                origin_id = soldier.location_id
            elif soldier.location_id != origin_id:
                raise InvalidOperationError(soldier_id)  # by motorcycle they must leave from the same place

        destination = self.elevated_graph.get_vertex(destination_id)  # NotFoundError if it does not exist
        is_valid = destination_id in self.towers
        if destination.vertex_type == "base" or destination.vertex_type == "helipad":
            is_valid = True
        if not is_valid or destination_id == origin_id:
            raise InvalidOperationError(destination_id)

        vertices, edges = self._ground_route(origin_id, destination_id, weight)

        if destination_id in self.towers and self.towers[destination_id].free_slots() < len(soldier_ids):
            raise InvalidOperationError(destination_id)  # the tower has no place for all of them

        # --- everything is fine: from here the state changes ---
        return self._create_trip(soldier_ids, mode, vertices, edges, destination_id)

    def _ground_route(self, origin_id, destination_id, weight):
        """Fab (taken out of _send_by_ground by Valery, D120). Shortest path by ground with the weight of the
        transport (F46): returns (vertices, edges).
        NotFoundError(destination_id) if there is no path, or if the only paths can not be used by this transport."""
        label = dijkstra(self.elevated_graph, origin_id, weight)
        vertices, edges, cost = path(self.elevated_graph, label, destination_id, weight)  # NotFoundError without a path
        if cost == math.inf: # the path uses an edge this transport can not use
            raise NotFoundError(destination_id)
        return vertices, edges

    def _create_trip(self, soldier_ids, mode, vertices, edges, destination_id):
        """Fab (taken out of _send_by_ground by Valery, D120). Creates a trip that was already checked: takes the
        soldiers out of their place, reserves the places and returns the id of the trip.
        It is used by _send_by_ground and by the walk back to the base from a helipad."""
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
            "mode": mode,               # "foot" or "moto"
            "vertices": vertices,       # ids of the vertices of the path, in order
            "edges": edge_ids,          # ids of the edges of the path, in order
            "index": 0,                 # position of the edge it is crossing
            "progress": 0.0,            # seconds inside that edge
            "destination": destination_id,
            "stopped": False,           # True if it has no route and waits at a vertex (F55)
        }
        return trip_id

    def _ground_time(self, edge, mode):
        """Fab. Seconds a trip needs to cross an edge, by its transport: walk_time or moto_time."""
        if mode == "foot":
            return edge.walk_time
        return edge.moto_time

    def _move_trips(self, seconds):
        """Fab. Moves all the ground trips 'seconds' seconds, in order of id. They go edge by edge;
        the time that is left when one edge ends is used in the next one (like the convoy, F31).
        When each edge ends it tells _on_edge_crossed; when the path ends, they arrive (F48).
        A stopped trip (without route) stays still at its vertex until a route is found for it (F55)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()

        for trip_id in trip_ids:
            remaining = seconds
            while remaining > EPSILON and trip_id in self.trips:
                trip = self.trips[trip_id]
                if trip["index"] == len(trip["edges"]):
                    break  # stopped at a vertex, waiting for a route
                edge = self.elevated_graph.get_edge(trip["edges"][trip["index"]])
                time_left = self._ground_time(edge, trip["mode"]) - trip["progress"]

                if remaining + EPSILON < time_left:  # it can not finish the edge in this step
                    trip["progress"] = trip["progress"] + remaining
                    break

                remaining = remaining - time_left # it finishes the edge and keeps the time that is left
                trip["progress"] = 0.0
                self._on_edge_crossed(trip, edge)
                trip["index"] = trip["index"] + 1
                if trip["index"] == len(trip["edges"]) and not trip["stopped"]: # it got to the end of the path
                    self._end_trip(trip_id)

    def _on_edge_crossed(self, trip, edge):
        """Fab. Called every time a trip finishes crossing an edge (PDF, section 8).
        If it is a motorcycle and the edge is an enabled bridge, it takes 1 of resistance (once per
        motorcycle, with 1 or 2 soldiers). At 0 the bridge is destroyed. On foot it does not wear it. If the bridge
        was already destroyed (the motorcycle started crossing before), it does not take more: never below 0 (F51)."""
        if trip["mode"] != "moto" or not edge.is_bridge or not edge.enabled:
            return

        edge.current_resistance = edge.current_resistance - 1
        if edge.current_resistance == 0:
            self._destroy_bridge(edge.id)

    def _end_trip(self, trip_id):
        """Fab. The soldiers get to their destination (F48): in a tower they become present (they use their reserved
        place and attack from the next step); at the base they become "base"; at a helipad they become "helipad"."""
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

    # --- Fab: dynamic bridges (task 8) ---

    def get_rebuilds(self):
        """Fab. Returns the bridges that are being rebuilt, sorted by id. Each one is a dict with
        "edge_id", "time_left" (seconds left) and "soldiers" (ids of the ones rebuilding).
        Front: to show the rebuilding bridges and how long they need."""
        edge_ids = list(self.rebuilds.keys())
        edge_ids.sort()
        result = []
        for edge_id in edge_ids:
            rebuild = self.rebuilds[edge_id]
            result.append({"edge_id": edge_id, "time_left": rebuild["time_left"],
                           "soldiers": list(rebuild["soldiers"])})
        return result

    def get_rebuild_queue(self):
        """Fab. Returns the ids of the destroyed bridges that wait for N free soldiers, in order.
        Front: to show which bridges are waiting to be rebuilt."""
        return list(self.rebuild_queue)

    def get_stopped_soldiers(self):
        """Fab. Returns a list of tuples (soldier_id, vertex_id) of the soldiers stopped because they have no route,
        and the vertex where they wait (or where they will wait when they finish the edge they are crossing).
        Front: to show which soldiers are stuck."""
        result = []
        for trip in self.trips.values():
            if trip["stopped"]:
                for soldier_id in trip["soldiers"]:
                    result.append((soldier_id, trip["vertices"][-1]))
        result.sort()
        return result

    def _destroy_bridge(self, edge_id):
        """Fab. Destroys a bridge (F51): it is disabled (the searches stop using it, D11), it goes into the
        rebuild queue (F53) and the trips that were going to use it calculate their route again (F55)."""
        self.elevated_graph.disable_edge(edge_id)
        self.rebuild_queue.append(edge_id)
        self._reroute_blocked_trips()

    def _reroute_blocked_trips(self):
        """Fab. Looks for the trips whose PENDING path uses a disabled edge (the one they are crossing now
        already "entered", so they finish it) and calculates their route again from the next vertex (PDF, section 7)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()

        for trip_id in trip_ids:
            trip = self.trips[trip_id]
            blocked = False
            for edge_id in trip["edges"][trip["index"] + 1:]: # only the edges after the current one
                if not self.elevated_graph.get_edge(edge_id).enabled:
                    blocked = True
            if blocked:
                self._reroute(trip)

    def _reroute(self, trip):
        """Fab. Calculates again the rest of the path of a trip, from its next vertex to its destination, with
        dijkstra + path and the weight of its transport (F46). If it finds a route, it replaces what was left and the
        trip goes on (stopped = False). If not, the path ends at that vertex and the trip stays
        stopped there (stopped = True), keeping its reserved place in the destination tower (F55)."""
        if trip["index"] < len(trip["edges"]):
            keep = trip["index"] + 1   # it finishes the edge it is crossing
        else:
            keep = trip["index"]       # it is already still at the last vertex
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
            if cost != math.inf: # a route this transport can really use
                new_vertices = vertices
                new_edges = edges

        kept_vertices = trip["vertices"][:keep + 1] # the part already done stays the same
        kept_edges = trip["edges"][:keep]
        if new_vertices is None:  # no route: it stops at start_id
            trip["vertices"] = kept_vertices
            trip["edges"] = kept_edges
            trip["stopped"] = True
            return

        for vertex_id in new_vertices[1:]: # the new route is added after the part already done
            kept_vertices.append(vertex_id)
        for edge in new_edges:
            kept_edges.append(edge.id)
        trip["vertices"] = kept_vertices
        trip["edges"] = kept_edges
        trip["stopped"] = False

    def _retry_stopped_trips(self):
        """Fab. When the connections change (a bridge is rebuilt), the stopped trips look for a route again
        from where they are (PDF, section 8). If they find it, they go on (F56)."""
        trip_ids = list(self.trips.keys())
        trip_ids.sort()
        for trip_id in trip_ids:
            if self.trips[trip_id]["stopped"]:
                self._reroute(self.trips[trip_id])

    def _free_base_soldiers(self):
        """Fab. Returns the ids (sorted) of the free soldiers at the base: status "base" and located at the base."""
        result = []
        for soldier in self.soldiers.values():
            if soldier.status == "base" and soldier.location_id == self.elevated_graph.base_id:
                result.append(soldier.id)
        result.sort()
        return result

    def _advance_rebuilds(self, seconds):
        """Fab. Moves the rebuilds in progress 'seconds' seconds and finishes the ones that get to 0.
        Then it tries to start the ones that wait in the queue (F53, F54)."""
        edge_ids = list(self.rebuilds.keys())
        edge_ids.sort()
        for edge_id in edge_ids:
            rebuild = self.rebuilds[edge_id]
            rebuild["time_left"] = rebuild["time_left"] - seconds
            if rebuild["time_left"] <= EPSILON:
                self._finish_rebuild(edge_id)

        self._start_queued_rebuilds()

    def _start_queued_rebuilds(self):
        """Fab. Starts, in the order of the queue, the rebuilds that have N free soldiers at the
        base (D34). It takes the first N by id; they become "rebuilding" without leaving the base. The time
        is rebuild_base_time / N and it starts now, not when the bridge was destroyed (F54)."""
        n = self.rebuild_soldiers
        while len(self.rebuild_queue) > 0:
            free = self._free_base_soldiers()
            if len(free) < n:
                return  # the first one of the queue keeps waiting (F53)

            edge_id = self.rebuild_queue.pop(0)
            chosen = free[:n]
            for soldier_id in chosen:
                self.soldiers[soldier_id].status = "rebuilding"
            self.rebuilds[edge_id] = {
                "soldiers": chosen,
                "time_left": self.parameters["rebuild_base_time"] / n, # more soldiers = faster
            }

    def _finish_rebuild(self, edge_id):
        """Fab. Ends a rebuild: the bridge gets its max resistance back and is enabled again,
        the soldiers are free at the base and the stopped trips try again (F56)."""
        edge = self.elevated_graph.get_edge(edge_id)
        edge.current_resistance = edge.max_resistance
        self.elevated_graph.enable_edge(edge_id)

        for soldier_id in self.rebuilds[edge_id]["soldiers"]:
            self.soldiers[soldier_id].status = "base"
        del self.rebuilds[edge_id]

        self._retry_stopped_trips()
