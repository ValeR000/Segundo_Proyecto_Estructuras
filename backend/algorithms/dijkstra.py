# DIJKSTRA: cheapest way from one vertex to all the others.
# The weight (cost) of each edge is given by the function weight(edge).

# It receives the graph (the maze, GM), the starting point and the weight function.
# It returns a "label" that says, for every intersection we can reach: where we come from,
# by which corridor we arrived, and how much it costs to get there.

# All the weights are positive, so a path can only get more expensive when it gets longer.
# When a vertex leaves pending as the cheapest of all, no other path that goes through vertices that
# are still pending can reach it cheaper. That is why it becomes final and it is not touched again.

# WHERE IT IS USED:
# - Initial route of the convoy (entrance -> exit), when the scenario is loaded and at the start.
# - Reactive navigation (navigation.py): a Dijkstra FROM THE EXIT in every intersection.
# - Ground trips of the soldiers in GE (on foot or by motorcycle, part of Fab).

def dijkstra(graph, start, weight):
    """Runs Dijkstra from start and returns the label: {id: (previous, edge_id, cost)}.
    The start stays as (None, None, 0).
    A vertex that is not in the label can not be reached from start.
    graph can be GE or GM; weight(edge) says how much one edge costs (for example the time of the convoy)."""

    label = {start: (None, None, 0)} # for each vertex: where I come from (previous), by which corridor I arrived, and how much it cost in total from the start
    pending = [(0, start)]  # list of vertices to check, each one with the cost it was found with: (cost, id). If two costs tie, sorted breaks the tie by id
    settled = set() # set of vertices already checked. The cost of a vertex in here can not get better anymore

    while pending: # repeats while there are vertices to check
        pending = sorted(pending) # sorts pending from the smallest cost to the biggest
        current_cost, current = pending.pop(0) # takes the first one with pop because it is the cheapest of all; that is the new current

        if current in settled: # if it was already in settled, skip it (it can appear twice in pending with different costs)
            continue
        else:
            settled.add(current) # if not, add it to settled: its cost is final now

        connections = graph.neighbors(current) # looks at its neighbors (with the Graph class; disabled edges do not appear)

        for neighbor_id, edge in connections: # for each neighbor, it calculates the new cost of going there through current
            new_cost = current_cost + weight(edge)

            if neighbor_id not in label or new_cost < label[neighbor_id][2]: # the neighbor was never seen, or this way is cheaper: update the label
                label[neighbor_id] = (current, edge.id, new_cost) # saves: I come from current, by this edge, with this cost
                pending.append((new_cost, neighbor_id)) # and puts the neighbor in pending to check it later

    return label
# NOTE: Dijkstra does not return the path, only the label. path.py builds the path from the end back to the start.

# IF THERE IS NO PATH: if no corridor reaches the exit, the exit never goes into the label.
# So "the exit is not in the label" means "there is no path", and we do not need a separate BFS.

# SMALL EXAMPLE: IN -c1(2)- A -c2(2)- OUT and IN -c3(3)- B -c4(3)- OUT.
# pending = [(0, IN)] -> takes IN: A costs 2, B costs 3.
# takes A (2): OUT costs 2 + 2 = 4. takes B (3): OUT through B would cost 6, it is not cheaper, so it is not changed.
# takes OUT (4). Final label: OUT = (A, c2, 4), A = (IN, c1, 2), B = (IN, c3, 3), IN = (None, None, 0).
