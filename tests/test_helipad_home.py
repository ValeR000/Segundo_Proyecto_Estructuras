# Pruebas de los helicópteros con helipuerto como casa (Parte 16)

import unittest

from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from tests.test_clock import small_scenario
from tests.test_helicopter import put_in_tower_at


def home_game(helipads=True, walk_link=True):
    """GE: base B (0, 0), torre T1 (10, 0) con camino B-T1 (4 s a pie).
    Helipuertos HA (0, 5) y HB (5, 0), los dos a 5 de la base (empate: gana HA), y HC (12, 0), a 2 de T1.
    Con walk_link, HC-T1 (1 s a pie): de HC a la base se camina en 5 s. Helicóptero: velocidad 10."""
    data = small_scenario()
    plain = {"watch_radius": None, "height": None}
    vertices = [
        dict({"id": "B", "x": 0, "y": 0, "vertex_type": "base"}, **plain),
        {"id": "T1", "x": 10, "y": 0, "vertex_type": "tower_candidate", "watch_radius": 5, "height": 0},
    ]
    if helipads:
        vertices.append(dict({"id": "HA", "x": 0, "y": 5, "vertex_type": "helipad"}, **plain))
        vertices.append(dict({"id": "HB", "x": 5, "y": 0, "vertex_type": "helipad"}, **plain))
        vertices.append(dict({"id": "HC", "x": 12, "y": 0, "vertex_type": "helipad"}, **plain))
    edges = [{"id": "e1", "a": "B", "b": "T1", "walk_time": 4, "moto_time": 2,
              "is_bridge": False, "max_resistance": None}]
    if helipads and walk_link:
        edges.append({"id": "e2", "a": "HC", "b": "T1", "walk_time": 1, "moto_time": 1,
                      "is_bridge": False, "max_resistance": None})
    data["elevated_graph"]["vertices"] = vertices
    data["elevated_graph"]["edges"] = edges
    data["soldiers"] = {"infantry": 6, "sniper": 0, "artillery": 0}
    data["helicopters"] = {"count": 1, "speed": 10, "cost": 50, "max_uses": 3}
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    use_manual_towers(game, ("T1",))
    return game


def fill_t1(game):
    for soldier_id in ("infantry_4", "infantry_5", "infantry_6"):
        put_in_tower_at(game, soldier_id, "T1")


class TestHelipadHome(unittest.TestCase):

    def test_starts_at_helipad_nearest_to_base(self):
        game = home_game()
        self.assertEqual(game.nearest_helipad(0, 0), "HA")  # HA y HB empatan: gana el id menor
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "HA")

    def test_without_helipads_starts_at_base(self):
        game = home_game(helipads=False)
        self.assertIsNone(game.nearest_helipad(0, 0))
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "B")

    def test_ends_at_helipad_nearest_to_last_stop(self):
        """HA -> B (0,5 s), B -> T1 (1 s), T1 -> HC (0,2 s): termina en HC, no en la base."""
        game = home_game()
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game.start()
        game.update(2.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])
        self.assertTrue(heli.available)
        self.assertEqual(heli.location_id, "HC")
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_leftovers_land_and_walk_to_base(self):
        """T1 está llena: los 2 bajan en HC (1,7 s) y caminan HC-T1-B (5 s) como traslados a pie."""
        game = home_game()
        fill_t1(game)
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "B", "T1")
        game.start()
        game.update(2.0)
        self.assertTrue(heli.available)
        self.assertEqual(heli.location_id, "HC")
        self.assertEqual(heli.uses, 1)
        self.assertEqual(len(game.trips), 2)
        for trip in game.trips.values():
            self.assertEqual(trip["mode"], "foot")
            self.assertEqual(trip["vertices"], ["HC", "T1", "B"])
            self.assertEqual(trip["destination"], "B")

        game.update(5.0)
        self.assertEqual(game.trips, {})
        for soldier_id in ("infantry_1", "infantry_2"):
            self.assertEqual(game.soldiers[soldier_id].status, "base")
            self.assertEqual(game.soldiers[soldier_id].location_id, "B")

    def test_no_walk_path_flies_them_to_base(self):
        """Sin camino a pie desde HC: T1 -> HC (1,7 s), HC -> B (1,2 s, bajan), B -> HA (0,5 s)."""
        game = home_game(walk_link=False)
        fill_t1(game)
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "B", "T1")
        game.start()
        game.update(3.0)
        for soldier_id in ("infantry_1", "infantry_2"):
            self.assertEqual(game.soldiers[soldier_id].status, "base")
            self.assertEqual(game.soldiers[soldier_id].location_id, "B")
        self.assertFalse(heli.available)
        self.assertEqual(game.trips, {})

        game.update(0.5)
        self.assertTrue(heli.available)
        self.assertEqual(heli.location_id, "HA")
        self.assertEqual(heli.uses, 1)
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_remove_helipad_moves_helicopter(self):
        game = home_game()
        heli = game.helicopters["helicopter_1"]

        preview = game.preview_edit("HA")
        self.assertEqual(preview, {"cancelled_orders": [], "back_to_base": []})

        game.remove_elevated_vertex("HA")
        self.assertEqual(heli.location_id, "HB")
        game.remove_elevated_vertex("HB")
        self.assertEqual(heli.location_id, "HC")
        game.remove_elevated_vertex("HC")
        self.assertEqual(heli.location_id, "B")

    def test_cancel_before_start_keeps_helicopter_in_place(self):
        game = home_game()
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")

        game.add_elevated_vertex({"id": "X", "x": 1, "y": 1, "vertex_type": "transit",
                                  "watch_radius": None, "height": None})

        self.assertEqual(game.flights, {})
        self.assertTrue(heli.available)
        self.assertEqual(heli.uses, 0)
        self.assertEqual(heli.location_id, "HA")
        self.assertEqual(game.soldiers["infantry_1"].location_id, "B")


if __name__ == "__main__":
    unittest.main()
