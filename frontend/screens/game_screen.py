from pathlib import Path

import pygame
from pygame_visor import Visor, VisorMode

from components.button import Button
from components.graph_config_editor import GraphConfigEditor
from sprites import reset_font_cache

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def renderGameScreen(graph_data=None):
    pygame.init()
    reset_font_cache()

    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "game.mp3"))
    pygame.mixer.music.play(-1)

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    world_size = 1000
    panel_width = screen.get_width() // 2
    map_surface = screen.subsurface(
        pygame.Rect(0, 0, panel_width, screen.get_height())
    )
    options_area = pygame.Rect(
        panel_width,
        0,
        screen.get_width() - panel_width,
        screen.get_height(),
    )

    background_image = pygame.image.load(
        str(MEDIA_DIR / "images" / "mapa.jpeg")
    )
    scale_factor = min(
        world_size / background_image.get_width(),
        world_size / background_image.get_height(),
    )
    background_size = (
        round(background_image.get_width() * scale_factor),
        round(background_image.get_height() * scale_factor),
    )
    background_image = pygame.transform.smoothscale(
        background_image,
        background_size,
    )
    world_surface = pygame.Surface((world_size, world_size))
    world_surface.fill("#1daeff")
    background_rect = background_image.get_rect(
        center=(world_size / 2, world_size / 2)
    )
    world_surface.blit(background_image, background_rect)

    view = Visor(
        VisorMode.RegionLetterbox,
        map_surface.get_rect(),
        region=(0, 0, world_size, world_size),
        limits=(0, 0, world_size, world_size),
    )
    if graph_data is None:
        editor = GraphConfigEditor(screen)
    else:
        editor = GraphConfigEditor(screen, graph_data[0], graph_data[1])
    editor.active_graph = "GE"

    button_font = pygame.font.Font(
        str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
        max(16, min(32, screen.get_height() // 35)),
    )
    button_surface = pygame.Surface(
        (
            max(1, int(screen.get_width() * 0.22)),
            max(48, min(80, screen.get_height() // 12)),
        )
    )
    button_surface.fill("#404040")
    buttons = []
    for label, return_state in (
        ("Editar grafos", "graph_config"),
        ("Volver al menu (ESC)", "menu"),
    ):
        button = Button(
            button_surface.copy(),
            label,
            button_font,
            return_state,
        )
        buttons.append(button)

    button_spacing = max(16, screen.get_height() // 30)
    first_button_y = screen.get_height() // 2
    for index, button in enumerate(buttons):
        button.set_center(
            (
                options_area.centerx,
                first_button_y + index * (button.rect.height + button_spacing),
            )
        )
    options_font = pygame.font.Font(
        str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"),
        max(18, min(30, screen.get_height() // 40)),
    )
    option_lines = (
        "Controles",
        "Flechas: mover el mapa",
        "+ / -: acercar y alejar",
        "GE: caminos y puentes",
        "GM: corredores del laberinto",
    )

    if not editor.elevated_graph.vertices and not editor.maze_graph.vertices:
        empty_message = button_font.render(
            "No hay grafos configurados.",
            True,
            "#FFFFFF",
        )
    else:
        empty_message = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit"

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return "menu"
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

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for button in buttons:
                    if button.checkForInput(event.pos):
                        pygame.quit()
                        return button.return_state

        mouse_position = pygame.mouse.get_pos()
        screen.fill("#242033")
        view.render(map_surface, [((0, 0), world_surface)])
        editor.draw_graphs(map_surface, view, mouse_position)

        title = button_font.render("Escenario de partida", True, "#FFFFFF")
        screen.blit(title, (options_area.left + 24, 28))
        line_height = options_font.get_linesize()
        for index, option_line in enumerate(option_lines):
            rendered_line = options_font.render(
                option_line,
                True,
                "#FFFFFF",
            )
            screen.blit(
                rendered_line,
                (
                    options_area.left + 24,
                    options_area.top + 100 + index * line_height,
                ),
            )
        if empty_message is not None:
            map_surface.blit(
                empty_message,
                empty_message.get_rect(center=map_surface.get_rect().center),
            )

        for button in buttons:
            button.update(screen, mouse_position)
        pygame.display.update()
        clock.tick(60)
