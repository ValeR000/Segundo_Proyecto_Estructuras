# Guía del backend para el front

Para: Serg. Cubre solo lo que existe hoy en el código. Cuando se agregue algo, se actualiza aquí.

---

## 1. Cómo empezar

```python
from backend.simulation.simulation import Simulation
from backend.errors import ProjectError, NotFoundError, InvalidOperationError, InvalidDataError

game = Simulation()
```

- Ejecuta el programa desde la raíz del repo para que `backend` se pueda importar.
- Para cargar otro escenario, crea otro `Simulation()`. No hay ninguna instancia global.
- `Simulation()` arranca vacía. Para llenarla, el front abre el JSON y le pasa el dict a `load_scenario`:

```python
import json

with open(path, encoding="utf-8") as file:
    data = json.load(file)        # FileNotFoundError / json.JSONDecodeError: los maneja el front

game.load_scenario(data)          # errores del backend: ver sección 5
```

- Los errores de archivo (no existe, JSON mal escrito) **no** son del backend: atrápalos tú.
- El formato del archivo está en `docs/esquema_json.md`.

---

## 2. Regla

- El front **solo llama métodos de `Simulation`** y lee los atributos de los objetos que esos métodos devuelven.
- El front **no cambia** atributos de los objetos ni llama a sus métodos que cambian el estado (`move_to`, `take_damage`, `reserve`, `use`, `enable_edge`...). Eso lo hace `Simulation`.
- El front **no modifica el código del backend**. Si necesitas algo nuevo, pídeselo a Val o a Fab.
- Excepción acordada: la pantalla de configuración de partida usa `_check_counts(counts, keys)`,
  `_check_helicopters(helicopters)` y `_check_parameters(parameters)` de `backend/loader/loader.py` para
  validar el formulario. El backend **no las renombra ni cambia sus parámetros**.

---

## 3. Métodos de lectura de `Simulation`

Ninguno cambia nada; puedes llamarlos en cada frame.

### Grafos

- **`get_elevated_vertices()`** → lista de `Vertex` de GE (`[]` si no hay escenario).
- **`get_elevated_edges()`** → lista de `Edge` de GE (`[]` si no hay escenario).
- **`get_maze_vertices()`** → lista de `Vertex` de GM (`[]` si no hay escenario).
- **`get_maze_edges()`** → lista de `Edge` de GM (`[]` si no hay escenario).

```python
for v in game.get_elevated_vertices():
    draw_point(v.x, v.y)
```

Las aristas solo guardan los **ids** de sus extremos (`a`, `b`). Para dibujarlas, arma un diccionario `id → Vertex`:

```python
positions = {}
for v in game.get_elevated_vertices():
    positions[v.id] = (v.x, v.y)

for e in game.get_elevated_edges():
    draw_line(positions[e.a], positions[e.b])
```

### Unidades

- **`get_towers()`** → lista de `Tower`.
- **`get_soldiers()`** → lista de `Soldier`.
- **`get_helicopters()`** → lista de `Helicopter`.
- **`get_convoy()`** → el `Convoy`, o `None` si todavía no hay.
- **`get_convoy_route()`** → la ruta inicial de menor costo del convoy, de la entrada a la salida de GM, como una tupla `(vertices, edges, cost)`, o `None` si no hay escenario:
  - `vertices` — lista de ids de vértices de GM, en orden entrada → salida.
  - `edges` — lista de `Edge` de GM, en el mismo orden.
  - `cost` — número: el costo total de la ruta.

```python
convoy = game.get_convoy()
if convoy is not None:
    print(convoy.current_vertex_id)

route = game.get_convoy_route()
if route is not None:
    vertices, edges, cost = route
    for e in edges:
        draw_line(positions[e.a], positions[e.b])   # pintar la ruta
```

- **`get_current_convoy_route()`** → la ruta que el convoy **planea seguir ahora**, desde el vértice donde
  está (`convoy.current_vertex_id`) hasta la salida, con el mismo formato `(vertices, edges, cost)`. **Esta es
  la que se dibuja durante la partida.**
  - Cambia en cada intersección: ahí el convoy vuelve a decidir con el peligro de ese momento, así que la
    ruta puede cambiar si un soldado llegó a una torre o salió de ella.
  - Antes de la primera decisión (antes de iniciar, o en el primer instante) devuelve lo mismo que
    `get_convoy_route()`. `None` sin escenario.
  - `get_convoy_route()` no cambia durante la partida: es la ruta inicial, calculada al cargar o al iniciar.

```python
route = game.get_current_convoy_route()
if route is not None:
    vertices, edges, cost = route
    for e in edges:
        draw_line(positions[e.a], positions[e.b], color=ORANGE)   # lo que el convoy piensa hacer
```

