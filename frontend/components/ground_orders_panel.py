import pygame

from backend.errors import ProjectError
from utils.scenario_io import format_project_error
from utils.ui_helpers import load_font, make_button


class GroundOrdersPanel:
    """Panel for selecting 1-2 soldiers, destination, and sending on foot or by motorcycle."""

    def __init__(self, content_rect, simulation, feedback_cb):
        self.content_rect = content_rect
        self.simulation = simulation
        self.feedback_cb = feedback_cb

        self.title_font = load_font(max(18, min(28, content_rect.height // 16)))
        self.small_font = load_font(max(15, min(22, content_rect.height // 21)))

        self.selected_soldiers = []
        self.selected_destination = None
        self.soldier_scroll = 0
        self.dest_scroll = 0

        self.soldier_buttons = []
        self.dest_buttons = []

        btn_w = int(content_rect.width * 0.44)
        btn_h = max(40, min(52, content_rect.height // 8))
        action_y = content_rect.bottom - btn_h // 2 - 6
        self.foot_button = make_button(
            "Enviar a pie (1)", "foot", btn_w, btn_h, self.title_font, "#2E7D32"
        )
        self.moto_button = make_button(
            "Enviar en moto (1-2)", "moto", btn_w, btn_h, self.title_font, "#EF6C00"
        )
        self.foot_button.set_center((content_rect.left + content_rect.width // 4, action_y))
        self.moto_button.set_center((content_rect.left + (content_rect.width * 3) // 4, action_y))

        self.list_top = content_rect.top + 36
        self.list_bottom = action_y - btn_h // 2 - 12
        self._sync_lists()

    def set_destination_from_map(self, vertex_id):
        self.selected_destination = vertex_id

    def _sync_lists(self):
        soldiers = self.simulation.get_soldiers()
        valid_ids = {s.id for s in soldiers}
        self.selected_soldiers = [sid for sid in self.selected_soldiers if sid in valid_ids]

        row_h = 34
        row_gap = 6
        slots = max(1, (self.list_bottom - self.list_top) // (row_h + row_gap))

        self.soldier_scroll = max(0, min(self.soldier_scroll, max(0, len(soldiers) - slots)))
        col_w = self.content_rect.width // 2 - 14
        self.soldier_buttons = []
        for idx in range(slots):
            s_idx = self.soldier_scroll + idx
            if s_idx >= len(soldiers):
                break
            s = soldiers[s_idx]
            loc = s.location_id if s.location_id is not None else "-"
            label = f"{s.id} [{s.status}@{loc}]"
            btn = make_button(label, s.id, col_w, row_h, self.small_font, "#2E3B55")
            btn.set_center(
                (self.content_rect.left + 8 + col_w // 2, self.list_top + row_h // 2 + idx * (row_h + row_gap))
            )
            self.soldier_buttons.append(btn)

        towers_by_id = {t.vertex_id: t for t in self.simulation.get_towers()}
        destinations = []
        for v in self.simulation.get_elevated_vertices():
            if v.vertex_type == "base":
                destinations.append((v.id, f"{v.id} (Base)"))
            elif v.id in towers_by_id:
                t = towers_by_id[v.id]
                destinations.append((v.id, f"{v.id} (Torre {t.free_slots()} libres)"))
            elif v.vertex_type == "helipad":
                destinations.append((v.id, f"{v.id} (Helipuerto)"))

        self.dest_scroll = max(0, min(self.dest_scroll, max(0, len(destinations) - slots)))
        self.dest_buttons = []
        for idx in range(slots):
            d_idx = self.dest_scroll + idx
            if d_idx >= len(destinations):
                break
            vid, label = destinations[d_idx]
            btn = make_button(label, vid, col_w, row_h, self.small_font, "#37474F")
            btn.set_center(
                (self.content_rect.right - 8 - col_w // 2, self.list_top + row_h // 2 + idx * (row_h + row_gap))
            )
            self.dest_buttons.append(btn)

    def send_foot(self):
        soldier_id = self.selected_soldiers[0] if len(self.selected_soldiers) == 1 else (
            self.selected_soldiers if self.selected_soldiers else ""
        )
        if len(self.selected_soldiers) != 1:
            self.feedback_cb(
                f"[InvalidDataError: {len(self.selected_soldiers)}] Selecciona exactamente 1 soldado para ir a pie.",
                is_error=True,
            )
            return None
        if self.selected_destination is None:
            self.feedback_cb("Selecciona un destino para el traslado.", is_error=True)
            return None
        try:
            trip_id = self.simulation.send_on_foot(soldier_id, self.selected_destination)
        except ProjectError as exc:
            self.feedback_cb(format_project_error(exc, context="ground"), is_error=True)
            return None
        self.selected_soldiers.clear()
        self.feedback_cb(f"Traslado a pie iniciado: {trip_id}", is_error=False)
        return trip_id

    def send_moto(self):
        if self.selected_destination is None:
            self.feedback_cb("Selecciona un destino para el traslado en moto.", is_error=True)
            return None
        try:
            trip_id = self.simulation.send_by_motorcycle(
                list(self.selected_soldiers),
                self.selected_destination,
            )
        except ProjectError as exc:
            self.feedback_cb(format_project_error(exc, context="ground"), is_error=True)
            return None
        self.selected_soldiers.clear()
        self.feedback_cb(f"Traslado en moto iniciado: {trip_id}", is_error=False)
        return trip_id

    def handle_event(self, event):
        self._sync_lists()
        if event.type == pygame.MOUSEWHEEL and self.content_rect.collidepoint(pygame.mouse.get_pos()):
            mx = pygame.mouse.get_pos()[0]
            if mx < self.content_rect.centerx:
                self.soldier_scroll -= event.y
            else:
                self.dest_scroll -= event.y
            self._sync_lists()
            return True

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False

        for btn in self.soldier_buttons:
            if btn.checkForInput(event.pos):
                sid = btn.return_state
                if sid in self.selected_soldiers:
                    self.selected_soldiers.remove(sid)
                else:
                    if len(self.selected_soldiers) >= 2:
                        self.selected_soldiers.pop(0)
                    self.selected_soldiers.append(sid)
                return True

        for btn in self.dest_buttons:
            if btn.checkForInput(event.pos):
                self.selected_destination = btn.return_state
                return True

        if self.foot_button.checkForInput(event.pos):
            self.send_foot()
            return True

        if self.moto_button.checkForInput(event.pos):
            self.send_moto()
            return True

        return False

    def draw(self, screen, mouse_position):
        self._sync_lists()
        left_title = self.title_font.render("Soldados (1 o 2):", True, "#FFF176")
        right_title = self.title_font.render("Destino (o clic en mapa):", True, "#FFF176")
        screen.blit(left_title, (self.content_rect.left + 8, self.content_rect.top + 6))
        screen.blit(right_title, (self.content_rect.centerx + 4, self.content_rect.top + 6))

        for btn in self.soldier_buttons:
            btn.image.fill("#1D88B8" if btn.return_state in self.selected_soldiers else "#2E3B55")
            btn.update(screen, mouse_position)

        for btn in self.dest_buttons:
            btn.image.fill("#00897B" if btn.return_state == self.selected_destination else "#37474F")
            btn.update(screen, mouse_position)

        self.foot_button.update(screen, mouse_position)
        self.moto_button.update(screen, mouse_position)
