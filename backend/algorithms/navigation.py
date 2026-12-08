# Navegación reactiva del convoy: en cada intersección elige el siguiente corredor de GM

# Se corre un Dijkstra DESDE LA SALIDA: como GM es no dirigido, el costo salida -> v es el mismo que v -> salida.
# Así, con un solo Dijkstra se sabe cuánto le falta a cada vecino para llegar a la salida.

from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.errors import NotFoundError


def choose_next_edge(gm, current_id, previous_id, weight):
    """Devuelve el id del corredor que toma el convoy parado en current_id.
    Costo de cada vecino = weight(corredor) + distancia del vecino a la salida; gana el menor y, si empatan,
    el id de corredor menor. No retrocede a previous_id (None en la entrada) salvo que sea la única opción
    con camino a la salida. Si ningún vecino llega a la salida: NotFoundError(current_id)."""
    label = dijkstra(gm, gm.exit_id, weight)

    best = None  # (costo, id_corredor) de la mejor opción sin retroceder
    back = None  # (costo, id_corredor) de la mejor opción que vuelve al vértice anterior

    for neighbor_id, edge in gm.neighbors(current_id):
        if neighbor_id not in label:  # desde ese vecino no hay camino a la salida
            continue

        option = (weight(edge) + label[neighbor_id][2], edge.id)  # comparar tuplas desempata por id

        if neighbor_id == previous_id:
            if back is None or option < back:
                back = option
        elif best is None or option < best:
            best = option

    if best is None:
        best = back
    if best is None:
        raise NotFoundError(current_id)
    return best[1]


def planned_route(gm, current_id, edge_id, weight):
    """Ruta planeada (vertices, edges, cost): current_id, el corredor edge_id y el camino más barato desde el
    otro extremo hasta la salida. El costo suma weight de todos sus corredores."""
    label = dijkstra(gm, gm.exit_id, weight)
    first_edge = gm.get_edge(edge_id)
    neighbor_id = first_edge.other_end(current_id)

    # path da el camino salida -> vecino; se voltea para que quede vecino -> salida
    rest_vertices, rest_edges, rest_cost = path(gm, label, neighbor_id, weight)
    rest_vertices.reverse()
    rest_edges.reverse()

    vertices = [current_id]
    for vertex_id in rest_vertices:
        vertices.append(vertex_id)

    edges = [first_edge]
    for edge in rest_edges:
        edges.append(edge)

    return vertices, edges, weight(first_edge) + rest_cost