- **`get_edge_dangers()`** → dict `{id del corredor de GM: P(e)}` con el peligro de cada corredor en este
  momento, o `{}` si no hay escenario. Trae todos los corredores de GM. `0` quiere decir que ninguna torre
  le dispara.
  - P(e) se calcula con los soldados **presentes** en torres (`tower.soldiers`). Los reservados (en camino)
    no cuentan. Por eso el peligro solo cambia cuando un soldado llega a una torre o sale de ella; comprar
    soldados o mandarlos en camino no lo cambia.
  - Cómo se calcula: en el inicio, el punto medio y el final del corredor se suma `damage · frequency` de
    cada soldado presente cuyo alcance (`effective_range`, con la altura de su torre y `beta`) llega a ese
    punto; se promedian los 3 puntos y se multiplica por el tiempo del corredor (`length / speed`).
  - El peso del convoy es `w(e) = t(e) + alpha · P(e)`; `alpha` y `beta` salen de `game.parameters`. La
    ruta de `get_convoy_route()` se calcula al cargar (todavía sin soldados en torres, así que `w(e) = t(e)`)
    y otra vez al iniciar si se editó GM.

```python
dangers = game.get_edge_dangers()
for edge in game.get_maze_edges():
    if dangers[edge.id] > 0:
        draw_line(positions[edge.a], positions[edge.b], color=RED)   # corredor vigilado
```

### Propuesta de defensa

- **`get_proposal()`** → `None` si todavía no se pidió; si no, un dict:
  - `"tree_edges"`: ids de las aristas de GE del árbol (MST a pie desde la base). Sirven para pintarlo.
  - `"towers"`: ids de los vértices de GE elegidos como torre, en el orden en que se eligieron.
  - `"covered_edges"`: ids de los corredores de GM que vigilan esas torres.
  - `"total_coverage"`: suma del largo de esos corredores.
- **`game.proposal_outdated`** → `True` si el grafo se editó después de pedir la propuesta. Úsalo
  para mostrar el aviso "Editaste el grafo: al iniciar, la propuesta se recalcula". Solo lectura.

```python
proposal = game.get_proposal()
if proposal is not None:
    for edge_id in proposal["tree_edges"]:
        draw_tree_edge(edge_id)
    for edge_id in proposal["covered_edges"]:
        draw_covered_corridor(edge_id)
if game.proposal_outdated:
    show_warning("Editaste el grafo: al iniciar, la propuesta se recalcula")
```

### Estado del juego

- **`get_budget()`** → diccionario `{"available": número, "reserved": número}`.
- **`get_clock()`** → segundos del reloj lógico (empieza en 0).
- **`get_time_limit()`** → segundos que dura la partida (hoy 300). Si el convoy no llega a la salida
  antes, gana la resistencia. Úsalo en vez de escribir el 300 en el front.
- **`game.parameters`** → dict con el bloque `"parameters"` del escenario (`max_towers`, `d0`, `alpha`, `beta`, `initial_budget`, `rebuild_base_time`), o `None` sin escenario. Solo lectura.
- **`get_result()`** → `None` mientras se juega; al terminar, `"victory_elimination"`, `"victory_resistance"` o `"defeat"`.

```python
money = game.get_budget()["available"]
if game.get_result() is not None:
    show_end_screen()
```

---

## 4. Atributos que puedes leer para dibujar

### Vertex (GE y GM)

- **`id`** — el del JSON.
- **`x`, `y`** — posición. En GE son ≥ 0.
- **`vertex_type`** — tipo de vértice:
  - GE: `"base"`, `"tower_candidate"`, `"transit"`, `"helipad"`.
  - GM: `"entrance"`, `"exit"` o `None` (intersección normal).
- **`watch_radius`** — radio de vigilancia. Número > 0 solo si es `"tower_candidate"`; si no, `None`.
- **`height`** — altura. Número ≥ 0 solo si es `"tower_candidate"`; si no, `None`.

### Edge (GE y GM)

- **`id`** — el del JSON.
- **`a`, `b`** — ids de los dos extremos.
- **`enabled`** — `True` si se puede usar; `False` si es un puente destruido o un corredor cerrado.
- **`is_bridge`** — `True` si es puente. En GM siempre es `False`.
- **`current_resistance`** — resistencia actual del puente (entero). `None` si no es puente.
- **`max_resistance`** — resistencia máxima del puente (entero > 0). `None` si no es puente.

### Tower

- **`vertex_id`** — id del vértice de GE donde está (un `"tower_candidate"`). Su posición, radio y altura se leen de ese `Vertex`.
- **`soldiers`** — lista de ids de los soldados presentes.
- **`reserved`** — lista de ids de los soldados que van en camino.
- **`free_slots()`** — cupos libres, de 0 a 3 (los 3 cupos se reparten entre `soldiers` y `reserved`).

### Soldier

- **`id`** — generado al cargar: `infantry_1`, `sniper_1`...
- **`soldier_type`** — `"infantry"`, `"sniper"` o `"artillery"`.
- **`status`** — `"base"`, `"tower"`, `"transit"`, `"rebuilding"` o `"helipad"` (Fab: parado en un helipuerto).
- **`location_id`** — id del vértice de GE donde está.
- **`cost`, `damage`, `base_range`, `frequency`** — estadísticas fijas según el tipo:
  - infantry: 100, 10, 5, 1
  - sniper: 300, 50, 20, 0.5
  - artillery: 500, 100, 15, 0.2

### Machine

