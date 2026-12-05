# Selección de torres: en cada vuelta elige el candidato con mayor S(p) = C(p) / (1 + D_T(B,p) / d0)

import math

from backend.algorithms.path import path
from backend.algorithms.prim import mst_weight


def watched_edges(vertex, maze_graph):
    """Ids de los corredores de GM cuyo punto medio está a distancia horizontal <= watch_radius del vértice."""
    result = []

    for edge in maze_graph.edges.values():
        a = maze_graph.get_vertex(edge.a)
        b = maze_graph.get_vertex(edge.b)
        middle_x = (a.x + b.x) / 2
        middle_y = (a.y + b.y) / 2
        distance = math.hypot(vertex.x - middle_x, vertex.y - middle_y)

        if distance <= vertex.watch_radius:
            result.append(edge.id)

    return result


def select_towers(elevated_graph, maze_graph, prim_label, max_towers, d0):
    """Devuelve {"towers": ids en orden de elección, "covered_edges": ids de corredores cubiertos,
    "total_coverage": suma de length de esos corredores}."""

    # Solo cuentan los candidatos de la componente de la base (los que quedaron en la etiqueta de Prim)
    candidates = []
    for vertex in elevated_graph.get_candidates():
        if vertex.id in prim_label:
            candidates.append(vertex)

    watched = {}   # id candidato -> ids de corredores que vigila
    distance = {}  # id candidato -> D_T(B,p)
    for vertex in candidates:
        watched[vertex.id] = watched_edges(vertex, maze_graph)
        distance[vertex.id] = path(elevated_graph, prim_label, vertex.id, mst_weight)[2]

    towers = []
    covered_edges = []
    total_coverage = 0

    while len(towers) < max_towers:
        best_id = None
        best_score = 0
        best_distance = 0

        for vertex in candidates:
            if vertex.id in towers:
                continue

            coverage = 0  # C(p): solo los corredores que aún no están cubiertos
            for edge_id in watched[vertex.id]:
                if edge_id not in covered_edges:
                    coverage = coverage + maze_graph.get_edge(edge_id).length

            if coverage <= 0:
                continue

            score = coverage / (1 + distance[vertex.id] / d0)

            # Empates: menor D_T y luego id menor
            better = False
            if best_id is None or score > best_score:
                better = True
            elif score == best_score:
                if distance[vertex.id] < best_distance:
                    better = True
                elif distance[vertex.id] == best_distance and vertex.id < best_id:
                    better = True

            if better:
                best_id = vertex.id
                best_score = score
                best_distance = distance[vertex.id]

        if best_id is None:  # ningún candidato aporta cobertura nueva
            break

        towers.append(best_id)
        for edge_id in watched[best_id]:
            if edge_id not in covered_edges:
                covered_edges.append(edge_id)
                total_coverage = total_coverage + maze_graph.get_edge(edge_id).length

    return {"towers": towers, "covered_edges": covered_edges, "total_coverage": total_coverage}
