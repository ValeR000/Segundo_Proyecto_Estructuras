# Reconstruye el camino a partir de la etiqueta (sirve para Dijkstra y para Prim)

# recibe el grafo, la etiqueta que devolvio dijkstra, el vertice al que quiero llegar y la funcion de peso.
# Devuelve el camino en orden: los vertices, los corredores y cuanto cuesta en total.
# Lo arma de atras hacia adelante: empieza en el destino y va preguntando "¿de donde vine?" hasta llegar al inicio.

from backend.errors import NotFoundError

def path(graph, label, destination, weight):
    """Devuelve (vertices, edges, cost) en orden inicio -> destino.
    El costo suma weight(edge) de cada arista; no se lee de la etiqueta porque en Prim
    la etiqueta guarda solo el peso de la última arista."""

    if destination not in label: #si el destino no esta en la etiqueta es porque no hay camino hasta el
        raise NotFoundError(destination)  # FRONT: no hay camino hasta {destination}

    vertices = [] #ids de los vertices del camino
    edges = [] #corredores del camino (objetos Edge)
    cost = 0 #suma de los pesos del camino
    current = destination #arranca en el destino y va para atras

    while current is not None: #el inicio tiene previo None, ahi para
        vertices.append(current) #guarda el vertice donde va
        previous, edge_id, _ = label[current] #saca de la etiqueta de donde vino y por que corredor (el costo no lo usa, por eso _)

        if edge_id is not None: #el inicio no tiene corredor de llegada
            edge = graph.get_edge(edge_id) #busca el corredor por su id (con clase graph)
            edges.append(edge) #lo guarda
            cost = cost + weight(edge) #suma lo que cuesta pasar por ese corredor

        current = previous #salta al vertice de donde vino

    vertices.reverse() #quedaron de destino a inicio, se voltean para que queden inicio -> destino
    edges.reverse()
    return vertices, edges, cost

#EJEMPLO: si la etiqueta dice OUT viene de B por c4, B viene de IN por c3 e IN viene de None,
# recorre OUT -> B -> IN, lo voltea y queda IN -> B -> OUT con los corredores c3, c4.