- **`id`** — generado al cargar: `tank_1`, `truck_1`...
- **`machine_type`** — `"tank"`, `"truck"` o `"robot"`.
- **`max_hp`** — vida máxima: tank 200, truck 100, robot 50.
- **`current_hp`** — vida actual, de 0 a `max_hp`.
- **`reward`** — recompensa al destruirla: tank 150, truck 100, robot 50.
- **`is_alive()`** — `True` si sigue viva.

### Convoy

- **`machines`** — lista con todas sus `Machine` (vivas y muertas).
- **`current_vertex_id`** — id del vértice de GM donde está. Empieza en la entrada.
- **`previous_vertex_id`** — id del vértice anterior, o `None` al inicio.
- **`alive_machines()`** — lista de las máquinas vivas.
- **`is_destroyed()`** — `True` si no queda ninguna viva.

### Helicopter

- **`id`** — generado al cargar: `helicopter_1`...
- **`location_id`** — id del vértice de GE donde está. Empieza en el helipuerto más cercano a la base
  (empate: menor id); si no hay helipuertos, en la base.
- **`capacity`** — soldados por viaje: siempre 4.
- **`cost`** — número ≥ 0.
- **`speed`** — número > 0.
- **`uses`, `max_uses`** — usos hechos y usos máximos (enteros, `max_uses` ≥ 1).
- **`available`** — `True` / `False`.
- **`can_fly()`** — `True` si está disponible y le quedan usos.

---

## 5. Errores

Todos los errores del proyecto heredan de `ProjectError`, así que con uno solo los atrapas todos:

```python
try:
    game.set_rebuild_soldiers(n)
except ProjectError as error:
    error_type = type(error).__name__   # "InvalidDataError", "NotFoundError", ...
    data = error.args[0]                # el dato que falló (id, número o nombre)
    show_message(error_type, data)
```

Los errores **no traen texto**: solo el tipo y el dato que falló. El mensaje lo arma el front.
Los mensajes de abajo son sugeridos (en el código ya no hay comentarios `# FRONT:`); cámbialos si quieres.

Formato: **método** — tipo de error — dato que trae → mensaje sugerido.

### Los que puedes recibir hoy desde `Simulation`

- **`set_rebuild_soldiers(n)`** — `InvalidOperationError` — `n`
  → "No se puede cambiar después de empezar la simulación."
- **`set_rebuild_soldiers(n)`** — `InvalidDataError` — `n`
  → "La cantidad de soldados debe ser un entero mayor o igual a 1."

**Reloj (Fab)** — si fallan, nada cambia.

- **`start()`** — `InvalidOperationError` — `"scenario"`
  → "Primero carga un escenario."
- **`start()`** — `InvalidOperationError` — `"started"`
  → "La simulación ya está en marcha."
- **`start()`** — `InvalidOperationError` — `"rebuild_soldiers"`
  → "Elige cuántos soldados reconstruyen un puente antes de iniciar."
- **`start()`** — además, los errores de "Al iniciar la simulación" (más abajo): `start()` hace ese chequeo
  antes de arrancar.
- **`update(dt)`** — `InvalidDataError` — el `dt` recibido
  → error de programación del front: `dt` debe ser un número ≥ 0 (segundos, no milisegundos).

**Compra de soldados (Fab)** — si falla, no se crea el soldado ni se cobra nada.

- **`buy_soldier(soldier_type)`** — `InvalidOperationError` — `"scenario"`
  → "Primero carga un escenario."
- **`buy_soldier(soldier_type)`** — `InvalidOperationError` — `"result"`
  → "La partida ya terminó."
- **`buy_soldier(soldier_type)`** — `InvalidDataError` — el tipo recibido
  → "Tipo de soldado inválido: {dato}."
- **`buy_soldier(soldier_type)`** — `InvalidOperationError` — el tipo (`"infantry"`, `"sniper"`, `"artillery"`)
  → "No alcanza el presupuesto para comprar {dato}."

**Alcance (Fab)**

- **`effective_range(base_range, beta, height)`** (en `backend/model/stats.py`) — `InvalidDataError` — el valor
  que no es un número ≥ 0 → error de programación: revisa los datos que le pasas.

**Helicópteros (Fab)** — si falla, nada cambia (ni dinero, ni usos, ni soldados).

- **`send_helicopter(...)`** — `InvalidOperationError` — `"scenario"` / `"result"`
  → "Primero carga un escenario." / "La partida ya terminó."
- **`send_helicopter(...)`** — `NotFoundError` — id del helicóptero, del vértice o del soldado
  → "No existe {dato}."
- **`send_helicopter(...)`** — `InvalidOperationError` — id del helicóptero
  → "El helicóptero {dato} está volando o ya no tiene usos."
- **`send_helicopter(...)`** — `InvalidDataError` — la cantidad de soldados (o lo que se pasó si no es una lista)
  → "Elige de 1 a 4 soldados distintos."
- **`send_helicopter(...)`** — `InvalidOperationError` — id del vértice de recogida o destino
  → "{dato} no sirve para este vuelo (recogida: base, torre o helipuerto; destino: torre o helipuerto; distintos)."
