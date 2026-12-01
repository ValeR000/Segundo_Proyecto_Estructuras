# DESICIONES — Segundo_Proyecto_Estructuras

> Todas las decisiones del proyecto, con fecha, motivo, alternativas descartadas y qué afectan.
> Sirve para justificarlas más adelante. Archivo compartido en el repo: cada quien registra aquí
> sus decisiones.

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

### D57 — `CLAUDE.md` y `DESICIONES.md` se suben al repo; Val guarda copias personales
- **Fecha:** 2026-12-01
- **Decisión:** Hay cuatro archivos:
  - En el repo (compartidos con Fab): `CLAUDE.md` y `DESICIONES.md`.
  - Solo en el computador de Val (en `.gitignore`): `CLAUDE.local.md` y `DESICIONES.local.md`.
  Las copias personales salieron de los compartidos el 2026-12-01. `.gitignore` ya no ignora
  `CLAUDE.md` ni `DESICIONES.md`; ahora ignora `CLAUDE.local.md` y `DESICIONES.local.md`.
- **Motivo:** Fab empieza a trabajar y necesita ver qué se hizo y por qué; Val también quiere ver
  lo que va registrando Fab. Las copias personales quedan para lo que solo es de Val.
- **Alternativas descartadas:** *Seguir con los archivos solo en local:* Fab no tendría el contexto.
- **Modifica:** D7 (ya no se ignora `CLAUDE.md`) y D26 (`DESICIONES.md` ya no es local).
- **Afecta:** `.gitignore`, `CLAUDE.md`, `DESICIONES.md`, `CLAUDE.local.md`, `DESICIONES.local.md`.

---

## 2. Decisiones pendientes

- Reparto de tareas entre Val y Fab dentro del backend.
- Versión de Python y de Pygame; si se crea `requirements.txt`.
- Idioma de la documentación en `docs/` (manuales, reporte de IA).
- Qué algoritmo de MST se usa para elegir torres (Prim / Kruskal / Borůvka) y fórmula de
  la puntuación de cobertura.
- Algoritmo de ruta del convoy (Dijkstra / Bellman-Ford) y fórmula de costo tiempo + peligro.
- Framework de tests (`unittest` vs `pytest`).
- Interfaz pública del backend: la puerta es `Simulation` (D44). Faltan sus métodos de acción:
  elegir torres, comprar soldado, enviar a pie / moto / helicóptero, avanzar
  el reloj (`step`) y revisar el fin del juego.
- Punto de entrada (`main.py`) y su ubicación.
- Fórmula del tiempo de reconstrucción de puentes (D34); `rebuild_base_time` ya viene en el JSON (D46).
- Que el JSON pueda cambiar las estadísticas de soldados y máquinas (D33; lo último).
- Confirmar el motivo de aceptar coordenada 0 en GE frente al enunciado (D23).
- Significado y uso de `d0`, `alpha` y `beta` (vienen en `parameters`; el loader solo valida su rango).
- Si `is_bridge` debe validarse como booleano (hoy `ElevatedGraph` solo pregunta si es verdadero).
