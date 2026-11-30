# Medios de transporte de los soldados: a pie, en moto y en helicóptero

import math
from backend.errors import InvalidDataError, InvalidOperationError


def _is_number(value): #se maman q este metodo este en todo lado ya no lo puse a parte
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class Transport:  # Clase padre: capacidad, costo y validación de cuántos soldados viajan
    def __init__(self, capacity, cost):

        self.capacity = capacity
        self.cost = cost
        self.wears_bridges = False #la simulación puede preguntarle a cualquier transporte si desgasta puentes sin revisar qué clase es. Solo la moto lo cambia a True

    def check_load(self, amount):
        """ revisa cuántos soldados van en el viaje.
        Si es un entero entre 1 y la capacidad, no pasa nada.
        Si es 0, si pasa de la capacidad o si no es un entero """

        if not isinstance(amount, int) or isinstance(amount, bool):
            raise InvalidDataError(amount)
        
        if amount < 1 or amount > self.capacity:
            raise InvalidDataError(amount)


class Foot(Transport):  # A pie: 1 soldado, gratis, usa el walk_time de la arista
    def __init__(self):
        super().__init__(1, 0) #Capacidad 1, costo 0

    def duration(self, edge):
        if edge.walk_time is None: #Si la arista no permite ir a pie (walk_time en None) lanza error
            raise InvalidOperationError(edge.id)
        
        return edge.walk_time #devuelve el walk_time de la arista


class Motorcycle(Transport):  # En moto: 2 soldados, gratis, usa el moto_time y desgasta los puentes.
    def __init__(self):
        super().__init__(2, 0) #Capacidad 2, costo 0
        self.wears_bridges = True

    def duration(self, edge): #todo igual que lo de foot pero con moto time

        if edge.moto_time is None:
            raise InvalidOperationError(edge.id)
        
        return edge.moto_time


class Helicopter(Transport):  # Helicóptero: 4 soldados, vuela directo entre vértices y tiene usos limitados.
    def __init__(self, id, cost, speed, max_uses, location_id):

        """el costo debe ser un número ≥ 0;
        la velocidad, un número > 0;
        los usos máximos, un entero ≥ 1.
        Si algo falla, lanza InvalidDataError con el id y el helicóptero no se crea."""

        if not _is_number(cost) or cost < 0:
            raise InvalidDataError(id)
        
        if not _is_number(speed) or speed <= 0:
            raise InvalidDataError(id)
        
        if not isinstance(max_uses, int) or isinstance(max_uses, bool) or max_uses < 1:
            raise InvalidDataError(id)

        super().__init__(4, cost) #capacidad 4
        self.id = id
        self.speed = speed
        self.max_uses = max_uses
        self.uses = 0
        self.available = True
        self.location_id = location_id

    def duration(self, origin_vertex, destination_vertex):
        """recibe dos vértices y calcula la distancia en línea recta entre sus coordenadas x, y, dividida entre la velocidad. 
        No usa aristas porque vuela directo."""

        dx = destination_vertex.x - origin_vertex.x
        dy = destination_vertex.y - origin_vertex.y
        distance = math.sqrt(dx * dx + dy * dy) #Distancia euclidiana
         
        return distance / self.speed

    def can_fly(self): #es true si  esta disponible y le quedan usos
        return self.available and self.uses < self.max_uses

    def use(self): #suma un uso. Si no puede volar (sin usos o no disponible), lanza error
        if not self.can_fly():
            raise InvalidOperationError(self.id)
        self.uses = self.uses + 1