- **`send_helicopter(...)`** — `InvalidOperationError` — id del soldado
  → "El soldado {dato} no está libre en el punto de recogida."
- **`send_helicopter(...)`** — `InvalidOperationError` — `"budget"`
  → "No alcanza el presupuesto para el vuelo."
- **`get_helicopter_position` / `get_helicopter_passengers`** — `NotFoundError` — id del helicóptero.

**Traslados a pie y en moto (Fab)** — si falla, nada cambia.

- **`send_on_foot` / `send_by_motorcycle`** — `InvalidOperationError` — `"scenario"` / `"result"`
  → "Primero carga un escenario." / "La partida ya terminó."
- **`send_on_foot` / `send_by_motorcycle`** — `InvalidDataError` — la cantidad (o lo que se pasó si no es una lista)
  → "A pie va 1 soldado; en moto, 1 o 2 distintos."
- **`send_on_foot` / `send_by_motorcycle`** — `NotFoundError` — id del soldado o del destino
  → "No existe {dato}."
- **`send_on_foot` / `send_by_motorcycle`** — `InvalidOperationError` — id del soldado
  → "El soldado {dato} no está libre o no está en el mismo lugar que su compañero."
- **`send_on_foot` / `send_by_motorcycle`** — `InvalidOperationError` — id del destino
  → "{dato} no sirve como destino (debe ser base, torre o helipuerto distinto del origen) o la torre no tiene cupo."
- **`send_on_foot` / `send_by_motorcycle`** — `NotFoundError` — id del destino (sin ruta para ese medio)
  → "No hay camino hasta {dato} con ese medio."
- **`get_soldier_position`** — `NotFoundError` — id del soldado.

**`load_scenario(data)`** — si falla, el escenario anterior queda igual.

- `InvalidOperationError` — `"scenario"`
  → "No se puede cargar otro escenario con la simulación ya empezada."
- `InvalidDataError` — nombre del bloque (`"maze_graph"`, `"vertices"`...)
  → "El bloque {dato} no tiene el formato correcto."
- `InvalidDataError` — nombre de la clave que falta o es inválida (`"beta"`, `"height"`, `"speed"`...)
  → "Falta o es inválido el valor {dato}."
- `InvalidDataError` — `"convoy"`
  → "El convoy debe tener al menos una máquina."
- `InvalidDataError` — un `id`, `a` o `b` de vértice o arista que no es texto (por ejemplo `1`)
  → "Los ids deben ser texto: {dato}."
- `NotFoundError` — `"base"`, `"entrance"` o `"exit"`
  → "El escenario no tiene {dato}."
- `NotFoundError` — id del vértice de salida
  → "No hay camino de la entrada a la salida {dato}."
- Además, cualquier error de **Grafos**, **Grafo elevado** o **Grafo del laberinto** de la lista de abajo (vértice o arista inválidos, ids repetidos, aristas hacia vértices que no existen). El dato es el id del vértice o arista.

**`plan_defense()`** — si falla, las torres y la propuesta quedan igual.

- `InvalidOperationError` — `"defense"`
  → "No se puede cambiar la defensa con la simulación ya empezada."
- `InvalidOperationError` — `"scenario"`
  → "Primero carga un escenario."

**Editar el grafo** (`add_elevated_vertex`, `add_elevated_edge`, `add_maze_vertex`, `add_maze_edge`,
`remove_elevated_vertex`, `remove_elevated_edge`, `remove_maze_vertex`, `remove_maze_edge`) — si
falla, el grafo y todo lo demás quedan igual.

- `InvalidOperationError` — `"scenario"`
  → "Primero carga un escenario."
- `InvalidOperationError` — `"started"`
  → "El grafo solo se puede editar antes de iniciar la simulación."
- `InvalidDataError` — nombre de la clave que falta en `data` (`"x"`, `"walk_time"`...)
  → "Falta el valor {dato}."
- **`add_...`** — `InvalidDataError` — el `id`, `a` o `b` que no es texto. **Los ids que crea el front
  deben ser texto** (`"1"`, no `1`).
  → "Los ids deben ser texto: {dato}."
- **`remove_elevated_vertex`** — `InvalidOperationError` — id de la base
  → "La base no se puede quitar."
- **`remove_...`** — `NotFoundError` — id del vértice o de la arista
  → "No existe {dato}."
- **`add_...`** — los mismos errores de **Grafos**, **Grafo elevado** y **Grafo del laberinto** de abajo
  (datos inválidos, id repetido, arista hacia un vértice que no existe, segunda base, entrada o salida).

**Al iniciar la simulación** (el chequeo previo, `prepare_start()`, lo llama `start()`; si falla, no inicia):

- `InvalidOperationError` — `"entrance"` o `"exit"` (solo si se editó el grafo)
  → "El laberinto no tiene {dato}: agrégala antes de iniciar."
- `NotFoundError` — id de la salida (solo si se editó el grafo)
  → "No hay camino de la entrada a la salida {dato}."
- `InvalidOperationError` — `"towers"`
  → "No hay ninguna torre: ningún candidato alcanzable vigila el laberinto."
