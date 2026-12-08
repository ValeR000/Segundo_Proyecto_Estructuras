# REACTIVE NAVIGATION of the convoy: in every intersection it chooses the next corridor of GM

# WHY "REACTIVE":
# The danger changes during the game (soldiers arrive at the towers or leave them). So the convoy does not
# follow a fixed route: every time it gets to an intersection it decides again with the danger of that moment.

# HOW IT DECIDES:
# A Dijkstra is run FROM THE EXIT: since GM is undirected, the cost exit -> v is the same as v -> exit.
# So, with only one Dijkstra, we know how much is left from every neighbor to the exit.
# For each neighbor of the current vertex: cost = weight(corridor to the neighbor) + distance(neighbor to the exit).
# The smallest cost wins. It does not go back to the previous vertex unless that is the only option.

from backend.algorithms.dijkstra import dijkstra
from backend.algorithms.path import path
from backend.errors import NotFoundError


def choose_next_edge(gm, current_id, previous_id, weight):
    """Returns the id of the corridor the convoy takes when it is stopped at current_id.
    Cost of each neighbor = weight(corridor) + distance from the neighbor to the exit; the smallest wins and,
    if they tie, the smaller corridor id wins. It does not go back to previous_id (None at the entrance)
    unless it is the only option with a path to the exit. If no neighbor reaches the exit: NotFoundError(current_id).
    It is the agreement with Fab (D72): do not change its name or parameters."""
    label = dijkstra(gm, gm.exit_id, weight) # distances from every vertex to the exit (the label keeps the cost in [2])

    best = None  # (cost, corridor_id) of the best option that does not go back
    back = None  # (cost, corridor_id) of the best option that goes back to the previous vertex

    for neighbor_id, edge in gm.neighbors(current_id): # checks every corridor that leaves the current vertex
        if neighbor_id not in label:  # from that neighbor there is no path to the exit: skip it
            continue

        option = (weight(edge) + label[neighbor_id][2], edge.id)  # comparing tuples breaks the ties by id

        if neighbor_id == previous_id: # going back: it is kept apart, only used if there is nothing else
            if back is None or option < back:
                back = option
        elif best is None or option < best: # going forward: keep it if it is the cheapest so far
            best = option

    if best is None: # there is no way forward (for example a dead end): it goes back
        best = back
    if best is None: # not even going back reaches the exit
        raise NotFoundError(current_id)
    return best[1] # only the id of the corridor


def planned_route(gm, current_id, edge_id, weight):
    """Returns the planned route (vertices, edges, cost): current_id, the corridor edge_id and the cheapest path
    from its other end to the exit. The cost adds weight of all its corridors.
    Front: this is what get_current_convoy_route() shows, the route the convoy plans to follow now."""
    label = dijkstra(gm, gm.exit_id, weight) # Dijkstra from the exit, like in choose_next_edge
    first_edge = gm.get_edge(edge_id) # the chosen corridor
    neighbor_id = first_edge.other_end(current_id) # where that corridor leads

    # path gives the path exit -> neighbor; it is turned around so it is neighbor -> exit
    rest_vertices, rest_edges, rest_cost = path(gm, label, neighbor_id, weight)
    rest_vertices.reverse()
    rest_edges.reverse()

    vertices = [current_id] # the route starts where the convoy is
    for vertex_id in rest_vertices:
        vertices.append(vertex_id)

    edges = [first_edge] # first the chosen corridor, then the rest of the way
    for edge in rest_edges:
        edges.append(edge)

    return vertices, edges, weight(first_edge) + rest_cost

# EXAMPLE (with alpha = 1): up IN -> U -> OUT, corridors of 10 s each, but a tower watches U, so each one weighs 43.3.
# Down IN -> D -> OUT, corridors of 11 s each, nobody watches them.
# Dijkstra from OUT: U = 43.3, D = 11, IN = 22.
# At IN: by up1 = 43.3 + 43.3 = 86.7; by down1 = 11 + 11 = 22 -> it takes down1.
# At D (it came from IN): to OUT by down2 = 11 + 0 = 11; going back to IN is left out because there is another option.
