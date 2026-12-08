import json
import math
from pathlib import Path

import pygame

from backend.errors import ProjectError
from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.edge import Edge
from backend.graphs.vertex import Vertex
from backend.simulation.simulation import Simulation
from components.graph_config_panel import GraphConfigPanel
from rendering.edge import draw_edge_preview, draw_edges, get_edge_at_position
from rendering.vertex import draw_sprite_vertices, draw_tower_radii
from sprites import VertexSprite, VertexSpriteGroup
from utils.file_dialogs import ask_open_json_path, ask_save_json_path
from utils.scenario_io import (
    SCENARIOS_DIR,
    format_project_error,
    get_default_scenario_settings,
    graphs_to_scenario_dict,
    load_scenario_json,
    save_scenario_json,
    scenario_dict_to_graphs,
    simulation_to_scenario_dict,
)

DEFAULT_WATCH_RADIUS = 180
DEFAULT_TOWER_HEIGHT = 20


class _SimulationGraphView:
    """Read-only graph facade backed by Simulation public getters."""

    def __init__(self, get_vertices_fn, get_edges_fn):
        self._get_vertices = get_vertices_fn
        self._get_edges = get_edges_fn

    @property
    def vertices(self):
        return {vertex.id: vertex for vertex in self._get_vertices()}

    @property
    def edges(self):
        return {edge.id: edge for edge in self._get_edges()}

    def get_vertex(self, vertex_id):
        return self.vertices[vertex_id]

    def get_edge(self, edge_id):
        return self.edges[edge_id]


