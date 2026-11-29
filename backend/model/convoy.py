# Convoy enemigo: sus máquinas y dónde está en GM

class Convoy:  # Grupo de maquinas que avanza por GM recuerda el vértice anterior para no retroceder
    def __init__(self, machines, entrance_id):
        self.machines = machines
        self.current_vertex_id = entrance_id
        self.previous_vertex_id = None

    def alive_machines(self):

        alive = [] #lista con maquinas aun  vivas

        for machine in self.machines:

            if machine.is_alive():
                alive.append(machine)

        return alive

    def is_destroyed(self): #si es destruido ps la vida vale 0
        return len(self.alive_machines()) == 0

    def move_to(self, vertex_id): #define el movimiento por el grafo

        self.previous_vertex_id = self.current_vertex_id
        self.current_vertex_id = vertex_id
