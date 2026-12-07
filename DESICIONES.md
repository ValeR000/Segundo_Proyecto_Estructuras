# DESICIONES — Segundo_Proyecto_Estructuras

> Todas las decisiones del proyecto, con fecha, motivo, alternativas descartadas y qué afectan.
> Sirve para justificarlas más adelante. Decisiones del equipo. Las de Fab van en
> `docs/fab/DESICIONES_F.md` (D109).

---

## 1. Decisiones tomadas

### D1 — El frontend importa el backend directamente
- **Fecha:** 2026-11-25 (registrada; tomada antes por el equipo)
- **Decisión:** La interfaz en Pygame importa los módulos de Python del backend como
  paquetes normales. No hay API, servidor ni comunicación por red.
- **Motivo:** Es una app de escritorio de un solo proceso. Llamar funciones directamente
  es lo más simple, rápido y fácil de depurar.
- **Alternativas descartadas:**
  - *API REST (Flask/FastAPI):* agrega un servidor, serialización y latencia sin ningún
    beneficio para una app local; más complejidad para el equipo.
  - *Sockets / procesos separados:* sincronización innecesaria del reloj lógico entre procesos.
- **Afecta:** `frontend/` (importa desde `backend/`), diseño de la interfaz pública del
  backend (debe exponer clases/funciones claras para que el front consulte el estado).

### D2 — Nombres de carpetas, archivos y código en inglés
- **Fecha:** 2026-11-25 (registrada; tomada antes por el equipo)
- **Decisión:** Todo identificador (carpetas, archivos, clases, métodos, variables) va en inglés.
- **Motivo:** Convención estándar en programación; evita mezclar idiomas y problemas con
  tildes/ñ en nombres de archivos e identificadores.
- **Alternativas descartadas:**
  - *Español:* mezcla con palabras clave y librerías en inglés; riesgo con caracteres especiales.
  - *Mixto:* inconsistente y difícil de mantener entre tres personas.
- **Afecta:** todo el repositorio.

### D3 — Comentarios del código en inglés
- **Fecha:** 2026-11-25 (registrada; tomada antes por el equipo)
- **Decisión:** Comentarios y docstrings en inglés.
- **Motivo:** Requisito explícito del entregable; además es coherente con D2.
- **Alternativas descartadas:**
  - *Comentarios en español:* incumple el requisito del entregable.
- **Afecta:** todos los archivos `.py` (backend, frontend, tests).
- **Nota:** La documentación en `docs/` (manuales, reporte de IA) no está cubierta por esta
  regla; su idioma está en Decisiones pendientes.
- **Modificada por D17:** durante el desarrollo los comentarios van en español; se traducen
  al inglés al final.

### D4 — Sin NetworkX ni librerías de algoritmos de grafos; POO propia
- **Fecha:** 2026-11-25 (registrada; tomada antes por el equipo)
- **Decisión:** Grafos y algoritmos se implementan desde cero con clases propias
  (`Vertex`, `Edge`, `Graph`). Las mismas clases sirven para GE y GM.
- **Motivo:** El objetivo del curso es implementar las estructuras y algoritmos; usar una
  librería que los resuelva invalida el trabajo.
- **Alternativas descartadas:**
  - *NetworkX / igraph / scipy.sparse.csgraph:* prohibidas porque resuelven los algoritmos.
  - *Matriz de adyacencia pura sin clases:* incumple el requisito de POO y dificulta guardar
    atributos (coordenadas, peso, desgaste de puentes, peligro).
- **Afecta:** `backend/graphs/`, `backend/algorithms/`, `backend/structures/`, `tests/`.

### D5 — Separación de lógica, algoritmos e interfaz
- **Fecha:** 2026-11-25 (registrada; tomada antes por el equipo)
- **Decisión:** El backend nunca importa nada del frontend. Los algoritmos son funciones
  que reciben un grafo y se pueden probar sin Pygame.
- **Motivo:** Permite probar algoritmos de forma aislada, trabajar en paralelo
  (back y front) y evita dependencias circulares.
- **Alternativas descartadas:**
  - *Lógica mezclada en el bucle de Pygame:* imposible de testear sin abrir la ventana y
    acopla el trabajo de Serg con el de Val/Fab.
  - *Algoritmos como métodos de `Graph`:* engorda la clase y mezcla estructura con algoritmo;
    se prefiere funciones independientes en `algorithms/`.
- **Afecta:** dirección de imports (`frontend → backend`, nunca al revés), `tests/`.

### D6 — Estructura de carpetas
- **Fecha:** 2026-11-25
- **Decisión:** Se adopta esta estructura:
  - `scenarios/` — los 2 escenarios JSON requeridos. Separados del código porque son datos
    que el usuario elige al cargar.
  - `docs/` — manual de usuario, manual técnico, esquema del JSON y reporte de uso de IA.
    Agrupa todos los entregables no-código.
  - `backend/graphs/` — clases `Vertex`, `Edge`, `Graph`. Una sola implementación para GE y GM
    (D4), así los algoritmos funcionan igual en ambos.
  - `backend/structures/` — estructuras auxiliares (cola de prioridad, cola de eventos).
    Separadas porque las usan tanto los algoritmos (Dijkstra, Prim) como la simulación (eventos).
  - `backend/algorithms/` — BFS, DFS, MST, Dijkstra, etc., como funciones que reciben un grafo.
    Aisladas para testearlas sin dominio ni Pygame (D5).
  - `backend/model/` — entidades del dominio (torre, soldado, máquina, convoy, helicóptero,
    escenario). Separan "qué existe en el juego" de "cómo se calcula".
  - `backend/loader/` — lee y valida el JSON y construye GE y GM. Un único punto de entrada
    de datos externos; si el formato cambia, solo cambia aquí.
  - `backend/simulation/` — reloj lógico, movimiento, combate, puentes, presupuesto y
    condiciones de fin. Orquesta modelo + algoritmos en el tiempo.
  - `frontend/` — interfaz Pygame, vacía por ahora; Serg la organiza.
  - `tests/` — tests de algoritmos que corren sin Pygame.
- **Motivo:** Refleja la separación de responsabilidades (D5) y permite repartir trabajo
  por carpeta sin pisarse.
- **Alternativas descartadas:**
  - *Estructura plana (todo en la raíz):* difícil de navegar y repartir entre tres personas.
  - *Algoritmos dentro de `graphs/`:* mezcla estructura y algoritmo (ver D5).
  - *Subcarpetas dentro de `frontend/` desde ya:* se deja a criterio de Serg.
- **Afecta:** todo el repositorio. Cada carpeta vacía lleva `.gitkeep` porque Git no versiona
  carpetas vacías.

### D7 — `.gitignore` inicial
- **Fecha:** 2026-11-25
- **Decisión:** Ignorar `CLAUDE.md`, `venv/`, `__pycache__/`, `.env`.
- **Motivo:** `CLAUDE.md` es memoria local de Claude (pedido de Val); `venv/` y
  `__pycache__/` son artefactos locales; `.env` puede contener datos sensibles.
- **Alternativas descartadas:** versionar `CLAUDE.md` — Val decidió mantenerlo local.
- **Afecta:** raíz del repo; Fab y Serg no verán este archivo en el repo.

> D8–D16: decisiones de Val para la **Fase 2 — Modelo del grafo** (registradas 2026-11-27).

### D8 — Representación: lista de adyacencia con objetos `Edge` compartidos
- **Fecha:** 2026-11-27
- **Decisión:** Cada vértice guarda una lista de objetos `Edge`. Como el grafo es no dirigido,
  el MISMO objeto `Edge` se guarda en la lista de ambos extremos (una arista, dos referencias).
- **Motivo:** Un cambio en la arista (resistencia, `enabled`) se ve desde los dos lados sin
  sincronizar copias; buscar vecinos es directo.
- **Alternativas descartadas:**
  - *Matriz de adyacencia:* V² de memoria; una celda no guarda varias propiedades ni la
    identidad de la arista.
  - *Lista de aristas sola:* buscar vecinos obliga a recorrer todas las aristas.
- **Afecta:** `backend/graphs/` (`Vertex`, `Edge`, `Graph`), todos los algoritmos.

### D9 — Clase base `Graph` con subclases `ElevatedGraph` (GE) y `MazeGraph` (GM)
- **Fecha:** 2026-11-27
- **Decisión:** Una base `Graph` y dos subclases. Siempre no dirigido: no existe el parámetro
  `directed`.
- **Motivo:** Código común en la base; cada grafo puede tener sus métodos propios.
- **Alternativas descartadas:**
  - *Una sola clase `Graph`:* sin lugar para métodos propios de cada grafo.
  - *Dos clases separadas:* código duplicado.
- **Afecta:** `backend/graphs/`, loader, simulación.

### D10 — Un solo `Vertex` y un solo `Edge` para ambos grafos
- **Fecha:** 2026-11-27
- **Decisión:** Las mismas clases sirven para GE y GM; los atributos que no aplican quedan en `None`.
- **Motivo:** Simplicidad; los algoritmos trabajan igual sobre ambos grafos.
- **Alternativas descartadas:** *Subclases de vértice y arista por grafo.*
- **Afecta:** `backend/graphs/`.

### D11 — Aristas deshabilitadas con `enabled = False`
- **Fecha:** 2026-11-27
- **Decisión:** La arista NUNCA sale de la lista de adyacencia; `neighbors()` la salta.
  Al reconstruirse, `enabled = True`.
- **Motivo:** No se pierde la arista ni sus datos; reconstruir es cambiar un booleano.
- **Alternativas descartadas:** *Sacarla de la lista y guardarla aparte.*
- **Afecta:** `Edge`, `Graph.neighbors()`, algoritmos, simulación de puentes.

### D12 — Puente como atributos de `Edge`
- **Fecha:** 2026-11-27
- **Decisión:** `Edge` tiene `is_bridge`, `max_resistance` y `current_resistance`.
- **Motivo:** Un puente no tiene un comportamiento distinto al de una arista.
- **Alternativas descartadas:** *Una clase `Bridge` propia.*
- **Afecta:** `Edge`, simulación de puentes.

### D13 — Atributos explícitos en `Vertex`: `x`, `y`, `vertex_type`
- **Fecha:** 2026-11-27
- **Decisión:** `Vertex` tiene atributos explícitos. El nombre era `kind`; se cambió a
  `vertex_type` porque `kind` se confundía con el tipo de transporte. `vertex_type` es el tipo
  de lugar; los medios de transporte permitidos están en la arista (`walk_time` o `moto_time`
  en `None` = no permitido).
- **Motivo:** Atributos claros y autodocumentados.
- **Alternativas descartadas / futuras:** *Opción B (anotada para el futuro):* un atributo
  `value` con un diccionario.
- **Afecta:** `Vertex`, `Edge`, loader.

### D14 — `snake_case` y sin método `insert`
- **Fecha:** 2026-11-27
- **Decisión:** Nombres en `snake_case`. No existe `insert`: se usa `add_vertex` + `add_edge`.
- **Motivo:** Convención de Python; dos operaciones explícitas en vez de una ambigua.
- **Alternativas descartadas:** *Método `insert` genérico.*
- **Afecta:** `backend/graphs/` y todo código que construya grafos.

### D15 — Excepciones propias en `backend/errors.py`
- **Fecha:** 2026-11-27
- **Decisión:** Se adapta el sistema de errores del proyecto 1:
  - `ProjectError` (Val lo renombró desde `GraphProjectError`): base, para que el front pueda atraparlas todas.
  - `NotFoundError`: algo no existe (antes HTTP 404).
  - `InvalidOperationError`: operación no permitida en el estado actual (antes 409).
  - `InvalidDataError`: dato mal formado o fuera de rango (antes 422).
  El grafo y el modelo lanzan la excepción; el front (Pygame) la atrapa y muestra el mensaje;
  `loader/` validará el JSON más adelante. Si una operación falla, el estado NO se modifica.
- **Motivo:** Distinguir los tipos de error y darle al front un único punto de captura.
- **Alternativas descartadas:** *`KeyError`/`ValueError` de Python:* `ValueError` no distingue
  entre el caso 409 y el 422.
- **Afecta:** `backend/errors.py`, `backend/graphs/`, `backend/model/`, `backend/loader/`, `frontend/`.

