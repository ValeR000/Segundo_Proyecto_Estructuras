import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
for path in (PROJECT_ROOT, FRONTEND_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import pygame
from pygame_visor import Visor, VisorMode

from backend.errors import InvalidDataError, NotFoundError
from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.edge import Edge
from backend.graphs.vertex import Vertex
from backend.simulation.simulation import Simulation
from components.graph_config_editor import GraphConfigEditor
from screens.game_screen import GameScreenController
from screens.scenario_select_screen import ScenarioSelectorUI, load_simulation_from_path
from utils.scenario_io import format_project_error, graphs_to_scenario_dict, save_scenario_json


def make_minimal_scenario():
    return {
        "elevated_graph": {
            "vertices": [
                {
                    "id": "B",
                    "x": 100,
                    "y": 100,
                    "vertex_type": "base",
                    "watch_radius": None,
                    "height": None,
                },
                {
                    "id": "T1",
                    "x": 300,
                    "y": 200,
                    "vertex_type": "tower_candidate",
                    "watch_radius": 250,
                    "height": 20,
                },
                {
                    "id": "H1",
                    "x": 400,
                    "y": 100,
                    "vertex_type": "helipad",
                    "watch_radius": None,
                    "height": None,
                },
            ],
            "edges": [
                {
                    "id": "e1",
                    "a": "B",
                    "b": "T1",
                    "walk_time": 1,
                    "moto_time": 0.5,
                    "is_bridge": True,
                    "max_resistance": 2,
                },
                {
                    "id": "e2",
                    "a": "T1",
                    "b": "H1",
                    "walk_time": 2,
                    "moto_time": 1,
                    "is_bridge": False,
                    "max_resistance": None,
                },
            ],
        },
        "maze_graph": {
            "vertices": [
                {"id": "IN", "x": 100, "y": 220, "vertex_type": "entrance"},
                {"id": "M1", "x": 300, "y": 220, "vertex_type": None},
                {"id": "OUT", "x": 600, "y": 220, "vertex_type": "exit"},
            ],
            "edges": [
                {"id": "c1", "a": "IN", "b": "M1", "length": 200, "speed": 20},
                {"id": "c2", "a": "M1", "b": "OUT", "length": 300, "speed": 20},
            ],
        },
        "convoy": {"tank": 0, "truck": 0, "robot": 1},
        "soldiers": {"infantry": 2, "sniper": 0, "artillery": 0},
        "helicopters": {"count": 1, "speed": 100, "cost": 50, "max_uses": 2},
        "parameters": {
            "max_towers": 2,
            "d0": 100,
            "alpha": 1,
            "beta": 0.5,
            "initial_budget": 400,
            "rebuild_base_time": 2,
        },
    }


class TestFrontendGameFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((1024, 768))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_editor_saves_and_reloads_valid_json(self):
        ge = ElevatedGraph()
        ge.add_vertex(Vertex("B", 100, 100, "base"))
        ge.add_vertex(Vertex("T1", 250, 200, "tower_candidate", watch_radius=150, height=10))
        ge.add_edge(Edge("e1", "B", "T1", walk_time=2, moto_time=1))

        gm = MazeGraph()
        gm.add_vertex(Vertex("IN", 100, 220, "entrance"))
        gm.add_vertex(Vertex("OUT", 350, 220, "exit"))
        gm.add_edge(Edge("c1", "IN", "OUT", length=250, speed=25))

        editor = GraphConfigEditor(self.screen, elevated_graph=ge, maze_graph=gm)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "custom_map.json"
            saved = editor.save_to_json(target)
            self.assertEqual(saved, target)
            self.assertTrue(target.exists())
            self.assertFalse(editor.status_is_error)

            sim, error = load_simulation_from_path(target)
            self.assertIsNone(error)
            self.assertIsNotNone(sim)
            self.assertEqual(len(sim.get_elevated_vertices()), 2)
            self.assertEqual(len(sim.get_maze_vertices()), 2)

            editor2 = GraphConfigEditor(self.screen)
            self.assertTrue(editor2.load_from_json(target))
            self.assertEqual(len(editor2.elevated_graph.vertices), 2)

    def test_editor_rejects_incomplete_json_save_with_explicit_error(self):
        editor = GraphConfigEditor(self.screen)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "broken.json"
            saved = editor.save_to_json(target)
            self.assertIsNone(saved)
            self.assertFalse(target.exists())
            self.assertTrue(editor.status_is_error)
            self.assertIn("NotFoundError", editor.status_message)
            self.assertIn("base", editor.status_message)

    def test_load_simulation_from_path_handles_file_json_and_backend_errors(self):
        existing_sim = Simulation()
        existing_sim.load_scenario(make_minimal_scenario())

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.json"
            sim, err = load_simulation_from_path(missing, simulation=existing_sim)
            self.assertIsNone(sim)
            self.assertIn("Archivo no encontrado", err)

            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("{not valid json", encoding="utf-8")
            sim, err = load_simulation_from_path(bad_json, simulation=existing_sim)
            self.assertIsNone(sim)
            self.assertIn("JSON mal escrito", err)

            bad_scenario = make_minimal_scenario()
            bad_scenario["convoy"] = {"tank": 0, "truck": 0, "robot": 0}
            invalid_path = Path(tmp) / "empty_convoy.json"
            invalid_path.write_text(json.dumps(bad_scenario), encoding="utf-8")
            sim, err = load_simulation_from_path(invalid_path, simulation=existing_sim)
            self.assertIsNone(sim)
            self.assertIn("InvalidDataError", err)
            self.assertIn("convoy", err)
            # Existing simulation remains untouched
            self.assertEqual(len(existing_sim.get_elevated_vertices()), 3)

    def test_scenario_selector_ui_renders_and_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            valid_path = Path(tmp) / "fixture.json"
            save_scenario_json(valid_path, make_minimal_scenario())

            ui = ScenarioSelectorUI(self.screen, scenarios_dir=tmp)
            ui.draw((0, 0))
            self.assertEqual(len(ui.files), 1)
            result = ui._attempt_load()
            self.assertIsNotNone(result)
            next_state, sim = result
            self.assertEqual(next_state, "defense_prep")
            self.assertEqual(len(sim.get_elevated_vertices()), 3)

    def test_defense_prep_edits_preview_confirmation_and_start_gate(self):
        sim = Simulation()
        sim.load_scenario(make_minimal_scenario())
        editor = GraphConfigEditor(self.screen, simulation=sim)
        visor = Visor(
            VisorMode.RegionLetterbox,
            pygame.Rect(0, 0, 512, 768),
            region=(0, 0, 1000, 1000),
            limits=(0, 0, 1000, 1000),
        )

        # Start without rebuild_soldiers must fail with explicit error
        self.assertFalse(editor.attempt_start_match())
        self.assertIn("InvalidOperationError", editor.status_message)
        self.assertIn("rebuild_soldiers", editor.status_message)

        # Plan defense and place a soldier in T1, then attempt to delete T1 -> requires confirmation
        self.assertTrue(editor.run_plan_defense())
        self.assertIn("T1", [t.vertex_id for t in sim.get_towers()])
        sim.send_on_foot("infantry_1", "T1")

        t1_vertex = editor.elevated_graph.get_vertex("T1")
        editor.select_vertex(t1_vertex)
        editor.remove_selected_vertex()
        self.assertIsNotNone(editor.pending_confirmation)
        self.assertIn("infantry_1", editor.pending_confirmation["preview"]["cancelled_orders"])

        # Cancel confirmation -> T1 still exists
        editor._handle_panel_action(("confirm_no", None))
        self.assertIsNone(editor.pending_confirmation)
        self.assertIn("T1", editor.elevated_graph.vertices)

        # Add a transit vertex through Simulation public API; since infantry_1 has a pending order,
        # preview_edit triggers confirmation first, and confirming executes the edit
        editor.add_vertex((450, 450))
        self.assertIsNotNone(editor.pending_confirmation)
        editor._handle_panel_action(("confirm_yes", None))
        self.assertTrue(sim.proposal_outdated)

        # Set rebuild soldiers and start match
        editor.panel.rebuild_input.text_input = "1"
        self.assertTrue(editor.attempt_start_match())
        self.assertEqual(editor.exit_action, "game")
        self.assertTrue(sim.is_running())

        editor.draw_graphs(self.screen.subsurface(pygame.Rect(0, 0, 512, 768)), visor, (100, 100))
        editor.draw_panel(self.screen, (600, 100))

    def test_full_match_integration_buy_orders_update_and_victory(self):
        sim = Simulation()
        sim.load_scenario(make_minimal_scenario())
        sim.plan_defense()
        sim.set_rebuild_soldiers(1)
        sim.start()

        controller = GameScreenController(self.screen, sim)

        # Valid purchase & invalid purchase (insufficient budget)
        new_id = controller.purchase_panel.buy("infantry")
        self.assertEqual(new_id, "infantry_3")
        self.assertIsNone(controller.purchase_panel.buy("artillery"))
        self.assertIn("InvalidOperationError", controller.feedback_message)

        # Ground orders: send infantry_1 and infantry_2 to T1 via moto (crosses bridge e1)
        controller.ground_panel.selected_soldiers = ["infantry_1", "infantry_2"]
        controller.ground_panel.selected_destination = "T1"
        trip_id = controller.ground_panel.send_moto()
        self.assertIsNotNone(trip_id)

        # Invalid ground order error handling
        controller.ground_panel.selected_soldiers = []
        self.assertIsNone(controller.ground_panel.send_foot())
        self.assertIn("InvalidDataError", controller.feedback_message)

        # Helicopter order: fly infantry_3 from B to H1
        controller.helicopter_panel.selected_helicopter = "helicopter_1"
        controller.helicopter_panel.selected_pickup = "B"
        controller.helicopter_panel.selected_destination = "H1"
        controller.helicopter_panel.selected_soldiers = ["infantry_3"]
        self.assertTrue(controller.helicopter_panel.send_flight())

        # Advance simulation in 0.1s steps until combat destroys the robot convoy
        for _ in range(400):
            controller.step(0.1)
            if sim.get_result() is not None:
                break

        self.assertEqual(sim.get_result(), "victory_elimination")
        self.assertFalse(sim.is_running())

        # Render every tab and result overlay headlessly
        for tab in ("buy", "ground", "helicopter", "bridges"):
            controller.active_tab = tab
            controller.draw((200, 200))

    def test_format_project_error_preserves_type_and_datum(self):
        msg1 = format_project_error(InvalidDataError("alpha"), context="load")
        msg2 = format_project_error(NotFoundError("OUT"), context="start")
        self.assertIn("InvalidDataError", msg1)
        self.assertIn("alpha", msg1)
        self.assertIn("NotFoundError", msg2)
        self.assertIn("OUT", msg2)


if __name__ == "__main__":
    unittest.main()
