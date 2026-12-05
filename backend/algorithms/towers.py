# Selección de torres: en cada vuelta elige el candidato con mayor S(p) = C(p) / (1 + D_T(B,p) / d0)

#QUE HACE ESTE ARCHIVO:
#Decide en qué candidatos de GE se ponen las torres, antes de iniciar la simulación.
#Una torre en p "vigila" un corredor de GM si el punto medio del corredor está dentro de su radio de vigilancia (watch_radius).
#La idea es poner pocas torres que vigilen la mayor parte del laberinto y que no queden muy lejos de la base.

#LAS FORMULAS (sección 6 del enunciado):
# C(p) = cobertura: suma del largo (length) de los corredores que p vigila y que TODAVIA nadie cubre.
# D_T(B,p) = cuánto se tarda a pie desde la base B hasta p por el árbol de Prim (lo da path).
# S(p) = C(p) / (1 + D_T(B,p) / d0) = puntaje: mucha cobertura sube el puntaje, estar lejos de la base lo baja.
#        d0 dice qué tanto castiga la distancia: con d0 grande la distancia casi no importa.

#COMO ELIGE (algoritmo voraz):
#En cada vuelta calcula S(p) de todos los candidatos que faltan y se queda con el mayor.
#Marca como cubiertos los corredores de ese candidato y repite.
#Como C(p) solo cuenta lo que aún no está cubierto, un candidato que vigila lo mismo que una torre ya elegida
#queda con C(p) = 0 y no se vuelve a elegir.
#Para cuando llega a max_towers o cuando ningún candidato aporta cobertura nueva.

import math

from backend.algorithms.path import path
from backend.algorithms.prim import mst_weight


def watched_edges(vertex, maze_graph):
    """Ids de los corredores de GM cuyo punto medio está a distancia horizontal <= watch_radius del vértice."""
    result = [] #aqui van los ids de los corredores que vigila este candidato

    for edge in maze_graph.edges.values(): #revisa todos los corredores del laberinto uno x uno
        a = maze_graph.get_vertex(edge.a) #saca los dos extremos del corredor (con clase graph)
        b = maze_graph.get_vertex(edge.b)
        middle_x = (a.x + b.x) / 2 #el punto medio es el promedio de las coordenadas de los extremos
        middle_y = (a.y + b.y) / 2
        distance = math.hypot(vertex.x - middle_x, vertex.y - middle_y) #distancia en linea recta (pitagoras) del candidato al punto medio. Solo x y y, sin la altura (D42)

        if distance <= vertex.watch_radius: #si el punto medio cae dentro del radio, el corredor queda vigilado
            result.append(edge.id)

    return result

#NOTA: los corredores de GM nunca se destruyen, por eso aqui se revisan todos sin mirar enabled.


def select_towers(elevated_graph, maze_graph, prim_label, max_towers, d0):
    """Devuelve {"towers": ids en orden de elección, "covered_edges": ids de corredores cubiertos,
    "total_coverage": suma de length de esos corredores}."""

    # Solo cuentan los candidatos de la componente de la base (los que quedaron en la etiqueta de Prim)
    #si un candidato no esta en la etiqueta es porque no se llega a pie desde la base, entonces no puede tener torre
    candidates = []
    for vertex in elevated_graph.get_candidates(): #get_candidates da los vertices con vertex_type "tower_candidate"
        if vertex.id in prim_label:
            candidates.append(vertex)

    #Lo que no cambia entre vueltas se calcula una sola vez antes del ciclo:
    watched = {}   # id candidato -> ids de corredores que vigila
    distance = {}  # id candidato -> D_T(B,p)
    for vertex in candidates:
        watched[vertex.id] = watched_edges(vertex, maze_graph) #que corredores vigila
        distance[vertex.id] = path(elevated_graph, prim_label, vertex.id, mst_weight)[2] #path devuelve (vertices, edges, cost); el [2] es el costo, osea D_T(B,p)

    towers = [] #ids de las torres elegidas, en el orden en que se eligieron
    covered_edges = [] #ids de los corredores que ya vigila alguna torre elegida
    total_coverage = 0 #suma del largo de esos corredores

    while len(towers) < max_towers: #cada vuelta elige maximo una torre; para si ya hay max_towers
        best_id = None #el mejor candidato de esta vuelta (None = todavia ninguno)
        best_score = 0 #su S(p)
        best_distance = 0 #su D_T, para los empates

        for vertex in candidates: #revisa a todos los candidatos que faltan
            if vertex.id in towers: #si ya es torre lo pasa
                continue

            coverage = 0  # C(p): solo los corredores que aún no están cubiertos
            for edge_id in watched[vertex.id]:
                if edge_id not in covered_edges: #lo que ya cubre otra torre no suma
                    coverage = coverage + maze_graph.get_edge(edge_id).length

            if coverage <= 0: #no aporta nada nuevo, no sirve ponerle torre
                continue

            score = coverage / (1 + distance[vertex.id] / d0) #S(p)

            # Empates: menor D_T y luego id menor
            #better dice si este candidato le gana al mejor que se lleva hasta ahora
            better = False
            if best_id is None or score > best_score: #es el primero que sirve o tiene mayor puntaje
                better = True
            elif score == best_score: #mismo puntaje: gana el que este mas cerca de la base
                if distance[vertex.id] < best_distance:
                    better = True
                elif distance[vertex.id] == best_distance and vertex.id < best_id: #misma distancia tambien: gana el id menor (orden alfabetico)
                    better = True

            if better: #si gano, pasa a ser el mejor de esta vuelta
                best_id = vertex.id
                best_score = score
                best_distance = distance[vertex.id]

        if best_id is None:  # ningún candidato aporta cobertura nueva
            break #no tiene sentido seguir aunque no se haya llegado a max_towers

        towers.append(best_id) #el mejor de la vuelta queda como torre
        for edge_id in watched[best_id]: #y sus corredores quedan cubiertos
            if edge_id not in covered_edges: #si ya estaba cubierto no se repite ni se suma dos veces
                covered_edges.append(edge_id)
                total_coverage = total_coverage + maze_graph.get_edge(edge_id).length

    return {"towers": towers, "covered_edges": covered_edges, "total_coverage": total_coverage}

#EJEMPLO: con d0 = 10, TA vigila 20 de laberinto y esta a 10 de la base: S = 20 / (1 + 10/10) = 10.
# TB vigila 15 y esta a 5: S = 15 / (1 + 5/10) = 10. Empatan en puntaje, entonces gana TB porque esta mas cerca.
#Si despues de elegir TB todos los demas solo vigilan corredores que TB ya cubre, todos quedan con C = 0 y el ciclo para.
