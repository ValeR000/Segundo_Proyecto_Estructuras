# el peso de cada arista lo da la función weight(edge)

#recibe el laberinto, el punto de partida y la función de peso.
# Devuelve una "etiqueta" que dice, para cada intersección a la que se puede llegar, de dónde se viene, por qué corredor y cuánto cuesta llegar.

#Todos los pesos son positivos, así que cualquier camino solo puede volverse más caro al alargarse. 
# Cuando un vértice sale de pending como el más barato de todos, ningún otro camino que pase por vértices aún pendientes puede llegar a él más barato. Por eso queda definitivo y ya no se toca.

def dijkstra(graph, start, weight):
    """Devuelve la etiqueta: {id: (previo, id_arista, costo)}. El inicio queda (None, None, 0).
    Un vértice que no está en la etiqueta no se puede alcanzar desde start."""

    label = {start: (None, None, 0)} # de qué vértice vengo (el previo), por qué corredor llegué, cuánto me costó llegar en total desde el inicio.
    pending = [(0, start)]  # solo (costo, id): si los costos empatan, desempata por id.  lista de vértices por revisar, cada uno con el costo con el que se encontró: (costo, id)
    settled = set() #es el conjunto de vértices que ya se revisaron. El costo de un vértice que está aquí ya no puede mejorar.

    while pending:
        pending = sorted(pending) #ordena pending de menor a mayor costo 
        current_cost, current = pending.pop(0) #saca el primero con el pop por que es el mas barato de todos, ese es el nuevo current

        if current in settled: #si ya estaba en settled lo pasa
            continue
        else:
            settled.add(current) #si no lo anade a settled

        connections = graph.neighbors(current) #mira sus vecinos (con clase graph)

        for neighbor_id, edge in connections: #por cada vecino calcula su nuevo costo
            new_cost = current_cost + weight(edge)

            if neighbor_id not in label or new_cost < label[neighbor_id][2]: #actualiza la etiqueta si el vecino nunca se havia revisado o si el costo es menor lo gyarda y mete el neighbor a pending
                label[neighbor_id] = (current, edge.id, new_cost) #lo guarda
                pending.append((new_cost, neighbor_id)) #lo mete a pending

    return label
#NOTA: Dijkstra no devuelve el camino, solo la etiqueta. path lo reconstruye de atrás hacia adelante:

#SI NO HAY CAMINO: Si ningún corredor llega a la salida, la salida nunca entra a label.
#  Por eso "la salida no está en la etiqueta" significa "no hay camino", y no hace falta un BFS aparte.
