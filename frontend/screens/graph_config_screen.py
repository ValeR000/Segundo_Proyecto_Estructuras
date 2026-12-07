from pathlib import Path

import pygame

from components.graph_config_editor import GraphConfigEditor
from sprites import reset_font_cache
from utils.ui_helpers import create_map_world, handle_visor_navigation

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def _run_editor_loop(graph_data=None, simulation=None, scenario_settings=None):
    pygame.init()
    reset_font_cache()

    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "graphConfig.mp3"))
    pygame.mixer.music.play(-1)

    clock = pygame.time.Clock()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

    panel_width = screen.get_width() // 2
    visor_surface = screen.subsurface(
        pygame.Rect(0, 0, panel_width, screen.get_height())
    )

    if simulation is not None:
        all_vertices = simulation.get_elevated_vertices() + simulation.get_maze_vertices()
        editor = GraphConfigEditor(screen, simulation=simulation)
    elif graph_data is not None:
        all_vertices = list(graph_data[0].vertices.values()) + list(graph_data[1].vertices.values())
        editor = GraphConfigEditor(
            screen,
            graph_data[0],
            graph_data[1],
            scenario_settings=scenario_settings,
        )
    else:
        all_vertices = []
        editor = GraphConfigEditor(screen, scenario_settings=scenario_settings)

    world_surface, view, world_span = create_map_world(
        visor_surface.get_rect(),
        vertices=all_vertices,
    )
    font = pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), 32)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit", editor

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if editor.edge_start_vertex is None and not editor.input_active:
                    if editor.selected_vertex is not None:
                        editor.select_vertex(None)
                        continue
                    if editor.selected_edge is not None:
                        editor.select_edge(None)
                        continue
                    pygame.quit()
                    next_state = "scenario_select" if simulation is not None else "menu"
                    return next_state, editor

            input_was_active = editor.input_active
            editor.handle_event(event, view)
            if editor.exit_action is not None:
                next_state = editor.exit_action
                pygame.quit()
                return next_state, editor

            if not input_was_active:
                handle_visor_navigation(event, view, world_span)

        mouse_position = pygame.mouse.get_pos()
        screen.fill("#242033")
        view.render(visor_surface, [((0, 0), world_surface)])
        editor.draw_graphs(visor_surface, view, mouse_position)

        if view.screen_pos_in_active_area(mouse_position):
            coordinates = view.screen_to_world(mouse_position)
            coordinates_text = f"({int(coordinates[0])}, {int(coordinates[1])})"
            text = font.render(coordinates_text, False, "#FFFFFF")
            screen.blit(text, text.get_rect(bottomleft=(20, screen.get_height() - 16)))

        editor.draw_panel(screen, mouse_position)
        pygame.display.update()
        clock.tick(60)


def renderGraphConfigScreen(graph_data=None, scenario_settings=None):
    next_state, editor = _run_editor_loop(
        graph_data=graph_data,
        scenario_settings=scenario_settings,
    )
    return next_state, (editor.elevated_graph, editor.maze_graph)


def renderDefensePrepScreen(simulation):
    next_state, _ = _run_editor_loop(simulation=simulation)
    return next_state
