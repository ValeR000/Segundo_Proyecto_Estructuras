# Pruebas del combate (tarea 3 de Fab). Se ejecutan sin Pygame:
#   python -m unittest discover tests -v     (desde la raíz del proyecto)
# Las torres se crean a mano porque la elección de torres todavía no existe (P10).

import unittest

from backend.simulation.simulation import Simulation
from backend.model.stats import effective_range
from backend.model.tower import Tower
from backend.errors import InvalidDataError, InvalidOperationError, NotFoundError
from tests.test_clock import small_scenario


def combat_game(convoy, soldiers, beta=0.5):
    """Crea una simulación con la torre T1 (x=5, y=5, altura 3) construida y el convoy en IN (0, 10).
    La distancia de T1 al convoy es raíz(50) ≈ 7,07. Con beta 0,5: infantería alcanza 12,5.
    convoy y soldiers son dicts de cantidades por tipo, como en el JSON."""
    data = small_scenario()
    data["convoy"] = {"tank": 0, "truck": 0, "robot": 0}
    data["soldiers"] = {"infantry": 0, "sniper": 0, "artillery": 0}
    data["convoy"].update(convoy)
    data["soldiers"].update(soldiers)
    data["parameters"]["beta"] = beta
    game = Simulation()
    game.load_scenario(data)
    game.set_rebuild_soldiers(1)
    game.towers["T1"] = Tower("T1")
    return game


def put_in_tower(game, soldier_id):
    """Reserva un cupo en T1 y hace llegar al soldado (como lo harán los traslados)."""
    game.towers["T1"].reserve(soldier_id)
    game._arrive_at_tower(soldier_id, "T1")


def machine(game, machine_id):
    """Busca una máquina del convoy por su id."""
    for m in game.convoy.machines:
        if m.id == machine_id:
            return m
    return None


class TestEffectiveRange(unittest.TestCase):  # Comprueba la fórmula Ref = Rbase·(1 + β·z)

    def test_formula(self):
        """5 · (1 + 0,5 · 3) = 12,5; con beta 0 o altura 0 queda el alcance base."""
        self.assertEqual(effective_range(5, 0.5, 3), 12.5)
        self.assertEqual(effective_range(20, 0, 7), 20)
        self.assertEqual(effective_range(15, 2, 0), 15)

    def test_invalid_values(self):
        """Negativos, texto, None o booleanos lanzan InvalidDataError."""
        for args in ((-1, 0, 0), (5, -0.1, 0), (5, 0, -2), ("5", 0, 0), (5, None, 0), (5, 0, True)):
            with self.assertRaises(InvalidDataError):
                effective_range(*args)


class TestArrive(unittest.TestCase):  # Comprueba la llegada de un soldado a una torre

    def test_arrive_ok(self):
        """Al llegar queda presente, con estado tower y su vértice."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        soldier = game.soldiers["infantry_1"]
        self.assertEqual(soldier.status, "tower")
        self.assertEqual(soldier.location_id, "T1")
        self.assertEqual(game.towers["T1"].soldiers, ["infantry_1"])

    def test_arrive_errors(self):
        """Torre o soldado inexistentes, o sin reserva: error y nada cambia."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        with self.assertRaises(NotFoundError):
            game._arrive_at_tower("infantry_1", "B")
        with self.assertRaises(NotFoundError):
            game._arrive_at_tower("ghost", "T1")
        with self.assertRaises(InvalidOperationError):
            game._arrive_at_tower("infantry_1", "T1")  # sin reserva
        self.assertEqual(game.soldiers["infantry_1"].status, "base")
        self.assertNotIn("infantry_1", game.next_attack)


