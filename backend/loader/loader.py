# Convierte el dict del escenario (ya leído por el front) en grafos y entidades (J6, J7)
# Las reglas de vértices y aristas las validan ElevatedGraph y MazeGraph; aquí solo lo propio del JSON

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

BLOCKS = ("elevated_graph", "maze_graph", "convoy", "soldiers", "helicopters", "parameters")
GRAPH_KEYS = ("vertices", "edges")
EG_VERTEX_KEYS = ("id", "x", "y", "vertex_type", "watch_radius", "height")
EG_EDGE_KEYS = ("id", "a", "b", "walk_time", "moto_time", "is_bridge", "max_resistance")
MG_VERTEX_KEYS = ("id", "x", "y", "vertex_type")
MG_EDGE_KEYS = ("id", "a", "b", "length", "speed")
HELICOPTER_KEYS = ("count", "speed", "cost", "max_uses")
PARAMETER_KEYS = ("max_towers", "d0", "alpha", "beta", "initial_budget", "rebuild_base_time")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_keys(block, block_name, keys):
    # El dato del error es el nombre del bloque si no es un objeto, o la clave que falta
    if not isinstance(block, dict):
        raise InvalidDataError(block_name)

    for key in keys:
        if key not in block:
            raise InvalidDataError(key)


def _check_ids(item, keys):
    # Los ids deben ser texto: el desempate es lexicográfico y comparar int con str falla
    for key in keys:
        if not isinstance(item[key], str):
            raise InvalidDataError(item[key])


def _check_list(block, key):
    if not isinstance(block[key], list):
        raise InvalidDataError(key)


def _check_parameters(parameters):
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
    for key in keys:
        if not _is_int(counts[key]) or counts[key] < 0:
            raise InvalidDataError(key)


def _check_helicopters(helicopters):
    # Se valida aquí aunque Helicopter también lo haga: con count 0 no se crea ninguno
    if not _is_int(helicopters["count"]) or helicopters["count"] < 0:
        raise InvalidDataError("count")

    if not _is_number(helicopters["speed"]) or helicopters["speed"] <= 0:
        raise InvalidDataError("speed")

    if not _is_number(helicopters["cost"]) or helicopters["cost"] < 0:
        raise InvalidDataError("cost")

    if not _is_int(helicopters["max_uses"]) or helicopters["max_uses"] < 1:
        raise InvalidDataError("max_uses")


def build_elevated_vertex(item):
    _check_keys(item, "vertices", EG_VERTEX_KEYS)
    _check_ids(item, ("id",))
    return Vertex(item["id"], item["x"], item["y"], item["vertex_type"],
                  item["watch_radius"], item["height"])


def build_elevated_edge(item):
    _check_keys(item, "edges", EG_EDGE_KEYS)
    _check_ids(item, ("id", "a", "b"))
    return Edge(item["id"], item["a"], item["b"], walk_time=item["walk_time"],
                moto_time=item["moto_time"], is_bridge=item["is_bridge"],
                max_resistance=item["max_resistance"])


def build_maze_vertex(item):
    _check_keys(item, "vertices", MG_VERTEX_KEYS)
    _check_ids(item, ("id",))
    return Vertex(item["id"], item["x"], item["y"], item["vertex_type"])


def build_maze_edge(item):
    _check_keys(item, "edges", MG_EDGE_KEYS)
    _check_ids(item, ("id", "a", "b"))
    return Edge(item["id"], item["a"], item["b"], length=item["length"], speed=item["speed"])


def _build_elevated_graph(block):
    _check_keys(block, "elevated_graph", GRAPH_KEYS)
    _check_list(block, "vertices")
    _check_list(block, "edges")

    graph = ElevatedGraph()

    for item in block["vertices"]:
        graph.add_vertex(build_elevated_vertex(item))

    for item in block["edges"]:
        graph.add_edge(build_elevated_edge(item))

    graph.get_base()  # NotFoundError("base") si no hay base
    return graph


def _build_maze_graph(block):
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
    """Recibe el dict del JSON y devuelve un dict con todo construido.
    Si algo falla lanza el error y no devuelve nada: quien llama no cambia su estado (J6)."""

    _check_keys(data, "scenario", BLOCKS)
    _check_keys(data["convoy"], "convoy", MACHINE_STATS)
    _check_keys(data["soldiers"], "soldiers", SOLDIER_STATS)
    _check_keys(data["helicopters"], "helicopters", HELICOPTER_KEYS)
    _check_keys(data["parameters"], "parameters", PARAMETER_KEYS)

    parameters = data["parameters"]
    _check_parameters(parameters)

    _check_counts(data["convoy"], MACHINE_STATS)
    _check_counts(data["soldiers"], SOLDIER_STATS)

    total_machines = 0
    for machine_type in MACHINE_STATS:
        total_machines = total_machines + data["convoy"][machine_type]

    if total_machines == 0:
        raise InvalidDataError("convoy")

    helicopter_data = data["helicopters"]
    _check_helicopters(helicopter_data)

    elevated_graph = _build_elevated_graph(data["elevated_graph"])
    maze_graph = _build_maze_graph(data["maze_graph"])
    base_id = elevated_graph.base_id

    machines = []
    for machine_type in MACHINE_STATS:
        for number in range(1, data["convoy"][machine_type] + 1):
            machines.append(Machine(machine_type + "_" + str(number), machine_type))

    convoy = Convoy(machines, maze_graph.entrance_id)

    soldiers = {}
    for soldier_type in SOLDIER_STATS:
        for number in range(1, data["soldiers"][soldier_type] + 1):
            soldier_id = soldier_type + "_" + str(number)
            soldiers[soldier_id] = Soldier(soldier_id, soldier_type, base_id)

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
        "parameters": dict(parameters),
    }