- Además, los mismos errores de `plan_defense()` si hay que recalcular la propuesta.

### Los que te llegarán cuando `Simulation` tenga más acciones

Existen en el backend. Los de grafos ya pueden salir desde `load_scenario`; el resto aparecerá durante el juego.

**Grafos (GE y GM)**

- **`add_vertex`** — `InvalidDataError` — id del vértice
  → "Vértice repetido: {dato}."
- **`add_edge`** — `InvalidDataError` — id de la arista
  → "Arista repetida o que une un vértice consigo mismo: {dato}."
- **`add_edge`, `get_vertex`** — `NotFoundError` — id del vértice
  → "No existe el vértice {dato}."
- **`get_edge`** — `NotFoundError` — id de la arista
  → "No existe la arista {dato}."
- **`enable_edge`** — `InvalidOperationError` — id de la arista
  → "La arista {dato} ya estaba activa."
- **`disable_edge`** — `InvalidOperationError` — id de la arista
  → "La arista {dato} ya estaba desactivada."

**Grafo elevado (GE)**

- **`add_vertex`** — `InvalidDataError` — id del vértice
  → "Vértice de GE inválido: {dato} (coordenadas, tipo, radio o altura)."
- **`add_vertex`** — `InvalidOperationError` — id del vértice
  → "Ya existe una base; {dato} no puede ser otra."
- **`add_edge`** — `InvalidDataError` — id de la arista
  → "Arista de GE inválida: {dato} (tiempos o resistencia del puente)."
- **`get_base`** — `NotFoundError` — `"base"`
  → "El escenario no tiene base."

**Grafo del laberinto (GM)**

- **`add_vertex`** — `InvalidDataError` — id del vértice
  → "Vértice de GM inválido: {dato} (coordenadas o tipo)."
- **`add_vertex`** — `InvalidOperationError` — id del vértice
  → "Ya existe una entrada o una salida; {dato} sobra."
- **`add_edge`** — `InvalidDataError` — id de la arista
  → "Corredor inválido: {dato} (largo o velocidad)."
- **`get_entrance`** — `NotFoundError` — `"entrance"`
  → "El laberinto no tiene entrada."
- **`get_exit`** — `NotFoundError` — `"exit"`
  → "El laberinto no tiene salida."

**Soldier y Machine**

- **`Soldier(...)`** — `InvalidDataError` — id del soldado
  → "Tipo o estado de soldado inválido."
- **`Machine(...)`** — `InvalidDataError` — id de la máquina
  → "Tipo de máquina inválido: {dato}."
- **`Machine.take_damage`** — `InvalidDataError` — id de la máquina
  → "El daño debe ser mayor que 0."
- **`Machine.take_damage`** — `InvalidOperationError` — id de la máquina
  → "La máquina {dato} ya está destruida."

**Tower**

- **`reserve`** — `InvalidOperationError` — id del soldado
  → "El soldado {dato} ya está o va hacia esa torre."
- **`reserve`** — `InvalidOperationError` — id del vértice de la torre
  → "La torre {dato} está llena."
- **`cancel_reservation`** — `NotFoundError` — id del soldado
  → "El soldado {dato} no tenía reserva."
- **`arrive`** — `InvalidOperationError` — id del soldado
  → "El soldado {dato} no tenía cupo reservado."
- **`remove_soldier`** — `NotFoundError` — id del soldado
  → "El soldado {dato} no está en la torre."

**Transportes**

- **`check_load`** (todos) — `InvalidDataError` — la cantidad
  → "Cantidad de soldados inválida para ese transporte."
- **`Foot.duration`** — `InvalidOperationError` — id de la arista
  → "No se puede ir a pie por {dato}."
- **`Motorcycle.duration`** — `InvalidOperationError` — id de la arista
  → "No se puede ir en moto por {dato}."
- **`Helicopter(...)`** — `InvalidDataError` — id del helicóptero
  → "Helicóptero inválido: {dato} (costo, velocidad o usos)."
- **`Helicopter.use`** — `InvalidOperationError` — id del helicóptero
  → "El helicóptero {dato} no puede volar (sin usos o no disponible)."

---

## 6. Métodos de acción de `Simulation`

### Listos

- **`load_scenario(data)`** — recibe el dict del JSON ya leído y reemplaza todo: grafos, soldados iniciales en la base, helicópteros en la base, convoy en la entrada, torres vacías, presupuesto disponible = `initial_budget`, reservado = 0, reloj en 0, `get_result()` en `None`, sin vuelos, traslados ni reconstrucciones. Además calcula la ruta inicial del convoy (`get_convoy_route()`); si no hay camino de la entrada a la salida, rechaza toda la carga. Solo antes de empezar. Si algo falla, no cambia nada.
- **`set_rebuild_soldiers(n)`** — fija cuántos soldados salen de la base a reconstruir un puente. Solo antes de empezar; `n` entero ≥ 1.

