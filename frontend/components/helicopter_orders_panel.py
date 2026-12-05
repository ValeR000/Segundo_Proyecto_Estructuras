import pygame

from backend.errors import ProjectError
from utils.scenario_io import format_project_error
from utils.ui_helpers import load_font, make_button


class HelicopterOrdersPanel:
    """Panel for configuring and dispatching helicopter flights via Simulation.send_helicopter."""

    def __init__(self, content_rect, simulation, feedback_cb):
        self.content_rect = content_rect
        self.simulation = simulation
        self.feedback_cb = feedback_cb

        self.title_font = load_font(max(18, min(26, content_rect.height // 17)))
        self.small_font = load_font(max(14, min(21, content_rect.height // 22)))

        self.selected_helicopter = None
        self.selected_pickup = None
        self.selected_destination = None
        self.selected_soldiers = []
        self.soldier_scroll = 0

        self.heli_buttons = []
        self.pickup_buttons = []
        self.dest_buttons = []
        self.soldier_buttons = []

        btn_w = int(content_rect.width * 0.78)
        btn_h = max(40, min(50, content_rect.height // 8))
        self.send_button = make_button(
            "Enviar helicoptero (1-4 soldados)",
            "send_heli",
            btn_w,
            btn_h,
            self.title_font,
            "#6A1B9A",
        )
        self.send_button.set_center((content_rect.centerx, content_rect.bottom - btn_h // 2 - 6))
        self._sync_lists()

    def set_point_from_map(self, vertex_id):
        if self.selected_pickup is None:
            self.selected_pickup = vertex_id
        else:
            self.selected_destination = vertex_id

    def _sync_lists(self):
        helis = self.simulation.get_helicopters()
        if self.selected_helicopter is None and helis:
            self.selected_helicopter = helis[0].id

        col_w = self.content_rect.width - 16
        self.heli_buttons = []
        y = self.content_rect.top + 30
        for heli in helis[:3]:
            passengers = self.simulation.get_helicopter_passengers(heli.id)
            state = "Libre" if heli.available else f"Volando ({len(passengers)} pas.)"
            label = f"{heli.id} | {state} | Usos {heli.uses}/{heli.max_uses} | ${heli.cost} | @{heli.location_id}"
            btn = make_button(label, heli.id, col_w, 30, self.small_font, "#4A148C")
            btn.set_center((self.content_rect.centerx, y + 15))
            self.heli_buttons.append(btn)
            y += 34

        if not helis:
            y += 30

        towers_by_id = {t.vertex_id: t for t in self.simulation.get_towers()}
        points = []
        for v in self.simulation.get_elevated_vertices():
            if v.vertex_type == "base" or v.id in towers_by_id or v.vertex_type == "helipad":
                points.append(v.id)

        if self.selected_pickup is None and points:
            self.selected_pickup = points[0]

        third_w = (self.content_rect.width - 24) // 3
        row_h = 30
        list_top = y + 26
        list_bottom = self.send_button.rect.top - 10
        slots = max(1, (list_bottom - list_top) // (row_h + 4))

        self.pickup_buttons = []
        for idx, pid in enumerate(points[:slots]):
            btn = make_button(f"Rec: {pid}", pid, third_w, row_h, self.small_font, "#37474F")
            btn.set_center((self.content_rect.left + 8 + third_w // 2, list_top + row_h // 2 + idx * (row_h + 4)))
            self.pickup_buttons.append(btn)

        dest_points = [pid for pid in points if pid in towers_by_id or self._is_helipad(pid)]
        self.dest_buttons = []
        for idx, did in enumerate(dest_points[:slots]):
            tag = f"T({towers_by_id[did].free_slots()})" if did in towers_by_id else "H"
            btn = make_button(f"Dest: {did} {tag}", did, third_w, row_h, self.small_font, "#37474F")
            btn.set_center((self.content_rect.centerx, list_top + row_h // 2 + idx * (row_h + 4)))
            self.dest_buttons.append(btn)

        soldiers = self.simulation.get_soldiers()
        valid_ids = {s.id for s in soldiers}
        self.selected_soldiers = [sid for sid in self.selected_soldiers if sid in valid_ids]
        self.soldier_scroll = max(0, min(self.soldier_scroll, max(0, len(soldiers) - slots)))
        self.soldier_buttons = []
        for idx in range(slots):
            s_idx = self.soldier_scroll + idx
            if s_idx >= len(soldiers):
                break
            s = soldiers[s_idx]
            loc = s.location_id if s.location_id is not None else "-"
            btn = make_button(f"{s.id}@{loc}", s.id, third_w, row_h, self.small_font, "#2E3B55")
            btn.set_center(
                (self.content_rect.right - 8 - third_w // 2, list_top + row_h // 2 + idx * (row_h + 4))
            )
            self.soldier_buttons.append(btn)
        self._headers_y = y + 4

    def _is_helipad(self, vertex_id):
        for v in self.simulation.get_elevated_vertices():
            if v.id == vertex_id:
                return v.vertex_type == "helipad"
        return False

    def send_flight(self):
        if self.selected_helicopter is None:
            self.feedback_cb("No hay helicopteros disponibles en este escenario.", is_error=True)
            return False
        if self.selected_pickup is None or self.selected_destination is None:
            self.feedback_cb("Elige vertice de recogida y destino.", is_error=True)
            return False
        try:
            self.simulation.send_helicopter(
                self.selected_helicopter,
                list(self.selected_soldiers),
                self.selected_pickup,
                self.selected_destination,
            )
        except ProjectError as exc:
            self.feedback_cb(format_project_error(exc, context="helicopter"), is_error=True)
            return False
        self.selected_soldiers.clear()
        self.feedback_cb(f"Vuelo enviado con {self.selected_helicopter}.", is_error=False)
        return True

    def handle_event(self, event):
        self._sync_lists()
        if event.type == pygame.MOUSEWHEEL and self.content_rect.collidepoint(pygame.mouse.get_pos()):
            self.soldier_scroll -= event.y
            self._sync_lists()
            return True

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False

        for btn in self.heli_buttons:
            if btn.checkForInput(event.pos):
                self.selected_helicopter = btn.return_state
                return True

        for btn in self.pickup_buttons:
            if btn.checkForInput(event.pos):
                self.selected_pickup = btn.return_state
                return True

        for btn in self.dest_buttons:
            if btn.checkForInput(event.pos):
                self.selected_destination = btn.return_state
                return True

        for btn in self.soldier_buttons:
            if btn.checkForInput(event.pos):
                sid = btn.return_state
                if sid in self.selected_soldiers:
                    self.selected_soldiers.remove(sid)
                else:
                    if len(self.selected_soldiers) >= 4:
                        self.selected_soldiers.pop(0)
                    self.selected_soldiers.append(sid)
                return True

        if self.send_button.checkForInput(event.pos):
            self.send_flight()
            return True

        return False

    def draw(self, screen, mouse_position):
        self._sync_lists()
        title = self.title_font.render("Helicopteros disponibles:", True, "#FFF176")
        screen.blit(title, (self.content_rect.left + 8, self.content_rect.top + 6))

        if not self.heli_buttons:
            no_heli = self.small_font.render("Escenario sin helicopteros.", True, "#C0C0C0")
            screen.blit(no_heli, (self.content_rect.left + 8, self.content_rect.top + 34))

        for btn in self.heli_buttons:
            btn.image.fill("#7B1FA2" if btn.return_state == self.selected_helicopter else "#3B1B54")
            btn.update(screen, mouse_position)

        third_w = (self.content_rect.width - 24) // 3
        headers = (
            ("Recogida", self.content_rect.left + 8),
            ("Destino", self.content_rect.left + 12 + third_w),
            ("Soldados (1-4)", self.content_rect.left + 16 + third_w * 2),
        )
        for text, hx in headers:
            screen.blit(self.small_font.render(text, True, "#FFF176"), (hx, self._headers_y))

        for btn in self.pickup_buttons:
            btn.image.fill("#00897B" if btn.return_state == self.selected_pickup else "#37474F")
            btn.update(screen, mouse_position)
        for btn in self.dest_buttons:
            btn.image.fill("#00897B" if btn.return_state == self.selected_destination else "#37474F")
            btn.update(screen, mouse_position)
        for btn in self.soldier_buttons:
            btn.image.fill("#1D88B8" if btn.return_state in self.selected_soldiers else "#2E3B55")
            btn.update(screen, mouse_position)

        self.send_button.update(screen, mouse_position)
