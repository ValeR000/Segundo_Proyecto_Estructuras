# MST con Prim desde un vértice: el árbol sale solo de la componente de ese vértice

def mst_weight(edge):
    """Recibe un camino de GE y devuelve cuánto se tarda a pie.
    Si el camino es solo de moto, devuelve None porque no tiene tiempo a pie.
    Por qué existe: Prim no sabe qué es el "peso" de un camino. Se lo dice esta función, igual que convoy_weight le dice a Dijkstra cuánto cuesta un corredor.
"""
    return edge.walk_time  # None si la arista es solo de moto


def prim(graph, start, weight):
    """Devuelve la etiqueta: {id: (previo, id_arista, peso_de_esa_arista)}. El inicio queda (None, None, 0).
    Las claves son la componente de start; los id_arista que no son None son las aristas del árbol."""

    label = {}
    pending = [(0, None, start)]  # (peso_arista, id_arista, id_vecino): con pesos iguales gana el id de arista menor (peso, id_del_camino, a_qué_vértice_lleva)
    settled = set()

    while pending: #Repite mientras queden caminos por revisar. Cuando la lista se vacía, ya no hay nada más que agregar al árbol.
        pending = sorted(pending) #ordena menor a mayor
        edge_weight, edge_id, current = pending.pop(0) #Saca el primero de la lista, que es el más barato, y lo separa en sus tres partes.

        if current in settled: #salta los vértices que ya están en el árbol
            continue
        else:
            settled.add(current)

        # La etiqueta se llena al sacar de pending, no al descubrir: así el desempate lo decide sorted
        if edge_id is None: #Si no tiene camino de llegada, es la base: en la etiqueta queda sin previo, sin camino y con peso 0.
            label[current] = (None, None, 0)

        else: #Si sí llegó por un camino, busca ese camino con get_edge y le pregunta por el otro extremo (other_end). Ese extremo es el vértice de donde se viene.
            #Guarda en la etiqueta: de dónde vino, por qué camino y cuánto pesa ese camino.

            previous = graph.get_edge(edge_id).other_end(current)
            label[current] = (previous, edge_id, edge_weight)

        connections = graph.neighbors(current) #Pide los vecinos del vértice nuevo.

        for neighbor_id, edge in connections: #Por cada vecino, pregunta cuánto pesa el camino hasta él, usando la función de peso
            new_weight = weight(edge)

            if new_weight is None or neighbor_id in settled: #salta si peso none osea que el camino es solo de moto o si ya estaba en el arbol
                continue

            pending.append((new_weight, edge.id, neighbor_id))

    return label

#Prim empieza en la base y en cada vuelta agrega al árbol el camino a pie más barato que lleva a un vértice nuevo, hasta que no queda ninguno al que se pueda llega