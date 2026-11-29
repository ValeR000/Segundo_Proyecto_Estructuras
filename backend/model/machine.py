# Maquina enemiga del convoy: su tipo y su vida actual

from backend.errors import InvalidDataError, InvalidOperationError
from backend.model.stats import MACHINE_STATS


class Machine:  # Una maquina, su vida máxima y recompensa salen de la tabla según su tipo
    def __init__(self, id, machine_type):
        if machine_type not in MACHINE_STATS: #si la maquina que viene no esta en la lista de tipos, error
            raise InvalidDataError(id)

        stats = MACHINE_STATS[machine_type]

        self.id = id
        self.machine_type = machine_type
        self.max_hp = stats["max_health"]
        self.reward = stats["reward"]
        self.current_hp = self.max_hp

    def is_alive(self):
        return self.current_hp > 0

    def take_damage(self, amount):
        if amount <= 0: #daño menor o igual que 0 saca error
            raise InvalidDataError(self.id)
        
        if not self.is_alive():
            raise InvalidOperationError(self.id) #Si la máquina ya está muerta no se le puede seguir atacando. evita que un soldado gaste disparos en una máquina eliminada y que se cobre recompensa dos veces

        self.current_hp = max(0, self.current_hp - amount) #amount ps lo que le quitan

        return not self.is_alive()
