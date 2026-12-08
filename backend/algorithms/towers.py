# TOWER SELECTION: in each round it chooses the candidate with the biggest S(p) = C(p) / (1 + D_T(B,p) / d0)

# WHAT THIS FILE DOES:
# It decides on which candidates of GE the towers go, before the simulation starts.
# A tower in p "watches" a corridor of GM if the middle point of the corridor is inside its watch radius (watch_radius).
# The idea is to put few towers that watch most of the maze and that are not too far from the base.

# THE FORMULAS (section 6 of the statement):
# C(p) = coverage: sum of the length of the corridors that p watches and that NOBODY covers yet.
# D_T(B,p) = how long it takes to walk from the base B to p through the Prim tree (path gives it).
# S(p) = C(p) / (1 + D_T(B,p) / d0) = score: a lot of coverage makes the score go up, being far from the base makes it go down.
#        d0 says how much the distance punishes: with a big d0 the distance almost does not matter.

# HOW IT CHOOSES (greedy algorithm):
# In each round it calculates S(p) of all the candidates that are left and keeps the biggest one.
# It marks the corridors of that candidate as covered and repeats.
# Since C(p) only counts what is not covered yet, a candidate that watches the same as a tower already chosen
# gets C(p) = 0 and is not chosen again.
# It stops when it gets to max_towers or when no candidate adds new coverage.

import math

from backend.algorithms.path import path
from backend.algorithms.prim import mst_weight


def watched_edges(vertex, maze_graph):
    """Returns the ids of the corridors of GM whose middle point is at a distance <= watch_radius from the vertex
    (distance in 2D, only x and y). These are the corridors a tower on that vertex would watch."""
    result = [] # here go the ids of the corridors that this candidate watches

    for edge in maze_graph.edges.values(): # checks all the corridors of the maze, one by one
        a = maze_graph.get_vertex(edge.a) # takes the two ends of the corridor (with the Graph class)
        b = maze_graph.get_vertex(edge.b)
        middle_x = (a.x + b.x) / 2 # the middle point is the average of the coordinates of the ends
        middle_y = (a.y + b.y) / 2
        distance = math.hypot(vertex.x - middle_x, vertex.y - middle_y) # straight-line distance (Pythagoras) from the candidate to the middle point. Only x and y, without the height (D42)

        if distance <= vertex.watch_radius: # if the middle point is inside the radius, the corridor is watched
            result.append(edge.id)

    return result

# NOTE: the corridors of GM are never destroyed, so here all of them are checked without looking at enabled.


def select_towers(elevated_graph, maze_graph, prim_label, max_towers, d0):
    """Chooses the towers with the greedy algorithm explained at the top of the file.
    prim_label is the label of Prim from the base; max_towers and d0 come from the scenario parameters.
    Returns {"towers": ids in the order they were chosen, "covered_edges": ids of the covered corridors,
    "total_coverage": sum of the length of those corridors}."""

    # Only the candidates of the component of the base count (the ones that are in the Prim label).
    # If a candidate is not in the label it is because it can not be reached on foot from the base, so it can not have a tower
    candidates = []
    for vertex in elevated_graph.get_candidates(): # get_candidates gives the vertices with vertex_type "tower_candidate"
        if vertex.id in prim_label:
            candidates.append(vertex)

    # What does not change between rounds is calculated only once, before the loop:
    watched = {}   # candidate id -> ids of the corridors it watches
    distance = {}  # candidate id -> D_T(B,p)
    for vertex in candidates:
        watched[vertex.id] = watched_edges(vertex, maze_graph) # which corridors it watches
        distance[vertex.id] = path(elevated_graph, prim_label, vertex.id, mst_weight)[2] # path returns (vertices, edges, cost); [2] is the cost, so D_T(B,p)

    towers = [] # ids of the chosen towers, in the order they were chosen
    covered_edges = [] # ids of the corridors that some chosen tower already watches
    total_coverage = 0 # sum of the length of those corridors

    while len(towers) < max_towers: # each round chooses one tower at most; it stops if there are already max_towers
        best_id = None # the best candidate of this round (None = none yet)
        best_score = 0 # its S(p)
        best_distance = 0 # its D_T, for the ties

        for vertex in candidates: # checks all the candidates that are left
            if vertex.id in towers: # if it is already a tower, skip it
                continue

            coverage = 0  # C(p): only the corridors that are not covered yet
            for edge_id in watched[vertex.id]:
                if edge_id not in covered_edges: # what another tower already covers does not add
                    coverage = coverage + maze_graph.get_edge(edge_id).length

            if coverage <= 0: # it does not add anything new, a tower there is useless
                continue

            score = coverage / (1 + distance[vertex.id] / d0) # S(p)

            # Ties: smaller D_T and then smaller id
            # better says if this candidate beats the best one we have so far
            better = False
            if best_id is None or score > best_score: # it is the first useful one, or it has a bigger score
                better = True
            elif score == best_score: # same score: the one closer to the base wins
                if distance[vertex.id] < best_distance:
                    better = True
                elif distance[vertex.id] == best_distance and vertex.id < best_id: # same distance too: the smaller id wins (alphabetical order)
                    better = True

            if better: # if it won, it becomes the best one of this round
                best_id = vertex.id
                best_score = score
                best_distance = distance[vertex.id]

        if best_id is None:  # no candidate adds new coverage
            break # it makes no sense to go on, even if max_towers was not reached

        towers.append(best_id) # the best one of the round becomes a tower
        for edge_id in watched[best_id]: # and its corridors become covered
            if edge_id not in covered_edges: # if it was already covered, it is not repeated or added twice
                covered_edges.append(edge_id)
                total_coverage = total_coverage + maze_graph.get_edge(edge_id).length

    return {"towers": towers, "covered_edges": covered_edges, "total_coverage": total_coverage}

# EXAMPLE: with d0 = 10, TA watches 20 of maze and is at 10 from the base: S = 20 / (1 + 10/10) = 10.
# TB watches 15 and is at 5: S = 15 / (1 + 5/10) = 10. They tie in score, so TB wins because it is closer.
# If after choosing TB all the others only watch corridors that TB already covers, all of them get C = 0 and the loop stops.
