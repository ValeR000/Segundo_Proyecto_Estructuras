# LOADER: turns the scenario dict (already read from the JSON file by the front) into graphs and entities (J6, J7)
# The rules of the vertices and edges are checked by ElevatedGraph and MazeGraph; here we only check what is
# special about the JSON (that the keys exist, the counts, the parameters...).
# If anything is wrong, it raises the error and nothing is returned, so the current scenario does not change.

import math

from backend.errors import InvalidDataError
from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.vertex import Vertex
from backend.graphs.edge import Edge
from backend.model.stats import SOLDIER_STATS, MACHINE_STATS
from backend.model.soldier import Soldier
from backend.model.machine import Machine
from backend.model.convoy import Convoy
from backend.model.transport import Helicopter

# Keys that each part of the JSON must have (all of them are required; what does not apply goes in null)
BLOCKS = ("elevated_graph", "maze_graph", "convoy", "soldiers", "helicopters", "parameters")
GRAPH_KEYS = ("vertices", "edges")
EG_VERTEX_KEYS = ("id", "x", "y", "vertex_type", "watch_radius", "height")
EG_EDGE_KEYS = ("id", "a", "b", "walk_time", "moto_time", "is_bridge", "max_resistance")
MG_VERTEX_KEYS = ("id", "x", "y", "vertex_type")
MG_EDGE_KEYS = ("id", "a", "b", "length", "speed")
HELICOPTER_KEYS = ("count", "speed", "cost", "max_uses")
PARAMETER_KEYS = ("max_towers", "d0", "alpha", "beta", "initial_budget", "rebuild_base_time")


def _is_number(value):
    """Checks that the value is a real, finite number (not text, None, True/False, infinity or NaN)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_int(value):
    """Checks that the value is an integer (True/False do not count as integers)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_keys(block, block_name, keys):
    """Checks that the block is a dict and that it has all the keys.
    The value of the error is the name of the block if it is not a dict, or the key that is missing."""
    if not isinstance(block, dict):
        raise InvalidDataError(block_name)

    for key in keys:
        if key not in block:
            raise InvalidDataError(key)


def _check_ids(item, keys):
    """Checks that the ids (and the ends a and b) are text.
    The ties are broken in alphabetical order, and comparing an int with a str fails."""
    for key in keys:
        if not isinstance(item[key], str):
            raise InvalidDataError(item[key])


def _check_list(block, key):
    """Checks that block[key] is a list (for example the list of vertices)."""
    if not isinstance(block[key], list):
        raise InvalidDataError(key)


def _check_parameters(parameters):
    """Checks the parameters block: max_towers integer >= 1, d0 > 0, alpha, beta and initial_budget >= 0,
    and rebuild_base_time > 0. The error carries the name of the bad parameter.
    Front: the front also uses this function (D116): do not change its name or parameters."""
    if not _is_int(parameters["max_towers"]) or parameters["max_towers"] < 1:
        raise InvalidDataError("max_towers")

    if not _is_number(parameters["d0"]) or parameters["d0"] <= 0:
        raise InvalidDataError("d0")

    for key in ("alpha", "beta", "initial_budget"):
        if not _is_number(parameters[key]) or parameters[key] < 0:
            raise InvalidDataError(key)

    if not _is_number(parameters["rebuild_base_time"]) or parameters["rebuild_base_time"] <= 0:
        raise InvalidDataError("rebuild_base_time")


def _check_counts(counts, keys):
    """Checks that every count (how many tanks, how many snipers...) is an integer >= 0.
    Front: the front also uses this function (D116): do not change its name or parameters."""
    for key in keys:
        if not _is_int(counts[key]) or counts[key] < 0:
            raise InvalidDataError(key)


def _check_helicopters(helicopters):
    """Checks the helicopters block: count integer >= 0, speed > 0, cost >= 0, max_uses integer >= 1.
    Front: the front also uses this function (D116): do not change its name or parameters."""
    # It is checked here even if Helicopter checks it too: with count 0 no helicopter is created, so nobody would check it
    if not _is_int(helicopters["count"]) or helicopters["count"] < 0:
        raise InvalidDataError("count")

    if not _is_number(helicopters["speed"]) or helicopters["speed"] <= 0:
        raise InvalidDataError("speed")

    if not _is_number(helicopters["cost"]) or helicopters["cost"] < 0:
        raise InvalidDataError("cost")

    if not _is_int(helicopters["max_uses"]) or helicopters["max_uses"] < 1:
        raise InvalidDataError("max_uses")


# The next four functions build one vertex or one edge from its dict.
# They are used when the JSON is loaded and also by the graph editor (Simulation.add_...).

def build_elevated_vertex(item):
    """Builds a Vertex of GE from a dict with all the GE vertex keys (it does not add it to the graph)."""
    _check_keys(item, "vertices", EG_VERTEX_KEYS)
    _check_ids(item, ("id",))
    return Vertex(item["id"], item["x"], item["y"], item["vertex_type"],
                  item["watch_radius"], item["height"])


