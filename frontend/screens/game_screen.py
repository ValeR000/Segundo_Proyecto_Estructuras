from pathlib import Path

import pygame

from components.game_hud import GameHUD
from components.ground_orders_panel import GroundOrdersPanel
from components.helicopter_orders_panel import HelicopterOrdersPanel
from components.soldier_purchase_panel import SoldierPurchasePanel
from rendering.game_units import GameUnitsRenderer
from rendering.game_world import GameWorldRenderer
from sprites import reset_font_cache
from utils.ui_helpers import (
    create_map_world,
    handle_visor_navigation,
    load_font,
    make_button,
)

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"

RESULT_TEXTS = {
    "victory_elimination": ("VICTORIA POR ELIMINACION", "#80FFB0"),
    "victory_resistance": ("VICTORIA POR RESISTENCIA", "#80DEEA"),
    "defeat": ("DERROTA: EL CONVOY LLEGO A LA SALIDA", "#FF8080"),
}


class GameScreenController:
    """Coordinates active Simulation updates, world/units rendering, HUD, and player panels."""

    def __init__(self, screen, simulation):
        self.screen = screen
        self.simulation = simulation
        self.width, self.height = screen.get_size()

        panel_width = self.width // 2
        self.map_surface = screen.subsurface(pygame.Rect(0, 0, panel_width, self.height))
        self.options_area = pygame.Rect(
            panel_width,
            0,
            self.width - panel_width,
            self.height,
        )

        all_vertices = simulation.get_elevated_vertices() + simulation.get_maze_vertices()
        self.world_surface, self.visor, self.world_span = create_map_world(
            self.map_surface.get_rect(),
            vertices=all_vertices,
        )

        self.world_renderer = GameWorldRenderer(simulation)
        self.units_renderer = GameUnitsRenderer(simulation)
        self.hud = GameHUD(self.options_area)

        self.feedback_message = ""
        self.feedback_is_error = False
        self.show_ranges = True
        self.selected_map_vertex_id = None
        self.active_tab = "buy"

        tab_y = 136
        tab_h = 38
        padding = self.hud.padding
        tab_specs = (
            ("Comprar", "buy"),
            ("Tierra", "ground"),
            ("Aire", "helicopter"),
            ("Puentes", "bridges"),
        )
        tab_w = (self.options_area.width - padding * 2 - 18) // len(tab_specs)
        tab_font = load_font(max(16, min(24, self.height // 34)))
        self.tab_buttons = []
        for idx, (label, tab_id) in enumerate(tab_specs):
            btn = make_button(label, tab_id, tab_w, tab_h, tab_font, "#37474F")
            btn.set_center(
                (
                    self.options_area.left + padding + tab_w // 2 + idx * (tab_w + 6),
                    tab_y + tab_h // 2,
                )
            )
            self.tab_buttons.append(btn)

        content_top = tab_y + tab_h + 8
        content_bottom = self.options_area.bottom - 116
        self.content_rect = pygame.Rect(
            self.options_area.left + padding,
            content_top,
            self.options_area.width - padding * 2,
            max(120, content_bottom - content_top),
        )

        self.purchase_panel = SoldierPurchasePanel(
            self.content_rect, simulation, self._set_feedback
        )
        self.ground_panel = GroundOrdersPanel(
            self.content_rect, simulation, self._set_feedback
        )
        self.helicopter_panel = HelicopterOrdersPanel(
            self.content_rect, simulation, self._set_feedback
        )

        footer_w = (self.options_area.width - padding * 3) // 2
        footer_h = 40
        footer_y = self.options_area.bottom - 28
        self.ranges_button = make_button(
            "Rangos: ON", "toggle_ranges", footer_w, footer_h, tab_font, "#464069"
        )
        self.menu_button = make_button(
            "Salir al menu (ESC)", "menu", footer_w, footer_h, tab_font, "#505050"
        )
        self.ranges_button.set_center(
            (self.options_area.left + padding + footer_w // 2, footer_y)
        )
        self.menu_button.set_center(
            (self.options_area.right - padding - footer_w // 2, footer_y)
        )

        # End-of-match overlay buttons (T019)
        end_btn_w = max(200, int(self.width * 0.22))
        end_btn_h = max(48, min(64, self.height // 13))
        end_font = load_font(max(20, min(32, self.height // 28)))
        self.replay_button = make_button(
            "Cargar otra partida", "scenario_select", end_btn_w, end_btn_h, end_font, "#00897B"
        )
        self.end_menu_button = make_button(
            "Volver al menu", "menu", end_btn_w, end_btn_h, end_font, "#505050"
        )
        self.replay_button.set_center((self.width // 2 - end_btn_w // 2 - 16, int(self.height * 0.64)))
        self.end_menu_button.set_center((self.width // 2 + end_btn_w // 2 + 16, int(self.height * 0.64)))
        self.result_title_font = load_font(max(34, min(60, self.height // 14)))
        self.result_body_font = load_font(max(22, min(36, self.height // 24)))

    def _set_feedback(self, message, is_error=False):
        self.feedback_message = message
        self.feedback_is_error = is_error

    def step(self, dt_seconds):
        if self.simulation.is_running():
            self.simulation.update(dt_seconds)

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return "quit"

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "menu"

        handle_visor_navigation(event, self.visor, self.world_span)

        result = self.simulation.get_result()
        if result is not None:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.replay_button.checkForInput(event.pos):
                    return "scenario_select"
                if self.end_menu_button.checkForInput(event.pos):
                    return "menu"
            return None

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.visor.screen_pos_in_active_area(event.pos)
        ):
            clicked = self.world_renderer.get_vertex_at_position(self.visor, event.pos)
            if clicked is not None:
                self.selected_map_vertex_id = clicked.id
                if self.active_tab == "ground":
                    self.ground_panel.set_destination_from_map(clicked.id)
                elif self.active_tab == "helicopter":
                    self.helicopter_panel.set_point_from_map(clicked.id)
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self.tab_buttons:
                if btn.checkForInput(event.pos):
                    self.active_tab = btn.return_state
                    return None
            if self.ranges_button.checkForInput(event.pos):
                self.show_ranges = not self.show_ranges
                self.ranges_button.text_input = f"Rangos: {'ON' if self.show_ranges else 'OFF'}"
                self.ranges_button.text_lines = [self.ranges_button.text_input]
                return None
            if self.menu_button.checkForInput(event.pos):
                return "menu"

        if self.active_tab == "buy":
            self.purchase_panel.handle_event(event)
        elif self.active_tab == "ground":
            self.ground_panel.handle_event(event)
        elif self.active_tab == "helicopter":
            self.helicopter_panel.handle_event(event)

        return None

    def draw(self, mouse_position):
        self.screen.fill("#242033")
        self.visor.render(self.map_surface, [((0, 0), self.world_surface)])

        selected_soldiers = ()
        if self.active_tab == "ground":
            selected_soldiers = self.ground_panel.selected_soldiers
        elif self.active_tab == "helicopter":
            selected_soldiers = self.helicopter_panel.selected_soldiers

        self.world_renderer.draw(
            self.map_surface,
            self.visor,
            mouse_position,
            selected_vertex_id=self.selected_map_vertex_id,
            show_ranges=self.show_ranges,
        )
        self.units_renderer.draw(
            self.map_surface,
            self.visor,
            selected_soldier_ids=selected_soldiers,
        )

        self.hud.draw_header(self.screen, self.simulation)

        for btn in self.tab_buttons:
            btn.image.fill("#1D88B8" if btn.return_state == self.active_tab else "#37474F")
            btn.update(self.screen, mouse_position)

        pygame.draw.rect(self.screen, "#1E1B2B", self.content_rect, border_radius=6)
        pygame.draw.rect(self.screen, "#464069", self.content_rect, 1, border_radius=6)

        if self.active_tab == "buy":
            self.purchase_panel.draw(self.screen, mouse_position)
        elif self.active_tab == "ground":
            self.ground_panel.draw(self.screen, mouse_position)
        elif self.active_tab == "helicopter":
            self.helicopter_panel.draw(self.screen, mouse_position)
        else:
            self.hud.draw_bridges_tab(self.screen, self.content_rect, self.simulation)

        self.hud.draw_feedback(self.screen, self.feedback_message, self.feedback_is_error)
        self.ranges_button.update(self.screen, mouse_position)
        self.menu_button.update(self.screen, mouse_position)

        if self.simulation.get_result() is not None:
            self._draw_result_overlay(mouse_position)

    def _draw_result_overlay(self, mouse_position):
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((12, 10, 22, 200))
        self.screen.blit(overlay, (0, 0))

        box = pygame.Rect(
            self.width // 6,
            self.height // 4,
            (self.width * 2) // 3,
            self.height // 2,
        )
        pygame.draw.rect(self.screen, "#242033", box, border_radius=12)
        pygame.draw.rect(self.screen, "#FFD54F", box, 3, border_radius=12)

        result = self.simulation.get_result()
        title_str, title_color = RESULT_TEXTS.get(result, (str(result).upper(), "#FFFFFF"))
        title = self.result_title_font.render(title_str, True, title_color)
        self.screen.blit(title, title.get_rect(center=(self.width // 2, box.top + 64)))

        convoy = self.simulation.get_convoy()
        alive_count = len(convoy.alive_machines()) if convoy else 0
        total_count = len(convoy.machines) if convoy else 0
        budget = self.simulation.get_budget()
        summary_lines = (
            f"Tiempo final: {self.simulation.get_clock():.1f} s",
            f"Maquinas destruidas: {total_count - alive_count} / {total_count}",
            f"Presupuesto restante: ${budget['available']}",
        )
        for idx, line in enumerate(summary_lines):
            rendered = self.result_body_font.render(line, True, "#FFFFFF")
            self.screen.blit(
                rendered,
                rendered.get_rect(center=(self.width // 2, box.top + 135 + idx * 38)),
            )

        self.replay_button.update(self.screen, mouse_position)
        self.end_menu_button.update(self.screen, mouse_position)


def renderGameScreen(simulation=None):
    if simulation is None or simulation.get_convoy() is None:
        return "scenario_select"

    pygame.init()
    reset_font_cache()

    pygame.display.set_caption("La derrota del general P. Tardo")
    pygame.display.set_icon(pygame.image.load(str(MEDIA_DIR / "images" / "logo.png")))

    pygame.mixer.init()
    pygame.mixer.music.load(str(MEDIA_DIR / "audio" / "game.mp3"))
    pygame.mixer.music.play(-1)

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    controller = GameScreenController(screen, simulation)

    while True:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            next_state = controller.handle_event(event)
            if next_state is not None:
                pygame.quit()
                return next_state

        controller.step(dt)
        controller.draw(pygame.mouse.get_pos())
        pygame.display.update()
