# Soldado de la resistencia: su tipo, su estado y dónde está
from backend.errors import InvalidDataError
from backend.model.stats import SOLDIER_STATS

STATUSES = ("base", "tower", "transit", "rebuilding", "helipad")


class Soldier:  # Un soldado: su costo, daño, alcance y frecuencia salen de la tabla según su tipo.
    def __init__(self, id, soldier_type, location_id, status="base"):

        #estos ifs sacan todo de stats.py validan que lo que viene si este 
        if soldier_type not in SOLDIER_STATS: #Si el tipo  no esta saca error
            raise InvalidDataError(id)
        
        if status not in STATUSES: 
            raise InvalidDataError(id)

        stats = SOLDIER_STATS[soldier_type]

        self.id = id
        self.soldier_type = soldier_type
        self.status = status
        self.location_id = location_id

    #Todo esto sale de stats
        self.cost = stats["cost"]
        self.damage = stats["damage"]
        self.base_range = stats["base_range"]
        self.frequency = stats["frequency"]

#IMPORTANTE:
#Hay una sola clase Soldier, con un atributo soldier_type que puede ser alguno de los 3 del enunciado.
# Lo que cambia entre tipos (costo, daño, alcance, frecuencia) se lee de la tabla de constantes en stats.py. 
# Las máquinas funcionan igual: una sola clase Machine con machine_type. MACHINE ES ENEMIGO
