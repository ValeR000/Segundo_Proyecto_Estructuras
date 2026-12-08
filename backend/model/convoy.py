# Enemy convoy: its machines and where it is in GM

class Convoy:  # Group of machines that moves through GM; it remembers the previous vertex so it does not go back
    def __init__(self, machines, entrance_id):
        """Creates the convoy at the entrance of GM. It has no previous vertex yet (None).
        Front: all the machines are in the same place, the position of the convoy."""
        self.machines = machines
        self.current_vertex_id = entrance_id
        self.previous_vertex_id = None

    def alive_machines(self):
        """Returns a list with the machines that are still alive."""

        alive = [] # list with the machines that are still alive

        for machine in self.machines:

            if machine.is_alive():
                alive.append(machine)

        return alive

    def is_destroyed(self):
        """Returns True if all the machines are dead (then we win by elimination)."""
        return len(self.alive_machines()) == 0

    def move_to(self, vertex_id):
        """Moves the convoy to vertex_id. The vertex where it was becomes the previous one.
        It does not decide the route: the simulation tells it where to go."""

        self.previous_vertex_id = self.current_vertex_id
        self.current_vertex_id = vertex_id
