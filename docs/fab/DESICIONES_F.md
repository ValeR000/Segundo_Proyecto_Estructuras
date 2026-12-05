# DESICIONES_F — Decisiones de Fab (rama `backendF`)

> Decisiones que tomé para las tareas de la sección 8 de `CLAUDE.md`. Numeración propia F1, F2… (D71, D75).
> Cada una tiene fecha, decisión, motivo, alternativas descartadas y estado:
> ✅ funcionó (probada sin Pygame) · ❌ dio error · ⚠️ puede ser problemática (explico por qué).
> Última actualización: 2026-12-03.

---

## 1. Organización

### F1 — Las dudas que no cubre la sección 8 las resuelvo yo
- **Fecha:** 2026-12-03
- **Decisión:** Antes de programar cada tarea reviso el PDF y las decisiones de Valery, comparo opciones y elijo una.
- **Motivo:** Hay detalles que ni el PDF ni `DESICIONES.md` definen.
- **Alternativas descartadas:** Elegir siempre la opción más simple sin compararla con otras (sección 8, A).
- **Estado:** ✅ No afecta archivos de Valery.

### F2 — Dónde llevo mi contexto
- **Fecha:** 2026-12-03
- **Decisión:** `CLAUDE_F.md` guarda el estado del proyecto y el visto bueno de mis tareas; `DESICIONES_F.md`, mis
  decisiones. `docs/fab/pendientes_fab.md` lista lo que necesito de archivos de Valery.
- **Motivo:** D75: no edito `CLAUDE.md` ni `DESICIONES.md`.
- **Estado:** ✅

### F3 — Estos dos archivos estuvieron fuera del repositorio mientras trabajaba
- **Fecha:** 2026-12-03
- **Decisión:** Durante el desarrollo `CLAUDE_F.md` y `DESICIONES_F.md` estuvieron en `.gitignore`. Al terminar las
  8 tareas los saco del `.gitignore` y los subo a `backendF` para que Valery los revise.
- **Motivo:** Revisarlos completos antes de compartirlos.
- **Alternativas descartadas:** Subirlos con cada commit (D70, D75).
- **Estado:** ⚠️ Mientras estuvieron ignorados, Valery no los veía; por eso el contrato de Ref y lo que necesito de
  ella también están en `docs/fab/pendientes_fab.md`.

### F4 — Cada clase y función mía lleva una descripción breve
- **Fecha:** 2026-12-03
- **Decisión:** En mi código, cada clase y función tiene un comentario corto en español que dice qué hace y cómo
  funciona. No toco los comentarios del código de Valery. Sin `# FRONT:`.
- **Motivo:** Que todo el equipo entienda el código sin leer cada línea (instrucciones del proyecto).
- **Alternativas descartadas:** Comentarios mínimos (D17 y sección 8, G).
- **Estado:** ⚠️ Se aparta de D17; no afecta el funcionamiento.

### F10 — Pruebas con `unittest`
- **Fecha:** 2026-12-03
- **Decisión:** Las pruebas van en `tests/` con `unittest` (viene con Python). Se ejecutan desde la raíz con
  `python -m unittest discover tests -v`. Los escenarios de prueba son dicts en el código (no creo archivos JSON).
- **Motivo:** No hay que instalar nada; el framework estaba pendiente en `DESICIONES.md`.
- **Alternativas descartadas:** `pytest` (hay que instalarlo).
- **Estado:** ✅ 87 pruebas pasan sin Pygame instalado.

---

## 2. Tarea 1 — Reloj lógico

### F5 — El reloj avanza en pasos fijos de 0,1 s
- **Fecha:** 2026-12-03
- **Decisión:** `update(dt)` guarda los segundos reales en `pending_time` y ejecuta pasos fijos de `TIME_STEP = 0.1`.
  El reloj se calcula como `round(ticks * 0.1, 1)` a partir de un contador entero, con un margen `EPSILON = 1e-9`.