### D16 — Punto de partida: clase Graph/Node anterior de Val
- **Fecha:** 2026-11-27
- **Decisión:** Se parte de la clase anterior de Val (dict de nodos + lista de adyacencia con
  tuplas `(vecino, peso)`). Se conserva el diccionario de vértices; las tuplas se reemplazan
  por objetos `Edge` (D8).
- **Motivo:** Reutilizar una base conocida por Val.
- **Alternativas descartadas:** *Mantener tuplas:* no guardan varias propiedades ni se
  comparten entre los dos extremos.
- **Afecta:** `backend/graphs/`.

### D17 — Comentarios en español y mínimos durante el desarrollo
- **Fecha:** 2026-11-27
- **Decisión:** Mientras se desarrolla, los comentarios van en ESPAÑOL y son mínimos:
  1. Una línea arriba del archivo: qué hace el archivo.
  2. Un comentario corto al lado de cada clase: qué hace la clase.
  Nada más: no se comenta cada línea ni cada método. Al final se traducen al inglés
  (requisito del entregable, D3). Los identificadores siguen en inglés (D2).
- **Motivo:** Que el equipo entienda el código rápido mientras trabaja, sin ruido; el
  requisito del entregable se cumple con la traducción final.
- **Alternativas descartadas:**
  - *Comentarios en inglés desde el principio (D3 original):* más lentos de leer y escribir
    para el equipo durante el desarrollo.
  - *Comentar cada método/línea:* ruido; el código debe ser simple y legible por sí solo.
- **Afecta:** todos los `.py` nuevos desde la Fase 2, Parte 2. Tarea pendiente al final:
  traducir todos los comentarios al inglés.
- **Nota:** `backend/errors.py` (Parte 1) se escribió antes de esta regla; Val lo editó
  después y no se tocó.

### D18 — Tipos de vértice (`vertex_type`)
- **Fecha:** 2026-11-27
- **Decisión:** GE usa `"base"`, `"tower_candidate"`, `"transit"` o `"helipad"`.
  GM usa `"entrance"`, `"exit"` o `None` (intersección normal).
- **Motivo:** Definido por Val en la Parte 2; amplía D13.
- **Alternativas descartadas:** ninguna registrada.
- **Afecta:** `Vertex`, validaciones del grafo (partes siguientes), loader.

### D19 — Los errores no llevan texto: solo el tipo y el dato que falló
- **Fecha:** 2026-11-27
- **Decisión:** El backend NO escribe mensajes en los errores. Solo lanza el tipo de error con
  el dato que falló, p. ej. `raise InvalidDataError(vertex.id)`. El front arma el mensaje para
  el usuario a partir del tipo de error y del dato.
- **Motivo:** Separar la lógica de la presentación; los textos para el usuario son
  responsabilidad de la interfaz.
- **Alternativas descartadas:** *Mensajes completos en el backend*
  (`raise InvalidDataError(f"Vertex id '{vertex.id}' already exists.")`).
- **Afecta:** todo el backend (Val cambia ella misma los `raise` que ya existen en `graph.py`;
  el código nuevo lo aplica desde la Parte 4) y `frontend/` (arma los mensajes).
- **Convención usada en la Parte 4:** el dato es el id del vértice o de la arista que falló;
  para un getter sin resultado (`get_base`, `get_entrance`, `get_exit`) es el nombre de lo que
  se buscaba (`"base"`, `"entrance"`, `"exit"`). En el modelo, `Soldier` lanza el error con el
  id del soldado.
- **Ampliación revertida (2026-11-29):** se pidió un comentario `# FRONT:` al lado de cada
  `raise`; ese mismo día se quitó (ver D37).

### D20 — Forma de entrega de cada parte
- **Fecha:** 2026-11-27
- **Decisión:** Claude NO muestra el código ni pruebas de escritorio/salidas de consola; Val
  abre y lee los archivos. Claude explica en lenguaje simple qué hace cada clase y cómo se
  comporta en los casos importantes (todo bien y cada caso de error).
- **Motivo:** Pedido de Val.
- **Afecta:** cómo se reporta cada parte.

> D21–D27: respuestas de Val a las preguntas abiertas de las Partes 3 y 4 (2026-11-29).

### D21 — Activar o desactivar una arista que ya está en ese estado es un error
- **Fecha:** 2026-11-29
- **Decisión:** `enable_edge` sobre una arista ya activa, o `disable_edge` sobre una ya
  desactivada, lanza `InvalidOperationError(edge_id)` y no cambia nada. La interfaz debe avisar que
  la arista ya estaba activa (o desactivada); el comentario `# FRONT:` que lo decía se quitó (D37).
- **Motivo:** Pedirlo dos veces indica un error de lógica (p. ej. reconstruir un puente que no
  está destruido); es mejor enterarse que ignorarlo en silencio. El dato es válido, pero el
  estado actual no permite la operación: por eso es `InvalidOperationError` (antes 409).
- **Alternativas descartadas:** *Ignorarlo en silencio (idempotente):* esconde errores de la
  simulación.
- **Afecta:** `Graph.enable_edge`, `Graph.disable_edge`, simulación de puentes, `frontend/`.

### D22 — No se permiten aristas de un vértice hacia sí mismo
- **Fecha:** 2026-11-29
- **Decisión:** Si `edge.a == edge.b`, `add_edge` lanza `InvalidDataError(edge.id)` y no agrega
  nada. La regla está en `Graph`, así aplica a GE y GM.
- **Motivo:** No sirve para moverse y casi seguro es un error del JSON. Es un dato mal
  formado, por eso `InvalidDataError` (antes 422).
- **Alternativas descartadas:** *Aceptarlas:* ensucian los vecinos y los algoritmos sin
  aportar nada.
- **Afecta:** `Graph.add_edge`, loader.

### D23 — En GE las coordenadas pueden valer 0
- **Fecha:** 2026-11-29
- **Decisión:** En GE las coordenadas deben ser finitas y **≥ 0** (antes > 0).
- **⚠ Se aparta del enunciado:** el enunciado dice "valores finitos positivos".
- **Motivo:** Facilidad para el front: en Pygame el origen (0, 0) es la esquina de la
  pantalla y es natural usarlo. *(Motivo dado por Val el 2026-11-29; pendiente que Val lo
  confirme como justificación definitiva frente al enunciado.)*
- **Alternativas descartadas:** *Estrictamente positivas (> 0):* rechazaría el origen de la
  pantalla sin ninguna ventaja.
- **Afecta:** `ElevatedGraph.add_vertex`, loader, `frontend/`.

### D24 — En GE se rechaza una arista sin ningún medio de transporte
- **Fecha:** 2026-11-29
- **Decisión:** Si `walk_time` y `moto_time` son ambos `None`, `add_edge` de GE lanza
  `InvalidDataError(edge.id)`.
- **Motivo:** No tiene sentido: no permitiría ningún medio terrestre (ni a pie ni en moto).
- **Alternativas descartadas:** *Aceptarla:* una arista inútil que confunde a los algoritmos.
- **Afecta:** `ElevatedGraph.add_edge`, loader.

### D25 — `_is_number` queda copiada en los dos grafos
- **Fecha:** 2026-11-29
- **Decisión:** La función `_is_number` se deja repetida en `EG.py` y `MG.py`.
- **Motivo:** Son dos líneas; moverla a otro módulo no vale la pena por ahora.
- **Alternativas descartadas:** *Moverla a un solo lugar (p. ej. `graph.py`).*
- **Afecta:** `backend/graphs/EG.py`, `backend/graphs/MG.py`.

### D26 — Archivo `DESICIONES.md` local con todas las decisiones
- **Fecha:** 2026-11-29
- **Decisión:** Todas las decisiones (tomadas y pendientes) viven EN DETALLE en
  `DESICIONES.md`, en la raíz, ignorado por Git (fecha, decisión, motivo, alternativas
  descartadas, qué afecta). Sirve para justificarlas más adelante. `CLAUDE.md` solo guarda
  una línea por decisión con la referencia a este archivo, más el Registro de cambios.
- **Motivo:** Pedido de Val: tener las justificaciones juntas y separadas de la memoria de Claude.
- **Alternativas descartadas:** *Dejarlas en `CLAUDE.md`.*
- **Afecta:** `DESICIONES.md`, `CLAUDE.md`, `.gitignore`.

### D27 — Archivos de los grafos renombrados a `EG.py` y `MG.py`
- **Fecha:** 2026-11-29 (cambio hecho por Val en el commit `3f06fec`)
- **Decisión:** `elevated_graph.py` → `backend/graphs/EG.py` y `maze_graph.py` →
  `backend/graphs/MG.py`. Las clases siguen llamándose `ElevatedGraph` y `MazeGraph`.
- **Motivo:** Decisión de Val (nombres cortos).
- **Afecta:** imports (`from backend.graphs.EG import ElevatedGraph`).

> D28–D36: reglas de código y decisiones del modelo (2026-11-29).

### D28 — Código simple, para alguien que está aprendiendo
- **Fecha:** 2026-11-29
- **Decisión:** Sin list comprehensions (un `for` normal y un `append` en líneas separadas).
  Preferir varios `if` cortos a una sola condición larga con `and`/`or`.
- **Motivo:** Que todo el equipo lea y entienda el código sin esfuerzo.
- **Alternativas descartadas:** *Código compacto (comprehensions, condiciones largas).*
- **Afecta:** todo el código nuevo.
- **Aclaración de Val (2026-11-29):** la regla se mantiene: se prefieren `if` cortos, pero
  si una condición con `and`/`or` queda clara y con buen formato, se usa, para no llenar el
  código de `if`. El código existente de Val NO se adapta.

### D29 — Soldados: una sola clase `Soldier` con `soldier_type` (M1)
- **Fecha:** 2026-11-29
- **Decisión:** Una clase `Soldier` con `soldier_type` (`"infantry"`, `"sniper"`, `"artillery"`).
  Sus estadísticas salen de una tabla de constantes. La diferencia del artillero (ataca a
  todos los que estén en su alcance) se resolverá con un `if` en el combate.
- **Motivo:** Los tres tipos solo cambian sus números; una clase basta.
- **Alternativas descartadas:** *Subclases `Infantry`/`Sniper`/`Artillery`:* tres clases casi iguales.
- **Afecta:** `backend/model/soldier.py`, `backend/model/stats.py`, simulación (combate).

### D30 — Máquinas: una sola clase `Machine` con `machine_type` (M2)
- **Fecha:** 2026-11-29
- **Decisión:** Una clase `Machine` con `machine_type` (`"tank"`, `"truck"`, `"robot"`) y su
  tabla de constantes.
- **Motivo:** Las máquinas se comportan igual; solo cambian sus números.
- **Alternativas descartadas:** *Subclases por tipo.*
- **Afecta:** `backend/model/` (máquina), `backend/model/stats.py`, simulación.

### D31 — Torre vs candidato; `watch_radius` y `height` en `Vertex` (M3)
- **Fecha:** 2026-11-29
- **Decisión:** Un candidato es un vértice de GE (un "lote") donde podría ir una torre; la
  torre (`Tower`) se crea solo en los candidatos que elija la fórmula S(p). El radio de
  vigilancia RV (`watch_radius`) y la altura z (`height`) son atributos de `Vertex`, en `None`
  si el vértice no es candidato. La torre guarda el id de su vértice y lee la altura de ahí.
  En GE, un `tower_candidate` debe tener `watch_radius` número > 0 y `height` número ≥ 0; los
  demás vértices deben tenerlos en `None` (si no, `InvalidDataError`).
- **Motivo:** El RV hace falta ANTES de que existan torres (para calcular S(p)), y la z es un
  dato del lugar que viene en el JSON junto con el candidato.
- **Alternativas descartadas:**
  - *z copiada dentro de `Tower`:* dato duplicado.
  - *RV y z en `Tower`:* obligaría a crear una torre por cada candidato.
- **Afecta:** `Vertex`, `ElevatedGraph.add_vertex`, `Tower` (futura), cálculo de S(p), loader.

### D32 — Transportes: base `Transport` con `Foot`, `Motorcycle`, `Helicopter` (M4)
- **Fecha:** 2026-11-29
- **Decisión:** Una base `Transport` con subclases `Foot`, `Motorcycle` y `Helicopter`. Cada
  una responde su capacidad, su costo y cómo calcula su duración. El convoy NO es un
  transporte: va aparte (D35).
