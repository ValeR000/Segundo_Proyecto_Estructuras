class Button:
    def __init__(self, image, text_input, font, return_state):
        self.image = image
        self.rect = self.image.get_rect()
        self.text_input = text_input
        self.font = font
        self.return_state = return_state
        self.text_offset = (int(self.rect.width * 0.11), int(self.rect.height * 0.02))
        self.text_lines = self._wrap_text(self.text_input, int(self.rect.width * 0.65))

    def set_center(self, center):
        self.rect.center = center

    def _wrap_text(self, text, max_width):
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            candidate = f"{current_line} {word}".strip()
            if current_line and self.font.size(candidate)[0] > max_width:
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate

        if current_line:
            lines.append(current_line)
        return lines

    def update(self, screen, mouse_position):
        color = "green" if self.rect.collidepoint(mouse_position) else "white"
        screen.blit(self.image, self.rect)
        line_height = self.font.get_linesize()
        text_height = len(self.text_lines) * line_height
        top = self.rect.centery + self.text_offset[1] - text_height // 2

        for line in self.text_lines:
            text = self.font.render(line, True, color)
            text_rect = text.get_rect(center=(self.rect.centerx + self.text_offset[0], top + line_height // 2))
            screen.blit(text, text_rect)
            top += line_height

    def checkForInput(self, position):
        return self.rect.collidepoint(position)
