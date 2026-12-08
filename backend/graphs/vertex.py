# Vertex used by both graphs, GE and GM.


class Vertex:  # A point of the map with its position, its type and its edges
    def __init__(self, id, x, y, vertex_type=None, watch_radius=None, height=None):
        """Creates a vertex. watch_radius and height are only used by the tower candidates of GE;
        the other vertices keep them in None.
        Front: x and y are the position where the front draws the vertex."""
        self.id = id # id that identifies it
        self.x = x # position in x
        self.y = y # position in y
        self.vertex_type = vertex_type # type of vertex: base, tower_candidate, transit, helipad (GE) or entrance, exit, None (GM)
        self.connections = [] # list of the edges that touch this vertex
        self.watch_radius = watch_radius # how far the tower watches (only tower candidates)
        self.height = height # height z of the tower (only tower candidates); a higher tower shoots farther
