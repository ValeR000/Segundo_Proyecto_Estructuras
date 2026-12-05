# Pruebas de los traslados terrestres (tarea 7 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)
# Las torres se crean a mano porque la elección de torres todavía no existe (P10).

import unittest

from backend.simulation.simulation import Simulation, walk_weight, moto_weight
from backend.model.tower import Tower
from backend.graphs.edge import Edge
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario
from tests.test_helicopter import put_in_tower_at


def ground_game():
    """GE de prueba (tiempos a pie / en moto):
    B -e1(4 / 2)- T1 -e2(3 / sin moto)- T2 ;  B -e4(20 / 5)- T2 ;  B -e3(5 / 1)- H (helipuerto).
    T3 es una torre aislada (sin caminos) y X un vértice de tránsito. 4 infantes en la base."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    plain = {"watch_radius": None, "height": None}
    data["elevated_graph"]["vertices"] = [
        dict({"id": "B", "x": 0, "y": 0, "vertex_type": "base"}, **plain),
        dict({"id": "T1", "x": 10, "y": 0}, **candidate),
        dict({"id": "T2", "x": 20, "y": 0}, **candidate),
        dict({"id": "T3", "x": 40, "y": 0}, **candidate),
        dict({"id": "H", "x": 0, "y": 10, "vertex_type": "helipad"}, **plain),
        dict({"id": "X", "x": 5, "y": 5, "vertex_type": "transit"}, **plain),
    ]

    def edge(edge_id, a, b, walk, moto):
        return {"id": edge_id, "a": a, "b": b, "walk_time": walk, "moto_time": moto,
                "is_bridge": False, "max_resistance": None}

    data["elevated_graph"]["edges"] = [
        edge("e1", "B", "T1", 4, 2),
        edge("e2", "T1", "T2", 3, None),
        edge("e3", "B", "H", 5, 1),
        edge("e4", "B", "T2", 20, 5),
        edge("e5", "B", "X", 1, 1),
    ]
    data["soldiers"] = {"infantry": 4, "sniper": 0, "artillery": 0}
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    for vertex_id in ("T1", "T2", "T3"):
        game.towers[vertex_id] = Tower(vertex_id)
    return game


class TestWeights(unittest.TestCase):  # Comprueba las funciones de peso a pie y en moto

    def test_weights(self):
        """Devuelven el tiempo del medio, o infinito si la arista no lo permite."""
        both = Edge("a", "B", "T1", walk_time=4, moto_time=2)
        foot_only = Edge("b", "B", "T1", walk_time=3, moto_time=None)
        self.assertEqual(walk_weight(both), 4)
        self.assertEqual(moto_weight(both), 2)
        self.assertEqual(moto_weight(foot_only), float("inf"))


class TestGroundTrips(unittest.TestCase):  # Comprueba rutas, tiempos, llegadas y posiciones

    def test_on_foot_to_tower(self):
        """A pie de B a T1 (4 s): sale en tránsito con cupo reservado y llega presente en la torre."""
        game = ground_game()
        trip_id = game.send_on_foot("infantry_1", "T1")
        self.assertEqual(trip_id, "trip_1")
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1"])
        game.start()
        game.update(2.0)
        x, y = game.get_soldier_position("infantry_1")
        self.assertAlmostEqual(x, 5)
        self.assertAlmostEqual(y, 0)
        game.update(2.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.trips, {})

    def test_foot_takes_shortest_route(self):
        """A pie de B a T2: B-T1-T2 cuesta 7 y B-T2 cuesta 20. Llega a los 7 s, no antes."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T2")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T1", "T2"])
        game.start()
        game.update(6.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1"])

    def test_moto_avoids_foot_only_path(self):
        """En moto, e2 no se puede usar: dos soldados van juntos por B-T2 y tardan 5 s."""
        game = ground_game()
        game.send_by_motorcycle(["infantry_1", "infantry_2"], "T2")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T2"])
        game.start()
        game.update(5.0)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1", "infantry_2"])

    def test_destroyed_bridge_is_avoided(self):
        """Con e1 deshabilitada, a pie de B a T1 va por B-T2-T1 (20 + 3 = 23 s)."""
        game = ground_game()
        game.elevated_graph.disable_edge("e1")
        game.send_on_foot("infantry_1", "T1")
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T2", "T1"])
        game.start()
        game.update(22.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")

    def test_tower_to_base(self):
        """Un soldado sale de T1 y vuelve a la base: libera su cupo y deja de atacar al salir."""
        game = ground_game()
        put_in_tower_at(game, "infantry_1", "T1")
        game.send_on_foot("infantry_1", "B")
        self.assertEqual(game.towers["T1"].soldiers, [])
        self.assertNotIn("infantry_1", game.next_attack)
        game.start()
        game.update(4.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("base", "B"))

    def test_helipad_and_back(self):
        """A pie a un helipuerto (5 s) queda "helipad"; de ahí a T1 por H-B-T1 (5 + 4 = 9 s)."""
        game = ground_game()
        game.send_on_foot("infantry_1", "H")
        game.start()
        game.update(5.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("helipad", "H"))
        game.send_on_foot("infantry_1", "T1")
        game.update(9.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])

    def test_trip_ids_increase(self):
        """Cada traslado recibe un id nuevo."""
        game = ground_game()
        self.assertEqual(game.send_on_foot("infantry_1", "T1"), "trip_1")
        self.assertEqual(game.send_on_foot("infantry_2", "T1"), "trip_2")

    def test_position_standing(self):
        """Un soldado quieto está en las coordenadas de su vértice; uno inexistente da NotFoundError."""
        game = ground_game()
        self.assertEqual(game.get_soldier_position("infantry_1"), (0, 0))
        with self.assertRaises(NotFoundError):
            game.get_soldier_position("ghost")

    def test_reset_clears_trips(self):
        """reset_fab_state borra los traslados y reinicia el contador."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T1")
        game.reset_fab_state()
        self.assertEqual(game.trips, {})
        self.assertEqual(game.trip_counter, 0)


class TestGroundErrors(unittest.TestCase):  # Comprueba cada error y que nada cambie si falla

    def test_errors(self):
        """Cada caso inválido lanza su error y deja todo igual."""
        game = ground_game()
        put_in_tower_at(game, "infantry_3", "T1")
        cases = [
            (InvalidDataError, game.send_by_motorcycle, (["infantry_1", "infantry_2", "infantry_4"], "T1")),
            (InvalidDataError, game.send_by_motorcycle, ([], "T1")),
            (InvalidDataError, game.send_by_motorcycle, (["infantry_1", "infantry_1"], "T1")),
            (InvalidDataError, game.send_by_motorcycle, ("infantry_1", "T1")),
            (NotFoundError, game.send_on_foot, ("ghost", "T1")),
            (NotFoundError, game.send_on_foot, ("infantry_1", "ZZ")),
            (InvalidOperationError, game.send_on_foot, ("infantry_1", "X")),     # tránsito
            (InvalidOperationError, game.send_on_foot, ("infantry_1", "B")),     # mismo lugar
            (InvalidOperationError, game.send_by_motorcycle, (["infantry_1", "infantry_3"], "T2")),  # lugares distintos
            (NotFoundError, game.send_on_foot, ("infantry_1", "T3")),            # torre aislada: sin ruta
        ]
        for error, method, args in cases:
            with self.assertRaises(error, msg=str(args)):
                method(*args)
            self.assertEqual(game.trips, {})
            self.assertEqual(game.soldiers["infantry_1"].status, "base")
            self.assertEqual(game.towers["T1"].reserved, [])

    def test_no_route_for_moto(self):
        """Si el único camino no permite moto (costo infinito), no hay ruta."""
        game = ground_game()
        game.elevated_graph.disable_edge("e4")
        game.elevated_graph.disable_edge("e1")
        game.elevated_graph.add_edge(Edge("e6", "B", "T1", walk_time=1, moto_time=None))
        with self.assertRaises(NotFoundError):
            game.send_by_motorcycle(["infantry_1"], "T2")

    def test_tower_without_space(self):
        """T1 con 2 presentes: no caben 2 más en moto (error), pero sí 1 a pie."""
        game = ground_game()
        put_in_tower_at(game, "infantry_3", "T1")
        put_in_tower_at(game, "infantry_4", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_by_motorcycle(["infantry_1", "infantry_2"], "T1")
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        game.send_on_foot("infantry_1", "T1")
        self.assertEqual(game.towers["T1"].free_slots(), 0)

    def test_soldier_already_traveling(self):
        """Un soldado en camino no puede salir en otro traslado ni en helicóptero."""
        game = ground_game()
        game.send_on_foot("infantry_1", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_1", "T2")

    def test_no_scenario_and_game_over(self):
        """Sin escenario o con la partida terminada no se puede ordenar un traslado."""
        with self.assertRaises(InvalidOperationError):
            Simulation().send_on_foot("infantry_1", "T1")
        game = ground_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_1", "T1")


if __name__ == "__main__":
    unittest.main()