- **Motivo:** El PDF pide un reloj independiente de la frecuencia de dibujo: con pasos fijos la partida es igual a
  30, 60 o 144 FPS. Con 0,1 s las frecuencias de ataque quedan exactas (10, 20 y 50 pasos).
- **Alternativas descartadas:** Usar `dt` tal cual (el resultado cambia con los FPS); pasos de 1 s (poca precisión);
  cola de eventos (más compleja).
- **Estado:** ✅ 2 s a 30, 60 y 144 FPS y en un solo `update(2)` dan `clock = 2.0`.

### F6 — `__init__` llama a `reset_fab_state()`
- **Fecha:** 2026-12-03
- **Decisión:** Única línea que agrego dentro de código de Valery: al final de `__init__`, `self.reset_fab_state()`.
- **Motivo:** Así mis atributos existen desde que se crea `Simulation`.
- **Alternativas descartadas:** Crearlos en `start()` (fallaría `update` antes de iniciar).
- **Estado:** ⚠️ Toca `__init__` (solo agrega una línea). ✅ Probado.

### F7 — No se inicia sin el N de reconstrucción
- **Fecha:** 2026-12-03
- **Decisión:** `start()` lanza `InvalidOperationError` si no hay escenario (`"scenario"`), si ya se inició
  (`"started"`) o si `rebuild_soldiers` es `None` (`"rebuild_soldiers"`). Si falla, nada cambia. Aún no exige torres.
- **Motivo:** D34: el usuario elige N antes de iniciar y no cambia después.
- **Alternativas descartadas:** N por defecto; exigir N solo si hay puentes.
- **Estado:** ✅

### F8 — Orden de un paso del reloj
- **Fecha:** 2026-12-03
- **Decisión:** Cada paso: movimientos (`_advance_movements`) → ataques (`_resolve_attacks`) → eliminación
  (`_check_elimination`) → salida (`_check_exit`) → tiempo (`_check_time_limit`). Si una etapa pone `result`, las
  siguientes no se ejecutan. `_finish(result)` termina la partida.
- **Motivo:** El PDF (sección 11) ordena: ataques, máquinas vivas en la salida, límite de tiempo. Los movimientos van
  primero para que en ese instante cada unidad ya esté en su lugar.
- **Alternativas descartadas:** Revisar el tiempo antes que los ataques.
- **Estado:** ✅

### F9 — `update` antes de iniciar o con el juego terminado no hace nada
- **Fecha:** 2026-12-03
- **Decisión:** `update(dt)` valida `dt` (número finito ≥ 0; si no, `InvalidDataError(dt)`) y, si no está corriendo,
  regresa sin cambiar nada. Al terminar, `started` sigue en `True`.
- **Motivo:** El front llama `update` en todos los frames, también en el menú. Para otra partida se crea otro
  `Simulation()` (D43).
- **Alternativas descartadas:** Lanzar error si no ha iniciado.
- **Estado:** ✅

---

## 3. Tarea 2 — Compras y presupuesto

### F11 — Se compra antes y durante la batalla, no al terminar
- **Fecha:** 2026-12-03
- **Decisión:** `buy_soldier(soldier_type)` funciona con un escenario cargado, antes o durante la batalla. Con la
  partida terminada lanza `InvalidOperationError("result")`; sin escenario, `("scenario")`.
- **Motivo:** El PDF (sección 13) pone "comprar soldados y ordenar transportes" entre las acciones de la interfaz.
- **Alternativas descartadas:** Solo antes; solo durante; también al terminar.
- **Estado:** ✅

### F12 — Dinero reservado = costo de vuelos autorizados
- **Fecha:** 2026-12-03
- **Decisión:** Comprar cobra del disponible al instante. Al autorizar un vuelo su costo pasa a reservado
  (`_reserve_money`) y al terminar la operación se gasta (`_spend_reserved`). El reservado no sirve para comprar.
