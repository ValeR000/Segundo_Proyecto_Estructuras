# Pruebas de los helicópteros (tarea 6 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)
# Las torres se crean a mano porque la elección de torres todavía no existe (P10).

import unittest

from backend.simulation.simulation import Simulation
from tests.helpers import use_manual_towers
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario


def heli_game(budget=1000, helicopters=1, max_uses=3, towers=("T1", "T2", "T4")):
    """Escenario para vuelos. Helicópteros con velocidad 10 y costo 50; 6 infantes en la base B (0, 0).
    Distancias: B->T1 (6, 8) = 10 (1 s); T1->T2 (12, 8) = 6; T1->T4 (0, 8) = 6 (empate con T2);
    B->H (helipuerto 0, 10) = 10 (1 s). T3 es candidato sin torre y X es de tránsito."""
    data = small_scenario()
    candidate = {"vertex_type": "tower_candidate", "watch_radius": 5, "height": 0}
    plain = {"watch_radius": None, "height": None}
    data["elevated_graph"]["vertices"] = [
        dict({"id": "B", "x": 0, "y": 0, "vertex_type": "base"}, **plain),
        dict({"id": "T1", "x": 6, "y": 8}, **candidate),
        dict({"id": "T2", "x": 12, "y": 8}, **candidate),
        dict({"id": "T3", "x": 30, "y": 30}, **candidate),
        dict({"id": "T4", "x": 0, "y": 8}, **candidate),
        dict({"id": "H", "x": 0, "y": 10, "vertex_type": "helipad"}, **plain),
        dict({"id": "X", "x": 3, "y": 3, "vertex_type": "transit"}, **plain),
    ]
    data["elevated_graph"]["edges"] = [
        {"id": "e1", "a": "B", "b": "T1", "walk_time": 4, "moto_time": 2,
         "is_bridge": False, "max_resistance": None},
    ]
    data["soldiers"] = {"infantry": 6, "sniper": 0, "artillery": 0}
    data["helicopters"] = {"count": helicopters, "speed": 10, "cost": 50, "max_uses": max_uses}
    data["parameters"]["initial_budget"] = budget
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    use_manual_towers(game, towers)
    for helicopter in game.helicopters.values():
        helicopter.location_id = "B"  # estas pruebas miden los tiempos saliendo de la base (D118 los pondría en H)
    return game


