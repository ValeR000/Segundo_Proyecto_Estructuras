# Torre defensiva: se construye sobre un candidato de GE y guarda sus soldados.

from backend.errors import InvalidOperationError, NotFoundError

MAX_CAPACITY = 3

class Tower:  # Una torre con hasta 3 cupos: soldados presentes + soldados en camino
    def __init__(self, vertex_id):
        self.vertex_id = vertex_id
        self.soldiers = [] #lista de soldados en la torre
        self.reserved = []

    def free_slots(self):
        return MAX_CAPACITY - len(self.soldiers) - len(self.reserved) #los cupos que quedan

    def reserve(self, soldier_id):

        if soldier_id in self.reserved or soldier_id in self.soldiers: #Antes de apartar un cupo, revisa si ese soldado ya tiene algo en la torre
            raise InvalidOperationError(soldier_id)
        
        if self.free_slots() == 0: #Lanza el error porque la torre está llena: los 3 cupos ya estan ocupados
            raise InvalidOperationError(self.vertex_id)
        
        self.reserved.append(soldier_id)

    def cancel_reservation(self, soldier_id):

        if soldier_id not in self.reserved: #si no esta en la reserva lanza q no se encontro
            raise NotFoundError(soldier_id)
        
        self.reserved.remove(soldier_id) #si no lo elimina

    def arrive(self, soldier_id):

        if soldier_id not in self.reserved: #llego un soldado que no esta reservado
            raise InvalidOperationError(soldier_id)
        
        self.reserved.remove(soldier_id) #lo saca de soldado en camino pq ya llego
        self.soldiers.append(soldier_id) #lo mete de que ya esta en la torre

    def remove_soldier(self, soldier_id):

        if soldier_id not in self.soldiers:
            raise NotFoundError(soldier_id)
        
        self.soldiers.remove(soldier_id)

#PODER CONSULTAR CADA SEGUNDO EN QUE COORDENADA ESTA EL SOLDADO