class TestCombat(unittest.TestCase):  # Comprueba turnos, blancos, artillero y recompensas

    def test_attacks_next_instant_and_frequency(self):
        """La infantería no ataca el mismo paso en que llega; ataca en el siguiente y luego cada 1 s."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.start()
        tank = machine(game, "tank_1")
        game.update(0.1)                   # paso 1: primer ataque
        self.assertEqual(tank.current_hp, 190)
        game.update(0.9)                   # pasos 2 a 10: espera
        self.assertEqual(tank.current_hp, 190)
        game.update(0.1)                   # paso 11: segundo ataque
        self.assertEqual(tank.current_hp, 180)

    def test_arrive_during_battle(self):
        """Un soldado que llega a los 0,5 s ataca en el paso siguiente (0,6 s)."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        game.start()
        game.update(0.5)
        put_in_tower(game, "infantry_1")
        self.assertEqual(machine(game, "tank_1").current_hp, 200)
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 190)

    def test_soldier_in_base_does_not_attack(self):
        """Un soldado que no está en una torre no ataca."""
        game = combat_game({"tank": 1}, {"sniper": 1})
        game.start()
        game.update(5)
        self.assertEqual(machine(game, "tank_1").current_hp, 200)

    def test_out_of_range_then_ready(self):
        """Fuera de alcance no ataca; cuando entra en alcance dispara de inmediato.
        Para simularlo se cambia beta (la tarea 5 moverá el convoy de verdad)."""
        game = combat_game({"tank": 1}, {"infantry": 1}, beta=0)  # alcance 5 < 7,07
        put_in_tower(game, "infantry_1")
        game.start()
        game.update(2)
        self.assertEqual(machine(game, "tank_1").current_hp, 200)
        game.parameters["beta"] = 0.5                              # alcance 12,5
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 190)

    def test_lowest_hp_target(self):
        """Infantería ataca a la máquina viva con menos vida (el robot, 50)."""
        game = combat_game({"tank": 1, "truck": 1, "robot": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.start()
        game.update(0.1)
        self.assertEqual(machine(game, "robot_1").current_hp, 40)
        self.assertEqual(machine(game, "truck_1").current_hp, 100)

    def test_tie_by_text_id(self):
        """Empate de vida: menor id en orden de texto. robot_1 antes que robot_10, y robot_10 antes que robot_2."""
        game = combat_game({"robot": 10}, {"sniper": 1})
        put_in_tower(game, "sniper_1")
        game.start()
        game.update(0.1)                                   # 50 de daño destruye a robot_1
        self.assertFalse(machine(game, "robot_1").is_alive())
        game.update(2)                                     # segundo disparo del francotirador
        self.assertFalse(machine(game, "robot_10").is_alive())
        self.assertTrue(machine(game, "robot_2").is_alive())

    def test_artillery_hits_all(self):
        """El artillero daña a todas las vivas: destruye robot y camión y deja al tanque en 100."""
        game = combat_game({"tank": 1, "truck": 1, "robot": 1}, {"artillery": 1})
        put_in_tower(game, "artillery_1")
        game.start()
        game.update(0.1)
        self.assertEqual(machine(game, "tank_1").current_hp, 100)
        self.assertFalse(machine(game, "truck_1").is_alive())
        self.assertFalse(machine(game, "robot_1").is_alive())
        self.assertEqual(game.get_budget()["available"], 1000 + 100 + 50)

    def test_reward_once_and_no_attack_on_dead(self):
        """Dos infantes en el mismo paso: el primero destruye al robot (10 de vida) y el segundo
        ataca al tanque, no al robot muerto. La recompensa del robot entra una sola vez."""
        game = combat_game({"tank": 1, "robot": 1}, {"infantry": 2})
        machine(game, "robot_1").take_damage(40)
        put_in_tower(game, "infantry_1")
        put_in_tower(game, "infantry_2")
        game.start()
        game.update(0.1)
        self.assertFalse(machine(game, "robot_1").is_alive())
        self.assertEqual(machine(game, "tank_1").current_hp, 190)
        self.assertEqual(game.get_budget()["available"], 1050)
        game.update(3)
        self.assertEqual(game.get_budget()["available"], 1050)

    def test_no_error_when_convoy_destroyed(self):
        """Con todas las máquinas destruidas los soldados dejan de atacar sin errores."""
        game = combat_game({"robot": 1}, {"artillery": 1, "sniper": 1})
        put_in_tower(game, "artillery_1")
        put_in_tower(game, "sniper_1")
        game.start()
        game.update(10)
        self.assertTrue(game.convoy.is_destroyed())
        self.assertEqual(game.get_budget()["available"], 1050)

    def test_reset_clears_turns(self):
        """reset_fab_state borra los turnos de ataque."""
        game = combat_game({"tank": 1}, {"infantry": 1})
        put_in_tower(game, "infantry_1")
        game.reset_fab_state()
        self.assertEqual(game.next_attack, {})


if __name__ == "__main__":
    unittest.main()
