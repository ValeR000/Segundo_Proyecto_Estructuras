import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from screens import (
    game_screen,
    game_settings_screen,
    graph_config_screen,
    menu_screen,
    scenario_select_screen,
    start_screen,
)
from utils.scenario_io import get_default_scenario_settings

state = "start"
graph_data = None
scenario_settings = get_default_scenario_settings()
simulation = None

while state != "quit":
    match state:
        case "start":
            state = start_screen.renderStartScreen()
        case "menu":
            simulation = None
            state = menu_screen.renderMenuScreen()
        case "graph_config":
            state, graph_data = graph_config_screen.renderGraphConfigScreen(
                graph_data,
                scenario_settings=scenario_settings,
            )
        case "game_settings":
            state, scenario_settings = game_settings_screen.renderGameSettingsScreen(
                scenario_settings
            )
        case "scenario_select":
            simulation = None
            state, simulation = scenario_select_screen.renderScenarioSelectScreen()
        case "defense_prep":
            if simulation is None:
                state = "scenario_select"
            else:
                state = graph_config_screen.renderDefensePrepScreen(simulation)
        case "game":
            if simulation is None:
                state = "scenario_select"
            else:
                state = game_screen.renderGameScreen(simulation)
        case _:
            state = "menu"

exit()