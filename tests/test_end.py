# Pruebas de las condiciones de fin (tarea 4 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)
# En varios casos el convoy se pone en la salida a mano con convoy.move_to para no esperar el recorrido.

import unittest

from backend.errors import InvalidOperationError
from tests.test_combat import combat_game, put_in_tower


class TestEnd(unittest.TestCase):  # Comprueba los tres finales y los empates del PDF

    def test_victory_elimination(self):
        """El artillero destruye robot y camión de un golpe: victoria por eliminación a los 0,1 s."""
        game = combat_game({"truck": 1, "robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")
        game.start()
        game.update(0.1)
        self.assertEqual(game.get_result(), "victory_elimination")
        self.assertEqual(game.get_clock(), 0.1)
        game.update(10)
        self.assertEqual(game.get_clock(), 0.1)  # el reloj queda congelado

    def test_defeat(self):
        """Una máquina viva en la salida: derrota."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.convoy.move_to("OUT")
        game.update(0.1)
        self.assertEqual(game.get_result(), "defeat")
        self.assertEqual(game.get_clock(), 0.1)
        self.assertFalse(game.is_running())

    def test_no_defeat_before_start(self):
        """Antes de iniciar no se revisa nada, aunque el convoy esté en la salida."""
        game = combat_game({"tank": 1}, {})
        game.convoy.move_to("OUT")
        game.update(1)
        self.assertIsNone(game.get_result())

    def test_tie_attack_before_exit(self):
        """Empate: el convoy está en la salida y la última máquina muere en ese mismo paso.
        Los ataques van primero, así que gana la resistencia (victoria por eliminación)."""
        game = combat_game({"robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")   # T1 alcanza la salida OUT (distancia 7,07 < 37,5)
        game.convoy.move_to("OUT")
        game.start()
        game.update(0.1)
        self.assertEqual(game.get_result(), "victory_elimination")

    def test_tie_exit_before_time(self):
        """Empate: el convoy llega a la salida justo a los 300 s. La salida va antes que el tiempo: derrota.
        El corredor se acorta a 300 s para que el convoy llegue moviéndose solo."""
        game = combat_game({"tank": 1}, {})
        game.maze_graph.get_edge("c1").length = 300
        game.start()
        game.update(299.9)
        self.assertIsNone(game.get_result())
        game.update(0.1)
        self.assertEqual(game.get_clock(), 300.0)
        self.assertEqual(game.get_result(), "defeat")

    def test_victory_resistance(self):
        """Sin llegada ni eliminación, a los 300 s gana la resistencia."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.update(300)
        self.assertEqual(game.get_result(), "victory_resistance")

    def test_no_buy_after_defeat(self):
        """Con la partida terminada no se puede comprar."""
        game = combat_game({"tank": 1}, {})
        game.start()
        game.convoy.move_to("OUT")
        game.update(0.1)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")


if __name__ == "__main__":
    unittest.main()