- **Motivo:** Cada medio calcula distinto su duración; la herencia lo expresa sin `if` largos.
- **Alternativas descartadas:**
  - *A pie y moto como un simple valor de modo.*
  - *Una base común con el convoy:* comparten casi nada.
- **Afecta:** `backend/model/` (transportes), simulación (movimiento).

### D33 — Estadísticas fijas en el código (M5)
- **Fecha:** 2026-11-29
- **Decisión:** Las estadísticas de soldados y máquinas son constantes fijas en
  `backend/model/stats.py` (el enunciado las da como una tabla fija). El JSON solo dice cuántas
  máquinas hay de cada tipo.
  - Soldados (costo/daño/alcance base/frecuencia): infantry 100/10/5/1 · sniper 300/50/20/0.5 ·
    artillery 500/100/15/0.2.
  - Máquinas (vida máxima/recompensa): tank 200/150 · truck 100/100 · robot 50/50.
- **Motivo:** Es lo que pide el enunciado y lo más simple.
- **Alternativas descartadas (por ahora):** *Que el JSON cambie esos valores* → queda
  PENDIENTE, lo último si alcanza el tiempo.
- **Afecta:** `backend/model/stats.py`, `Soldier`, `Machine`, loader.

### D34 — Reconstrucción de puentes: N personas (M6)
- **Fecha:** 2026-11-29
- **Decisión:** Interpretación de Val de "ocupará a N personas" (enunciado, página 2, sección 3):
  - Todos los puentes son iguales.
  - N = cantidad de soldados que quedan inhabilitados mientras se reconstruye un puente.
    Es igual para todos los puentes.
  - El usuario elige N en el front antes de iniciar. El back solo recibe el número, valida que
    sea un entero ≥ 1 y no deja cambiarlo durante la simulación.
  - Tiempo de reconstrucción = tiempo base configurable / N.
  - Los soldados salen solo de la base. Al terminar, vuelven a la base.
  - Si no hay N soldados libres en la base, el puente espera caído (cola de puentes
    pendientes) hasta que los haya.
  - No viajan hasta el puente: solo quedan marcados como ocupados (`status = "rebuilding"`).
  - Se implementa en la fase de simulación, no ahora.
- **Motivo:** La interpretación más simple que cumple el enunciado sin cancelar viajes ni reservas.
- **Alternativas descartadas:**
  - *N y tiempo distintos por puente.*
  - *Sacar soldados de las torres o en tránsito:* cancelar viajes y reservas es complejo.
  - *Que los soldados se pierdan.*
  - *Que viajen hasta el puente.*
  - *Elegir N en el JSON.*
- **Afecta:** simulación (puentes, cola de puentes pendientes), `Soldier.status`, `frontend/`.

### D35 — Convoy: clase `Convoy` con máquinas, vértice actual y anterior (M7)
- **Fecha:** 2026-11-29
- **Decisión:** `Convoy` guarda la lista de máquinas, el vértice actual y el vértice anterior
  (este último hace falta para la regla de no retroceder).
- **Motivo:** El convoy y su posición van juntos; la regla de no retroceder necesita el anterior.
- **Alternativas descartadas:** *Solo una lista de máquinas, con la posición guardada en otro lado.*
- **Afecta:** `backend/model/` (convoy), simulación (ruta del convoy).

### D36 — `Soldier`: estados y constructor
- **Fecha:** 2026-11-29
- **Decisión:** `Soldier(id, soldier_type, location_id, status="base")`. `status` es `"base"`,
  `"tower"`, `"transit"` o `"rebuilding"`; `location_id` es el id del vértice donde está (`None`
  en tránsito). Un `soldier_type` o un `status` que no existan → `InvalidDataError(id)`. Las
  estadísticas se copian de la tabla al crear el soldado.
- **Motivo:** Un soldado nuevo aparece en la base (D34); validar el estado evita valores inventados.
- **Alternativas descartadas:** *Leer la tabla cada vez:* más código sin beneficio mientras la
  tabla sea fija (D33).
- **Afecta:** `backend/model/soldier.py`, simulación.

### D37 — Val documenta el código; Claude no agrega comentarios `# FRONT:`
- **Fecha:** 2026-11-29
- **Decisión:** Se quitan todos los comentarios `# FRONT:` y no se ponen más. Val es quien
  documenta. Claude solo agrega un comentario cuando algo es poco intuitivo, es una decisión
  o es muy complejo de entender a simple vista (además de la línea arriba del archivo y la de
  cada clase, D17).
- **Motivo:** El tipo de error y el dato que se lanza ya dicen qué pasó; el comentario repetía
  lo que el código muestra.
- **Alternativas descartadas:** *`# FRONT:` al lado de cada `raise`* (ampliación de D19 del
  mismo día, revertida).
- **Afecta:** todo el código; reemplaza la ampliación de D19 y el comentario mencionado en D21.

> D38–D40: modelo, Parte 2 (2026-11-29).

### D38 — `Tower`: cupos con soldados presentes y reservados
- **Fecha:** 2026-11-29
- **Decisión:** `Tower(vertex_id)`. `vertex_id` es el candidato donde está y sirve como id de la
  torre. Guarda `soldiers` (ids presentes) y `reserved` (ids en camino). Capacidad máxima
  `MAX_CAPACITY = 3`; cupos ocupados = presentes + reservados. Métodos:
  - `free_slots()`: cupos que quedan.
  - `reserve(id)`: si ese soldado ya tiene reserva o ya está presente →
    `InvalidOperationError(id)` (decisión de Val: no se permite); sin cupo →
    `InvalidOperationError(vertex_id)`.
  - `cancel_reservation(id)`: sin reserva → `NotFoundError(id)`.
  - `arrive(id)`: pasa de `reserved` a `soldiers`; sin reserva → `InvalidOperationError(id)`.
  - `remove_soldier(id)`: no estaba → `NotFoundError(id)`.
  La altura NO se guarda en `Tower`: se lee del `Vertex` del candidato (D31).
- **Motivo:** Reservar el cupo al salir evita que dos soldados en camino llenen de más la torre.
  `arrive` sin reserva es `InvalidOperationError` (el soldado existe, pero el estado no lo
  permite); cancelar o sacar a alguien que no está es `NotFoundError`.
- **Alternativas descartadas:** *Contar solo los presentes:* permitiría sobrellenar la torre
  con soldados en camino.
- **Afecta:** `backend/model/tower.py`, simulación (movimiento, helicóptero).

### D39 — `Machine`: vida y recompensa una sola vez
- **Fecha:** 2026-11-29
- **Decisión:** `Machine(id, machine_type)`. Guarda `current_hp` (empieza en la vida máxima de la
  tabla), `max_hp` y `reward` copiados de `MACHINE_STATS`. Un `machine_type` que no exista →
  `InvalidDataError(id)`. `is_alive()` = `current_hp > 0`. `take_damage(amount)` resta vida sin
  bajar de 0 y devuelve `True` SOLO en el ataque que la mata. Un daño de 0 o negativo →
  `InvalidDataError(id)` (decisión de Val: un daño negativo sumaría vida). Atacar una máquina ya muerta →
  `InvalidOperationError(id)`.
- **Motivo:** Devolver `True` solo en el golpe final hace que la recompensa se dé una sola vez;
  una máquina eliminada no recibe nuevos ataques.
- **Alternativas descartadas:** *Que el combate revise la vida antes y después:* repartiría la
  regla fuera de la máquina.
- **Afecta:** `backend/model/machine.py`, simulación (combate, presupuesto).

### D40 — `Convoy`: constructor y movimiento
- **Fecha:** 2026-11-29
- **Decisión:** `Convoy(machines, entrance_id)`. `current_vertex_id` empieza en la entrada de GM y
  `previous_vertex_id` en `None`. Métodos: `alive_machines()`, `is_destroyed()` y
  `move_to(vertex_id)` (el actual pasa a anterior y `vertex_id` a actual). El convoy NO decide su
  ruta: eso es de algoritmos y simulación.
- **Motivo:** Amplía D35; separa el estado del convoy de la lógica de rutas (D5).
- **Alternativas descartadas:** *Que el convoy calcule su propia ruta:* mezclaría modelo y algoritmo.
- **Afecta:** `backend/model/convoy.py`, simulación (ruta del convoy).

### D41 — Transportes: `Transport`, `Foot`, `Motorcycle`, `Helicopter`
- **Fecha:** 2026-11-29
- **Decisión:** Amplía D32. Las 4 clases van en `backend/model/transport.py`.
  - `Transport(capacity, cost)`: `check_load(amount)` exige un entero entre 1 y `capacity`; si no
    → `InvalidDataError(amount)`. Tiene `wears_bridges = False` por defecto.
  - `Foot`: capacidad 1, costo 0; `duration(edge)` = `edge.walk_time`; si es `None` →
    `InvalidOperationError(edge.id)`.
  - `Motorcycle`: capacidad 2, costo 0; `duration(edge)` = `edge.moto_time`; si es `None` →
    `InvalidOperationError(edge.id)`. `wears_bridges = True`; el desgaste real (restar
    resistencia, hacer caer el puente) se hace en la simulación.
  - `Helicopter(id, cost, speed, max_uses, location_id)`: capacidad 4; `uses = 0`,
    `available = True`. Valida `cost` número ≥ 0, `speed` número > 0 y `max_uses` entero ≥ 1;
    si no → `InvalidDataError(id)`. `duration(origen, destino)` = distancia euclidiana (x, y)
    / `speed` (vuela directo, sin aristas). `can_fly()` = disponible y con usos restantes.
    `use()` suma 1 uso; si no puede volar → `InvalidOperationError(id)`.
  - Un vuelo completo (con su reparto de excedentes y su regreso a la base) gasta UN solo uso;
    eso y el reparto los maneja la simulación.
- **Motivo:** Cada medio calcula distinto su duración; el padre concentra capacidad, costo y la
  validación de carga. `wears_bridges` está en el padre (en `False`) para que la simulación
  pregunte lo mismo a cualquier transporte sin revisar de qué clase es.
- **Alternativas descartadas:** *`wears_bridges` solo en `Motorcycle`:* obligaría a la simulación
  a revisar si el atributo existe. (Val aprobó tenerlo en el padre, 2026-11-29.)
- **Afecta:** `backend/model/transport.py`, simulación (movimiento, puentes, helicóptero).
- **Nota:** `_is_number` queda copiada también aquí (como en D25; Val confirmó dejarla así).

### D42 — La simulación es en 2D
- **Fecha:** 2026-11-29
- **Decisión:** Todas las distancias de la simulación se calculan en 2D (x, y). La distancia del
  helicóptero no usa la altura z.
- **Motivo:** Toda la simulación se contempla en 2D (decisión de Val).
- **Alternativas descartadas:** *Distancia 3D con la altura z en el vuelo del helicóptero.*
- **Afecta:** `Helicopter.duration`, simulación, cálculo de alcances.

### D43 — El front crea su propio `Simulation()` (S1)
- **Fecha:** 2026-11-30
- **Decisión:** El front crea su objeto en su main: `game = Simulation()`. No hay instancia global
  ni `state.py` como en el proyecto 1.
- **Motivo:** En Pygame hay un solo programa (no varios routers que compartan un objeto), y para
  cargar otro escenario basta con crear otro `Simulation()`.
- **Alternativas descartadas:** *`backend/state.py` con una instancia global.*
- **Afecta:** `backend/simulation/simulation.py`, `frontend/` (main).

### D44 — `Simulation` es el único punto de entrada del front al backend (S2)
- **Fecha:** 2026-11-30
- **Decisión:** El front solo usa el backend a través de los métodos de `Simulation`. Puede
  llamarlos, pero NO modifica su código. Si necesita algo nuevo, lo pide al equipo de backend.
- **Motivo:** Una sola puerta mantiene la separación back/front (D1, D5) y evita que el front
  cambie el estado del backend por su cuenta.
- **Afecta:** `backend/simulation/simulation.py`, `frontend/`.

