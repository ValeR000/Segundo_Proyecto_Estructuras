# Undirected edge used by both graphs, GE and GM


class Edge:  # Joins two vertices: keeps times (GE), bridge data (GE) or length and speed (GM)
    def __init__(self, id, a, b, walk_time=None, moto_time=None, is_bridge=False,
                 max_resistance=None, length=None, speed=None):
        """Creates an edge between the vertices a and b.
        Only the attributes of its own graph get a value; the others stay in None.
        Front: enabled = False means the edge can not be used now (for example a destroyed bridge)."""

        self.id = id
        self.a = a # a and b are the ids of the two ends
        self.b = b
        self.enabled = True # the edge is active (for a bridge: it is not destroyed)
        # both graphs share these 4 attributes

        # GE ATTRIBUTES
        self.walk_time = walk_time # seconds to cross it on foot (None if it is only for motorcycles)
        self.moto_time = moto_time # seconds to cross it by motorcycle (None if it is only on foot)
        self.is_bridge = is_bridge
        self.max_resistance = max_resistance # how many motorcycle crossings the bridge can take
        self.current_resistance = max_resistance # what is left; when it gets to 0 the bridge breaks

        # GM ATTRIBUTES
        self.length = length
        self.speed = speed

    def travel_time(self):
        """Time the convoy needs to cross a corridor: t = length / speed.
        Only GM has it. In GE the times are already in walk_time and moto_time."""
        return self.length / self.speed

    def other_end(self, vertex_id):
        """If you give it one end, it returns the other one.
        It is needed because the edge has no direction:
        from A the neighbor is B, and from B it is A."""
        if vertex_id == self.a:
            return self.b
        return self.a

    # The idea is to use only one edge class with the attributes of both graphs; when it is created
    # for one graph, only the attributes of that graph get a value and the rest stay in None.