class TestHelicopterFlight(unittest.TestCase):  # Comprueba un vuelo completo, cobro, usos y posiciones

    def test_basic_flight(self):
        """Vuelo B -> T1 con 2 infantes: al autorizar se reserva el dinero y los cupos; al llegar bajan;
        al llegar a su helipuerto final (H, el más cercano a T1) se gasta el dinero y queda libre."""
        game = heli_game()
        heli = game.helicopters["helicopter_1"]
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "B", "T1")
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 50})
        self.assertEqual(heli.uses, 1)
        self.assertFalse(heli.available)
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1", "infantry_2"])
        self.assertEqual(game.get_helicopter_passengers("helicopter_1"), ["infantry_1", "infantry_2"])

        game.start()
        game.update(0.5)
        x, y = game.get_helicopter_position("helicopter_1")
        self.assertAlmostEqual(x, 3)
        self.assertAlmostEqual(y, 4)

        game.update(0.5)                                   # 1 s: llega a T1
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1", "infantry_2"])
        self.assertEqual(game.soldiers["infantry_1"].status, "tower")
        self.assertEqual(game.get_helicopter_passengers("helicopter_1"), [])

        game.update(1.0)                                   # T1 -> H: raíz(40) / 10 = 0,63 s
        self.assertTrue(heli.available)
        self.assertEqual(heli.location_id, "H")
        self.assertEqual(game.get_budget(), {"available": 950, "reserved": 0})

    def test_no_move_before_start(self):
        """Se puede ordenar antes de iniciar, pero el vuelo avanza solo con la batalla en marcha."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game.update(5)
        self.assertEqual(game.get_helicopter_position("helicopter_1"), (0, 0))

    def test_excess_to_nearest_tower(self):
        """T1 ya tiene 2: baja 1 y los otros 3 van a la torre más cercana con espacio.
        T2 y T4 están a la misma distancia (6): gana el menor id, T2."""
        game = heli_game()
        put_in_tower_at(game, "infantry_5", "T1")
        put_in_tower_at(game, "infantry_6", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3", "infantry_4"], "B", "T1")
        self.assertEqual(game.towers["T1"].reserved, ["infantry_1"])
        game.start()
        game.update(1.0)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)
        self.assertEqual(game.towers["T2"].reserved, ["infantry_2", "infantry_3", "infantry_4"])
        game.update(0.6)                                   # T1 -> T2: 0,6 s
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_2", "infantry_3", "infantry_4"])
        self.assertEqual(game.towers["T4"].soldiers, [])
        self.assertEqual(game.helicopters["helicopter_1"].uses, 1)   # todo en un solo uso

    def test_leftovers_return_to_base(self):
        """Si no caben en ninguna torre, regresan a la base. Aquí H no tiene camino a pie a la base:
        el helicóptero los lleva volando T1 -> H (0,63 s) -> B (1 s) y luego vuelve a H (1 s)."""
        game = heli_game(towers=("T1",))
        put_in_tower_at(game, "infantry_5", "T1")
        put_in_tower_at(game, "infantry_6", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "T1")
        game.start()
        game.update(3.0)
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_5", "infantry_6", "infantry_1"])
        for soldier_id in ("infantry_2", "infantry_3"):
            self.assertEqual(game.soldiers[soldier_id].status, "base")
            self.assertEqual(game.soldiers[soldier_id].location_id, "B")
        self.assertFalse(game.helicopters["helicopter_1"].available)   # todavía va de B a H
        game.update(0.7)
        self.assertTrue(game.helicopters["helicopter_1"].available)
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "H")
        self.assertEqual(game.helicopters["helicopter_1"].uses, 1)   # todo en un solo uso

    def test_helipad_destination_and_pickup(self):
        """A un helipuerto bajan todos (estado "helipad"). El helicóptero se queda en H (su helipuerto
        más cercano). Después se recogen ahí y van a T1, en una sola operación."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "H")
        game.start()
        game.update(1.0)
        soldier = game.soldiers["infantry_1"]
        self.assertEqual((soldier.status, soldier.location_id), ("helipad", "H"))
        self.assertTrue(game.helicopters["helicopter_1"].available)    # termina en H
        self.assertEqual(game.helicopters["helicopter_1"].location_id, "H")

        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2"], "H", "T1")
        self.assertEqual(game.soldiers["infantry_1"].status, "transit")
        game.update(0.7)                                   # H -> T1: raíz(40) / 10 = 0,63 s
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1", "infantry_2"])
        self.assertEqual(game.helicopters["helicopter_1"].uses, 2)
        self.assertEqual(game.get_budget()["available"], 900)

    def test_pickup_from_tower(self):
        """Recoger en una torre libera el cupo y el soldado deja de atacar desde que sube."""
        game = heli_game()
        put_in_tower_at(game, "infantry_1", "T1")
        game.send_helicopter("helicopter_1", ["infantry_1"], "T1", "T2")
        self.assertEqual(game.towers["T1"].soldiers, [])
        self.assertNotIn("infantry_1", game.next_attack)
        game.start()
        game.update(1.6)                                   # B -> T1 (1 s) y T1 -> T2 (0,6 s)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_1"])

    def test_simultaneous_flights_respect_reservations(self):
        """Dos vuelos a T1: el primero reserva los 3 cupos; el segundo no sobrellena la torre
        y su soldado termina en otra torre."""
        game = heli_game(helicopters=2)
        game.send_helicopter("helicopter_1", ["infantry_1", "infantry_2", "infantry_3"], "B", "T1")
        game.send_helicopter("helicopter_2", ["infantry_4"], "B", "T1")
        self.assertEqual(game.towers["T1"].free_slots(), 0)
        game.start()
        game.update(1.6)
        self.assertEqual(len(game.towers["T1"].soldiers), 3)
        self.assertEqual(game.towers["T2"].soldiers, ["infantry_4"])

    def test_reset_clears_flights(self):
        """reset_fab_state borra los vuelos en curso."""
        game = heli_game()
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game.reset_fab_state()
        self.assertEqual(game.flights, {})


