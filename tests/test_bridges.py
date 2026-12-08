# Pruebas de los puentes dinámicos (tarea 8 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)
# Las torres se crean a mano porque la elección de torres todavía no existe (P10).

import unittest

from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from backend.errors import InvalidOperationError
from tests.test_clock import small_scenario


def make_game(edges, extra_vertices, rebuild_soldiers, infantry=6):
    """Arma un escenario con base B (0, 0), torres T1 (10, 0) y T2 (20, 0) y los vértices y aristas
    que se pidan. Tiempo base de reconstrucción: 5 s (de small_scenario)."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    vertices = [
        {"id": "B", "x": 0, "y": 0, "vertex_type": "base", "watch_radius": None, "height": None},
        dict({"id": "T1", "x": 10, "y": 0}, **candidate),
        dict({"id": "T2", "x": 20, "y": 0}, **candidate),
    ]
    for vertex_id, x, y in extra_vertices:
        vertices.append(dict({"id": vertex_id, "x": x, "y": y}, **candidate))
    data["elevated_graph"]["vertices"] = vertices
    data["elevated_graph"]["edges"] = edges
    data["soldiers"] = {"infantry": infantry, "sniper": 0, "artillery": 0}
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(rebuild_soldiers)
    tower_ids = []
    for vertex in vertices:
        if vertex["id"] != "B":
            tower_ids.append(vertex["id"])
    use_manual_towers(game, tower_ids)
    return game


def edge(edge_id, a, b, walk, moto, resistance=None):
    """Arista de GE para el JSON; si se da resistencia, es un puente."""
    return {"id": edge_id, "a": a, "b": b, "walk_time": walk, "moto_time": moto,
            "is_bridge": resistance is not None, "max_resistance": resistance}


def bridge_game(rebuild_soldiers=2):
    """Puente e1 B-T1 (a pie 4, moto 2, resistencia 2) y camino alterno B-T2 (20 / 5) + T2-T1 (3 / 1)."""
    edges = [edge("e1", "B", "T1", 4, 2, 2), edge("e4", "B", "T2", 20, 5), edge("e2", "T1", "T2", 3, 1)]
    return make_game(edges, [], rebuild_soldiers)


def route_game(rebuild_soldiers):
    """B-T1 (4 / 2); puente e2 T1-T2 (3 / 1, resistencia 1); B-T2 (20 / 10); puente e5 T1-T3 (3 / 1,
    resistencia 1). T3 (10, 10) solo se alcanza por el puente e5."""
    edges = [edge("e1", "B", "T1", 4, 2), edge("e2", "T1", "T2", 3, 1, 1),
             edge("e4", "B", "T2", 20, 10), edge("e5", "T1", "T3", 3, 1, 1)]
    return make_game(edges, [("T3", 10, 10)], rebuild_soldiers)


class TestWear(unittest.TestCase):  # Comprueba el desgaste y la destrucción

    def test_moto_wears_foot_does_not(self):
        """Una moto que cruza resta 1; un soldado a pie no resta nada."""
        game = bridge_game()
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1", "infantry_2"], "T1")  # una moto con dos soldados: resta 1
        game.send_on_foot("infantry_3", "T1")
        game.start()
        game.update(4.0)
        self.assertEqual(bridge.current_resistance, 1)
        self.assertTrue(bridge.enabled)

    def test_destroy_and_rebuild(self):
        """Dos motos dejan el puente en 0: se destruye y empieza la reconstrucción con los 2 primeros
        soldados libres de la base. Tarda 5 / 2 = 2,5 s y al terminar el puente vuelve como nuevo."""
        game = bridge_game(rebuild_soldiers=2)
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        self.assertEqual(bridge.current_resistance, 0)
        self.assertFalse(bridge.enabled)
        self.assertEqual(game.get_rebuilds()[0]["soldiers"], ["infantry_3", "infantry_4"])
        self.assertEqual(game.soldiers["infantry_3"].status, "rebuilding")
        self.assertEqual(game.soldiers["infantry_3"].location_id, "B")
        game.update(2.4)
        self.assertFalse(bridge.enabled)
        game.update(0.1)                                     # 4,5 s = 2,0 + 2,5
        self.assertTrue(bridge.enabled)
        self.assertEqual(bridge.current_resistance, 2)
        self.assertEqual(game.soldiers["infantry_3"].status, "base")
        self.assertEqual(game.get_rebuilds(), [])

    def test_started_crossing_finishes(self):
        """Tres motos cruzan a la vez: la segunda lo destruye y la tercera, que ya había entrado,
        termina de cruzar sin restar más (la resistencia no baja de 0)."""
        game = bridge_game(rebuild_soldiers=5)               # nadie reconstruye: hay 3 libres
        bridge = game.elevated_graph.get_edge("e1")
        for soldier_id in ("infantry_1", "infantry_2", "infantry_3"):
            game.send_by_motorcycle([soldier_id], "T1")
        game.start()
        game.update(2.0)
        self.assertEqual(bridge.current_resistance, 0)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)

    def test_rebuilding_soldier_is_busy(self):
        """Un soldado que reconstruye no puede salir a otro lado."""
        game = bridge_game(rebuild_soldiers=2)
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        with self.assertRaises(InvalidOperationError):
            game.send_on_foot("infantry_3", "T2")


class TestQueue(unittest.TestCase):  # Comprueba la cola de reconstrucción

    def test_waits_for_soldiers(self):
        """Con N = 5 y solo 4 libres, el puente espera en la cola. Al comprar uno más, la reconstrucción
        empieza en el paso siguiente y tarda 5 / 5 = 1 s desde ahí (la espera no cuenta)."""
        game = bridge_game(rebuild_soldiers=5)
        bridge = game.elevated_graph.get_edge("e1")
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(3.0)
        self.assertEqual(game.get_rebuild_queue(), ["e1"])
        self.assertEqual(game.get_rebuilds(), [])
        game.buy_soldier("infantry")
        game.update(0.1)                                     # 3,1 s: empieza
        self.assertEqual(game.get_rebuild_queue(), [])
        self.assertEqual(len(game.get_rebuilds()[0]["soldiers"]), 5)
        game.update(0.9)
        self.assertFalse(bridge.enabled)
        game.update(0.1)                                     # 4,1 s = 3,1 + 1
        self.assertTrue(bridge.enabled)


class TestReroute(unittest.TestCase):  # Comprueba el recálculo, la detención y el reintento

    def test_reroute_with_alternative(self):
        """A pie de B a T2 (por e1 + e2 = 7 s). Una moto destruye e2 a los 3 s: el soldado a pie, que va
        por e1, termina ese tramo y sigue por T1-B-T2 (4 + 4 + 20): llega a los 28 s."""
        game = route_game(rebuild_soldiers=10)               # nadie reconstruye
        game.send_on_foot("infantry_1", "T2")
        game.send_by_motorcycle(["infantry_2"], "T2")
        game.start()
        game.update(3.0)
        self.assertFalse(game.elevated_graph.get_edge("e2").enabled)
        self.assertEqual(game.trips["trip_1"]["vertices"], ["B", "T1", "B", "T2"])
        game.update(24.9)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.1)
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.soldiers["infantry_1"].location_id, "T2")

    def test_stop_and_retry(self):
        """A pie de B a T3 (e1 + e5). Una moto destruye e5 a los 3 s y T3 no tiene otro camino: el soldado
        termina e1 y se detiene en T1 (sigue en tránsito y conserva su cupo en T3). Con N = 1 el puente
        se reconstruye a los 8 s (3 + 5); el detenido reintenta, sigue por e5 y llega a los 11 s."""
        game = route_game(rebuild_soldiers=1)
        game.send_on_foot("infantry_1", "T3")
        game.send_by_motorcycle(["infantry_2"], "T3")
        game.start()
        game.update(4.0)
        self.assertEqual(game.get_stopped_soldiers(), [("infantry_1", "T1")])
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("transit", None))
        self.assertEqual(game.get_soldier_position("infantry_1"), (10, 0))
        self.assertIn("infantry_1", game.towers["T3"].reserved)
        game.update(3.9)                                     # 7,9 s: sigue detenido
        self.assertEqual(game.get_stopped_soldiers(), [("infantry_1", "T1")])
        game.update(0.1)                                     # 8,0 s: reconstruido, reintenta
        self.assertEqual(game.get_stopped_soldiers(), [])
        game.update(2.9)
        self.assertEqual(soldier.status, "transit")
        game.update(0.1)                                     # 11,0 s
        self.assertEqual((soldier.status, soldier.location_id), ("tower", "T3"))

    def test_reset_clears_bridges_state(self):
        """reset_fab_state borra reconstrucciones y cola."""
        game = bridge_game()
        game.send_by_motorcycle(["infantry_1"], "T1")
        game.send_by_motorcycle(["infantry_2"], "T1")
        game.start()
        game.update(2.0)
        game.reset_fab_state()
        self.assertEqual(game.get_rebuilds(), [])
        self.assertEqual(game.get_rebuild_queue(), [])


if __name__ == "__main__":
    unittest.main()
