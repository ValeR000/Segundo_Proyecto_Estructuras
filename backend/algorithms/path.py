# PATH: rebuilds the path from a label (it works for the label of Dijkstra and for the label of Prim)

# It receives the graph, the label that Dijkstra (or Prim) returned, the vertex I want to reach and the weight function.
# It returns the path in order: the vertices, the corridors and how much it costs in total.
# It builds it from the end back to the start: it begins at the destination and keeps asking
# "where did I come from?" until it gets to the start.

from backend.errors import NotFoundError

def path(graph, label, destination, weight):
    """Returns (vertices, edges, cost) in order start -> destination.
    vertices are ids, edges are Edge objects and cost is a number.
    The cost adds weight(edge) of each edge; it is not read from the label because in Prim
    the label only keeps the weight of the last edge.
    If the destination is not in the label, there is no path: raises NotFoundError(destination)."""

    if destination not in label: # if the destination is not in the label, it is because there is no path to it
        raise NotFoundError(destination)  # there is no path to destination

    vertices = [] # ids of the vertices of the path
    edges = [] # corridors of the path (Edge objects)
    cost = 0 # sum of the weights of the path
    current = destination # it starts at the destination and goes backwards

    while current is not None: # the start has previous None; it stops there
        vertices.append(current) # saves the vertex where it is
        previous, edge_id, _ = label[current] # takes from the label where it came from and by which corridor (the cost is not used, that is why _)

        if edge_id is not None: # the start has no arrival corridor
            edge = graph.get_edge(edge_id) # looks for the corridor by its id (with the Graph class)
            edges.append(edge) # saves it
            cost = cost + weight(edge) # adds how much it costs to go through that corridor

        current = previous # jumps to the vertex it came from

    vertices.reverse() # they are destination -> start, so they are turned around to be start -> destination
    edges.reverse()
    return vertices, edges, cost

# EXAMPLE: if the label says OUT comes from B by c4, B comes from IN by c3 and IN comes from None,
# it walks OUT -> B -> IN, turns it around and gets IN -> B -> OUT with the corridors c3, c4.
