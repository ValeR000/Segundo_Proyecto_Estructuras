# PRIM: minimum spanning tree (MST) from one vertex. The tree only has the component of that vertex
# (the vertices we can reach on foot from it).

# WHAT IT IS FOR:
# Before the battle, the tower proposal needs to know how the soldiers can walk from the base to each
# candidate. Prim builds the cheapest tree of paths (on foot) that joins the base with every vertex it can
# reach. Then path.py, over this tree, gives D_T(B, p): how long it takes to walk from the base B to p.

def mst_weight(edge):
    """Receives a path of GE and returns how long it takes to cross it on foot (walk_time).
    If the path is only for motorcycles, it returns None because it has no time on foot.
    Why it exists: Prim does not know what the "weight" of a path is. This function tells it, the same way
    Simulation.convoy_weight tells Dijkstra how much a corridor costs."""
    return edge.walk_time  # None if the edge is only for motorcycles


def prim(graph, start, weight):
    """Runs Prim from start and returns the label: {id: (previous, edge_id, weight_of_that_edge)}.
    The start stays as (None, None, 0).
    The keys of the label are the component of start (what we can reach); the edge_id values that are
    not None are the edges of the tree.
    Edges whose weight is None (only motorcycle) do not go into the tree."""

    label = {}
    pending = [(0, None, start)]  # (edge_weight, edge_id, neighbor_id) = (weight, id of the path, which vertex it leads to). With equal weights, the smaller edge id wins
    settled = set() # vertices that are already in the tree

    while pending: # repeats while there are paths to check. When the list is empty, there is nothing else to add to the tree
        pending = sorted(pending) # sorts from the smallest to the biggest
        edge_weight, edge_id, current = pending.pop(0) # takes the first one of the list, the cheapest, and splits it in its three parts

        if current in settled: # skips the vertices that are already in the tree
            continue
        else:
            settled.add(current)

        # The label is filled when the vertex leaves pending, not when it is found: like this sorted decides the ties
        if edge_id is None: # if it has no arrival path, it is the base: in the label it has no previous, no path and weight 0
            label[current] = (None, None, 0)

        else: # if it arrived by a path, it looks for that path with get_edge and asks for the other end (other_end). That end is the vertex we come from
            # It saves in the label: where it comes from, by which path, and how much that path weighs

            previous = graph.get_edge(edge_id).other_end(current)
            label[current] = (previous, edge_id, edge_weight)

        connections = graph.neighbors(current) # asks for the neighbors of the new vertex

        for neighbor_id, edge in connections: # for each neighbor, asks how much the path to it weighs, using the weight function
            new_weight = weight(edge)

            if new_weight is None or neighbor_id in settled: # skips it if the weight is None (the path is only for motorcycles) or if it was already in the tree
                continue

            pending.append((new_weight, edge.id, neighbor_id))

    return label

# Prim starts at the base and in each round it adds to the tree the cheapest path on foot that leads to a
# new vertex, until there is none left that can be reached.

# DIFFERENCE WITH DIJKSTRA: Dijkstra keeps the TOTAL cost from the start; Prim only keeps the weight of the
# LAST edge. That is why Prim joins everything as cheap as possible, but it does not give the shortest way
# from the base to each vertex.