### D45 — `Simulation` empieza como esqueleto: atributos y lecturas (S3)
- **Fecha:** 2026-11-30
- **Decisión:** `backend/simulation/simulation.py`, clase `Simulation`:
  - Atributos (vacíos, en 0 o `None`): `elevated_graph`, `maze_graph` (`None` hasta que exista el
    loader), `towers` (vertex_id → `Tower`), `soldiers` (id → `Soldier`), `helicopters`
    (id → `Helicopter`), `convoy`, `budget_available`, `budget_reserved`, `clock` (segundos,
    empieza en 0), `rebuild_soldiers` (el N de D34), `started` (`False`) y `result` (`None`,
    `"victory_elimination"`, `"defeat"` o `"victory_resistance"`).
  - Lecturas (no cambian nada): `get_elevated_vertices()`, `get_elevated_edges()`,
    `get_maze_vertices()`, `get_maze_edges()` (lista vacía si el grafo es `None`),
    `get_towers()`, `get_soldiers()`, `get_helicopters()` (listas de objetos), `get_convoy()`,
    `get_budget()` (dict `{"available", "reserved"}`), `get_clock()`, `get_result()`.
  - Única acción por ahora, `set_rebuild_soldiers(n)` (D34): si `started` →
    `InvalidOperationError(n)`; si `n` no es entero ≥ 1 → `InvalidDataError(n)`.
  - Los demás métodos de acción se hacen en la fase de simulación (ver Pendientes).
- **Motivo:** Que el front pueda empezar a dibujar ya.
- **Afecta:** `backend/simulation/`, `frontend/`.


> D46–D55: esquema del JSON y loader (J1–J10), pedidos por Val el 2026-11-30.

### D46 — El JSON se organiza por bloques (J1)
- **Fecha:** 2026-11-30
- **Decisión:** Seis bloques de primer nivel: `elevated_graph`, `maze_graph`, `convoy`, `soldiers`,
  `helicopters` y `parameters`. Todos obligatorios.
- **Motivo:** Cada bloque corresponde a una parte del sistema; el archivo se lee y se valida por partes
  y un error se ubica fácil.
- **Alternativas descartadas:** *Todo plano en el primer nivel:* mezcla datos de GE, GM, convoy y
  parámetros y obliga a prefijar claves para no chocar.
- **Afecta:** `backend/loader/loader.py`, `docs/esquema_json.md`, `scenarios/`.

### D47 — Base, candidatos, entrada y salida se marcan con `vertex_type` (J2)
- **Fecha:** 2026-11-30
- **Decisión:** No hay listas aparte de base, candidatos, entrada o salida: se marcan con el
  `vertex_type` de cada vértice (D18).
- **Motivo:** Un solo lugar para cada dato; `ElevatedGraph` y `MazeGraph` ya validan los tipos y la
  unicidad de base, entrada y salida.
- **Alternativas descartadas:** *Listas aparte (`"base": "B"`, `"candidates": [...]`):* el dato
  queda duplicado y puede contradecirse con el vértice.
- **Afecta:** loader, esquema.

### D48 — Vértices y aristas son objetos con nombres de clave (J3)
- **Fecha:** 2026-11-30
- **Decisión:** Cada vértice y arista es un objeto JSON con claves con nombre (`{"id": ..., "x": ...}`).
- **Motivo:** Se lee y se edita a mano sin recordar el orden; las claves coinciden con los
  atributos de `Vertex` y `Edge`.
- **Alternativas descartadas:** *Listas cortas posicionales (`["B", 0, 0, "base"]`):* más cortas,
  pero frágiles y difíciles de leer.
- **Afecta:** loader, esquema.

### D49 — Un medio no permitido se escribe como `null` explícito (J4)
- **Fecha:** 2026-11-30
- **Decisión:** Todas las claves son obligatorias. Lo que no aplica se escribe `null`
  (p. ej. `"moto_time": null`, `"watch_radius": null`). Una clave que falta →
  `InvalidDataError(nombre_de_la_clave)`.
- **Motivo:** Distingue "no se permite" de "se olvidó escribirlo".
- **Alternativas descartadas:** *Omitir la clave:* un error de tipeo pasaría como "no permitido".
- **Afecta:** loader, esquema.

### D50 — Helicópteros: una configuración más una cantidad (J5)
- **Fecha:** 2026-11-30
- **Decisión:** `"helicopters": {"count", "speed", "cost", "max_uses"}`. Todos los helicópteros son
  iguales y empiezan en la base. Ids generados: `helicopter_1`, `helicopter_2`...
- **Motivo:** El enunciado no distingue helicópteros entre sí.
- **Alternativas descartadas:** *Lista con valores por helicóptero:* más datos sin uso.
- **Afecta:** loader, `Simulation.load_scenario`, esquema.

### D51 — Si algo está mal, se rechaza toda la carga (J6)
- **Fecha:** 2026-11-30
- **Decisión:** El loader construye todo en variables temporales y lo entrega solo si todo salió
  bien. Si falla, lanza el error y el escenario actual de `Simulation` no cambia (como en el proyecto 1).
- **Motivo:** Nunca queda un escenario a medias.
- **Alternativas descartadas:** *Cargar lo bueno e ignorar lo malo:* el usuario jugaría un escenario
  distinto al que escribió sin enterarse.
- **Afecta:** loader, `Simulation.load_scenario`.

### D52 — El front abre el archivo y pasa un dict (J7)
- **Fecha:** 2026-11-30
- **Decisión:** El front abre el archivo, lo lee con `json` y le pasa el dict a
  `Simulation.load_scenario(data)`. Los errores de archivo (no existe, JSON mal escrito) los maneja el front.
- **Motivo:** El back no toca archivos ni rutas; el loader se prueba con dicts sin crear archivos.
- **Alternativas descartadas:** *Que el back reciba la ruta y abra el archivo.*
- **Afecta:** loader, `Simulation`, `frontend/`.

### D53 — "Unidades" del enunciado = soldados iniciales en la base (J8)
- **Fecha:** 2026-11-30
- **Decisión:** El bloque `soldiers` son los soldados con los que se empieza: aparecen en la base
  (`status = "base"`, `location_id` = id de la base) y son gratis (no gastan presupuesto).
- **Afecta:** loader, `Simulation.load_scenario`, presupuesto.

### D54 — Convoy y soldados: solo cantidades por tipo (J9)
- **Fecha:** 2026-11-30
- **Decisión:** `convoy` = `{"tank", "truck", "robot"}` y `soldiers` = `{"infantry", "sniper",
  "artillery"}`, cada uno un entero ≥ 0. Los ids se generan solos: `tank_1`, `tank_2`,
  `infantry_1`... El convoy necesita al menos una máquina en total → si no,
  `InvalidDataError("convoy")`.
- **Motivo:** Las máquinas y soldados de un mismo tipo son iguales; el JSON queda corto.
- **Alternativas descartadas:** *Cada uno con su id en el JSON.*
- **Afecta:** loader, esquema.

### D55 — El loader no revisa que exista camino entrada → salida (J10)
- **Fecha:** 2026-11-30
- **Decisión:** Esa verificación necesita un algoritmo de recorrido (BFS/DFS) y va en la Fase 3.
- **Motivo:** El loader solo valida forma y valores; los algoritmos van en `algorithms/` (D5).
- **Afecta:** loader, Fase 3.

### D56 — Detalles del loader y de `load_scenario`
- **Fecha:** 2026-11-30
- **Decisión:**
  - `backend/loader/loader.py`, función `build_scenario(data)`: devuelve un dict con
    `elevated_graph`, `maze_graph`, `convoy`, `soldiers` (id → `Soldier`), `helicopters`
    (id → `Helicopter`) y `parameters` (copia del bloque).
  - No repite las reglas de vértices y aristas: las validan `ElevatedGraph` y `MazeGraph`. Base,
    entrada y salida se revisan con `get_base()`, `get_entrance()` y `get_exit()`
    (`NotFoundError("base"/"entrance"/"exit")`).
  - Dato de cada error propio del loader: el nombre de la clave que falta o es inválida; si un
    bloque no es un objeto (o la lista no es lista), el nombre del bloque; si `data` no es un
    objeto, `"scenario"`.
  - Los valores de `helicopters` se validan en el loader aunque `Helicopter` también lo haga: con
    `count = 0` no se crea ninguno y no se revisarían.
  - Claves de más en el JSON se ignoran.
  - `Simulation.load_scenario(data)`: si `started` → `InvalidOperationError("scenario")`. Si no,
    reemplaza grafos, convoy, soldados, helicópteros, `parameters` (atributo nuevo), vacía `towers`,
    presupuesto disponible = `initial_budget`, reservado = 0, `clock = 0`, `started = False`,
    `result = None`. `rebuild_soldiers` no se toca (lo fija el usuario).
- **Motivo:** Implementación de D46–D55.
- **Afecta:** `backend/loader/`, `backend/simulation/simulation.py`, `docs/guia_front.md`.

### D57 — `CLAUDE.md` y `DESICIONES.md` se comparten en el repo
- **Fecha:** 2026-12-01
- **Decisión:** `CLAUDE.md` y `DESICIONES.md` se suben al repo y `.gitignore` ya no los ignora.
- **Motivo:** Fab empieza a trabajar y necesita ver qué se hizo y por qué; el equipo registra ahí
  lo que va haciendo.
- **Alternativas descartadas:** *Seguir con los archivos solo en local:* Fab no tendría el contexto.
- **Modifica:** D7 (ya no se ignora `CLAUDE.md`) y D26 (`DESICIONES.md` ya no es local).
- **Afecta:** `.gitignore`, `CLAUDE.md`, `DESICIONES.md`.

> D58–D63: Dijkstra, reconstrucción de camino y peso del convoy (Parte 7.1, 2026-12-02).

### D58 — Algoritmos como funciones sueltas, un archivo por algoritmo
- **Fecha:** 2026-12-02
- **Decisión:** Cada algoritmo es una función en su propio archivo de `backend/algorithms/`
  (`dijkstra.py`, `path.py`, ...) y recibe el grafo como parámetro.
- **Motivo:** Amplía D5: se prueban solos, sin dominio ni Pygame, y sirven igual para GE y GM.
- **Alternativas descartadas:** *Métodos dentro de `Graph`:* engordan la clase y mezclan
  estructura con algoritmo.
- **Afecta:** `backend/algorithms/`.

### D59 — El peso se pasa como una función `weight(edge) -> número`
- **Fecha:** 2026-12-02
- **Decisión:** Los algoritmos reciben el peso como una función que recibe una arista y devuelve
  un número.
- **Motivo:** El mismo Dijkstra sirve con cualquier peso, incluso uno calculado como w(e).
- **Alternativas descartadas:**
  - *El nombre del atributo como texto (`"length"`):* no sirve para w(e), que se calcula.
  - *Una función de Dijkstra por cada peso:* código repetido.
- **Afecta:** `backend/algorithms/`.

### D60 — Camino del convoy en GM: Dijkstra
- **Fecha:** 2026-12-02
- **Decisión:** El camino entrada → salida en GM se calcula con Dijkstra (todos los pesos son
  positivos). La existencia del camino la responde el mismo Dijkstra: si la salida no aparece en
  la etiqueta, no hay camino.
- **Motivo:** Es el más eficiente para un origen con pesos positivos.
- **Alternativas descartadas:**
  - *Bellman-Ford:* más lento; solo hace falta con pesos negativos.
  - *Floyd-Warshall:* O(V³) y habría que repetirlo en cada intersección.
  - *BFS aparte para saber si hay camino:* Dijkstra ya lo responde.
- **Afecta:** `backend/algorithms/dijkstra.py`, simulación (ruta del convoy), D55.

### D61 — Cola de prioridad: lista ordenada con `sorted` (versión del curso)
- **Fecha:** 2026-12-02
- **Decisión:** `pending` es una lista que se ordena con `sorted` en cada vuelta y se saca el
  primero. Guarda solo tuplas `(costo, id)`: si dos costos empatan, Python desempata por id y
  nunca compara objetos `Edge`.
- **Motivo:** Es la versión vista en el curso.
- **Alternativas descartadas:** *`heapq`* y *un `MinHeap` propio.*
- **Afecta:** `backend/algorithms/dijkstra.py`.