- **Motivo:** El PDF (sección 10) pide distinguir disponible y reservado; el vuelo dura un tiempo, la compra no.
- **Alternativas descartadas:** Cobrar el vuelo de una vez (el reservado siempre sería 0).
- **Estado:** ✅

### F13 — Id de los soldados comprados
- **Fecha:** 2026-12-03
- **Decisión:** Primer id libre del tipo, con la forma del loader (`infantry_3` si ya existen 1 y 2).
- **Motivo:** Misma regla que los soldados iniciales (D54).
- **Alternativas descartadas:** Un prefijo distinto (`bought_1`).
- **Estado:** ✅

### F14 — Recompensas con `_collect_reward(machine)`
- **Fecha:** 2026-12-03
- **Decisión:** Suma `machine.reward` al disponible. El combate la llama solo cuando `take_damage` devuelve `True`,
  que pasa una sola vez por máquina (D39).
- **Motivo:** Un solo lugar para las recompensas.
- **Alternativas descartadas:** Guardar aparte las máquinas ya cobradas (duplica D39).
- **Estado:** ✅

### F15 — Errores de la compra
- **Fecha:** 2026-12-03
- **Decisión:** Tipo inexistente o que no es texto → `InvalidDataError(tipo)`; dinero insuficiente →
  `InvalidOperationError(tipo)`; reserva sin dinero → `InvalidOperationError("budget")`. Si falla, nada cambia.
- **Motivo:** Estilo de Valery (D15, D19): tipo de error y dato, sin texto.
- **Estado:** ✅

---

## 4. Tarea 3 — Combate

### F16 — Ref en `stats.py`: `effective_range(base_range, beta, height)`
- **Fecha:** 2026-12-03
- **Decisión:** Devuelve `base_range * (1 + beta * height)`; si un valor no es un número ≥ 0 lanza
  `InvalidDataError(valor)`. **Contrato con Valery (D73): no cambia nombre ni parámetros.**
- **Motivo:** Es una fórmula pura; Valery solo la importa para el peligro. `Tower` no guarda β ni la altura (D31).
- **Alternativas descartadas:** Método de `Tower`.
- **Estado:** ✅ ⚠️ Agrega a `stats.py` otra copia de `_is_number` (como D25).

### F17 — Distancia torre → convoy en 2D, alcance con ≤
- **Fecha:** 2026-12-03
- **Decisión:** Una máquina está al alcance si la distancia en 2D (D42) desde el vértice de la torre hasta la
  posición del convoy (`_convoy_position()`, F33) es **≤** Ref.
- **Motivo:** Todas las máquinas comparten posición (PDF, sección 6). "≤" como el radio de vigilancia ("no excede").
- **Alternativas descartadas:** "<" estricto.
- **Estado:** ✅

### F18 — Turno propio por soldado
- **Fecha:** 2026-12-03
- **Decisión:** `next_attack` (`soldier_id → paso`) guarda desde qué paso puede atacar cada soldado. Al llegar a la
  torre, el paso siguiente; después de atacar suma su periodo `round(1 / (frecuencia · 0,1))`: 10, 20 o 50 pasos.
- **Motivo:** El PDF pide atacar "en el siguiente instante" tras llegar y a la frecuencia de cada tipo.
- **Alternativas descartadas:** Turnos globales (toda la infantería en segundos exactos).
- **Estado:** ✅

### F19 — Sin blancos, el soldado queda listo
- **Fecha:** 2026-12-03
- **Decisión:** Si le toca y no hay máquinas a su alcance, dispara en el primer paso en que el convoy entre.
- **Motivo:** No castigar al soldado por algo que no controla.
- **Alternativas descartadas:** Perder el turno.
- **Estado:** ✅

### F20 — Desempate por id en orden de texto
- **Fecha:** 2026-12-03
- **Decisión:** Infantería y francotirador eligen la máquina viva con menor `(current_hp, id)`
  (`robot_1 < robot_10 < robot_2 < tank_1`).
