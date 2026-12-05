import pygame

from backend.errors import ProjectError
from backend.model.stats import SOLDIER_STATS
from utils.scenario_io import format_project_error
from utils.ui_helpers import load_font, make_button

SOLDIER_LABELS = (
    ("infantry", "Infanteria", "#2E7D32"),
    ("sniper", "Francotirador", "#0277BD"),
    ("artillery", "Artilleria", "#D84315"),
)


class SoldierPurchasePanel:
    """Panel for purchasing infantry, sniper, and artillery units via Simulation.buy_soldier."""

    def __init__(self, content_rect, simulation, feedback_cb):
        self.content_rect = content_rect
        self.simulation = simulation
        self.feedback_cb = feedback_cb

        self.title_font = load_font(max(20, min(30, content_rect.height // 14)))
        self.body_font = load_font(max(16, min(24, content_rect.height // 18)))

        btn_w = int(content_rect.width * 0.88)
        btn_h = max(48, min(68, content_rect.height // 6))
        self.buttons = []
        start_y = content_rect.top + 46 + btn_h // 2
        gap = max(14, content_rect.height // 24)

        for idx, (stype, label, color) in enumerate(SOLDIER_LABELS):
            stats = SOLDIER_STATS[stype]
            text = (
                f"Comprar {label} (${stats['cost']}) | "
                f"Dmg {stats['damage']} | Alc {stats['base_range']} | {stats['frequency']}/s"
            )
            btn = make_button(text, stype, btn_w, btn_h, self.body_font, color)
            btn.set_center((content_rect.centerx, start_y + idx * (btn_h + gap)))
            self.buttons.append(btn)

    def buy(self, soldier_type):
        try:
            new_id = self.simulation.buy_soldier(soldier_type)
        except ProjectError as exc:
            self.feedback_cb(format_project_error(exc, context="buy"), is_error=True)
            return None
        self.feedback_cb(f"Comprado {new_id} en la base.", is_error=False)
        return new_id

    def handle_event(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        for btn in self.buttons:
            if btn.checkForInput(event.pos):
                self.buy(btn.return_state)
                return True
        return False

    def draw(self, screen, mouse_position):
        title = self.title_font.render("Comprar soldados (aparecen en la base)", True, "#FFF176")
        screen.blit(title, (self.content_rect.left + 10, self.content_rect.top + 8))

        for btn in self.buttons:
            btn.update(screen, mouse_position)

        soldiers = self.simulation.get_soldiers()
        counts = {"infantry": 0, "sniper": 0, "artillery": 0}
        free_base = 0
        for s in soldiers:
            if s.soldier_type in counts:
                counts[s.soldier_type] += 1
            if s.status == "base":
                free_base += 1

        summary_y = self.buttons[-1].rect.bottom + 20
        lines = [
            f"Total soldados: {len(soldiers)} (libres en base: {free_base})",
            f"Infanteria: {counts['infantry']}  |  Francotiradores: {counts['sniper']}  |  Artilleria: {counts['artillery']}",
        ]
        for idx, line in enumerate(lines):
            rendered = self.body_font.render(line, True, "#E0E0E0")
            screen.blit(rendered, (self.content_rect.left + 10, summary_y + idx * (self.body_font.get_linesize() + 4)))
