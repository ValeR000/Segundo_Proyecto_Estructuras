from pathlib import Path

import pygame
from components.button import Button

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def _button_area(screen_size, background_rect, button_count):
    padding = max(12, int(screen_size[1] * 0.02))
    available_area = pygame.Rect(padding, background_rect.bottom + padding, screen_size[0] - padding * 2, screen_size[1] - background_rect.bottom - padding * 2)
    columns = min(2, button_count)
    rows = (button_count + columns - 1) // columns
    spacing = max(4, int(screen_size[1] * 0.02))
    button_size = (max(1, (available_area.width - spacing * (columns - 1)) // columns), max(1, (available_area.height - spacing * (rows - 1)) // rows))
    return available_area, button_size


def _layout_buttons(buttons, available_area):
    columns = min(2, len(buttons))
    rows = (len(buttons) + columns - 1) // columns
    for row in range(rows):
        row_button_count = min(columns, len(buttons) - row * columns)
        for column in range(row_button_count):
            button = buttons[row * columns + column]
            center_x = available_area.centerx if row_button_count == 1 else available_area.left + button.rect.width // 2 if column == 0 else available_area.right - button.rect.width // 2
            center_y = available_area.centery if rows == 1 else available_area.top + button.rect.height // 2 + row * (available_area.height - button.rect.height) // (rows - 1)
            button.set_center((center_x, center_y))


def renderMenuScreen():
    pygame.init()

    pygame.display.set_caption("La derrota del general P. Tardo")

    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "menu.mp3"))
    pygame.mixer.music.play(-1)

    clock = pygame.time.Clock()

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    screen_size = screen.get_size()

    background_image = pygame.image.load(str(MEDIA_DIR / "images" / "portada.png"))
    max_background_size = (int(screen_size[0] * 0.65), int(screen_size[1] * 0.58))
    max_background_area = screen_size[0] * screen_size[1] * 0.2
    max_area_scale = (max_background_area / (background_image.get_width() * background_image.get_height())) ** 0.5
    background_scale = min(max_background_size[0] / background_image.get_width(), max_background_size[1] / background_image.get_height(), max_area_scale)
    background_size = (int(background_image.get_width() * background_scale), int(background_image.get_height() * background_scale))
    background_image = pygame.transform.smoothscale(background_image, background_size)
    background_rect = background_image.get_rect(center=(screen_size[0] // 2, int(screen_size[1] * 0.29)))

    sword_image = pygame.image.load(str(MEDIA_DIR / "images" / "espada.png")).convert_alpha()
    sword_image = sword_image.subsurface(sword_image.get_bounding_rect(min_alpha=100)).copy()
    #Here you place the text of each button and the text that it returns to the main file

    button_specs = [
        ("Iniciar partida", "game"),
        ("Configurar grafos", "graphs"),
        ("Salir", "quit"),
        ("Configuraciones partida", "game_settings"),
    ]
    available_area, max_button_size = _button_area(screen_size, background_rect, len(button_specs))
    button_scale = min(
        max_button_size[0] / sword_image.get_width(),
        max_button_size[1] / sword_image.get_height(),
    )
    button_size = (int(sword_image.get_width() * button_scale), int(sword_image.get_height() * button_scale))
    sword_image = pygame.transform.scale(sword_image, button_size)

    font_size = max(10, min(screen_size[1] // 20, button_size[1] // 4))
    font_path = str(MEDIA_DIR / "fonts" / "Pixeltype.ttf")
    labels = [word for label, _ in button_specs for word in label.split()]
    while font_size > 10:
        font = pygame.font.Font(font_path, font_size)
        if max(font.size(label)[0] for label in labels) <= button_size[0] * 0.65:
            break
        font_size -= 1
    font = pygame.font.Font(font_path, font_size)
    buttons = [Button(sword_image, label, font, return_state) for label, return_state in button_specs]
    _layout_buttons(buttons, available_area)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "quit"

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit()
                return "quit"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for button in buttons:
                    if button.checkForInput(event.pos):
                        pygame.quit()
                        return button.return_state

        screen.fill("#1daeff")
        screen.blit(background_image, background_rect)
        mouse_position = pygame.mouse.get_pos()
        for button in buttons:
            button.update(screen, mouse_position)

        pygame.display.update()
        clock.tick(60)