- **`plan_defense()`** — calcula la propuesta de defensa: el árbol a pie desde la base (Prim) y las
  torres que más corredores vigilan (hasta `max_towers`). Crea las torres de inmediato, así que ya
  puedes mandarles soldados antes de iniciar. Se puede llamar de nuevo antes de iniciar: las torres
  que siguen se conservan con sus soldados; si una torre desaparece, sus soldados presentes vuelven
  a la base y las órdenes hacia ella se cancelan, incluidos los traslados y vuelos que iban a esa
  torre (el soldado vuelve al lugar de donde salía; ver "Qué pasa con cada edición").
  Lo que calcula se lee con `get_proposal()`.
- Al iniciar, la propuesta se recalcula solo si nunca se pidió o si `proposal_outdated` es `True`.
  Sin ninguna torre no se puede iniciar.

#### Editar el grafo (solo antes de iniciar)

`data` es un dict con las mismas claves de un vértice o arista del JSON (ver `docs/esquema_json.md`).
Para cambiar un dato (un peso, un tipo, la entrada...), quita el elemento y vuelve a agregarlo.

- **`add_elevated_vertex(data)`**, **`add_elevated_edge(data)`** — agregan a GE.
- **`add_maze_vertex(data)`**, **`add_maze_edge(data)`** — agregan a GM.
- **`remove_elevated_vertex(id)`**, **`remove_maze_vertex(id)`** — quitan el vértice y todas sus aristas.
  La base no se puede quitar. La entrada y la salida sí: al iniciar se exige una de cada y un camino.
- **`remove_elevated_edge(id)`**, **`remove_maze_edge(id)`** — quitan la arista.

Qué pasa con cada edición que sale bien:

- Se cancelan **todas** las órdenes pendientes: reservas en torres, traslados a pie o en moto y vuelos
  de helicóptero. Como todavía no se ha iniciado, nadie se había movido:
  - el soldado vuelve al lugar de donde salía (`status` `"base"`, `"tower"` o `"helipad"`). Si salía de una
    torre que ya no existe o está llena, o de un helipuerto que se quitó, vuelve a la base;
  - se liberan los cupos reservados en la torre destino;
  - en un vuelo, el dinero reservado vuelve a `available`, el helicóptero queda libre donde estaba y el uso
    no se gasta.
- Si se quitó un vértice con torre, sus soldados presentes vuelven a la base y la torre desaparece.
- Si se quitó un helipuerto donde había helicópteros, pasan al helipuerto más cercano a la base (o a la base
  si no queda ninguno). `preview_edit` no los lista: solo avisa de soldados.
- `proposal_outdated` y `route_outdated` quedan en `True`. La propuesta que tenías ya no es la
  actual: **vuelve a llamar `plan_defense()`** para ver la nueva (si no, se recalcula al iniciar).
  La ruta del convoy se recalcula al iniciar.

**Aviso antes de confirmar:** `preview_edit(vertex_id=None)` no cambia nada y dice a quién afectaría
la edición. Pasa el id del vértice si vas a quitar uno.

```python
preview = game.preview_edit(vertex_id)   # o game.preview_edit() para otras ediciones
if preview["cancelled_orders"] or preview["back_to_base"]:
    ok = ask_user("Se cancelarán las órdenes de " + str(preview["cancelled_orders"]) +
                  " y volverán a la base " + str(preview["back_to_base"]) + ". ¿Continuar?")
    if not ok:
        return
try:
    game.remove_elevated_vertex(vertex_id)
except ProjectError as error:
    show_message(type(error).__name__, error.args[0])
```

- `"cancelled_orders"`: ids de los soldados con orden pendiente: reservados en torres, en traslados o en
  vuelos (todas se cancelan).
- `"back_to_base"`: ids de los soldados presentes en la torre de `vertex_id` (si tiene torre) y de los
  soldados parados en ese vértice si es un helipuerto (status `"helipad"`). Al quitarlo, todos vuelven a
  la base (status `"base"`).
- **`game.route_outdated`** → `True` si se editó el grafo: la ruta de `get_convoy_route()` es la vieja
  hasta que se inicie. Solo lectura.

### Reloj lógico (Fab)

- **`start()`** — inicia la simulación. Pide un escenario cargado y `set_rebuild_soldiers(n)` antes. Solo una vez.
  Antes de arrancar recalcula la ruta del convoy si se editó el grafo y la propuesta de defensa si no existe o
  está vieja (`prepare_start()`); sin ninguna torre no inicia.
- **`update(dt)`** — llámalo en **cada frame** con los segundos reales del frame. Con Pygame:

```python
clock = pygame.time.Clock()
while running:
    dt = clock.tick(60) / 1000    # tick devuelve milisegundos: pásalo a segundos
    game.update(dt)               # antes de start() o con el juego terminado no hace nada
    draw(game)
```

  Por dentro el reloj avanza en pasos fijos de 0,1 s, así que el resultado es el mismo con cualquier FPS.
  `get_clock()` sube de 0,1 en 0,1.
- **`is_running()`** → `True` si ya inició y todavía no hay resultado.
- Al llegar a `get_time_limit()` segundos (300) sin derrota, `get_result()` pasa a `"victory_resistance"` y el reloj se detiene.
  Para jugar otro escenario, crea otro `Simulation()`.

### Compra de soldados y presupuesto (Fab)

