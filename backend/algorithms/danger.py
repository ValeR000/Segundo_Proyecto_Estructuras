# DANGER of the corridors of GM for the convoy: P(e)
# The weight of the convoy w(e) = t(e) + alpha * P(e) is built by Simulation.convoy_weight with these functions.

# WHAT IT IS FOR:
# The convoy does not only look for the fastest way: it also avoids the corridors where our towers shoot.
# P(e) says "how much damage the convoy would take if it crosses this corridor".

# THE FORMULAS (section 8 of the statement):
# D(q) = damage rate in a point q: the sum of damage * frequency of every soldier PRESENT in a tower
#        that reaches q (its 2D distance to q is <= its effective range).
#        damage * frequency = damage per second of that soldier.
# P(e) = (D(start) + D(middle) + D(end)) / 3 * t(e)
#        = average damage per second in 3 points of the corridor, times the seconds the convoy is inside it.
#        So P(e) is about the total damage the convoy takes while it crosses the corridor.

import math

from backend.model.stats import effective_range


def point_danger(x, y, towers, soldiers, elevated_graph, beta):
    """Returns the damage rate D(q) in the point (x, y): the sum of damage * frequency of every soldier
    PRESENT in a tower (tower.soldiers) that reaches that point. The reserved soldiers do not count:
    they are still on the way and do not shoot yet.
    towers is the dict vertex_id -> Tower and soldiers the dict id -> Soldier of Simulation."""
    total = 0
    for tower in towers.values(): # checks every tower
        vertex = elevated_graph.get_vertex(tower.vertex_id) # the vertex of GE where the tower is (it has x, y and height)
        dx = x - vertex.x
        dy = y - vertex.y
        distance = math.sqrt(dx * dx + dy * dy)  # straight-line distance from the tower to the point, in 2D (D42)

        for soldier_id in tower.soldiers: # only the present soldiers
            soldier = soldiers[soldier_id]
            reach = effective_range(soldier.base_range, beta, vertex.height) # how far this soldier shoots from this tower
            if distance <= reach: # the point is inside its range: it adds its damage per second
                # the artillery hurts every machine, but here it counts only once per soldier
                total = total + soldier.damage * soldier.frequency
    return total


def edge_danger(edge, maze_graph, towers, soldiers, elevated_graph, beta):
    """Returns P(e) = (D(start) + D(middle) + D(end)) / 3 * t(e), with the start in vertex a and the end in b.
    0 means no tower shoots at this corridor."""
    start = maze_graph.get_vertex(edge.a) # the two ends of the corridor
    end = maze_graph.get_vertex(edge.b)
    middle_x = (start.x + end.x) / 2 # the middle point is the average of the two ends
    middle_y = (start.y + end.y) / 2

    danger_start = point_danger(start.x, start.y, towers, soldiers, elevated_graph, beta)
    danger_middle = point_danger(middle_x, middle_y, towers, soldiers, elevated_graph, beta)
    danger_end = point_danger(end.x, end.y, towers, soldiers, elevated_graph, beta)

    return (danger_start + danger_middle + danger_end) / 3 * edge.travel_time() # average of the 3 points, times the time inside

# EXAMPLE: corridor from (0, 0) to (10, 0), length 10 and speed 1, so t = 10.
# An infantry soldier (damage 10, frequency 1, range 5) in a tower at (5, 4):
# to the middle (5, 0) there is 4 -> it reaches it: D = 10. To each end there is about 6.4 -> it does not reach.
# P = (0 + 10 + 0) / 3 * 10 = 33.3. With alpha = 1 the weight is 10 + 33.3 = 43.3.