- **Motivo:** Una comparación de tuplas; fácil de explicar.
- **Alternativas descartadas:** Orden natural (`tank_2 < tank_10`).
- **Estado:** ✅

### F21 — Ataques uno por uno, por id de soldado
- **Fecha:** 2026-12-03
- **Decisión:** En cada paso los soldados presentes atacan en orden de id; cada uno ve la vida ya actualizada, así
  nadie ataca una máquina destruida. El artillero daña a todas las vivas a su alcance.
- **Motivo:** Resultado determinista y sin disparos a máquinas muertas (PDF, sección 11).
- **Alternativas descartadas:** Ataques simultáneos.
- **Estado:** ✅

### F22 — Llegada a la torre: `_arrive_at_tower(soldier_id, vertex_id)`
- **Fecha:** 2026-12-03
- **Decisión:** Hace `Tower.arrive`, pone `status = "tower"` y `location_id`, y da turno para el paso siguiente.
  Torre o soldado inexistentes → `NotFoundError`; sin reserva → error de `Tower.arrive`. Si falla, nada cambia.
- **Motivo:** Un solo lugar para "llegar a una torre" (lo usan helicópteros y traslados).
- **Estado:** ✅

---

## 5. Tarea 4 — Condiciones de fin

### F24 — Victoria por eliminación en su propio método
- **Fecha:** 2026-12-03
- **Decisión:** `_check_elimination()` pone `"victory_elimination"` si no queda ninguna máquina viva; va justo
  después de los ataques.
- **Motivo:** Un método por condición, en el orden de la tabla del PDF.
- **Alternativas descartadas:** Revisarla dentro de `_resolve_attacks()`.
- **Estado:** ✅

### F25 — Derrota cuando el convoy queda en el vértice de salida
- **Fecha:** 2026-12-03
- **Decisión:** `_check_exit()` pone `"defeat"` si el convoy tiene al menos una máquina viva y su vértice actual es
  la salida. Cuenta al terminar el último corredor, no al entrar en él.
- **Motivo:** El PDF dice "llega a la salida"; en el último corredor todavía pueden destruirlo.
- **Alternativas descartadas:** Derrota al entrar al último corredor.
- **Estado:** ✅

### F26 — Empates resueltos por el orden del paso
- **Fecha:** 2026-12-03
- **Decisión:** Si la última máquina muere cuando el convoy está en la salida, es victoria por eliminación; si el
  convoy llega a la salida justo a los 300 s, es derrota.
- **Motivo:** Orden del PDF para coincidencias temporales.
- **Estado:** ✅ Probados los dos empates.

### F27 — Al terminar no agrego información extra
- **Fecha:** 2026-12-03
- **Decisión:** El front usa `get_result()` y `get_clock()`, que queda congelado en el instante del final.
- **Alternativas descartadas:** Un resumen aparte.
- **Estado:** ✅

---

## 6. Tarea 5 — Movimiento del convoy

### F29 — Mientras llega `choose_next_edge`, el convoy sigue la ruta inicial
- **Fecha:** 2026-12-03
- **Decisión:** `_choose_next_convoy_edge()` es el único lugar que elige el siguiente corredor, con la línea
  `# VAL: reemplazar por choose_next_edge(gm, current_id, previous_id, weight)`. Hoy llama a `_next_route_edge()`,
  que toma el siguiente corredor de `get_convoy_route()`.
- **Motivo:** Es lo que pide la sección 8; el cambio de Valery es de una línea.
- **Alternativas descartadas:** Recalcular Dijkstra en cada intersección (es la navegación reactiva de Valery).
- **Estado:** ✅ ⚠️ Provisional: no hace navegación reactiva ni la regla de no retroceder.

