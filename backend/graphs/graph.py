# Base graph: undirected, saved as an adjacency list. GE and GM inherit from here,
# so there is only one graph class and everything common comes from it.

from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError


class Graph:  # Keeps vertices and edges, and lets us add them, find them and walk to the neighbors
    def __init__(self):
        """Creates an empty graph.
        vertices is a dict id -> Vertex and edges is a dict id -> Edge."""
        self.vertices = {} # vertices (id -> Vertex)
        self.edges = {} # edges (id -> Edge)



 # Both add methods receive the object already created
    def add_vertex(self, vertex):
        """Adds a vertex to the graph.
        If the id is already used, it raises InvalidDataError and nothing changes."""

        if vertex.id in self.vertices:
            raise InvalidDataError(vertex.id)

        self.vertices[vertex.id] = vertex

    def add_edge(self, edge):
        """Adds an edge. First it checks everything (repeated id, an edge from a vertex to itself,
        ends that exist) and only then it saves it.
        The same Edge object goes into the connections of both ends, so a change in the edge
        (for example a destroyed bridge) is seen from both sides."""

        if edge.id in self.edges:
            raise InvalidDataError(edge.id)

        if edge.a == edge.b: # an edge from a vertex to itself is not allowed
            raise InvalidDataError(edge.id)

        vertex_a = self.get_vertex(edge.a) # NotFoundError if an end does not exist
        vertex_b = self.get_vertex(edge.b)

        self.edges[edge.id] = edge

        vertex_a.connections.append(edge)
        vertex_b.connections.append(edge)

# Both get methods raise NotFoundError if the id does not exist
    def get_vertex(self, vertex_id):
        """Returns the Vertex with that id. If it does not exist, raises NotFoundError(vertex_id)."""

        if vertex_id not in self.vertices:
            raise NotFoundError(vertex_id)

        return self.vertices[vertex_id]

    def get_edge(self, edge_id):
        """Returns the Edge with that id. If it does not exist, raises NotFoundError(edge_id)."""

        if edge_id not in self.edges:
            raise NotFoundError(edge_id)

        return self.edges[edge_id]





    def neighbors(self, vertex_id):
        """Returns a list of tuples (neighbor_id, edge) for the vertex.
        It skips the edges with enabled = False, so destroyed bridges do not count.
        The algorithms (Dijkstra, Prim...) use this to walk the graph."""

        vertex = self.get_vertex(vertex_id)
        result = []

        for edge in vertex.connections:
            if edge.enabled: # only edges that can be used right now
                result.append((edge.other_end(vertex_id), edge))

        return result

# enable and disable only change the boolean. The edge never leaves the list,
# because a destroyed bridge keeps its information (so it can be rebuilt later)
    def enable_edge(self, edge_id):
        """Turns an edge on again (for example a rebuilt bridge).
        If it was already on, raises InvalidOperationError and nothing changes."""

        edge = self.get_edge(edge_id)

        if edge.enabled: # it was already on: error and nothing changes
            raise InvalidOperationError(edge_id)

        edge.enabled = True

    def disable_edge(self, edge_id):
        """Turns an edge off (for example a destroyed bridge).
        If it was already off, raises InvalidOperationError and nothing changes."""

        edge = self.get_edge(edge_id)

        if not edge.enabled:
            raise InvalidOperationError(edge_id)

        edge.enabled = False

    def remove_edge(self, edge_id):
        """Takes an edge out of the graph for good (dynamic graph, only before the game starts).
        Front: used by the graph editor through Simulation."""

        edge = self.get_edge(edge_id) # NotFoundError if it does not exist; up to here nothing changes

        self.vertices[edge.a].connections.remove(edge) # the same object is in both ends (D8)
        self.vertices[edge.b].connections.remove(edge)
        del self.edges[edge_id]

    def remove_vertex(self, vertex_id):
        """Takes a vertex out of the graph, together with all its edges.
        Front: used by the graph editor through Simulation."""

        vertex = self.get_vertex(vertex_id) # NotFoundError if it does not exist; up to here nothing changes

        edge_ids = [] # copy the ids first: remove_edge changes the connections list while we walk it
        for edge in vertex.connections:
            edge_ids.append(edge.id)

        for edge_id in edge_ids:
            self.remove_edge(edge_id)

        del self.vertices[vertex_id]

    # The idea is to have only one graph class with everything the two graphs share,
    # and the class of each graph (GE and GM) inherits from this one.
