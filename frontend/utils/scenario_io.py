import copy
import json
from pathlib import Path

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError, ProjectError
from backend.loader.loader import build_scenario
from backend.simulation.simulation import Simulation

SCENARIOS_DIR = Path(__file__).resolve().parent.parent.parent / "scenarios"

DEFAULT_SCENARIO_SETTINGS = {
    "convoy": {"tank": 1, "truck": 2, "robot": 2},
    "soldiers": {"infantry": 2, "sniper": 1, "artillery": 0},
    "helicopters": {"count": 1, "speed": 120, "cost": 50, "max_uses": 3},
    "parameters": {
        "max_towers": 3,
        "d0": 200,
        "alpha": 1,
        "beta": 0.5,
        "initial_budget": 1000,
        "rebuild_base_time": 5,
    },
}


def get_default_scenario_settings():
    """Return a deep copy of the default scenario configuration blocks."""
    return copy.deepcopy(DEFAULT_SCENARIO_SETTINGS)


def serialize_graphs(elevated_vertices, elevated_edges, maze_vertices, maze_edges):
    """Serialize elevated and maze graph entities into JSON-compatible dicts."""
    ge_vertices = []
    for vertex in elevated_vertices:
        is_candidate = vertex.vertex_type == "tower_candidate"
        ge_vertices.append(
            {
                "id": vertex.id,
                "x": round(float(vertex.x), 2) if isinstance(vertex.x, float) else vertex.x,
                "y": round(float(vertex.y), 2) if isinstance(vertex.y, float) else vertex.y,
                "vertex_type": vertex.vertex_type,
                "watch_radius": vertex.watch_radius if is_candidate else None,
                "height": vertex.height if is_candidate else None,
            }
        )

    ge_edges = []
    for edge in elevated_edges:
        ge_edges.append(
            {
                "id": edge.id,
                "a": edge.a,
                "b": edge.b,
                "walk_time": edge.walk_time,
                "moto_time": edge.moto_time,
                "is_bridge": bool(edge.is_bridge),
                "max_resistance": edge.max_resistance if edge.is_bridge else None,
            }
        )

    gm_vertices = []
    for vertex in maze_vertices:
        gm_vertices.append(
            {
                "id": vertex.id,
                "x": round(float(vertex.x), 2) if isinstance(vertex.x, float) else vertex.x,
                "y": round(float(vertex.y), 2) if isinstance(vertex.y, float) else vertex.y,
                "vertex_type": vertex.vertex_type,
            }
        )

    gm_edges = []
    for edge in maze_edges:
        gm_edges.append(
            {
                "id": edge.id,
                "a": edge.a,
                "b": edge.b,
                "length": edge.length,
                "speed": edge.speed,
            }
        )

    return {
        "elevated_graph": {"vertices": ge_vertices, "edges": ge_edges},
        "maze_graph": {"vertices": gm_vertices, "edges": gm_edges},
    }


def graphs_to_scenario_dict(elevated_graph, maze_graph, settings=None):
    """Build a complete scenario dictionary from in-memory graphs and settings."""
    merged = get_default_scenario_settings()
    if settings:
        for block in ("convoy", "soldiers", "helicopters", "parameters"):
            if block in settings:
                merged[block].update(settings[block])

    graph_blocks = serialize_graphs(
        elevated_graph.vertices.values(),
        elevated_graph.edges.values(),
        maze_graph.vertices.values(),
        maze_graph.edges.values(),
    )
    return {
        "elevated_graph": graph_blocks["elevated_graph"],
        "maze_graph": graph_blocks["maze_graph"],
        "convoy": merged["convoy"],
        "soldiers": merged["soldiers"],
        "helicopters": merged["helicopters"],
        "parameters": merged["parameters"],
    }


def simulation_to_scenario_dict(simulation):
    """Build a scenario dictionary from a loaded Simulation using only public getters."""
    convoy = simulation.get_convoy()
    convoy_counts = {"tank": 0, "truck": 0, "robot": 0}
    if convoy is not None:
        for machine in convoy.machines:
            if machine.machine_type in convoy_counts:
                convoy_counts[machine.machine_type] += 1

    soldier_counts = {"infantry": 0, "sniper": 0, "artillery": 0}
    for soldier in simulation.get_soldiers():
        if soldier.soldier_type in soldier_counts:
            soldier_counts[soldier.soldier_type] += 1

    helicopters = simulation.get_helicopters()
    if helicopters:
        first_heli = helicopters[0]
        heli_block = {
            "count": len(helicopters),
            "speed": first_heli.speed,
            "cost": first_heli.cost,
            "max_uses": first_heli.max_uses,
        }
    else:
        heli_block = copy.deepcopy(DEFAULT_SCENARIO_SETTINGS["helicopters"])
        heli_block["count"] = 0

    parameters = (
        dict(simulation.parameters)
        if simulation.parameters is not None
        else copy.deepcopy(DEFAULT_SCENARIO_SETTINGS["parameters"])
    )
    graph_blocks = serialize_graphs(
        simulation.get_elevated_vertices(),
        simulation.get_elevated_edges(),
        simulation.get_maze_vertices(),
        simulation.get_maze_edges(),
    )
    return {
        "elevated_graph": graph_blocks["elevated_graph"],
        "maze_graph": graph_blocks["maze_graph"],
        "convoy": convoy_counts,
        "soldiers": soldier_counts,
        "helicopters": heli_block,
        "parameters": parameters,
    }