### F30 — Estado del movimiento en `Simulation`
- **Fecha:** 2026-12-03
- **Decisión:** Atributos `convoy_edge_id`, `convoy_target_id`, `convoy_progress` y `convoy_route_index`.
- **Motivo:** No toca el `__init__` de `Convoy`, que es de Valery.
- **Alternativas descartadas:** Guardarlos en `Convoy`.
- **Estado:** ✅

### F31 — El tiempo sobrante pasa al corredor siguiente
- **Fecha:** 2026-12-03
- **Decisión:** Si un corredor termina a mitad de un paso de 0,1 s, lo que sobra se usa en el siguiente (dos
  corredores de 3,33 s → llega a los 6,7 s). Lo mismo para vuelos y traslados.
- **Alternativas descartadas:** Redondear cada corredor (6,8 s, con error acumulado).
- **Estado:** ✅

### F32 — Cómo se mueve el convoy en cada paso
- **Fecha:** 2026-12-03
- **Decisión:** `_move_convoy` corre dentro de `_advance_movements()`. Al completar un corredor llama a
  `convoy.move_to(destino)` y, si no es la salida, elige el siguiente en ese instante. En la salida se detiene.
- **Motivo:** PDF, sección 6: decide en cada intersección y no cambia de dirección dentro de un corredor.
- **Estado:** ✅

### F33 — Posición dentro del corredor en línea recta
- **Fecha:** 2026-12-03
- **Decisión:** `_convoy_position()` interpola entre los extremos del corredor según `progreso / travel_time()`.
  Lectura pública `get_convoy_position()`.
- **Motivo:** Las torres atacan según la posición real y el front dibuja el avance.
- **Estado:** ✅

---

## 7. Tarea 6 — Helicópteros

### F35 — Recogida donde diga el usuario
- **Fecha:** 2026-12-03
- **Decisión:** `send_helicopter(helicopter_id, soldier_ids, pickup_id, destination_id)`. Si el helicóptero no está en
  la recogida, primero vuela vacío hasta allá, en la misma operación.
- **Motivo:** Mover soldados desde torres y helipuertos, no solo desde la base.
- **Alternativas descartadas:** Recoger siempre donde está el helicóptero.
- **Estado:** ✅

### F36 — Helipuertos como punto de recogida y destino; estado `"helipad"`
- **Fecha:** 2026-12-03
- **Decisión:** El PDF solo nombra el tipo "helipuerto" y Valery no le dio uso (D18). Decidí usarlos: el helicóptero
  recoge en base, torre o helipuerto y deja en torre o helipuerto (distintos). Un soldado parado en un helipuerto
  queda con `status = "helipad"` y `location_id` = el helipuerto. `soldier.py` no cambia: `Soldier` solo valida el
  estado al crearse.
- **Motivo:** Le da sentido al tipo helipuerto y conecta el transporte aéreo con el terrestre.
- **Alternativas descartadas:** Ignorar los helipuertos; helipuerto obligatorio para despegar. Para el estado:
  reusar `"base"` (cambiaría su significado) o `"transit"` (contradice D36).
- **Estado:** ✅ ⚠️ Agrega un valor a `Soldier.status`: le pido a Valery que lo agregue a `STATUSES`
  (`docs/fab/pendientes_fab.md`) y Serg debe dibujarlo. Si Valery no lo aprueba, se quitan los helipuertos de
  `_check_flight_point`, `_drop_soldiers`, `_send_by_ground` y `_end_trip`.

### F37 — Un helipuerto no tiene límite de soldados
- **Fecha:** 2026-12-03
- **Decisión:** En un helipuerto bajan todos; no hay reservas ni excedentes.
- **Motivo:** El PDF solo limita las torres (3 cupos).
- **Estado:** ✅

### F38 — Reservas al autorizar y excedentes al llegar
- **Fecha:** 2026-12-03
- **Decisión:** Al autorizar se reservan en la torre destino los cupos libres que haya. Al llegar bajan los
  reservados; con el resto el helicóptero busca la torre con cupo más cercana (línea recta; empate por menor id),
  reserva y vuela, hasta que no lleve a nadie o no haya espacio. Un destino lleno se acepta: todos van al reparto.