- **`buy_soldier(soldier_type)`** → id del soldado nuevo (`"infantry_2"`...). `soldier_type` es `"infantry"`,
  `"sniper"` o `"artillery"`. El soldado aparece en la base y su costo (100, 300 o 500) sale del
  presupuesto disponible. Se puede comprar antes y durante la batalla; no con la partida terminada.

```python
try:
    new_id = game.buy_soldier("sniper")
except ProjectError as error:
    show_message(type(error).__name__, error.args[0])
```

- **`get_budget()`** → `{"available", "reserved"}`:
  - `available`: lo que se puede gastar ya.
  - `reserved`: dinero apartado para vuelos de helicóptero autorizados que aún no terminan (tarea 6).
    No se puede usar para comprar.
- Cada máquina destruida suma su recompensa (tank 150, truck 100, robot 50) al disponible, una sola vez.

### Combate (Fab)

El combate es **automático**: ocurre dentro de `update(dt)`, no hay que llamar nada. Lo que el front ve cambiar:

- `Machine.current_hp` baja y `is_alive()` pasa a `False` cuando una máquina es destruida.
- `get_budget()["available"]` sube con la recompensa de cada máquina destruida (una sola vez).

Reglas, por si quieres explicarlas en pantalla:

- Solo atacan los soldados **presentes** en una torre (`Tower.soldiers`); los que van en camino no.
- Un soldado ataca desde el paso siguiente a su llegada y luego cada: infantería 1 s, francotirador 2 s, artillero 5 s.
- Infantería y francotirador atacan a la máquina viva con menos vida (empate: menor id en orden de texto).
  El artillero daña a todas las vivas a su alcance.
- Si no hay máquinas a su alcance, el soldado espera listo y dispara en cuanto el convoy entre.

Para **dibujar el alcance** de un soldado (un círculo alrededor de la torre):

```python
from backend.model.stats import effective_range

tower_vertex = positions_by_id[tower.vertex_id]        # el Vertex de GE de la torre
reach = effective_range(soldier.base_range, game.parameters["beta"], tower_vertex.height)
draw_circle(tower_vertex.x, tower_vertex.y, reach)
```

### Movimiento del convoy (Fab)

El convoy se mueve **solo** dentro de `update(dt)`, desde el primer paso de la batalla. Cada corredor tarda
`longitud / velocidad` segundos y no cambia de dirección a mitad de camino. En cada intersección elige el
siguiente corredor con el peligro de ese momento (navegación reactiva de Val); no vuelve al vértice de donde
vino salvo que sea su única salida. Lo que planea hacer se lee con `get_current_convoy_route()`.

- **`get_convoy_position()`** → `(x, y)` del convoy **ahora mismo**, también en medio de un corredor (en línea
  recta entre sus extremos). `None` sin escenario. Úsalo para dibujar el convoy en cada frame.
- `convoy.current_vertex_id` es el último vértice al que **llegó** (mientras recorre un corredor sigue siendo
  el de salida del corredor); `convoy.previous_vertex_id` es el anterior.
- Las torres atacan según esa posición real.

```python
pos = game.get_convoy_position()
if pos is not None:
    draw_convoy(pos[0], pos[1])
```

### Helicópteros (Fab)

- **`send_helicopter(helicopter_id, soldier_ids, pickup_id, destination_id)`** — ordena un vuelo con 1 a 4
  soldados (lista de ids). Antes o durante la batalla; no con la partida terminada.
  - **Recogida** (`pickup_id`): la base, una torre construida o un helipuerto. Los soldados deben estar ahí y
    libres (`status` `"base"`, `"tower"` o `"helipad"`). Si el helicóptero está en otro lugar, primero vuela vacío
    hasta la recogida.
  - **Destino** (`destination_id`): una torre construida o un helipuerto.
  - Al ordenarlo: se reserva el costo (sale de `available` y pasa a `reserved`), se gasta un uso, el helicóptero
    queda ocupado (`available = False`) y los soldados suben de inmediato (`status = "transit"`; si estaban en una
    torre dejan su cupo y de atacar).
  - Al llegar a una **torre** bajan los que quepan (cuenta las reservas). Los demás van a la torre con espacio
    más cercana (empate: menor id).
  - A un **helipuerto** bajan todos y quedan con `status = "helipad"`.
  - Al terminar el reparto, el helicóptero vuela al **helipuerto más cercano a donde terminó** (empate: menor
    id); si no hay helipuertos, a la base. Al llegar ahí se gasta el dinero reservado y queda libre.
  - Si quedaron soldados que no cupieron en ninguna torre, bajan en ese helipuerto y **caminan solos a la
    base**: el backend les crea un traslado a pie por soldado. El front los ve como un traslado a pie normal
    (en `game.trips`, `status = "transit"`, posición con `get_soldier_position`). Si no hay camino a pie del
    helipuerto a la base, el helicóptero los lleva volando a la base, los deja ahí (`status = "base"`) y luego
    va al helipuerto más cercano a la base.
  - Todo el viaje cuenta como un solo uso.
