import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from screens import game_screen, menu_screen, start_screen, graph_config_screen

state = "start"
graph_data = None

while state != "quit":
    match state:
        case "start":
            state = start_screen.renderStartScreen()
        case "menu":
            state = menu_screen.renderMenuScreen()
        case "graph_config":
            state, graph_data = graph_config_screen.renderGraphConfigScreen(
                graph_data
            )
        case "game":
            state = game_screen.renderGameScreen(graph_data)
        case "game_settings":
            state = "menu"
        case _:
            state = "menu"

exit()