- **Motivo:** Es lo que dice el PDF (sección 9); las reservas evitan sobreocupar con vuelos simultáneos.
- **Alternativas descartadas:** Planear todo el reparto al autorizar.
- **Estado:** ✅ Probado con excedentes, empate y vuelos simultáneos.

### F39 — Los soldados suben al autorizar
- **Fecha:** 2026-12-03
- **Decisión:** Al ordenar el vuelo los soldados pasan a `"transit"`; si estaban en una torre dejan su cupo y de
  atacar en ese momento, aunque el helicóptero aún vaya a recogerlos.
- **Motivo:** Nadie más puede usarlos mientras el helicóptero llega; es lo más simple.
- **Alternativas descartadas:** Que suban cuando llega el helicóptero (habría que apartarlos aparte).
- **Estado:** ✅

### F40 — Estado de los vuelos en `Simulation.flights`
- **Fecha:** 2026-12-03
- **Decisión:** `flights` (`helicopter_id → vuelo`): soldados a bordo, reservados de la próxima parada, recogida,
  destino, fase (`to_pickup`, `to_destination`, `distributing`, `returning`), tramo actual, avance y costo.
  Lecturas: `get_helicopter_position()` y `get_helicopter_passengers()`.
- **Estado:** ✅

### F41 — El helicóptero siempre regresa a la base
- **Fecha:** 2026-12-03
- **Decisión:** Al autorizar: reserva el costo, `use()` y `available = False`. Tras el reparto vuelve a la base (con
  los que no cupieron o vacío); al llegar: esos soldados quedan en la base, se gasta el reservado y queda libre.
  Todo es un solo uso.
- **Motivo:** PDF, sección 9: el retorno es parte de la misma operación.
- **Alternativas descartadas:** Quedarse en la última torre.
- **Estado:** ✅

### F42 — Errores de `send_helicopter`
- **Fecha:** 2026-12-03
- **Decisión:** Sin escenario / terminado → `InvalidOperationError("scenario"/"result")`; helicóptero, vértice o
  soldado inexistente → `NotFoundError(id)`; ocupado o sin usos → `InvalidOperationError(helicopter_id)`; 0, más de 4
  o repetidos → `InvalidDataError(cantidad)`; vértice que no sirve → `InvalidOperationError(vértice)`; soldado no
  libre en la recogida → `InvalidOperationError(soldier_id)`; sin dinero → `InvalidOperationError("budget")`. Se
  puede ordenar antes de `start()`.
- **Estado:** ✅ Cada caso deja todo igual.

---

## 8. Tarea 7 — Traslados a pie y en moto

### F44 — Dos métodos para los traslados
- **Fecha:** 2026-12-03
- **Decisión:** `send_on_foot(soldier_id, destination_id)` y `send_by_motorcycle(soldier_ids, destination_id)`
  (1 o 2). Devuelven el id del traslado (`trip_1`...). Antes y durante la batalla, no al terminar.
- **Motivo:** Cada medio valida su cantidad (`Foot`/`Motorcycle.check_load`); más claro para el front.
- **Alternativas descartadas:** Un solo método con `mode`.
- **Estado:** ✅

### F45 — Origen y destino de un traslado
- **Fecha:** 2026-12-03
- **Decisión:** Origen: donde están los soldados (base, torre o helipuerto), libres; en moto los dos en el mismo
  lugar. Destino: base, torre construida o helipuerto, distinto del origen.
- **Motivo:** PDF, sección 7; helipuertos según F36.
- **Estado:** ✅ ⚠️ Depende de F36.