### D62 — Una sola función de peso para el convoy: w(e) = t(e) + α·P(e)
- **Fecha:** 2026-12-02
- **Decisión:** `convoy_weight(edge)` en `backend/algorithms/danger.py`. Mientras no exista el
  cálculo de peligro, P(e) = 0 y w(e) = t(e) = `edge.travel_time()`.
- **Motivo:** El convoy decide por tiempo + peligro; un solo lugar para esa fórmula.
- **Afecta:** `backend/algorithms/danger.py`, simulación.

### D63 — `path` suma los pesos en vez de leer el costo de la etiqueta
- **Fecha:** 2026-12-02
- **Decisión:** `path(graph, label, destination, weight)` sigue `previo` desde el destino hasta
  `None`, voltea la lista y devuelve `(vertices, edges, cost)`. El costo es la suma de
  `weight(edge)` de las aristas del camino. Las aristas se obtienen con `Graph.get_edge`. Si el
  destino no está en la etiqueta → `NotFoundError(destino)`.
- **Motivo:** Sirve igual con Dijkstra (la etiqueta guarda el costo acumulado) y con Prim (guarda
  solo el peso de la última arista).
- **Alternativas descartadas:** *Leer el costo de la etiqueta:* daría un valor incorrecto con Prim.
- **Afecta:** `backend/algorithms/path.py`.
- **Nota:** `dijkstra.py` parte del código del curso, con los nombres en inglés (D2):
  `etiqueta` → `label`, `pendientes` → `pending`, `definitivos` → `settled`.

### D64 — El camino entrada → salida se verifica en `load_scenario`
- **Fecha:** 2026-12-02
- **Decisión:** Después del loader (con todo aún en variables temporales), `load_scenario` corre
  `dijkstra` sobre el GM nuevo desde la entrada con `convoy_weight` y luego `path` hasta la salida.
  Si no hay camino, `path` lanza `NotFoundError(id_de_la_salida)`: se rechaza toda la carga y el
  estado actual no cambia.
- **Motivo:** Sigue D51 (J6) y D55 (J10): un escenario sin salida no se puede jugar, y se detecta
  al cargarlo.
- **Alternativas descartadas:** *Verificar al iniciar la simulación:* el usuario se enteraría tarde
  y el escenario inválido ya estaría cargado.
- **Afecta:** `Simulation.load_scenario`, `docs/guia_front.md`.

### D65 — La ruta inicial del convoy se guarda en `Simulation`
- **Fecha:** 2026-12-02
- **Decisión:** Atributo `convoy_route` = `(vertices, edges, cost)` (o `None` sin escenario) y
  lectura `get_convoy_route()`.
- **Motivo:** El front pinta la ruta que tomaría el convoy; ya se calcula al cargar.
- **Afecta:** `backend/simulation/simulation.py`, `docs/guia_front.md`.

> D66–D75: reparto del backend con el Claude de Fab y grafo dinámico (Parte 8, 2026-12-03).

### D66 — Grafo dinámico: se edita solo antes de iniciar la simulación
- **Fecha:** 2026-12-03
- **Decisión:** Pedido del front para la sustentación. Antes de iniciar la simulación, el usuario
  puede editar GE y GM: agregar y quitar vértices y aristas, cambiar tipos, pesos, entrada, salida
  y base. Al iniciar, los dos grafos quedan fijos.
- **Motivo:** Permite mostrar escenarios distintos en la sustentación sin escribir otro JSON y sin
  chocar con las reglas del enunciado durante el combate.
- **Alternativas descartadas:** *Editar durante la simulación:* rompe "las torres no se reubican" y
  "las conexiones del laberinto no se destruyen".
- **Afecta:** `backend/graphs/`, inicio de `Simulation`, `frontend/`.
- **Estado:** implementado el 2026-12-05 (D96–D106).

### D67 — El grafo dinámico lo implementa Val en `backend/graphs/`
- **Fecha:** 2026-12-03
- **Decisión:** Las operaciones de edición de GE y GM las escribe Val, en `backend/graphs/`.
- **Motivo:** `backend/graphs/` es de Val y el grafo dinámico cambia sus clases; un solo
  responsable evita conflictos.
- **Alternativas descartadas:** *Que lo haga el Claude de Fab:* tocaría archivos de Val sin nadie
  que revise.
- **Afecta:** `backend/graphs/`.

### D68 — Cada edición valida sus reglas; lo demás se recalcula una vez al iniciar
- **Fecha:** 2026-12-03
- **Decisión:** Cada edición del grafo valida sus propias reglas, como ya hacen `ElevatedGraph` y
  `MazeGraph`. El camino entrada → salida, la ruta del convoy, el MST y las torres se recalculan
  UNA sola vez, al iniciar la simulación. Si algo falla, la simulación no inicia y el estado no
  cambia. Ese recálculo va en una línea marcada `# VAL:` del método de inicio (la deja el Claude
  de Fab, la llena Val).
- **Motivo:** Mientras se edita, el grafo puede quedar incompleto un momento (p. ej. al mover la
  salida); revisar todo solo al iniciar es más simple y más barato.
- **Alternativas descartadas:** *Recalcular todo en cada edición:* costoso y fallaría por estados
  intermedios.
- **Afecta:** método de inicio de `Simulation`, D64 (la verificación al cargar se mantiene).

### D69 — Fab trabaja en la rama `backendF`
- **Fecha:** 2026-12-03
- **Decisión:** Fab (y su Claude) trabaja en la rama `backendF`, creada desde `backendV`. Nunca hace
  push a `backendV` ni a `main`. Val revisa y fusiona.
- **Motivo:** Val conserva el control de `backendV`; lo de Fab se revisa antes de entrar.
- **Alternativas descartadas:** *Trabajar los dos en `backendV`:* conflictos y cambios sin revisar.
- **Afecta:** Git, flujo de trabajo del equipo.

### D70 — El Claude de Fab hace commit y push a `backendF` al terminar cada parte
- **Fecha:** 2026-12-03
- **Decisión:** Una parte terminada = un commit + push a `origin backendF`. Es una excepción a la
  regla 6 de `CLAUDE.md` (commits solo con aprobación de Val), válida solo para `backendF`.
- **Motivo:** Fab no está disponible; así el trabajo queda guardado y Val ve el avance parte por parte.
- **Alternativas descartadas:** *Dejar todo sin commit:* se puede perder y Val no lo ve.
- **Afecta:** rama `backendF`.

### D71 — Las decisiones de Fab se numeran F1, F2…
- **Fecha:** 2026-12-03
- **Decisión:** Numeración aparte de las D. Dónde se guardan: `DESICIONES_F.md` (D75).
- **Motivo:** Los dos registran decisiones a la vez en ramas distintas.
- **Alternativas descartadas:** *Compartir la numeración D:* dos decisiones con el mismo número.
- **Modificada por:** D75 (primero se pensó en una sección aparte de `DESICIONES.md`).
- **Afecta:** `DESICIONES_F.md`.

### D72 — Movimiento del convoy y contrato `choose_next_edge`
- **Fecha:** 2026-12-03
- **Decisión:** El Claude de Fab hace avanzar el convoy con el reloj siguiendo `get_convoy_route()`.
  La elección del siguiente corredor queda en UN solo lugar, marcado
  `# VAL: reemplazar por choose_next_edge(gm, current_id, previous_id, weight)`. Cuando Val termine
  la navegación reactiva, se reemplaza por `choose_next_edge(gm, current_id, previous_id, weight)`
  (en `backend/algorithms/`), que devuelve el id de la arista. Nombre y parámetros quedan fijos
  desde ya.
- **Motivo:** Fab puede probar reloj, combate y fin del juego con un convoy que se mueve; el cambio
  posterior es de una línea.
- **Alternativas descartadas:** *No mover el convoy hasta que Val termine:* bloquea las pruebas de Fab.
- **Afecta:** `Simulation` (parte de Fab), `backend/algorithms/` (Val), D60, D62, D65.

### D73 — El alcance efectivo Ref = Rbase·(1+βz) lo crea el Claude de Fab
- **Fecha:** 2026-12-03
- **Decisión:** El Claude de Fab lo escribe en un solo lugar (método de `Tower` o función en
  `stats.py`, él elige), lo registra como decisión F y anota en `CLAUDE_F.md` dónde quedó y su
  firma. Después no cambia nombre ni parámetros. Val lo importa para el peligro D(q).
- **Motivo:** Lo usan su combate y el peligro de Val; un solo lugar evita dos fórmulas distintas.
- **Alternativas descartadas:** *Que cada uno escriba su fórmula:* podrían quedar distintas.
- **Afecta:** `backend/model/` (Fab), peligro P(e) (Val), D42 (z = `height` del vértice).

### D74 — Las estadísticas siguen como constantes en `stats.py`
- **Fecha:** 2026-12-03
- **Decisión:** Se mantiene D33. Volverlas configurables desde el JSON queda para el final, si
  alcanza el tiempo.
- **Motivo:** Fab las usa ya en combate y compras; cambiarlas tocaría loader y esquema (de Val).
- **Alternativas descartadas:** *Hacerlas configurables ahora.*
- **Afecta:** `backend/model/stats.py`.

### D75 — El Claude de Fab lleva sus propios archivos: `CLAUDE_F.md` y `DESICIONES_F.md`
- **Fecha:** 2026-12-03
- **Decisión:** El Claude de Fab NO modifica `CLAUDE.md` ni `DESICIONES.md` (solo lectura). Crea en
  la raíz:
  - `CLAUDE_F.md`: su memoria de trabajo (qué hizo, en qué va, contrato de Ref y "Avance de Fab").
  - `DESICIONES_F.md`: sus decisiones F, cada una con número, qué decidió, motivo, alternativas
    descartadas y estado (✅ funcionó, ❌ dio error, ⚠️ puede ser problemática), y al final un
    resumen con las tres listas.
  Los dos se suben con cada commit a `backendF`.
- **Motivo:** Los archivos del equipo quedan a salvo y las decisiones de Fab no se mezclan con las de Val.
- **Alternativas descartadas:** *Escribir en los archivos del equipo* (incluida una sección aparte de
  `DESICIONES.md`, plan inicial de D71): riesgo de dañarlos o mezclar decisiones.
- **Modifica:** D71.
- **Afecta:** `CLAUDE_F.md`, `DESICIONES_F.md` (rama `backendF`).
- **Modificada por:** D109 (ahora en `docs/fab/`).

> D76–D80: ajustes a la sección 8 de `CLAUDE.md` (Parte 8.1, 2026-12-03).

### D76 — Nadie escribe comentarios `# FRONT:` (corregida por D81)
- **Fecha:** 2026-12-03
- **Decisión:** Ninguno de los dos escribe comentarios `# FRONT:`; lo que Serg debe saber de los
  errores va solo en `docs/guia_front.md`. El resto de reglas de comentarios es igual para los dos:
  español, mínimos, una línea arriba del archivo y una al lado de cada clase (D17). Para el manejo
  de errores, la regla G de la sección 8 remite a la D37 tal como está, sin repetirla.
- **Corregida por D81 (2026-12-03):** antes decía que los `# FRONT:` eran solo del código de Val.
- **Motivo:** La regla G de la Parte 8 pedía `# FRONT:` y chocaba con la D37.
- **Alternativas descartadas:** *Que el Claude de Fab también los escriba:* dos estilos distintos en
  el mismo proyecto y choque con D37.
- **Afecta:** sección 8 de `CLAUDE.md` (regla G), código de Fab.

### D77 — Error base `ProjectError` y verificar nombres antes de usarlos
- **Fecha:** 2026-12-03
- **Decisión:** La regla G nombra `ProjectError` (D15), no `GraphProjectError`. El Claude de Fab
  importa los errores desde `backend/errors.py` con los nombres actuales y, antes de usar cualquier
  clase o método existente, verifica su nombre en el código.
- **Motivo:** La regla G tenía el nombre viejo; importarlo haría fallar el código.
- **Alternativas descartadas:** *Dejar el nombre viejo y confiar en que lo note:* trabaja solo, sin
  nadie a quién preguntar.
- **Afecta:** sección 8 de `CLAUDE.md` (regla G), código de Fab.