class GraphConfigEditor:
    """Allows creating, modifying, saving, and preparing scenario graphs."""

    def __init__(
        self,
        screen,
        elevated_graph=None,
        maze_graph=None,
        simulation=None,
        scenario_settings=None,
    ):
        self.simulation = simulation
        self.scenario_settings = (
            scenario_settings if scenario_settings is not None else get_default_scenario_settings()
        )
        self.exit_action = None
        self.pending_confirmation = None
        self.status_is_error = True

        if simulation is not None:
            self.elevated_graph = _SimulationGraphView(
                simulation.get_elevated_vertices,
                simulation.get_elevated_edges,
            )
            self.maze_graph = _SimulationGraphView(
                simulation.get_maze_vertices,
                simulation.get_maze_edges,
            )
            self.active_graph = "GE"
        else:
            self.elevated_graph = elevated_graph if elevated_graph is not None else ElevatedGraph()
            self.maze_graph = maze_graph if maze_graph is not None else MazeGraph()
            self.active_graph = "GM"

        self.elevated_sprites = VertexSpriteGroup(self.elevated_graph, "#464069")
        self.maze_sprites = VertexSpriteGroup(self.maze_graph, "#A55A2A")
        self.selected_vertex = None
        self.selected_edge = None
        self.edge_start_vertex = None
        self.preview_vertex_sprite = None
        self.current_mode = None
        self.status_message = ""
        self.panel = GraphConfigPanel(screen, simulation_mode=simulation is not None)

    @property
    def input_active(self):
        return self.panel.input_active

    def _set_status(self, message, is_error=True):
        self.status_message = message
        self.status_is_error = is_error

    def _validate_free_scenario(self):
        if self.simulation is not None:
            return
        try:
            Simulation().load_scenario(self.build_scenario_data())
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="load"))
            return
        self._set_status("Escenario valido.", is_error=False)

    def handle_event(self, event, visor):
        input_was_active = self.input_active
        action = self.panel.handle_event(
            event,
            self.active_graph,
            self.selected_vertex,
            self.selected_edge,
            self.current_mode,
            pending_confirmation=self.pending_confirmation,
        )

        if action is not None:
            self._handle_panel_action(action)
            return

        if (
            self.simulation is None
            and event.type in (pygame.TEXTINPUT, pygame.KEYDOWN)
            and self.selected_vertex is not None
            and self.active_graph == "GE"
            and self.selected_vertex.vertex_type == "tower_candidate"
        ):
            self.update_candidate_values()
        elif (
            self.simulation is None
            and event.type in (pygame.TEXTINPUT, pygame.KEYDOWN)
            and self.selected_edge is not None
        ):
            self.update_edge_values()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if visor.screen_pos_in_active_area(event.pos):
                if self.current_mode == "place_edge":
                    self._handle_edge_click(event.pos, visor)
                else:
                    active_sprites = self._active_sprites()
                    clicked_vertex = active_sprites.get_vertex_at_position(visor, event.pos)
                    if clicked_vertex is not None:
                        self.select_vertex(clicked_vertex)
                        if self.current_mode == "place_vertex":
                            self.current_mode = None
                    elif self.current_mode == "place_vertex":
                        self.add_vertex(visor.screen_to_world(event.pos))
                    else:
                        clicked_edge = get_edge_at_position(visor, self._active_graph(), event.pos)
                        if clicked_edge is not None:
                            self.select_edge(clicked_edge)
                        else:
                            self.select_vertex(None)

        if event.type == pygame.KEYDOWN and not input_was_active:
            if event.key == pygame.K_ESCAPE and self.edge_start_vertex is not None:
                self.edge_start_vertex = None
                self._set_status("")
            elif event.key == pygame.K_z:
                self.current_mode = None if self.current_mode == "place_vertex" else "place_vertex"
                self.edge_start_vertex = None
                self.select_vertex(None)
                self.select_edge(None)
            elif event.key == pygame.K_x:
                self.current_mode = None if self.current_mode == "place_edge" else "place_edge"
                self.edge_start_vertex = None
                self.select_vertex(None)
                self.select_edge(None)

    def _handle_panel_action(self, action):
        action_name, value = action
        if action_name == "confirm_yes":
            pending = self.pending_confirmation
            self.pending_confirmation = None
            if pending is not None:
                pending["execute"]()
            return
        if action_name == "confirm_no":
            self.pending_confirmation = None
            self._set_status("Edicion cancelada.", is_error=False)
            return

        if action_name == "graph":
            self.active_graph = value
            self.edge_start_vertex = None
            self.select_vertex(None)
            self.select_edge(None)
            self.current_mode = None
        elif action_name == "mode":
            self.current_mode = None if self.current_mode == value else value
            self.edge_start_vertex = None
            self.select_vertex(None)
            self.select_edge(None)
        elif action_name == "exit_creation":
            self.current_mode = None
            self.edge_start_vertex = None
            self.select_vertex(None)
            self.select_edge(None)
        elif action_name == "type":
            self.change_vertex_type(value)
        elif action_name == "bridge":
            self.panel.set_edge_bridge(value)
            if self.simulation is None:
                self.update_edge_values()
        elif action_name == "apply_vertex":
            self.update_candidate_values()
        elif action_name == "apply_edge":
            self.update_edge_values()
        elif action_name == "remove_edge":
            self.remove_selected_edge()
        elif action_name == "remove_vertex":
            self.remove_selected_vertex()
        elif action_name == "save_json":
            self.save_to_default_folder()
        elif action_name == "save_as":
            chosen = ask_save_json_path(
                SCENARIOS_DIR,
                self.panel.filename_input.text_input.strip() or "escenario.json",
            )
            if chosen:
                self.save_to_json(chosen)
        elif action_name == "load_json":
            chosen = ask_open_json_path(SCENARIOS_DIR)
            if chosen:
                self.load_from_json(chosen)
        elif action_name == "plan_defense":
            self.run_plan_defense()
        elif action_name == "set_rebuild":
            self.apply_rebuild_soldiers()
        elif action_name == "start_match":
            self.attempt_start_match()
        elif action_name == "back_menu":
            self.exit_action = "scenario_select" if self.simulation is not None else "menu"

    def _run_or_confirm_simulation_edit(self, vertex_id, execute_fn):
        """Check preview_edit in Simulation mode and ask confirmation if orders/soldiers are affected."""
        if self.simulation is None:
            execute_fn()
            return
        preview = self.simulation.preview_edit(vertex_id)
        if preview["cancelled_orders"] or preview["back_to_base"]:
            self.pending_confirmation = {
                "preview": preview,
                "execute": execute_fn,
            }
            return
        execute_fn()

    def build_scenario_data(self):
        if self.simulation is not None:
            return simulation_to_scenario_dict(self.simulation)
        return graphs_to_scenario_dict(
            self.elevated_graph,
            self.maze_graph,
            self.scenario_settings,
        )

    def save_to_default_folder(self):
        raw_name = self.panel.filename_input.text_input.strip()
        if not raw_name:
            self._set_status("Escribe un nombre de archivo para guardar el JSON.")
            return None
        target = Path(raw_name)
        if not target.is_absolute():
            target = SCENARIOS_DIR / target
        return self.save_to_json(target)

    def save_to_json(self, path):
        data = self.build_scenario_data()
        try:
            saved_path = save_scenario_json(path, data)
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="load"))
            return None
        except OSError as exc:
            self._set_status(f"No se pudo guardar el archivo: {exc}")
            return None

        self.panel.filename_input.text_input = saved_path.stem
        self._set_status(f"Guardado en {saved_path.name}", is_error=False)
        return saved_path

    def load_from_json(self, path):
        try:
            data = load_scenario_json(path)
            elevated, maze, settings = scenario_dict_to_graphs(data)
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            self._set_status(f"Error leyendo JSON: {exc}")
            return False
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="load"))
            return False

        self.elevated_graph = elevated
        self.maze_graph = maze
        self.scenario_settings = settings
        self.elevated_sprites = VertexSpriteGroup(self.elevated_graph, "#464069")
        self.maze_sprites = VertexSpriteGroup(self.maze_graph, "#A55A2A")
        self.select_vertex(None)
        self.select_edge(None)
        self.panel.filename_input.text_input = Path(path).stem
        self._set_status(f"Cargado {Path(path).name}", is_error=False)
        self._validate_free_scenario()
        return True

    def run_plan_defense(self):
        if self.simulation is None:
            return False
        try:
            self.simulation.plan_defense()
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="start"))
            return False
        proposal = self.simulation.get_proposal()
        self._set_status(
            f"Propuesta lista: {len(proposal['towers'])} torres, cobertura {proposal['total_coverage']}",
            is_error=False,
        )
        return True

    def apply_rebuild_soldiers(self):
        if self.simulation is None:
            return False
        raw = self.panel.rebuild_input.text_input.strip()
        try:
            value = int(raw)
        except ValueError:
            self._set_status("[InvalidDataError] Ingresa un entero >= 1 para reconstruccion.")
            return False
        try:
            self.simulation.set_rebuild_soldiers(value)
        except ProjectError as exc:
            self._set_status(format_project_error(exc))
            return False
        self._set_status(f"Soldados de reconstruccion: {value}", is_error=False)
        return True

    def attempt_start_match(self):
        if self.simulation is None:
            return False
        if self.panel.rebuild_input is not None and self.panel.rebuild_input.text_input.strip():
            if not self.apply_rebuild_soldiers():
                return False
        try:
            self.simulation.start()
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="start"))
            return False
        self.exit_action = "game"
        return True

    def draw_graphs(self, surface, visor, mouse_position):
        if self.simulation is not None:
            self._draw_simulation_overlays(surface, visor)

        if self.active_graph == "GE":
            draw_edges(surface, visor, self.maze_graph, "GM")
            draw_edges(surface, visor, self.elevated_graph, "GE", self.selected_edge)
            draw_tower_radii(surface, visor, self.elevated_graph)
            if self.edge_start_vertex is not None:
                draw_edge_preview(surface, visor, self.edge_start_vertex, mouse_position, "GE")
            draw_sprite_vertices(surface, visor, self.maze_sprites, mouse_position)
            draw_sprite_vertices(surface, visor, self.elevated_sprites, mouse_position)
        else:
            draw_edges(surface, visor, self.maze_graph, "GM", self.selected_edge)
            if self.edge_start_vertex is not None:
                draw_edge_preview(surface, visor, self.edge_start_vertex, mouse_position, "GM")
            draw_sprite_vertices(surface, visor, self.maze_sprites, mouse_position)

        self._draw_vertex_preview(surface, visor, mouse_position)

    def _draw_vertex_preview(self, surface, visor, mouse_position):
        if self.current_mode != "place_vertex":
            return
        if not visor.screen_pos_in_active_area(mouse_position):
            return

        if self._active_sprites().get_vertex_at_position(visor, mouse_position) is not None:
            return

        graph = self._active_graph()
        world_position = visor.screen_to_world(mouse_position)
        x = round(float(world_position[0]), 1)
        y = round(float(world_position[1]), 1)
        vertex_id = self._next_vertex_id(graph)

        if self.active_graph == "GE":
            x = max(0.0, x)
            vertex_type = "transit"
            color = "#464069"
        else:
            vertex_type = None
            color = "#A55A2A"

        sprite = self.preview_vertex_sprite
        if (
            sprite is None
            or sprite.vertex.id != vertex_id
            or sprite.vertex.vertex_type != vertex_type
            or sprite.color != color
        ):
            self.preview_vertex_sprite = VertexSprite(
                Vertex(vertex_id, x, y, vertex_type),
                color,
            )
            sprite = self.preview_vertex_sprite
        else:
            sprite.vertex.x = x
            sprite.vertex.y = y

        sprite.update(visor, mouse_position)
        sprite.image.set_alpha(128)

        previous_clip = surface.get_clip()
        active_area = visor.get_active_screen_area()
        surface.set_clip(previous_clip.clip(active_area))
        try:
            surface.blit(sprite.image, sprite.rect)
        finally:
            surface.set_clip(previous_clip)

    def _draw_simulation_overlays(self, surface, visor):
        previous_clip = surface.get_clip()
        active_area = visor.get_active_screen_area()
        surface.set_clip(previous_clip.clip(active_area))
        try:
            scale_factor = visor.get_scaling_factor()
            ge_vertices = self.elevated_graph.vertices
            ge_edges = self.elevated_graph.edges
            gm_vertices = self.maze_graph.vertices
            gm_edges = self.maze_graph.edges

            route = self.simulation.get_convoy_route()
            if route is not None and not self.simulation.route_outdated:
                _, route_edges, _ = route
                for edge in route_edges:
                    if edge.a in gm_vertices and edge.b in gm_vertices:
                        va, vb = gm_vertices[edge.a], gm_vertices[edge.b]
                        pygame.draw.line(
                            surface,
                            "#FF9800",
                            visor.world_to_screen((va.x, va.y)),
                            visor.world_to_screen((vb.x, vb.y)),
                            max(2, round(6 * scale_factor)),
                        )

            proposal = self.simulation.get_proposal()
            if proposal is None:
                return

            for edge_id in proposal["covered_edges"]:
                edge = gm_edges.get(edge_id)
                if edge is not None and edge.a in gm_vertices and edge.b in gm_vertices:
                    va, vb = gm_vertices[edge.a], gm_vertices[edge.b]
                    pygame.draw.line(
                        surface,
                        "#00E5FF",
                        visor.world_to_screen((va.x, va.y)),
                        visor.world_to_screen((vb.x, vb.y)),
                        max(2, round(8 * scale_factor)),
                    )

            for edge_id in proposal["tree_edges"]:
                edge = ge_edges.get(edge_id)
                if edge is not None and edge.a in ge_vertices and edge.b in ge_vertices:
                    va, vb = ge_vertices[edge.a], ge_vertices[edge.b]
                    pygame.draw.line(
                        surface,
                        "#FFD54F",
                        visor.world_to_screen((va.x, va.y)),
                        visor.world_to_screen((vb.x, vb.y)),
                        max(2, round(7 * scale_factor)),
                    )

            for tower_id in proposal["towers"]:
                vertex = ge_vertices.get(tower_id)
                if vertex is not None:
                    center = visor.world_to_screen((vertex.x, vertex.y))
                    pygame.draw.circle(
                        surface,
                        "#FFD54F",
                        center,
                        max(6, round(26 * scale_factor)),
                        width=max(2, round(4 * scale_factor)),
                    )
        finally:
            surface.set_clip(previous_clip)

    def draw_panel(self, screen, mouse_position):
        self.panel.draw(
            screen,
            self.active_graph,
            self.selected_vertex,
            self.selected_edge,
            self.current_mode,
            self.status_message,
            mouse_position,
            status_is_error=self.status_is_error,
            simulation=self.simulation,
            pending_confirmation=self.pending_confirmation,
        )

    def add_vertex(self, world_position):
        graph = self._active_graph()
        vertex_id = self._next_vertex_id(graph)
        x = round(float(world_position[0]), 1)
        y = round(float(world_position[1]), 1)

        if self.simulation is not None:
            def execute():
                try:
                    if self.active_graph == "GE":
                        self.simulation.add_elevated_vertex(
                            {
                                "id": vertex_id,
                                "x": max(0.0, x),
                                "y": max(0.0, y),
                                "vertex_type": "transit",
                                "watch_radius": None,
                                "height": None,
                            }
                        )
                    else:
                        self.simulation.add_maze_vertex(
                            {"id": vertex_id, "x": x, "y": y, "vertex_type": None}
                        )
                except ProjectError as exc:
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                self._active_sprites().sync_graph()
                self.select_vertex(None)

            self._run_or_confirm_simulation_edit(None, execute)
            return

        if self.active_graph == "GE":
            vertex = Vertex(vertex_id, max(0.0, x), max(0.0, y), "transit")
        else:
            vertex = Vertex(vertex_id, x, y)
        try:
            graph.add_vertex(vertex)
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="edit"))
            return
        self.select_vertex(None)
        self._validate_free_scenario()

    def _handle_edge_click(self, position, visor):
        graph = self._active_graph()
        clicked_vertex = self._active_sprites().get_vertex_at_position(visor, position)
        if self.edge_start_vertex is None and clicked_vertex is not None:
            self.select_edge(None)
            self.edge_start_vertex = clicked_vertex
            self._set_status("Selecciona el segundo vertice.", is_error=False)
            return

        clicked_edge = get_edge_at_position(visor, graph, position)
        if self.edge_start_vertex is None and clicked_edge is not None:
            self.select_edge(clicked_edge)
            return

        if clicked_vertex is None:
            return
        if clicked_vertex.id == self.edge_start_vertex.id:
            self.edge_start_vertex = None
            self._set_status("No se puede conectar un vertice consigo mismo.")
            return

        self.add_edge(self.edge_start_vertex, clicked_vertex)

    def add_edge(self, vertex_a, vertex_b):
        graph = self._active_graph()
        edge_id = self._next_edge_id(graph)
        distance = max(1.0, round(math.hypot(vertex_b.x - vertex_a.x, vertex_b.y - vertex_a.y), 1))

        if self.simulation is not None:
            def execute():
                try:
                    if self.active_graph == "GE":
                        self.simulation.add_elevated_edge(
                            {
                                "id": edge_id,
                                "a": vertex_a.id,
                                "b": vertex_b.id,
                                "walk_time": 4,
                                "moto_time": 2,
                                "is_bridge": False,
                                "max_resistance": None,
                            }
                        )
                    else:
                        self.simulation.add_maze_edge(
                            {
                                "id": edge_id,
                                "a": vertex_a.id,
                                "b": vertex_b.id,
                                "length": distance,
                                "speed": 20,
                            }
                        )
                except ProjectError as exc:
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                self.edge_start_vertex = None
                self.select_edge(self._active_graph().edges.get(edge_id))

            self._run_or_confirm_simulation_edit(None, execute)
            return

        if self.active_graph == "GE":
            edge = Edge(edge_id, vertex_a.id, vertex_b.id, walk_time=4, moto_time=2)
        else:
            edge = Edge(edge_id, vertex_a.id, vertex_b.id, length=distance, speed=20)
        try:
            graph.add_edge(edge)
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="edit"))
            return
        self.edge_start_vertex = None
        self.select_edge(edge)
        self._validate_free_scenario()

    def select_vertex(self, vertex):
        self.selected_edge = None
        self.selected_vertex = vertex
        self._set_status("")
        self.panel.set_selected_edge(None, self.active_graph)
        self.panel.set_selected_vertex(vertex)

    def select_edge(self, edge):
        if edge is not None:
            self.current_mode = None
        self.selected_vertex = None
        self.selected_edge = edge
        self._set_status("")
        self.panel.set_selected_vertex(None)
        self.panel.set_selected_edge(edge, self.active_graph)

    def remove_selected_edge(self):
        edge = self.selected_edge
        if edge is None:
            return
        edge_id = edge.id
        if self.simulation is not None:
            def execute():
                try:
                    if self.active_graph == "GE":
                        self.simulation.remove_elevated_edge(edge_id)
                    else:
                        self.simulation.remove_maze_edge(edge_id)
                except ProjectError as exc:
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                self.select_edge(None)

            self._run_or_confirm_simulation_edit(None, execute)
            return

        graph = self._active_graph()
        graph.remove_edge(edge_id)
        self.select_edge(None)
        self._validate_free_scenario()

    def remove_selected_vertex(self):
        vertex = self.selected_vertex
        if vertex is None:
            return
        vertex_id = vertex.id
        if self.simulation is not None:
            def execute():
                try:
                    if self.active_graph == "GE":
                        self.simulation.remove_elevated_vertex(vertex_id)
                    else:
                        self.simulation.remove_maze_vertex(vertex_id)
                except ProjectError as exc:
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                self._active_sprites().sync_graph()
                self.select_vertex(None)

            self._run_or_confirm_simulation_edit(vertex_id, execute)
            return

        graph = self._active_graph()
        try:
            graph.remove_vertex(vertex_id)
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="edit"))
            return
        self._active_sprites().sync_graph()
        self.select_vertex(None)
        self._validate_free_scenario()

    def _edge_to_dict(self, edge, active_graph):
        if active_graph == "GE":
            return {
                "id": edge.id,
                "a": edge.a,
                "b": edge.b,
                "walk_time": edge.walk_time,
                "moto_time": edge.moto_time,
                "is_bridge": bool(edge.is_bridge),
                "max_resistance": edge.max_resistance if edge.is_bridge else None,
            }
        return {
            "id": edge.id,
            "a": edge.a,
            "b": edge.b,
            "length": edge.length,
            "speed": edge.speed,
        }

    def _replace_simulation_vertex(self, vertex, new_type, watch_radius, height):
        vertex_id = vertex.id
        graph = self._active_graph()
        incident_edges = [
            self._edge_to_dict(e, self.active_graph)
            for e in graph.edges.values()
            if e.a == vertex_id or e.b == vertex_id
        ]
        old_data = (
            {
                "id": vertex.id,
                "x": vertex.x,
                "y": vertex.y,
                "vertex_type": vertex.vertex_type,
                "watch_radius": vertex.watch_radius,
                "height": vertex.height,
            }
            if self.active_graph == "GE"
            else {
                "id": vertex.id,
                "x": vertex.x,
                "y": vertex.y,
                "vertex_type": vertex.vertex_type,
            }
        )
        new_data = dict(old_data)
        new_data["vertex_type"] = new_type
        if self.active_graph == "GE":
            new_data["watch_radius"] = watch_radius if new_type == "tower_candidate" else None
            new_data["height"] = height if new_type == "tower_candidate" else None

        remove_v = (
            self.simulation.remove_elevated_vertex
            if self.active_graph == "GE"
            else self.simulation.remove_maze_vertex
        )
        add_v = (
            self.simulation.add_elevated_vertex
            if self.active_graph == "GE"
            else self.simulation.add_maze_vertex
        )
        add_e = (
            self.simulation.add_elevated_edge
            if self.active_graph == "GE"
            else self.simulation.add_maze_edge
        )

        try:
            remove_v(vertex_id)
        except ProjectError as exc:
            self._set_status(format_project_error(exc, context="edit"))
            return

        try:
            add_v(new_data)
        except ProjectError as exc:
            restore_errors = []
            try:
                add_v(old_data)
            except ProjectError as restore_exc:
                restore_errors.append(
                    f"No se pudo restaurar el vertice {vertex_id}: "
                    f"{format_project_error(restore_exc, context='edit')}"
                )
            for edge_data in incident_edges:
                try:
                    add_e(edge_data)
                except ProjectError as restore_exc:
                    restore_errors.append(
                        f"No se pudo restaurar la arista {edge_data['id']}: "
                        f"{format_project_error(restore_exc, context='edit')}"
                    )
            self._active_sprites().sync_graph()
            self.select_vertex(self._active_graph().vertices.get(vertex_id))
            message = format_project_error(exc, context="edit")
            if restore_errors:
                message = (
                    f"{message} {'; '.join(restore_errors)} "
                    "El grafo puede haber quedado incompleto."
                )
            self._set_status(message)
            return

        for edge_data in incident_edges:
            add_e(edge_data)

        self._active_sprites().sync_graph()
        self.select_vertex(self._active_graph().vertices.get(vertex_id))

    def change_vertex_type(self, vertex_type):
        if self.selected_vertex is None:
            return
        if self.active_graph == "GM" and vertex_type == "none":
            vertex_type = None

        graph = self._active_graph()
        if vertex_type in ("base", "entrance", "exit"):
            for vertex in graph.vertices.values():
                if vertex.id != self.selected_vertex.id and vertex.vertex_type == vertex_type:
                    self._set_status("Ese tipo de vertice ya esta en uso.")
                    return

        watch_radius = DEFAULT_WATCH_RADIUS if vertex_type == "tower_candidate" else None
        height = DEFAULT_TOWER_HEIGHT if vertex_type == "tower_candidate" else None

        if self.simulation is not None:
            target_vertex = self.selected_vertex

            def execute():
                self._replace_simulation_vertex(target_vertex, vertex_type, watch_radius, height)

            self._run_or_confirm_simulation_edit(target_vertex.id, execute)
            return

        previous_type = self.selected_vertex.vertex_type
        self.selected_vertex.vertex_type = vertex_type
        self._set_status("")
        if self.active_graph == "GE":
            if previous_type == "base":
                self.elevated_graph.base_id = None
            if vertex_type == "base":
                self.elevated_graph.base_id = self.selected_vertex.id
        else:
            if previous_type == "entrance":
                self.maze_graph.entrance_id = None
            elif previous_type == "exit":
                self.maze_graph.exit_id = None
            if vertex_type == "entrance":
                self.maze_graph.entrance_id = self.selected_vertex.id
            elif vertex_type == "exit":
                self.maze_graph.exit_id = self.selected_vertex.id

        if vertex_type == "tower_candidate":
            self.selected_vertex.watch_radius = DEFAULT_WATCH_RADIUS
            self.selected_vertex.height = DEFAULT_TOWER_HEIGHT
            self.panel.set_tower_values(DEFAULT_WATCH_RADIUS, DEFAULT_TOWER_HEIGHT)
        else:
            self.selected_vertex.watch_radius = None
            self.selected_vertex.height = None
        self._validate_free_scenario()

    def update_candidate_values(self):
        vertex = self.selected_vertex
        if vertex is None or vertex.vertex_type != "tower_candidate":
            return
        values, error = self.panel.read_tower_values()
        if error:
            self._set_status(error)
            return
        if values is None:
            self._set_status("No se pudieron leer los valores de la torre.")
            return

        if self.simulation is not None:
            def execute():
                self._replace_simulation_vertex(vertex, "tower_candidate", values[0], values[1])
                self._set_status("Torre actualizada.", is_error=False)

            self._run_or_confirm_simulation_edit(vertex.id, execute)
            return

        vertex.watch_radius = values[0]
        vertex.height = values[1]
        self._validate_free_scenario()

    def update_edge_values(self):
        edge = self.selected_edge
        if edge is None:
            return
        values, error = self.panel.read_edge_values(self.active_graph, self.panel.edge_is_bridge)
        if error:
            self._set_status(error)
            return
        if values is None:
            self._set_status("No se pudieron leer los valores de la arista.")
            return

        if self.simulation is not None:
            old_data = self._edge_to_dict(edge, self.active_graph)
            if self.active_graph == "GE":
                new_data = {
                    "id": edge.id,
                    "a": edge.a,
                    "b": edge.b,
                    "walk_time": values["walk_time"],
                    "moto_time": values["moto_time"],
                    "is_bridge": bool(self.panel.edge_is_bridge),
                    "max_resistance": values["max_resistance"],
                }
                remove_e = self.simulation.remove_elevated_edge
                add_e = self.simulation.add_elevated_edge
            else:
                new_data = {
                    "id": edge.id,
                    "a": edge.a,
                    "b": edge.b,
                    "length": values["length"],
                    "speed": values["speed"],
                }
                remove_e = self.simulation.remove_maze_edge
                add_e = self.simulation.add_maze_edge

            def execute():
                try:
                    remove_e(edge.id)
                except ProjectError as exc:
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                try:
                    add_e(new_data)
                except ProjectError as exc:
                    add_e(old_data)
                    self._set_status(format_project_error(exc, context="edit"))
                    return
                self.select_edge(self._active_graph().edges.get(edge.id))
                self._set_status("Arista actualizada.", is_error=False)

            self._run_or_confirm_simulation_edit(None, execute)
            return

        if self.active_graph == "GE":
            was_bridge = edge.is_bridge
            edge.is_bridge = self.panel.edge_is_bridge
            edge.walk_time = values["walk_time"]
            edge.moto_time = values["moto_time"]
            edge.max_resistance = values["max_resistance"]
            if edge.is_bridge:
                if was_bridge and edge.current_resistance is not None:
                    edge.current_resistance = min(edge.current_resistance, edge.max_resistance)
                else:
                    edge.current_resistance = edge.max_resistance
            else:
                edge.current_resistance = None
        else:
            edge.length = values["length"]
            edge.speed = values["speed"]
        self._validate_free_scenario()

    def _active_graph(self):
        return self.elevated_graph if self.active_graph == "GE" else self.maze_graph

    def _active_sprites(self):
        return self.elevated_sprites if self.active_graph == "GE" else self.maze_sprites

    def _next_vertex_id(self, graph):
        vertex_id = 1
        while vertex_id in graph.vertices or str(vertex_id) in graph.vertices:
            vertex_id += 1
        return str(vertex_id)

    def _next_edge_id(self, graph):
        edge_id = 1
        while edge_id in graph.edges or str(edge_id) in graph.edges:
            edge_id += 1
        return edge_id