### F46 — Pesos a pie y en moto con infinito
- **Fecha:** 2026-12-03
- **Decisión:** `walk_weight(edge)` y `moto_weight(edge)` devuelven `walk_time`/`moto_time`, o `math.inf` si la
  arista no permite ese medio. Uso `dijkstra` y `path` de Valery; si no hay destino o el costo es infinito →
  `NotFoundError(destino)`. Los puentes destruidos los salta `neighbors()`.
- **Motivo:** Una ruta prohibida nunca le gana a una permitida y se detecta al final, sin copiar el grafo.
- **Alternativas descartadas:** Copia del grafo sin las aristas prohibidas.
- **Estado:** ✅

### F47 — Se rechaza si la torre no tiene cupo para todos
- **Fecha:** 2026-12-03
- **Decisión:** Torre destino con menos cupos libres (contando reservas) que soldados → `InvalidOperationError(destino)`.
  Si hay cupo se reserva al salir. Base y helipuertos sin límite. Motos ilimitadas.
- **Motivo:** El PDF pide revisar la capacidad antes de aceptar; el reparto es solo del helicóptero.
- **Alternativas descartadas:** Repartir excedentes como el helicóptero.
- **Estado:** ✅

### F48 — Avance y llegada de los traslados
- **Fecha:** 2026-12-03
- **Decisión:** Al salir quedan en `"transit"` (dejan torre y ataques). Avanzan arista por arista con sobrante. Al
  terminar cada arista se llama a `_on_edge_crossed` (desgaste, F51). Al llegar: torre → presente; base → `"base"`;
  helipuerto → `"helipad"`. Lectura `get_soldier_position(soldier_id)`.
- **Estado:** ✅

### F49 — Estado de los traslados en `Simulation.trips`
- **Fecha:** 2026-12-03
- **Decisión:** `trips` (`trip_id → traslado`): soldados, medio, vértices y aristas del camino, índice de la arista
  actual, avance, destino y `stopped`. `trip_counter` genera los ids.
- **Motivo:** El índice permite recalcular desde el siguiente vértice si cae un puente.
- **Estado:** ✅

---

## 9. Tarea 8 — Puentes dinámicos

### F51 — Desgaste y destrucción
- **Fecha:** 2026-12-03
- **Decisión:** En `_on_edge_crossed`: si es moto y la arista es un puente habilitado, resta 1 (una vez por moto,
  lleve 1 o 2 soldados). En 0, `_destroy_bridge` usa `disable_edge` de Valery. Si una moto termina de cruzar un
  puente que ya estaba destruido (había entrado antes), no resta: la resistencia nunca baja de 0.
- **Motivo:** PDF, sección 8: "los cruces iniciados previamente podrán terminar".
- **Estado:** ✅

### F52 — Quiénes reconstruyen
- **Fecha:** 2026-12-03
- **Decisión:** Los N primeros por id libres en la base (`"base"` y ubicados en la base). Quedan en `"rebuilding"`
  sin moverse de la base (D34) y al terminar vuelven a `"base"`.
- **Motivo:** D34.
- **Estado:** ✅

### F53 — Cola de reconstrucción
- **Fecha:** 2026-12-03
- **Decisión:** Si no hay N libres, el puente entra a `rebuild_queue` en orden de destrucción. En cada paso del reloj
  se intenta empezar el primero de la cola (cuenta cualquier soldado que llegue a la base o se compre).
- **Alternativas descartadas:** Reintentar solo cuando un soldado llega a la base.
- **Estado:** ✅

### F54 — El tiempo de reconstrucción empieza al asignar los soldados
- **Fecha:** 2026-12-03
- **Decisión:** `rebuilds` (`edge_id → soldados y tiempo que falta`). El tiempo es `rebuild_base_time / N` y corre
  desde que se asignan los N soldados, no desde la destrucción. Al terminar, `_finish_rebuild` devuelve la
  resistencia máxima y llama a `enable_edge`.
- **Estado:** ✅

