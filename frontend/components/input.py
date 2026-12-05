import pygame


class Input:
    def __init__(
        self,
        image,
        font,
        placeholder="",
        initial_text="",
        max_length=None,
    ):
        self.image = image
        self.rect = self.image.get_rect()
        self.font = font
        self.placeholder = placeholder
        self.text_input = initial_text
        self.max_length = max_length
        self.active = False
        self.padding = max(8, int(self.rect.width * 0.05))

    def set_center(self, center):
        self.rect.center = center

    def checkForInput(self, position):
        return self.rect.collidepoint(position)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            is_inside = self.checkForInput(event.pos)
            if is_inside != self.active:
                self.active = is_inside
                if self.active:
                    pygame.key.start_text_input()
                else:
                    pygame.key.stop_text_input()
            return

        if not self.active:
            return

        if event.type == pygame.TEXTINPUT:
            new_text = self.text_input + event.text
            if self.max_length is not None:
                new_text = new_text[:self.max_length]
            self.text_input = new_text
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.text_input = self.text_input[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.active = False
                pygame.key.stop_text_input()

    def update(self, screen, mouse_position):
        screen.blit(self.image, self.rect)

        if self.text_input:
            visible_text = self.text_input
            color = "green" if self.rect.collidepoint(mouse_position) else "white"
        else:
            visible_text = self.placeholder
            color = "#C0C0C0"

        available_width = self.rect.width - self.padding * 2
        while visible_text and self.font.size(visible_text)[0] > available_width:
            visible_text = visible_text[1:]

        rendered_text = self.font.render(visible_text, True, color)
        text_rect = rendered_text.get_rect(
            midleft=(self.rect.left + self.padding, self.rect.centery)
        )
        screen.blit(rendered_text, text_rect)

        if self.active and pygame.time.get_ticks() % 1000 < 500:
            cursor_x = min(self.rect.right - self.padding, text_rect.right + 2)
            pygame.draw.line(
                screen,
                "white",
                (cursor_x, self.rect.top + self.padding),
                (cursor_x, self.rect.bottom - self.padding),
            )