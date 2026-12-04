# Pruebas del movimiento del convoy (tarea 5 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)

import unittest

from backend.simulation.simulation import Simulation
from backend.model.tower import Tower
from tests.test_clock import small_scenario
from tests.test_combat import put_in_tower


def two_corridor_game():
    """Laberinto IN (0,10) -> M (5,10) -> OUT (10,10). Cada corredor: largo 10, velocidad 3 = 3,333... s.
    Un tanque y ningún soldado en torres."""
    data = small_scenario()
    data["maze_graph"] = {
        "vertices": [
            {"id": "IN", "x": 0, "y": 10, "vertex_type": "entrance"},
            {"id": "M", "x": 5, "y": 10, "vertex_type": None},
            {"id": "OUT", "x": 10, "y": 10, "vertex_type": "exit"},
        ],
        "edges": [
            {"id": "c1", "a": "IN", "b": "M", "length": 10, "speed": 3},
            {"id": "c2", "a": "M", "b": "OUT", "length": 10, "speed": 3},
        ],
    }
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    return game


class TestConvoyMovement(unittest.TestCase):  # Comprueba tiempos, posición y llegada del convoy

    def test_no_move_before_start(self):
        """Antes de iniciar el convoy sigue en la entrada."""
        game = two_corridor_game()
        game.update(5)
        self.assertEqual(game.convoy.current_vertex_id, "IN")
        self.assertEqual(game.get_convoy_position(), (0, 10))

    def test_first_corridor_time(self):
        """El primer corredor dura 3,33 s: a los 3,3 s sigue dentro; a los 3,4 s ya está en M."""
        game = two_corridor_game()
        game.start()
        game.update(0.1)
        self.assertEqual(game.convoy_edge_id, "c1")
        game.update(3.2)
        self.assertEqual(game.convoy.current_vertex_id, "IN")
        game.update(0.1)
        self.assertEqual(game.convoy.current_vertex_id, "M")
        self.assertEqual(game.convoy.previous_vertex_id, "IN")
        self.assertEqual(game.convoy_edge_id, "c2")  # eligió el siguiente en la intersección

    def test_leftover_time_carries(self):
        """El sobrante pasa al corredor siguiente: llega a la salida a los 6,7 s (no a los 6,8) y pierde."""
        game = two_corridor_game()
        game.start()
        game.update(6.6)
        self.assertIsNone(game.get_result())
        game.update(0.1)
        self.assertEqual(game.convoy.current_vertex_id, "OUT")
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 6.7)

    def test_position_in_middle(self):
        """A los 5 s de un corredor de 10 s el convoy está en su punto medio."""
        game = Simulation()
        data = small_scenario()
        data["maze_graph"]["edges"][0]["length"] = 10
        game.load_scenario(data)
        game.set_rebuild_soldiers(1)
        game.start()
        game.update(5)
        x, y = game.get_convoy_position()
        self.assertAlmostEqual(x, 5)
        self.assertAlmostEqual(y, 10)

    def test_no_position_without_scenario(self):
        """Sin escenario no hay posición."""
        self.assertIsNone(Simulation().get_convoy_position())

    def test_reset_clears_movement(self):
        """reset_fab_state borra el corredor actual y el avance."""
        game = two_corridor_game()
        game.start()
        game.update(1)
        game.reset_fab_state()
        self.assertIsNone(game.convoy_edge_id)
        self.assertEqual(game.convoy_progress, 0.0)
        self.assertEqual(game.convoy_route_index, 0)


class TestCombatWhileMoving(unittest.TestCase):  # Comprueba que las torres atacan según la posición real

    def test_enters_range_while_moving(self):
        """Torre en (8,05; 10), altura 0, beta 0: la infantería alcanza 5. El convoy avanza 1 unidad por
        segundo desde (0, 10), así que entra en alcance pasados los 3,05 s: primer ataque a los 3,1 s.
        Luego llega a la salida a los 10 s con el tanque vivo: derrota."""
        data = small_scenario()
        data["maze_graph"]["edges"][0]["length"] = 10
        data["elevated_graph"]["vertices"][1]["x"] = 8.05
        data["elevated_graph"]["vertices"][1]["y"] = 10
        data["elevated_graph"]["vertices"][1]["height"] = 0
        data["parameters"]["beta"] = 0
        game = Simulation()
        game.load_scenario(data)
        game.set_rebuild_soldiers(1)
        game.towers["T1"] = Tower("T1")
        put_in_tower(game, "infantry_1")
        tank = game.convoy.machines[0]
        game.start()
        game.update(3.0)
        self.assertEqual(tank.current_hp, 200)
        game.update(0.1)
        self.assertEqual(tank.current_hp, 190)
        game.update(10)
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 10.0)
        self.assertTrue(tank.is_alive())


if __name__ == "__main__":
    unittest.main()