- **`get_helicopter_position(helicopter_id)`** → `(x, y)` ahora mismo, también en pleno vuelo. Para dibujarlo.
- **`get_helicopter_passengers(helicopter_id)`** → lista de ids de los soldados a bordo (`[]` si no vuela).

```python
try:
    game.send_helicopter("helicopter_1", ["infantry_1", "sniper_1"], "B", "T1")
except ProjectError as error:
    show_message(type(error).__name__, error.args[0])

for heli in game.get_helicopters():
    x, y = game.get_helicopter_position(heli.id)
    draw_helicopter(x, y, game.get_helicopter_passengers(heli.id))
```

### Traslados a pie y en moto (Fab)

Gratis. Los soldados salen del lugar donde están (base, torre o helipuerto) y deben estar libres
(`status` `"base"`, `"tower"` o `"helipad"`). El destino puede ser la base, una torre construida o un helipuerto,
distinto del origen. La ruta es la de menor tiempo para ese medio y evita los puentes destruidos.

- **`send_on_foot(soldier_id, destination_id)`** → id del traslado (`"trip_1"`...). Un soldado.
- **`send_by_motorcycle(soldier_ids, destination_id)`** → id del traslado. Lista con 1 o 2 soldados que estén
  en el mismo lugar; viajan juntos.
- Al salir quedan en `"transit"` (si estaban en una torre dejan su cupo y de atacar). Si el destino es una torre,
  debe tener cupo para **todos** (cuenta reservas) y se reserva al salir; si no, error.
- Al llegar: en una torre quedan presentes (atacan desde el paso siguiente); en la base, `"base"`; en un
  helipuerto, `"helipad"`.
- **`get_soldier_position(soldier_id)`** → `(x, y)` del soldado ahora mismo: en el camino si va por tierra,
  con el helicóptero si va volando, o en su vértice si está quieto. Úsalo para dibujar a todos los soldados.

```python
try:
    game.send_by_motorcycle(["infantry_1", "infantry_2"], "T2")
except ProjectError as error:
    show_message(type(error).__name__, error.args[0])

for soldier in game.get_soldiers():
    x, y = game.get_soldier_position(soldier.id)
    draw_soldier(x, y, soldier.soldier_type, soldier.status)
```

### Puentes dinámicos (Fab)

Todo es **automático** dentro de `update(dt)`; no hay métodos de acción nuevos.

- Cada **moto** que termina de cruzar un puente le resta 1 a `Edge.current_resistance` (una vez por moto, lleve
  1 o 2 soldados). A pie no desgasta.
- En 0 el puente se **destruye**: `Edge.enabled = False`. Nadie empieza a cruzarlo, pero quien ya iba cruzando
  termina.
- **Reconstrucción:** la hacen los N soldados (los de `set_rebuild_soldiers(n)`) libres en la base; quedan con
  `status = "rebuilding"` (siguen en la base) y tarda `rebuild_base_time / N` segundos. Si no hay N libres, el
  puente espera en una cola y empieza en cuanto los haya. Al terminar: `enabled = True`, resistencia al máximo
  y los soldados vuelven a `"base"`.
- Los soldados que iban a usar el puente caído **recalculan su ruta** desde el siguiente vértice. Si no hay otra,
  se **detienen** ahí (siguen en `"transit"`) y reintentan cuando se reconstruya un puente.

Lecturas nuevas (no cambian nada):

- **`get_rebuilds()`** → lista de dicts `{"edge_id", "time_left", "soldiers"}` de los puentes en reconstrucción.
- **`get_rebuild_queue()`** → lista de ids de puentes destruidos que esperan soldados.
- **`get_stopped_soldiers()`** → lista de tuplas `(soldier_id, vertex_id)` de los soldados detenidos sin ruta.

```python
for e in game.get_elevated_edges():
    if e.is_bridge:
        color = RED if not e.enabled else GREEN
        draw_line(positions[e.a], positions[e.b], color)
        draw_text(f"{e.current_resistance}/{e.max_resistance}")

for item in game.get_rebuilds():
    show_text(f"Reconstruyendo {item['edge_id']}: faltan {item['time_left']:.1f} s")
```

### Fin de la partida (Fab)

Se decide solo, dentro de `update(dt)`. Mientras se juega `get_result()` es `None`; al terminar vale:

- **`"victory_elimination"`** — todas las máquinas del convoy fueron destruidas.
- **`"defeat"`** — el convoy llegó a la salida con al menos una máquina viva.
- **`"victory_resistance"`** — pasaron 300 s sin que el convoy llegara a la salida.

Si dos cosas pasan en el mismo instante se resuelven en este orden: ataques → salida → tiempo. Por ejemplo,
si la última máquina muere justo al llegar a la salida, es victoria por eliminación.

Al terminar, `get_clock()` queda congelado en el instante del final, `is_running()` es `False`, `update()` ya
no hace nada y `buy_soldier()` da error. Para jugar otra vez, crea otro `Simulation()`.

```python
result = game.get_result()
if result is not None:
    show_end_screen(result, game.get_clock())
```

### Pendientes

Los nombres exactos se definen cuando se programen; aquí se actualizan.

- Nada por ahora.
