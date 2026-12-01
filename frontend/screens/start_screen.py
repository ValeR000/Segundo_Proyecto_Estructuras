from math import cos, pi
from pathlib import Path

import pygame

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"

def renderStartScreen():
    pygame.init()

    pygame.display.set_caption("La derrota del general P. Tardo")

    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "start.mp3"))
    pygame.mixer.music.play(-1)

    clock = pygame.time.Clock()

    start_image = pygame.image.load(str(MEDIA_DIR / "images" / "portada.png"))
    start_image = pygame.transform.smoothscale(
        start_image,
        (start_image.get_width() // 2, start_image.get_height() // 2),
    )

    font = pygame.font.Font(str(MEDIA_DIR / "fonts" / "Pixeltype.ttf"), 50)
    text = font.render("Presione cualquier tecla para continuar", False, "#FFFFFF")
    padding = 20
    content_width = max(start_image.get_width(), text.get_width())
    screen_size = (
        content_width + padding * 2,
        start_image.get_height() + text.get_height() + padding * 3,
    )

    screen = pygame.display.set_mode(screen_size)
    start_image_rect = start_image.get_rect(midtop=(screen_size[0] // 2, padding))
    text_rect = text.get_rect(
        midtop=(screen_size[0] // 2, start_image_rect.bottom + padding)
    )
    fade_start = pygame.time.get_ticks()

    while True:
        """Main cycle, this keeps the game running"""

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit() #Closes the current window
                exit() #Kills the process

            if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                pygame.quit()
                return "menu"

        screen.fill('#1daeff')
        screen.blit(start_image,start_image_rect)
        pulse = (1 - cos((pygame.time.get_ticks() - fade_start) * pi / 1000)) / 2
        text.set_alpha(round(150 + (255 - 150) * pulse))
        screen.blit(text, text_rect)


        pygame.display.update()
        clock.tick(60)        