def build_elevated_edge(item):
    """Builds an Edge of GE (a path or a bridge) from a dict with all the GE edge keys."""
    _check_keys(item, "edges", EG_EDGE_KEYS)
    _check_ids(item, ("id", "a", "b"))
    return Edge(item["id"], item["a"], item["b"], walk_time=item["walk_time"],
                moto_time=item["moto_time"], is_bridge=item["is_bridge"],
                max_resistance=item["max_resistance"])


def build_maze_vertex(item):
    """Builds a Vertex of GM (an intersection, the entrance or the exit) from a dict."""
    _check_keys(item, "vertices", MG_VERTEX_KEYS)
    _check_ids(item, ("id",))
    return Vertex(item["id"], item["x"], item["y"], item["vertex_type"])


def build_maze_edge(item):
    """Builds an Edge of GM (a corridor with length and speed) from a dict."""
    _check_keys(item, "edges", MG_EDGE_KEYS)
    _check_ids(item, ("id", "a", "b"))
    return Edge(item["id"], item["a"], item["b"], length=item["length"], speed=item["speed"])


def _build_elevated_graph(block):
    """Builds the whole GE from its block: first all the vertices, then all the edges.
    At the end it asks for the base, so a GE without base fails."""
    _check_keys(block, "elevated_graph", GRAPH_KEYS)
    _check_list(block, "vertices")
    _check_list(block, "edges")

    graph = ElevatedGraph()

    for item in block["vertices"]:
        graph.add_vertex(build_elevated_vertex(item))

    for item in block["edges"]: # the edges go after the vertices, because their ends must exist
        graph.add_edge(build_elevated_edge(item))

    graph.get_base()  # NotFoundError("base") if there is no base
    return graph


def _build_maze_graph(block):
    """Builds the whole GM from its block. At the end it asks for the entrance and the exit,
    so a GM without one of them fails."""
    _check_keys(block, "maze_graph", GRAPH_KEYS)
    _check_list(block, "vertices")
    _check_list(block, "edges")

    graph = MazeGraph()

    for item in block["vertices"]:
        graph.add_vertex(build_maze_vertex(item))

    for item in block["edges"]:
        graph.add_edge(build_maze_edge(item))

    graph.get_entrance()  # NotFoundError("entrance")
    graph.get_exit()      # NotFoundError("exit")
    return graph


def build_scenario(data):
    """Receives the dict of the JSON and returns a dict with everything built:
    the two graphs, the convoy, the soldiers, the helicopters and a copy of the parameters.
    If something fails, it raises the error and returns nothing: whoever calls it does not change its state (J6)."""

    # 1. All the blocks and keys exist
    _check_keys(data, "scenario", BLOCKS)
    _check_keys(data["convoy"], "convoy", MACHINE_STATS)
    _check_keys(data["soldiers"], "soldiers", SOLDIER_STATS)
    _check_keys(data["helicopters"], "helicopters", HELICOPTER_KEYS)
    _check_keys(data["parameters"], "parameters", PARAMETER_KEYS)

    # 2. The values are valid
    parameters = data["parameters"]
    _check_parameters(parameters)

    _check_counts(data["convoy"], MACHINE_STATS)
    _check_counts(data["soldiers"], SOLDIER_STATS)

    total_machines = 0 # a convoy with no machines makes no sense
    for machine_type in MACHINE_STATS:
        total_machines = total_machines + data["convoy"][machine_type]

    if total_machines == 0:
        raise InvalidDataError("convoy")

    helicopter_data = data["helicopters"]
    _check_helicopters(helicopter_data)

    # 3. The graphs
    elevated_graph = _build_elevated_graph(data["elevated_graph"])
    maze_graph = _build_maze_graph(data["maze_graph"])
    base_id = elevated_graph.base_id

    # 4. The convoy: the ids are made from the type and a number (tank_1, tank_2, truck_1...)
    machines = []
    for machine_type in MACHINE_STATS:
        for number in range(1, data["convoy"][machine_type] + 1):
            machines.append(Machine(machine_type + "_" + str(number), machine_type))

    convoy = Convoy(machines, maze_graph.entrance_id) # the convoy starts at the entrance

    # 5. The first soldiers: free, all of them in the base (infantry_1, sniper_1...)
    soldiers = {}
    for soldier_type in SOLDIER_STATS:
        for number in range(1, data["soldiers"][soldier_type] + 1):
            soldier_id = soldier_type + "_" + str(number)
            soldiers[soldier_id] = Soldier(soldier_id, soldier_type, base_id)

    # 6. The helicopters, all with the same settings (helicopter_1, helicopter_2...).
    # They are created at the base; then Simulation moves them to the helipad closest to the base
    helicopters = {}
    for number in range(1, helicopter_data["count"] + 1):
        helicopter_id = "helicopter_" + str(number)
        helicopters[helicopter_id] = Helicopter(helicopter_id, helicopter_data["cost"],
                                                helicopter_data["speed"],
                                                helicopter_data["max_uses"], base_id)

    return {
        "elevated_graph": elevated_graph,
        "maze_graph": maze_graph,
        "convoy": convoy,
        "soldiers": soldiers,
        "helicopters": helicopters,
        "parameters": dict(parameters), # a copy, so a later change in the JSON dict does not change the game
    }