### D78 — Excepciones a las reglas 6 y 8 para el Claude de Fab
- **Fecha:** 2026-12-03
- **Decisión:** Debajo de las reglas 6 y 8 de la sección 3 de `CLAUDE.md` se agrega: "Excepción: el
  Claude de Fab sigue la sección 8 (commit propio en `backendF`, decisiones en `DESICIONES_F.md`)".
  El encabezado de `DESICIONES.md` pasa a: "Decisiones del equipo. Las de Fab van en
  `DESICIONES_F.md` (rama `backendF`)".
- **Motivo:** Las reglas 6 y 8 y el encabezado ("cada quien registra aquí") contradecían D70 y D75.
- **Alternativas descartadas:** *Dejar la excepción solo en la sección 8:* el Claude de Fab leería
  primero la sección 3 y vería dos reglas opuestas.
- **Afecta:** `CLAUDE.md` (sección 3), encabezado de `DESICIONES.md`.

### D79 — Contrato de reinicio: `reset_fab_state()`
- **Fecha:** 2026-12-03
- **Decisión:** El Claude de Fab crea en `Simulation` un método `reset_fab_state()` que reinicia
  TODO lo que él agregue (reloj, colas, eventos, vuelos, etc.) a su estado inicial, y lo mantiene
  al día con cada atributo nuevo. No toca `load_scenario`: Val agrega la línea que lo llama al
  fusionar `backendF`.
- **Motivo:** `load_scenario` reinicia el estado de Val, pero no conoce los atributos de Fab; al
  cargar otro escenario quedarían datos viejos.
- **Alternativas descartadas:** *Que el Claude de Fab edite `load_scenario`:* es de Val (sección 8,
  C). *Que Val liste a mano los atributos de Fab:* se desactualiza con cada atributo nuevo.
- **Afecta:** `Simulation` (Fab agrega el método; Val agrega la llamada en `load_scenario`).
- **Implementada:** 2026-12-05, al fusionar (D112).

### D80 — El Claude de Fab documenta sus métodos y errores en `docs/guia_front.md`
- **Fecha:** 2026-12-03
- **Decisión:** Se mantiene: el Claude de Fab documenta en `docs/guia_front.md` sus métodos y sus
  errores, solo en sus secciones.
- **Motivo:** Serg necesita una sola guía con todo lo que puede llamar y los errores que recibe.
- **Alternativas descartadas:** *Una guía aparte para lo de Fab:* el front tendría que leer dos guías.
- **Afecta:** `docs/guia_front.md`.

> D81–D83: últimos ajustes a `CLAUDE.md` (Parte 8.2, 2026-12-03).

### D81 — Sin `# FRONT:` en ningún código (D37 vigente para todo el proyecto)
- **Fecha:** 2026-12-03
- **Decisión:** La D37 sigue vigente para TODO el proyecto: no hay comentarios `# FRONT:` ni en el
  código de Val ni en el de Fab. Lo que Serg debe saber de los errores va solo en
  `docs/guia_front.md`. Se corrige el texto de la D76 y se quita el comentario `# FRONT:` de
  `backend/graphs/graph.py` (en `enable_edge`; solo el comentario, el código no cambia).
- **Motivo:** La D76 decía que los `# FRONT:` eran del código de Val y contradecía la D37 y la regla 4.
- **Alternativas descartadas:** *Volver a usarlos en el código de Val.*
- **Modifica:** D76.
- **Afecta:** `backend/graphs/graph.py` (un comentario), sección 8 de `CLAUDE.md` (regla G).

### D82 — El Claude de Fab solo borra o sobrescribe lo que él mismo creó
- **Fecha:** 2026-12-03
- **Decisión:** El Claude de Fab solo puede borrar o sobrescribir archivos y código que ÉL MISMO
  creó en `backendF`; nada que existiera antes de crear `backendF`. Cada borrado o sobrescritura lo
  registra en `DESICIONES_F.md` con estado ⚠️. En la sección 3 de `CLAUDE.md`, debajo de las reglas 5
  y 7, se agrega: "Excepción: el Claude de Fab no puede preguntar; sigue la sección 8 (lo ajeno va a
  `docs/pendientes_fab.md`, lo propio solo si lo creó él)".
- **Motivo:** Las reglas 5 y 7 piden preguntar o confirmar, y el Claude de Fab no tiene a quién;
  así puede corregir su propio trabajo sin riesgo para lo que ya existe.
- **Alternativas descartadas:** *Que nunca borre nada:* no podría corregir sus propios errores.
- **Afecta:** `CLAUDE.md` (secciones 3 y 8, apartado A), `DESICIONES_F.md`.

### D83 — La sección 6 lista los archivos del Claude de Fab
- **Fecha:** 2026-12-03
- **Decisión:** La estructura de la sección 6 incluye `CLAUDE_F.md`, `DESICIONES_F.md` y
  `docs/pendientes_fab.md`, con una línea cada uno: los crea el Claude de Fab y viven en `backendF`.
- **Motivo:** Quien lea la estructura sabe que existen y dónde buscarlos.
- **Alternativas descartadas:** *Mencionarlos solo en la sección 8:* la estructura quedaría incompleta.
- **Afecta:** `CLAUDE.md` (sección 6).
- **Modificada por:** D109 (los archivos están en `docs/fab/`).

> D84–D87: MST con Prim (Parte 9, 2026-12-03).

### D84 — MST con Prim desde la base, escrito desde cero
- **Fecha:** 2026-12-03
- **Decisión:** `prim(graph, start, weight)` en `backend/algorithms/prim.py`, con la misma
  estructura que `dijkstra.py` (lista que se ordena con `sorted`, `pop(0)`, conjunto `settled`,
  etiqueta). No hay código del curso: se escribió desde cero. Como el árbol crece solo por lo
  conectado a la base, la componente de la base sale sola: son las claves de la etiqueta. Las
  aristas de TE son los `id_arista` de la etiqueta que no son `None`.
  - Etiqueta: `{id: (previo, id_arista, peso_de_esa_arista)}`; el inicio queda `(None, None, 0)`.
  - `pending` guarda `(peso_arista, id_arista, id_vecino)`: ordena por el peso de la ARISTA, no
    por costo acumulado.
  - La etiqueta se llena al sacar un vértice de `pending` (no al descubrirlo); el previo se saca
    con `get_edge(id_arista).other_end(...)`. Así el desempate lo decide solo `sorted` (D86).
  - Las aristas deshabilitadas ya las salta `neighbors()`.
- **Motivo:** Prim con la misma forma que Dijkstra es fácil de explicar y da la componente de la
  base sin un recorrido aparte.
- **Alternativas descartadas:**
  - *Kruskal:* necesita un BFS/DFS aparte para la componente de la base, más union-find.
  - *Borůvka:* difícil de sustentar.
- **Afecta:** `backend/algorithms/prim.py`, selección de torres, D_T(B,p) (con `path`, D63).

### D85 — Peso del MST: tiempo a pie; las aristas solo de moto no entran
- **Fecha:** 2026-12-03
- **Decisión:** `mst_weight(edge)` devuelve `edge.walk_time` (puede ser `None`). Si `weight(edge)`
  es `None`, Prim salta esa arista. Un vértice al que solo se llega en moto queda fuera de TE y no
  puede tener torre.
- **Motivo:** Es lo que pide el enunciado: el árbol se arma con tiempos a pie.
- **Alternativas descartadas:** *Usar `moto_time` cuando falta `walk_time`:* contradice el enunciado.
- **Afecta:** `backend/algorithms/prim.py`, candidatos a torre.

### D86 — Desempate del MST por id de arista
- **Fecha:** 2026-12-03
- **Decisión:** En `pending` se guardan tuplas `(walk_time, id_arista, id_vecino)`. Como `sorted`
  compara de izquierda a derecha, si dos pesos empatan gana el id de arista menor, sin `if` extra.
- **Motivo:** El resultado es siempre el mismo para el mismo grafo, sin código adicional.
- **Alternativas descartadas:** *Desempatar con `if` en el código:* más código para lo mismo.
- **Nota:** los ids se comparan como texto (`"e10"` va antes que `"e2"`), y todos deben ser del mismo
  tipo (texto) para poder compararse.
- **Afecta:** `backend/algorithms/prim.py`.

### D87 — La propuesta de torres se calcula cuando el usuario la pide
- **Fecha:** 2026-12-03
- **Decisión:** La propuesta (árbol + torres) se calcula cuando el usuario la pide. Si edita el
  grafo después, al iniciar se recalcula siempre y el front avisa que puede cambiar. Se implementa
  en la parte de selección de torres, no ahora.
- **Motivo:** Sigue D68: todo se recalcula una vez al iniciar; el usuario ve la propuesta antes.
- **Alternativas descartadas:**
  - *Usar la propuesta vieja validándola:* más código, y validarla exige recalcular igual.
  - *Dejar elegir al usuario entre la vieja y la nueva.*
- **Afecta:** selección de torres (pendiente), inicio de `Simulation`, `frontend/`.
- **Modificada por:** D91 (al iniciar solo se recalcula si la propuesta está vieja o no existe).

> D88: nombre de la función de peso del MST (Parte 9.1, 2026-12-05).

### D88 — La función de peso del MST se llama `mst_weight`
- **Fecha:** 2026-12-05
- **Decisión:** `walk_weight` de `prim.py` pasa a llamarse `mst_weight`. Devuelve `edge.walk_time`, o
  `None` si la arista es solo de moto, para que Prim la salte (D85).
- **Motivo:** En `backendF` existe otra `walk_weight` (de Fab, en `simulation.py`) que devuelve
  infinito para los traslados de soldados. Son distintas a propósito: una sirve al MST y la otra a
  Dijkstra. Con el mismo nombre se confundirían al fusionar.
- **Alternativas descartadas:** *Una sola función para los dos usos:* Prim necesita `None` para
  saltar la arista y Dijkstra necesita un número para sumar.
- **Modifica:** D84, D85 (el nombre).
- **Afecta:** `backend/algorithms/prim.py`.

> D89: pruebas guardadas (Parte 9.2, 2026-12-05).

### D89 — Las pruebas de los algoritmos se guardan en `tests/` con `unittest`
- **Fecha:** 2026-12-05
- **Decisión:** Las pruebas se guardan en `tests/` con `unittest` (viene con Python) y se corren con
  `python -m unittest discover tests -v`. `tests/__init__.py` vacío. Primeros archivos:
  `test_dijkstra.py` (Partes 7.1 y 7.2) y `test_prim.py` (Parte 9).
- **Motivo:** El enunciado pide verificar los algoritmos sin Pygame; guardadas, cualquiera del
  equipo las repite después de un cambio.
- **Alternativas descartadas:** *Dejarlas solo en consola:* se pierden y no se pueden repetir.
- **Nota:** en `backendF` ya existe un `tests/__init__.py` vacío; al fusionar no choca.
- **Afecta:** `tests/`.

> D90–D95: selección de torres y propuesta de defensa (Parte 10, 2026-12-05).

### D90 — Las torres se crean al pedir la propuesta con `plan_defense()`
- **Fecha:** 2026-12-05
- **Decisión:** `plan_defense()` crea los objetos `Tower` (en `self.towers`) de las torres elegidas.
  Las que ya existían y siguen elegidas se conservan con sus soldados.
- **Motivo:** Así se pueden mandar soldados a las torres antes de iniciar.
- **Alternativas descartadas:** *Crearlas solo al iniciar:* no se podrían preparar las torres antes.
- **Afecta:** `Simulation.plan_defense`, `docs/guia_front.md`.

### D91 — Al iniciar solo se recalcula si la propuesta está vieja o no existe
- **Fecha:** 2026-12-05
- **Decisión:** Al iniciar, la propuesta se recalcula solo si nunca se pidió (`proposal` es `None`)
  o si el grafo se editó después (`proposal_outdated` es `True`). El algoritmo es determinista: con
  el mismo grafo da lo mismo. `proposal` y `proposal_outdated` se reinician en `load_scenario`.
- **Motivo:** Recalcular con el mismo grafo no cambia nada; además, recalcular podría devolver a la
  base soldados ya ubicados sin necesidad.
- **Alternativas descartadas:** *Recalcular siempre (D87):* trabajo repetido.
- **Modifica:** D87 (ya no se recalcula siempre).
- **Nota:** `proposal_outdated` lo pondrá en `True` el grafo dinámico (D66–D67), todavía sin implementar.
- **Afecta:** `Simulation.prepare_start`, `docs/guia_front.md`.

