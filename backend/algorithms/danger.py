# Peligro de los corredores de GM para el convoy: P(e)
# El peso w(e) = t(e) + α·P(e) lo arma Simulation.convoy_weight con estas funciones.

import math

from backend.model.stats import effective_range


def point_danger(x, y, towers, soldiers, elevated_graph, beta):
    """Tasa de daño D(q) en el punto (x, y): suma damage · frequency de cada soldado PRESENTE en una
    torre (tower.soldiers) que alcanza ese punto. Los reservados no cuentan: todavía no disparan.
    towers es el dict vertex_id -> Tower y soldiers el dict id -> Soldier de Simulation."""
    total = 0
    for tower in towers.values():
        vertex = elevated_graph.get_vertex(tower.vertex_id)
        dx = x - vertex.x
        dy = y - vertex.y
        distance = math.sqrt(dx * dx + dy * dy)  # en 2D (D42)

        for soldier_id in tower.soldiers:
            soldier = soldiers[soldier_id]
            reach = effective_range(soldier.base_range, beta, vertex.height)
            if distance <= reach:
                # el artillero daña a todas las máquinas, pero aquí cuenta una sola vez por soldado
                total = total + soldier.damage * soldier.frequency
    return total


def edge_danger(edge, maze_graph, towers, soldiers, elevated_graph, beta):
    """P(e) = (D(inicio) + D(medio) + D(final)) / 3 · t(e), con inicio en el vértice a y final en b."""
    start = maze_graph.get_vertex(edge.a)
    end = maze_graph.get_vertex(edge.b)
    middle_x = (start.x + end.x) / 2
    middle_y = (start.y + end.y) / 2

    danger_start = point_danger(start.x, start.y, towers, soldiers, elevated_graph, beta)
    danger_middle = point_danger(middle_x, middle_y, towers, soldiers, elevated_graph, beta)
    danger_end = point_danger(end.x, end.y, towers, soldiers, elevated_graph, beta)

    return (danger_start + danger_middle + danger_end) / 3 * edge.travel_time()
