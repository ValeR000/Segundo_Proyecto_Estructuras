# Peso de las aristas de GM para el convoy: w(e) = t(e) + α·P(e)

# dijkstra no sabe cuanto "cuesta" un corredor, eso se lo dice esta funcion: se la pasan como weight.
# t(e) es el tiempo que tarda el convoy en recorrer el corredor (largo / velocidad)
# P(e) es el peligro del corredor (su formula aun no esta definida) y α dice cuanto importa ese peligro.
# El convoy busca la ruta donde la suma de estos pesos sea la mas pequeña.

def convoy_weight(edge): #recibe un corredor de GM y devuelve cuanto le cuesta al convoy pasar por ahi
    return edge.travel_time()  # P(e) se suma cuando exista el cálculo de peligro