### D92 — Sin ninguna torre no se puede iniciar
- **Fecha:** 2026-12-05
- **Decisión:** Si después del chequeo previo no hay torres → `InvalidOperationError("towers")`.
- **Motivo:** Sin torres no hay defensa: la simulación sería una derrota segura.
- **Alternativas descartadas:** *Iniciar sin defensa.*
- **Afecta:** `Simulation.prepare_start`.

### D93 — `select_towers` en `backend/algorithms/towers.py`; `plan_defense()` en `simulation.py`
- **Fecha:** 2026-12-05
- **Decisión:** `select_towers(elevated_graph, maze_graph, prim_label, max_towers, d0)` devuelve
  `{"towers", "covered_edges", "total_coverage"}`. Sigue la sección 6 del enunciado:
  - Candidatos: vértices `tower_candidate` que estén en la etiqueta de Prim.
  - Un corredor está vigilado por p si la distancia horizontal de p al punto medio del corredor es
    ≤ `watch_radius` de p.
  - C(p) = suma de `length` de los corredores aún no cubiertos que vigila p.
  - D_T(B,p) = costo de `path(GE, etiqueta_prim, p, mst_weight)`.
  - S(p) = C(p) / (1 + D_T(B,p) / d0).
  - En cada vuelta se elige el de mayor S(p) > 0; empates: menor D_T y luego id menor. Se detiene
    en `max_towers` o cuando nadie aporta cobertura nueva.
  - El mejor se busca con `for` + `if` (sin `sorted` con `key` ni `lambda`).
  `plan_defense()` corre Prim desde la base con `mst_weight`, luego `select_towers` con `max_towers`
  y `d0` de `parameters`, y guarda en `proposal`: `tree_edges` (aristas de TE) más lo que devuelve
  `select_towers`. Errores: simulación empezada → `InvalidOperationError("defense")`; sin escenario
  → `NotFoundError("scenario")`. `get_proposal()` devuelve `proposal`.
- **Motivo:** El algoritmo queda separado y se prueba solo (D58); `Simulation` solo lo llama.
- **Alternativas descartadas:** *Todo dentro de `simulation.py`.*
- **PENDIENTE:** revisar al fusionar `backendF` si conviene moverlo todo a `simulation.py`.
- **Afecta:** `backend/algorithms/towers.py`, `Simulation`, `tests/test_towers.py`.
- **Modificada por:** D105 (sin escenario → `InvalidOperationError("scenario")`).

### D94 — Torres que desaparecen al replanificar
- **Fecha:** 2026-12-05
- **Decisión:** Si al replanificar una torre deja de estar elegida: sus soldados presentes vuelven a
  la base (`status = "base"`, `location_id` = base) y la torre se borra. Si tiene soldados reservados
  (en camino), `plan_defense` lanza `InvalidOperationError(id_torre)` y no cambia nada: primero
  revisa todas las torres y solo después modifica.
- **Motivo:** No tocar los traslados de Fab, que manejan las reservas.
- **Alternativas descartadas:** *Cancelar las reservas y devolver a los soldados en camino:* tocaría
  la lógica de traslados de Fab.
- **Afecta:** `Simulation.plan_defense`, `Soldier.status`, `Tower`.
- **Modificada por:** D103 (con reservados ya no da error: se cancela la orden).

### D95 — `prepare_start()`: chequeo previo al inicio
- **Fecha:** 2026-12-05
- **Decisión:** Método de Val en `Simulation`: si `proposal` es `None` o `proposal_outdated` → llama
  `plan_defense()`; después, si no hay torres → `InvalidOperationError("towers")`. Se llamará desde la
  línea `# VAL:` del `start()` de Fab al fusionar `backendF`.
- **Motivo:** Un solo lugar para todo lo previo al inicio (D68), sin tocar el código de Fab.
- **Afecta:** `Simulation`, línea `# VAL:` del `start()` de Fab.
- **Implementada:** 2026-12-05, al fusionar (D112).

> D96–D106: grafo dinámico, solo antes de iniciar (Parte 13, 2026-12-05).

### D96 — Ediciones permitidas: agregar y quitar vértices y aristas
- **Fecha:** 2026-12-05
- **Decisión:** En GE y GM se pueden agregar y quitar vértices y aristas. Para cambiar un dato (peso,
  tipo, entrada, salida) se quita el elemento y se vuelve a agregar. En `Simulation`:
  `add_elevated_vertex(data)`, `add_elevated_edge(data)`, `add_maze_vertex(data)`,
  `add_maze_edge(data)` (`data` con las mismas claves del JSON) y `remove_elevated_vertex(id)`,
  `remove_elevated_edge(id)`, `remove_maze_vertex(id)`, `remove_maze_edge(id)`. En los grafos:
  `Graph.remove_edge(edge_id)` y `Graph.remove_vertex(vertex_id)` (`NotFoundError` si no existe).
  Sin escenario → `InvalidOperationError("scenario")`; con la simulación empezada →
  `InvalidOperationError("started")`. Si falla algo, nada cambia.
- **Motivo:** Dos operaciones por grafo cubren todos los cambios y reutilizan las validaciones que ya
  hacen `ElevatedGraph` y `MazeGraph` al agregar.
- **Alternativas descartadas:** *Modificar atributos sueltos:* cada atributo necesitaría su propia
  validación, repetida de `add_vertex` / `add_edge`.
- **Afecta:** `backend/graphs/`, `Simulation`, `docs/guia_front.md`.

### D97 — Quitar un vértice quita también sus aristas
- **Fecha:** 2026-12-05
- **Decisión:** `remove_vertex` quita primero todas sus aristas (de `edges` y de las `connections` de
  ambos extremos) y luego el vértice.
- **Motivo:** Una arista no puede quedar apuntando a un vértice que ya no existe.
- **Alternativas descartadas:** *Exigir que se quiten antes:* más pasos para el usuario sin ganar nada.
- **Afecta:** `backend/graphs/graph.py`.

### D98 — La base no se puede quitar
- **Fecha:** 2026-12-05
- **Decisión:** `ElevatedGraph.remove_vertex` de la base → `InvalidOperationError(base_id)`.
- **Motivo:** Ahí viven los soldados y los helicópteros.
- **Alternativas descartadas:** *Permitir mover la base:* habría que mover soldados y helicópteros.
- **Afecta:** `backend/graphs/EG.py`.

### D99 — Entrada y salida se pueden quitar; se exigen al iniciar
- **Fecha:** 2026-12-05
- **Decisión:** Al quitar la entrada o la salida, `entrance_id` / `exit_id` vuelven a `None`
  (`add_vertex` ya impide que haya dos). Toda edición pone `route_outdated = True` (atributo nuevo,
  se reinicia en `load_scenario`). En `prepare_start()`, si `route_outdated`: sin entrada o sin
  salida → `InvalidOperationError("entrance"/"exit")`; corre `dijkstra` + `path` con `convoy_weight`
  (`NotFoundError(exit_id)` si no hay camino), guarda `convoy_route`, pone el convoy en la entrada
  nueva (anterior = `None`) y `route_outdated = False`.
- **Motivo:** Mientras se edita, el laberinto puede quedar sin entrada un momento (D68); se exige
  solo al iniciar.
- **Alternativas descartadas:** *Prohibir quitarlas:* no se podría cambiar la entrada ni la salida.
- **Afecta:** `backend/graphs/MG.py`, `Simulation.prepare_start`.

### D100 — Cualquier edición cancela todas las órdenes pendientes
- **Fecha:** 2026-12-05
- **Decisión:** Si una edición sale bien, se cancelan las reservas de todas las torres. El soldado se
  queda donde estaba: antes de iniciar nadie se ha movido.
- **Motivo:** Cualquier cambio en el grafo puede dejar sin camino una orden ya dada.
- **Alternativas descartadas:**
  - *Mandarlos a la base:* no se han movido; no hace falta.
  - *Cancelar solo las órdenes hacia la torre quitada:* dejaría rutas rotas por otras ediciones.
- **Afecta:** `Simulation`, `Tower.reserved`.

### D101 — Quitar un vértice con torre
- **Fecha:** 2026-12-05
- **Decisión:** Sus soldados presentes vuelven a la base (`status = "base"`, `location_id` = base) y la
  torre se borra de `self.towers`.
- **Motivo:** La misma regla que una torre que desaparece al replanificar (D94).
- **Afecta:** `Simulation.remove_elevated_vertex`.

### D102 — El aviso sale antes del cambio: `preview_edit()`
- **Fecha:** 2026-12-05
- **Decisión:** `preview_edit(vertex_id=None)` no cambia nada y devuelve `{"cancelled_orders": [ids
  de soldados con orden pendiente], "back_to_base": [ids de soldados presentes en la torre de
  vertex_id]}`.
- **Motivo:** El usuario decide con la información antes de perder órdenes.
- **Alternativas descartadas:** *Avisar después del cambio:* ya no se puede deshacer.
- **Afecta:** `Simulation`, `docs/guia_front.md`.

### D103 — `plan_defense()` cancela las órdenes hacia torres que desaparecen
- **Fecha:** 2026-12-05
- **Decisión:** Si una torre que desaparece tiene soldados reservados, se cancela la orden y el
  soldado se queda donde estaba (antes daba error, D94). Los presentes siguen volviendo a la base.
- **Motivo:** La misma regla que el grafo dinámico (D100); antes de iniciar nadie se ha movido.
- **Alternativas descartadas:** *Mantener el error de D94:* el usuario tendría que deshacer órdenes a mano.
- **Modifica:** D94.
- **Afecta:** `Simulation.plan_defense`, `tests/test_towers.py`.

### D104 — Al fusionar `backendF`: cancelar también viajes y vuelos
- **Fecha:** 2026-12-05
- **Decisión:** PENDIENTE al fusionar: al cancelar órdenes, borrar también el viaje en `self.trips` o
  el vuelo en `self.flights` (y liberar el helicóptero), sin cambiar código de Fab.
- **Ampliación (2026-12-05):** en `backendF`, el `_board()` de Fab saca al soldado de su torre y pone
  `status = "transit"` y `location_id = None`. Por eso, al cancelar una orden, además de borrar el
  viaje o el vuelo, hay que devolver al soldado a su origen:
  - Origen: `trip["vertices"][0]` en un viaje terrestre, o el vértice de recogida (pickup) del vuelo.
  - `location_id` = ese origen y `status` según el lugar: `"base"`, `"tower"` o `"helipad"`.
  - Si el origen era una torre: volver a meterlo en `tower.soldiers`. Si esa torre ya no existe o
    está llena, va a la base (`status = "base"`, `location_id` = base).
- **Ojo:** hoy `Soldier` solo acepta los estados `"base"`, `"tower"`, `"transit"` y `"rebuilding"`
  (D36); `"helipad"` no existe. Revisar al fusionar si Fab lo agregó o si se usa otro estado.
- **Motivo:** Hoy solo se cancela la reserva en `Tower`; en `backendF` las órdenes también viven en
  `trips` / `flights` y el soldado ya salió de su lugar. Sin devolverlo quedaría en tránsito para siempre.
- **Afecta:** `Simulation._cancel_orders` (al fusionar), `Soldier.status`, `Tower.soldiers`.
- **Implementada:** 2026-12-05, en D111; `"helipad"` aprobado en D107.

### D105 — Error "no hay escenario" unificado: `InvalidOperationError("scenario")`
- **Fecha:** 2026-12-05
- **Decisión:** Sin escenario cargado, todos los métodos lanzan `InvalidOperationError("scenario")`,
  igual que Fab. Cambia el `NotFoundError("scenario")` de `plan_defense` (D93).
- **Motivo:** Un solo error para el mismo caso; el front lo maneja igual en todos lados.
- **Alternativas descartadas:** *Dejar `NotFoundError` en `plan_defense`:* dos errores para lo mismo.
- **Modifica:** D93.
- **Afecta:** `Simulation`, `docs/guia_front.md`.