### F55 — Recálculo de rutas y soldados detenidos
- **Fecha:** 2026-12-03
- **Decisión:** Al destruirse un puente, cada traslado cuyo camino **pendiente** lo use recalcula con Dijkstra desde
  el siguiente vértice (la arista que recorre ya "entró" y la termina). Si hay ruta, reemplaza lo que faltaba. Si no,
  termina el tramo actual y se **detiene** en ese vértice: sigue en `"transit"` con `location_id = None` (D36), su
  traslado queda con `stopped = True` y conserva su reserva en la torre destino. Lectura
  `get_stopped_soldiers()`; `get_soldier_position()` da el vértice donde espera. Los helicópteros no se afectan.
- **Motivo:** PDF, secciones 7 y 8.
- **Alternativas descartadas:** `location_id` con el vértice donde espera (contradice D36); cancelar el traslado.
- **Estado:** ✅

### F56 — Los detenidos reintentan al reconstruirse un puente
- **Fecha:** 2026-12-03
- **Decisión:** Cada vez que termina una reconstrucción, todos los traslados detenidos recalculan su ruta desde
  donde están; si ya hay camino, siguen.
- **Motivo:** PDF: reintentar "cuando se produzca un cambio de conectividad".
- **Estado:** ✅ Probado: se detiene a los 4 s, reintenta a los 8 s y llega a los 11 s.

### F57 — Orden en el paso y lecturas de puentes
- **Fecha:** 2026-12-03
- **Decisión:** En cada paso: helicópteros → traslados (con desgaste, destrucción y recálculo) → reconstrucciones. Si
  un puente termina de reconstruirse, los detenidos reintentan en ese mismo paso. Lecturas: `get_rebuilds()`,
  `get_rebuild_queue()`, `get_stopped_soldiers()`. No hay métodos de acción nuevos.
- **Estado:** ✅

---

## 10. Cambios a mi propio código (D82)

### F23, F28, F34, F43, F50, F58 — Sobrescrituras de código mío
- **Fecha:** 2026-12-03
- **Decisión:** Los métodos que dejé vacíos en la tarea 1 (`_resolve_attacks`, `_check_exit`,
  `_advance_movements`, `_advance_units`) y `_on_edge_crossed` (tarea 7) se llenaron en las tareas siguientes;
  `reset_fab_state()` creció con cada atributo nuevo; se actualizaron algunas descripciones (`_step`,
  `_resolve_attacks`, `_board`, `_move_trips`). En las pruebas, el corredor de `small_scenario()` pasó de 10 a
  1000 s y el empate salida/tiempo de `test_end.py` usa un corredor de 300 s, para que el convoy en movimiento no
  cambiara los resultados.
- **Motivo:** Eran los lugares previstos para conectar cada tarea.
- **Estado:** ⚠️ Sobrescritura de código propio, registrada como pide D82. Las 87 pruebas pasan.

---

## 11. Decisiones abiertas

| N.º | Tarea | Pregunta | Propuesta | Qué afecta |
|---|---|---|---|---|
| P10 | 3, 6, 7 | ¿Quién implementa la elección de torres (MST y S(p), sección 4 del PDF)? | Preguntar a Valery; mientras, las pruebas crean torres a mano. | Entrega. |

---

## 12. Resumen
- ✅ F1, F2, F5, F7, F8, F9, F10, F11, F12, F13, F14, F15, F17, F18, F19, F20, F21, F22, F24, F25, F26, F27, F30,
  F31, F32, F33, F35, F37, F38, F39, F40, F41, F42, F44, F46, F47, F48, F49, F51, F52, F53, F54, F55, F56, F57
- ❌ Ninguna
- ⚠️ F3 (archivos fuera del repo mientras trabajaba), F4 (se aparta de D17), F6 (una línea en `__init__`),
  F16 (copia de `_is_number`), F29 (provisional hasta `choose_next_edge`), F36 y F45 (estado `"helipad"` pendiente
  de Valery), F23/F28/F34/F43/F50/F58 (sobrescritura de código propio)
