# Pruebas de compra de soldados y presupuesto (tarea 2 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)

import unittest

from backend.simulation.simulation import Simulation
from backend.errors import InvalidDataError, InvalidOperationError
from tests.test_clock import small_scenario


def loaded_game(budget=1000):
    """Crea una simulación con el escenario mínimo cargado y el presupuesto indicado (sin iniciar)."""
    data = small_scenario()
    data["parameters"]["initial_budget"] = budget
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    return game


class TestBuySoldier(unittest.TestCase):  # Comprueba compras válidas, errores y que nada cambie si fallan

    def test_buy_ok(self):
        """Comprar infantería: aparece en la base, con el siguiente id, y se cobra 100."""
        game = loaded_game()
        soldier_id = game.buy_soldier("infantry")
        self.assertEqual(soldier_id, "infantry_2")  # el escenario ya trae infantry_1
        soldier = game.soldiers[soldier_id]
        self.assertEqual(soldier.status, "base")
        self.assertEqual(soldier.location_id, "B")
        self.assertEqual(game.get_budget(), {"available": 900, "reserved": 0})

    def test_ids_continue(self):
        """Los ids siguen el orden por tipo: sniper_1, sniper_2."""
        game = loaded_game()
        self.assertEqual(game.buy_soldier("sniper"), "sniper_1")
        self.assertEqual(game.buy_soldier("sniper"), "sniper_2")
        self.assertEqual(game.get_budget()["available"], 400)

    def test_exact_budget(self):
        """Con el dinero justo se puede comprar y queda en 0, nunca negativo."""
        game = loaded_game(500)
        game.buy_soldier("artillery")
        self.assertEqual(game.get_budget()["available"], 0)

    def test_not_enough_money(self):
        """Sin dinero suficiente da error y no se crea ni se cobra nada."""
        game = loaded_game(250)
        before = len(game.soldiers)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("sniper")
        self.assertEqual(len(game.soldiers), before)
        self.assertEqual(game.get_budget()["available"], 250)

    def test_invalid_type(self):
        """Un tipo que no existe (o que no es texto) da InvalidDataError."""
        game = loaded_game()
        for bad in ("tank", "", None, 5, ["infantry"]):
            with self.assertRaises(InvalidDataError):
                game.buy_soldier(bad)
        self.assertEqual(game.get_budget()["available"], 1000)

    def test_no_scenario(self):
        """Sin escenario no se puede comprar."""
        with self.assertRaises(InvalidOperationError):
            Simulation().buy_soldier("infantry")

    def test_buy_during_battle(self):
        """También se puede comprar con la batalla en marcha."""
        game = loaded_game()
        game.start()
        game.update(1)
        self.assertEqual(game.buy_soldier("infantry"), "infantry_2")

    def test_no_buy_after_end(self):
        """Con el juego terminado no se puede comprar y nada cambia."""
        game = loaded_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")
        self.assertEqual(game.get_budget()["available"], 1000)


class TestBudget(unittest.TestCase):  # Comprueba reservas de dinero y recompensas

    def test_reserve_and_spend(self):
        """Reservar mueve dinero a reservado; gastarlo lo saca del reservado."""
        game = loaded_game()
        game._reserve_money(50)
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 50})
        game._spend_reserved(50)
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_reserve_too_much(self):
        """No se puede reservar más de lo disponible y nada cambia."""
        game = loaded_game(40)
        with self.assertRaises(InvalidOperationError):
            game._reserve_money(50)
        self.assertEqual(game.get_budget(), {"available": 40, "reserved": 0})

    def test_reserved_money_cannot_buy(self):
        """El dinero reservado no sirve para comprar soldados."""
        game = loaded_game(150)
        game._reserve_money(100)
        with self.assertRaises(InvalidOperationError):
            game.buy_soldier("infantry")

    def test_collect_reward(self):
        """Destruir el tanque suma 150 al disponible."""
        game = loaded_game(0)
        tank = game.convoy.machines[0]
        killed = tank.take_damage(tank.max_hp)
        self.assertTrue(killed)
        game._collect_reward(tank)
        self.assertEqual(game.get_budget()["available"], 150)


if __name__ == "__main__":
    unittest.main()