def scenario_dict_to_graphs(data):
    """Validate and convert a scenario dict back into ElevatedGraph, MazeGraph, and settings."""
    built = build_scenario(data)
    settings = {
        "convoy": dict(data["convoy"]),
        "soldiers": dict(data["soldiers"]),
        "helicopters": dict(data["helicopters"]),
        "parameters": dict(data["parameters"]),
    }
    return built["elevated_graph"], built["maze_graph"], settings


def save_scenario_json(path, data):
    """Validate a scenario dict via Simulation.load_scenario and write it as JSON."""
    validator = Simulation()
    validator.load_scenario(data)

    target = Path(path)
    if target.suffix.lower() != ".json":
        target = target.with_suffix(".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    return target


def load_scenario_json(path):
    """Read and parse a JSON scenario file."""
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise InvalidDataError("scenario")
    return data


def list_scenario_files(directory=None):
    """Return sorted list of .json files in the scenarios directory."""
    folder = Path(directory) if directory is not None else SCENARIOS_DIR
    if not folder.exists():
        return []
    return sorted(
        (path for path in folder.iterdir() if path.is_file() and path.suffix.lower() == ".json"),
        key=lambda p: p.name.lower(),
    )


def format_project_error(error, context=None):
    """Format a ProjectError preserving both error type and failing data"""
    error_type = type(error).__name__
    datum = error.args[0] if error.args else None
    header = f"[{error_type}: {datum}]" if datum is not None else f"[{error_type}]"

    if context == "start":
        if isinstance(error, InvalidOperationError):
            if datum == "scenario":
                return f"{header} Primero carga un escenario."
            if datum == "started":
                return f"{header} La simulacion ya esta en marcha."
            if datum == "rebuild_soldiers":
                return f"{header} Elige cuantos soldados reconstruyen un puente antes de iniciar."
            if datum in ("entrance", "exit"):
                return f"{header} El laberinto no tiene {datum}: agregala antes de iniciar."
            if datum == "towers":
                return f"{header} No hay ninguna torre: ningun candidato alcanzable vigila el laberinto."
        if isinstance(error, NotFoundError):
            return f"{header} No hay camino de la entrada a la salida {datum}."

    if context == "load":
        if isinstance(error, InvalidOperationError) and datum == "scenario":
            return f"{header} No se puede cargar otro escenario con la simulacion iniciada."
        if isinstance(error, InvalidDataError) and datum == "convoy":
            return f"{header} El convoy debe tener al menos una maquina."
        if isinstance(error, NotFoundError):
            if datum in ("base", "entrance", "exit"):
                return f"{header} El escenario no tiene {datum}."
            return f"{header} No hay camino de la entrada a la salida {datum}, o falta un vertice."

    if context == "buy":
        if isinstance(error, InvalidOperationError):
            if datum == "scenario":
                return f"{header} Primero carga un escenario."
            if datum == "result":
                return f"{header} La partida ya termino."
            return f"{header} No alcanza el presupuesto para comprar {datum}."
        if isinstance(error, InvalidDataError):
            return f"{header} Tipo de soldado invalido: {datum}."

    if context == "ground":
        if isinstance(error, InvalidOperationError):
            if datum == "scenario":
                return f"{header} Primero carga un escenario."
            if datum == "result":
                return f"{header} La partida ya termino."
            return f"{header} Orden terrestre invalida para {datum} (estado, origen o cupo)."
        if isinstance(error, InvalidDataError):
            return f"{header} A pie va 1 soldado; en moto, 1 o 2 distintos ({datum})."
        if isinstance(error, NotFoundError):
            return f"{header} No existe o no hay camino por ese medio hasta {datum}."

    if context == "helicopter":
        if isinstance(error, InvalidOperationError):
            if datum == "scenario":
                return f"{header} Primero carga un escenario."
            if datum == "result":
                return f"{header} La partida ya termino."
            if datum == "budget":
                return f"{header} No alcanza el presupuesto para el vuelo."
            return f"{header} Vuelo invalido en {datum} (disponibilidad, usos o punto)."
        if isinstance(error, InvalidDataError):
            return f"{header} Elige de 1 a 4 soldados distintos ({datum})."
        if isinstance(error, NotFoundError):
            return f"{header} No existe {datum}."

    if context == "edit":
        if isinstance(error, InvalidOperationError) and datum == "started":
            return f"{header} El grafo solo se puede editar antes de iniciar la simulacion."
        if isinstance(error, NotFoundError):
            return f"{header} No existe el elemento {datum}."

    if isinstance(error, InvalidOperationError):
        return f"{header} Operacion no permitida para {datum}."
    if isinstance(error, InvalidDataError):
        return f"{header} Dato invalido o faltante: {datum}."
    if isinstance(error, NotFoundError):
        return f"{header} No se encontro: {datum}."
    if isinstance(error, ProjectError):
        return f"{header} Error del proyecto."
    return str(error)
