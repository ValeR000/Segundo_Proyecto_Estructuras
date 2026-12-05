from pathlib import Path

import pygame
from pygame_visor import Visor, VisorMode

from components.graph_config_editor import GraphConfigEditor
from sprites import reset_font_cache

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def renderGraphConfigScreen(graph_data=None):
    pygame.init()
    reset_font_cache()

    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "graphConfig.mp3"))
    pygame.mixer.music.play(-1)

    clock = pygame.time.Clock()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    background_image = pygame.image.load(
        str(MEDIA_DIR / "images" / "mapa.jpeg")
    )
    world_size = 1000
    scale_factor = min(
        world_size / background_image.get_width(),
        world_size / background_image.get_height(),
    )
    scaled_size = (
        round(background_image.get_width() * scale_factor),
        round(background_image.get_height() * scale_factor),
    )
    background_image = pygame.transform.smoothscale(
        background_image,
        scaled_size,
    )
    world_surface = pygame.Surface((world_size, world_size))
    world_surface.fill("#1daeff")
    background_rect = background_image.get_rect(
        center=(world_size / 2, world_size / 2)
    )
    world_surface.blit(background_image, background_rect)

    font = pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), 50)
    text = font.render(
        "Presione cualquier tecla para continuar",
        False,
        "#FFFFFF",
    )

    panel_width = screen.get_width() // 2
    visor_surface = screen.subsurface(
        pygame.Rect(0, 0, panel_width, screen.get_height())
    )
    view = Visor(
        VisorMode.RegionLetterbox,
        visor_surface.get_rect(),
        region=(0, 0, world_size, world_size),
        limits=(0, 0, world_size, world_size),
    )
    if graph_data is None:
        editor = GraphConfigEditor(screen)
    else:
        editor = GraphConfigEditor(screen, graph_data[0], graph_data[1])

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit", (editor.elevated_graph, editor.maze_graph)

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit()
                return "menu", (editor.elevated_graph, editor.maze_graph)

            input_was_active = editor.input_active
            editor.handle_event(event, view)

            if event.type == pygame.KEYDOWN and not input_was_active:
                if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    if (
                        view.region.width * 2 <= world_size
                        and view.region.height * 2 <= world_size
                    ):
                        view.scale_by_at(2)
                elif event.key in (pygame.K_PLUS, pygame.K_KP_PLUS):
                    view.scale_by_at(0.5)
                elif event.key == pygame.K_LEFT:
                    view.move_to(
                        (view.region.centerx - 25, view.region.centery)
                    )
                elif event.key == pygame.K_RIGHT:
                    view.move_to(
                        (view.region.centerx + 25, view.region.centery)
                    )
                elif event.key == pygame.K_UP:
                    view.move_to(
                        (view.region.centerx, view.region.centery - 25)
                    )
                elif event.key == pygame.K_DOWN:
                    view.move_to(
                        (view.region.centerx, view.region.centery + 25)
                    )

        mouse_position = pygame.mouse.get_pos()
        screen.fill("#1daeff")
        view.render(visor_surface, [((0, 0), world_surface)])
        editor.draw_graphs(visor_surface, view, mouse_position)

        if view.screen_pos_in_active_area(mouse_position):
            coordinates = view.screen_to_world(mouse_position)
            coordinates_text = (
                "coordenadas actuales:("
                + str(int(coordinates[0]))
                + ","
                + str(int(coordinates[1]))
                + ")"
            )
            text = font.render(coordinates_text, False, "#FFFFFF")
            coordinates_text_rect = text.get_rect(
                bottomleft=(20, screen.get_height() - 20)
            )
            screen.blit(text, coordinates_text_rect)

        editor.draw_panel(screen, mouse_position)
        pygame.display.update()
        clock.tick(60)