### D106 — El loader expone cuatro funciones para construir un vértice o una arista
- **Fecha:** 2026-12-05
- **Decisión:** `build_elevated_vertex(item)`, `build_elevated_edge(item)`, `build_maze_vertex(item)`
  y `build_maze_edge(item)` en `loader.py`: revisan las claves (`InvalidDataError(clave)`) y crean el
  objeto. `_build_elevated_graph` y `_build_maze_graph` pasan a usarlas (mismo comportamiento).
  `Simulation` las usa para las ediciones.
- **Motivo:** El grafo dinámico recibe los mismos dicts que el JSON; así no se repite la construcción.
- **Alternativas descartadas:**
  - *Funciones nuevas sin tocar las viejas:* la construcción quedaría repetida.
  - *Construir en `simulation.py`:* la lógica del loader quedaría fuera de él.
- **Afecta:** `backend/loader/loader.py`, `Simulation`.

### D107 — Se aprueba el estado `"helipad"` y el uso de los helipuertos (F36, F45)
- **Fecha:** 2026-12-05
- **Decisión:** Un soldado puede quedarse en un helipuerto (`status = "helipad"`, `location_id` = el
  helipuerto). Los helipuertos sirven de recogida y de destino (helicóptero, a pie y en moto) sin límite de
  soldados. `"helipad"` se agrega a `STATUSES` en `soldier.py`.
- **Motivo:** El enunciado nombra los helipuertos pero no les da regla; la de Fab es simple y ya está
  probada. Sin el estado en `STATUSES`, `Soldier(...)` no aceptaría un valor que `Simulation` sí asigna.
- **Alternativas descartadas:** *Helipuertos solo de paso:* habría que quitarlos de `_check_flight_point`,
  `_drop_soldiers`, `_send_by_ground` y `_end_trip`, y el soldado no tendría dónde quedarse al bajar.
- **Modifica:** D36 (nuevo estado), D18 (uso de `"helipad"`).
- **Afecta:** `backend/model/soldier.py`, `Simulation`, `docs/guia_front.md`.

### D108 — Fusión de `backendF` con `git merge` (sin squash)
- **Fecha:** 2026-12-05
- **Decisión:** `backendF` se fusiona en `backendV` con `git merge --no-ff`, conservando los commits de Fab.
- **Motivo:** El enunciado pide aportes verificables de cada integrante; los commits de Fab deben verse
  en el historial.
- **Alternativas descartadas:** *Squash:* junta todo en un solo commit de Val y borra la autoría de Fab.
- **Afecta:** historial de `backendV`.

### D109 — Los archivos de Fab se mueven a `docs/fab/`
- **Fecha:** 2026-12-05
- **Decisión:** `CLAUDE_F.md`, `DESICIONES_F.md`, `reporte_para_valery.md` y `pendientes_fab.md` pasan a
  `docs/fab/` (con `git mv`, se conserva su historial). Se actualizan las rutas que los mencionan.
- **Motivo:** La raíz queda solo con lo del proyecto; lo de Fab queda junto y fácil de encontrar.
- **Alternativas descartadas:** *Dejarlos en la raíz:* la raíz se llena de archivos de trabajo.
- **Modifica:** D75, D83.
- **Afecta:** `docs/fab/`, `CLAUDE.md` (secciones 3, 4, 6 y 8).

### D110 — `backendF` sigue activa
- **Fecha:** 2026-12-05
- **Decisión:** La rama `backendF` no se congela. Antes de volver a trabajar, el Claude de Fab trae
  `backendV` a su rama (`git merge origin/backendV`) y usa los archivos de `docs/fab/`.
- **Motivo:** Fab puede seguir aportando; trabajar sobre `backendV` evita repetir los conflictos de esta fusión.
- **Alternativas descartadas:** *Congelarla:* Fab tendría que crear otra rama y perdería su contexto.
- **Afecta:** `CLAUDE.md` (sección 8).

### D111 — Cómo se deshacen traslados y vuelos al cancelar órdenes (implementa D104)
- **Fecha:** 2026-12-05
- **Decisión:** `_cancel_trips_and_flights(tower_ids=None)` en `Simulation` deshace exactamente lo que
  hicieron `send_on_foot`, `send_by_motorcycle` y `send_helicopter` (con `_board`, `_reserve_seats` y
  `_reserve_money`):
  - Una edición (`_after_edit`) cancela todos; `plan_defense()` solo los que van a torres que desaparecen.
  - Primero se liberan todos los cupos reservados en las torres destino y se borra cada viaje o vuelo;
    después se devuelve a los soldados, para que quepan en su torre de origen.
  - Origen: `trip["vertices"][0]` o `flight["pickup"]`. Torre que sigue existiendo y con cupo: se usa
    `tower.reserve` + `_arrive_at_tower` de Fab (deja `status`, `location_id` y `next_attack` completos).
    Helipuerto que sigue existiendo: `"helipad"`. Si no (torre quitada o llena, helipuerto quitado): base.
  - Vuelo: el costo vuelve de reservado a disponible, `uses` baja en 1 y el helicóptero queda disponible.
    No se toca su `location_id`: antes de iniciar nunca despegó y sigue en la base.
  - `trip_counter` no se resta: los ids de traslado no se reutilizan.
  - `preview_edit()["cancelled_orders"]` incluye los soldados de traslados y vuelos, sin repetir.
- **Motivo:** Las ediciones y `plan_defense()` solo pasan antes de iniciar, así que nadie se ha movido y
  basta con invertir cada paso. Usar los métodos de Fab evita duplicar su lógica sin cambiarla.
- **Alternativas descartadas:**
  - *Devolver a todos a la base:* pierde la posición que el usuario había armado.
  - *Cambiar `_board` de Fab para que guarde el origen:* toca código de Fab; el origen ya está en el viaje.
- **Afecta:** `Simulation` (`_after_edit`, `plan_defense`, `_pending_orders`), `tests/test_dynamic.py`.

### D112 — Integraciones de la fusión: `reset_fab_state()` y `prepare_start()`
- **Fecha:** 2026-12-05
- **Decisión:** `load_scenario` llama `self.reset_fab_state()` junto a `clock`, `started` y `result` (D79).
  El `start()` de Fab llama `self.prepare_start()` en lugar de la línea `# VAL:`, antes de
  `self.started = True` (D95). Si `prepare_start()` falla, la simulación no inicia.
- **Motivo:** Son los dos contratos que quedaron marcados para la fusión.
- **Consecuencia:** Las pruebas de Fab que crean torres a mano sin pedir la propuesta ahora pasan por
  `plan_defense()` al iniciar; ver Pendientes.
- **Afecta:** `Simulation.load_scenario`, `Simulation.start`.

### D113 — Pruebas de Fab con torres puestas a mano: se ajustan solo las pruebas
- **Fecha:** 2026-12-07
- **Decisión:** Las 17 pruebas de Fab que fallaban tras la fusión (D112) se arreglan cambiando solo cómo
  preparan las torres. Una ayuda de prueba, `use_manual_towers(game, ids)` en `tests/helpers.py`, crea las
  torres y deja `game.proposal` hecha con ellas (mismas claves que `plan_defense`: `tree_edges`, `towers`,
  `covered_edges`, `total_coverage`) y `proposal_outdated = False`. Así `prepare_start()` no recalcula.
  No cambia qué prueba cada prueba ni lo que espera; el código de Fab en `simulation.py` no se toca.
- **Motivo:** Las pruebas querían probar puentes, traslados y vuelos con torres fijas, no la elección de
  torres. Al iniciar, `prepare_start()` recalculaba la propuesta y borraba esas torres.
- **Alternativas descartadas:**
  - *Que lo arregle el Claude de Fab:* `backendV` quedaría con pruebas rotas mientras tanto.
  - *Cambiar `prepare_start()` solo para las pruebas:* el código del juego no debe depender de las pruebas.
- **Afecta:** `tests/helpers.py`, `tests/test_bridges.py`, `tests/test_ground.py`, `tests/test_helicopter.py`.

### D114 — Quitar un helipuerto con soldados parados: vuelven a la base
- **Fecha:** 2026-12-07
- **Decisión:** Al quitar con `remove_elevated_vertex` un helipuerto, los soldados con status `"helipad"` y
  `location_id` en ese vértice pasan a status `"base"` y `location_id` = base, igual que los de una torre
  quitada (D101). `preview_edit(vertex_id)` los incluye en `"back_to_base"`.
- **Motivo:** Si no, quedaban apuntando a un vértice que ya no existe (pendiente de D107).
- **Alternativas descartadas:**
  - *Prohibir quitar un helipuerto con soldados:* obliga al usuario a moverlos antes; no aporta nada.
- **Afecta:** `Simulation._after_edit`, `Simulation.preview_edit`, nuevo ayudante `_standing_at_helipad`.

### D115 — Los ids de vértices y aristas son texto
- **Fecha:** 2026-12-07
- **Decisión:** `id` de vértices y aristas, y los extremos `a` y `b` de las aristas, deben ser `str`. Si no,
  `InvalidDataError(valor)`. Lo revisan las cuatro funciones de construcción del loader
  (`build_elevated_vertex/edge`, `build_maze_vertex/edge`), que usan la carga y las ediciones. El front se
  adapta al backend.
- **Motivo:** Los desempates (por ejemplo D86) comparan ids; comparar un entero con un texto falla en Python.
- **Alternativas descartadas:**
  - *Convertir los ids a texto automáticamente:* esconde el error y `1` y `"1"` podrían chocar.
- **Afecta:** `backend/loader/loader.py` (`_check_ids`), `docs/esquema_json.md`, `docs/guia_front.md`, el
  editor de grafos del front (crea ids enteros).

### D116 — El front usa `_check_counts`, `_check_helicopters` y `_check_parameters`
- **Fecha:** 2026-12-07
- **Decisión:** Estas tres funciones del loader las usa la pantalla de configuración de partida del front.
  No se renombran ni cambian sus parámetros.
- **Motivo:** Así el formulario valida con las mismas reglas que la carga del JSON.
- **Alternativas descartadas:**
  - *Hacerlas públicas (quitar el `_`):* no hace falta; basta con no tocarlas.
- **Afecta:** `backend/loader/loader.py`, `docs/guia_front.md`, `CLAUDE.md`.

### D117 — `get_time_limit()`: el front lee de ahí la duración de la partida
- **Fecha:** 2026-12-07
- **Decisión:** `Simulation.get_time_limit()` devuelve `TIME_LIMIT` (la constante de Fab, 300 s; no cambia).
  El front deja de tener el 300 escrito.
- **Motivo:** Un solo lugar para el límite; si cambia, el front no se entera tarde.
- **Afecta:** `Simulation`, `docs/guia_front.md`, el HUD del front.

---

## 2. Decisiones pendientes

- Para Serg (front): el editor de grafos crea ids enteros (`1`, `2`...) y con D115 se rechazan;
  `_next_vertex_id` y `_next_edge_id` de `graph_config_editor.py` deben devolver texto. Hasta entonces
  falla `test_frontend_game_flow`. Además, el HUD debe usar `get_time_limit()` en vez del 300 (D117).
- Limpieza que encontró Fab: `# FRONT:` en el `raise` de `backend/algorithms/path.py`; primera línea
  "pasa#" y sección "Lo que no revisa la carga" desactualizada en `docs/esquema_json.md`.
- Navegación reactiva del convoy: `choose_next_edge` (D72), de Val.
- Versión de Python y de Pygame; si se crea `requirements.txt`.
- Idioma de la documentación en `docs/` (manuales, reporte de IA).
- Al fusionar `backendF`: revisar si `select_towers` y `plan_defense` conviene moverlos todos a
  `simulation.py` (D93).
- Fórmula del peligro P(e) del convoy y valor de α (el algoritmo ya es Dijkstra, D60).
- Punto de entrada (`main.py`) y su ubicación.
- Fórmula del tiempo de reconstrucción de puentes (D34); `rebuild_base_time` ya viene en el JSON (D46).
- Que el JSON pueda cambiar las estadísticas de soldados y máquinas (D33; lo último).
- Confirmar el motivo de aceptar coordenada 0 en GE frente al enunciado (D23).
- Significado y uso de `d0`, `alpha` y `beta` (vienen en `parameters`; el loader solo valida su rango).
- Si `is_bridge` debe validarse como booleano (hoy `ElevatedGraph` solo pregunta si es verdadero).