class TestHelicopterErrors(unittest.TestCase):  # Comprueba cada error y que nada cambie si falla

    def assert_nothing_changed(self, game):
        """Revisa que un vuelo rechazado no cambió dinero, usos, soldados ni torres."""
        self.assertEqual(game.get_budget(), {"available": 1000, "reserved": 0})
        self.assertEqual(game.helicopters["helicopter_1"].uses, 0)
        self.assertTrue(game.helicopters["helicopter_1"].available)
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        self.assertEqual(game.towers["T1"].reserved, [])
        self.assertEqual(game.flights, {})

    def test_errors(self):
        """Cada caso inválido lanza su error y deja todo igual."""
        game = heli_game()
        cases = [
            (NotFoundError, ("helicopter_9", ["infantry_1"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", [], "B", "T1")),
            (InvalidDataError, ("helicopter_1", ["infantry_1", "infantry_2", "infantry_3", "infantry_4",
                                                 "infantry_5"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", ["infantry_1", "infantry_1"], "B", "T1")),
            (InvalidDataError, ("helicopter_1", "infantry_1", "B", "T1")),
            (NotFoundError, ("helicopter_1", ["infantry_1"], "B", "ZZ")),
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "B", "T3")),   # candidato sin torre
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "X", "T1")),   # tránsito
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "B", "B")),    # base como destino
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "T1", "T1")),  # mismo lugar
            (InvalidOperationError, ("helicopter_1", ["infantry_1"], "T1", "T2")),  # no está en T1
            (NotFoundError, ("helicopter_1", ["ghost"], "B", "T1")),
        ]
        for error, args in cases:
            with self.assertRaises(error, msg=str(args)):
                game.send_helicopter(*args)
            self.assert_nothing_changed(game)

    def test_no_money(self):
        """Sin dinero para el costo del vuelo: error y nada cambia."""
        game = heli_game(budget=30)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        self.assertEqual(game.get_budget(), {"available": 30, "reserved": 0})

    def test_busy_and_out_of_uses(self):
        """Ocupado en un vuelo o sin usos restantes: no puede volar."""
        game = heli_game(max_uses=1)
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_2"], "B", "T1")   # ocupado
        game.start()
        game.update(2.0)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_2"], "B", "T1")   # sin usos

    def test_soldier_in_transit(self):
        """Un soldado que ya va en un vuelo no puede subir a otro."""
        game = heli_game(helicopters=2)
        game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_2", ["infantry_1"], "B", "T2")

    def test_no_scenario_and_game_over(self):
        """Sin escenario o con la partida terminada no se puede ordenar un vuelo."""
        with self.assertRaises(InvalidOperationError):
            Simulation().send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")
        game = heli_game()
        game.start()
        game.update(300)
        with self.assertRaises(InvalidOperationError):
            game.send_helicopter("helicopter_1", ["infantry_1"], "B", "T1")


def put_in_tower_at(game, soldier_id, vertex_id):
    """Pone a un soldado presente en la torre indicada (reserva + llegada), como si ya hubiera llegado."""
    game.towers[vertex_id].reserve(soldier_id)
    game._arrive_at_tower(soldier_id, vertex_id)


if __name__ == "__main__":
    unittest.main()
