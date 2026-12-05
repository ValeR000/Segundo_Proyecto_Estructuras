import pygame

from backend.graphs.EG import ElevatedGraph
from backend.graphs.MG import MazeGraph
from backend.graphs.edge import Edge
from backend.graphs.vertex import Vertex
from components.graph_config_panel import GraphConfigPanel
from rendering.edge import draw_edge_preview, draw_edges, get_edge_at_position
from rendering.vertex import draw_sprite_vertices, draw_tower_radii
from sprites import VertexSpriteGroup

DEFAULT_WATCH_RADIUS = 150
DEFAULT_TOWER_HEIGHT = 20

"""Allows the user to create, modify, select and delete vertices and edges of both graphs"""

class GraphConfigEditor:
    def __init__(self, screen, elevated_graph=None, maze_graph=None):
        if elevated_graph is None:
            elevated_graph = ElevatedGraph()
        if maze_graph is None:
            maze_graph = MazeGraph()

        self.elevated_graph = elevated_graph
        self.maze_graph = maze_graph
        self.elevated_sprites = VertexSpriteGroup(
            self.elevated_graph,
            "#464069",
        )
        self.maze_sprites = VertexSpriteGroup(self.maze_graph, "#A55A2A")
        self.active_graph = "GM"
        self.selected_vertex = None
        self.selected_edge = None
        self.edge_start_vertex = None
        self.current_mode = None
        self.status_message = ""
        self.panel = GraphConfigPanel(screen)

    @property
    def input_active(self):
        """Property made so that when there's an active input, the user's inputs does not modify the game state and only affects the game"""
        return self.panel.input_active

    def handle_event(self, event, visor):
        """Gets the events and chooses what to do"""
        input_was_active = self.input_active
        action = self.panel.handle_event(
            event,
            self.active_graph,
            self.selected_vertex,
            self.selected_edge,
            self.current_mode,
        )

        if action is not None:
            action_name, value = action
            if action_name == "graph":
                self.active_graph = value
                self.edge_start_vertex = None
                self.select_vertex(None)
                self.select_edge(None)
                self.current_mode = None
            elif action_name == "mode":
                if self.current_mode == value:
                    self.current_mode = None
                else:
                    self.current_mode = value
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
                self.update_edge_values()
            elif action_name == "remove_edge":
                self.remove_selected_edge()
            elif action_name == "remove_vertex":
                self.remove_selected_vertex()
            return

        if (
            event.type in (pygame.TEXTINPUT, pygame.KEYDOWN)
            and self.selected_vertex is not None
            and self.active_graph == "GE"
            and self.selected_vertex.vertex_type == "tower_candidate"
        ):
            self.update_candidate_values()
        elif (
            event.type in (pygame.TEXTINPUT, pygame.KEYDOWN)
            and self.selected_edge is not None
        ):
            self.update_edge_values()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if visor.screen_pos_in_active_area(event.pos):
                if self.current_mode == "place_edge":
                    self._handle_edge_click(event.pos, visor)
                else:
                    active_sprites = self._active_sprites()
                    clicked_vertex = active_sprites.get_vertex_at_position(
                        visor,
                        event.pos,
                    )
                    if clicked_vertex is not None:
                        self.select_vertex(clicked_vertex)
                    elif self.current_mode == "place_vertex":
                        self.add_vertex(visor.screen_to_world(event.pos))
                    else:
                        self.select_vertex(None)

        if event.type == pygame.KEYDOWN and not input_was_active:
            if event.key == pygame.K_ESCAPE and self.edge_start_vertex is not None:
                self.edge_start_vertex = None
                self.status_message = ""
            elif event.key == pygame.K_z:
                if self.current_mode == "place_vertex":
                    self.current_mode = None
                else:
                    self.current_mode = "place_vertex"
                self.edge_start_vertex = None
                self.select_vertex(None)
                self.select_edge(None)
            elif event.key == pygame.K_x:
                if self.current_mode == "place_edge":
                    self.current_mode = None
                else:
                    self.current_mode = "place_edge"
                self.edge_start_vertex = None
                self.select_vertex(None)
                self.select_edge(None)

    def draw_graphs(self, surface, visor, mouse_position):
        if self.active_graph == "GE":
            draw_edges(surface, visor, self.maze_graph, "GM")
            draw_edges(
                surface,
                visor,
                self.elevated_graph,
                "GE",
                self.selected_edge,
            )
            draw_tower_radii(surface, visor, self.elevated_graph)
            if self.edge_start_vertex is not None:
                draw_edge_preview(
                    surface,
                    visor,
                    self.edge_start_vertex,
                    mouse_position,
                    "GE",
                )
            draw_sprite_vertices(
                surface,
                visor,
                self.maze_sprites,
                mouse_position,
            )
            draw_sprite_vertices(
                surface,
                visor,
                self.elevated_sprites,
                mouse_position,
            )
        else:
            draw_edges(
                surface,
                visor,
                self.maze_graph,
                "GM",
                self.selected_edge,
            )
            if self.edge_start_vertex is not None:
                draw_edge_preview(
                    surface,
                    visor,
                    self.edge_start_vertex,
                    mouse_position,
                    "GM",
                )
            draw_sprite_vertices(
                surface,
                visor,
                self.maze_sprites,
                mouse_position,
            )

    def draw_panel(self, screen, mouse_position):
        self.panel.draw(
            screen,
            self.active_graph,
            self.selected_vertex,
            self.selected_edge,
            self.current_mode,
            self.status_message,
            mouse_position,
        )

    def add_vertex(self, world_position):
        graph = self._active_graph()
        vertex_id = self._next_vertex_id(graph)
        if self.active_graph == "GE":
            vertex = Vertex(
                vertex_id,
                world_position[0],
                world_position[1],
                "transit",
            )
        else:
            vertex = Vertex(vertex_id, world_position[0], world_position[1])
        graph.add_vertex(vertex)
        self.select_vertex(vertex)

    def _handle_edge_click(self, position, visor):
        graph = self._active_graph()
        clicked_vertex = self._active_sprites().get_vertex_at_position(
            visor,
            position,
        )
        if self.edge_start_vertex is None and clicked_vertex is not None:
            self.select_edge(None)
            self.edge_start_vertex = clicked_vertex
            self.status_message = "Selecciona el segundo vertice."
            return

        clicked_edge = get_edge_at_position(
            visor,
            graph,
            position,
        )
        if self.edge_start_vertex is None and clicked_edge is not None:
            self.select_edge(clicked_edge)
            return

        if clicked_vertex is None:
            return

        if clicked_vertex is self.edge_start_vertex:
            self.edge_start_vertex = None
            self.status_message = "No se puede conectar un vertice consigo mismo."
            return

        self.add_edge(self.edge_start_vertex, clicked_vertex)

    def add_edge(self, vertex_a, vertex_b):
        graph = self._active_graph()
        edge_id = self._next_edge_id(graph)
        if self.active_graph == "GE":
            edge = Edge(
                edge_id,
                vertex_a.id,
                vertex_b.id,
                walk_time=1,
                moto_time=1,
            )
        else:
            edge = Edge(
                edge_id,
                vertex_a.id,
                vertex_b.id,
                length=1,
                speed=1,
            )

        graph.add_edge(edge)
        self.edge_start_vertex = None
        self.select_edge(edge)

    def select_vertex(self, vertex):
        self.selected_edge = None
        self.selected_vertex = vertex
        self.status_message = ""
        self.panel.set_selected_edge(None, self.active_graph)
        self.panel.set_selected_vertex(vertex)

    def select_edge(self, edge):
        self.selected_vertex = None
        self.selected_edge = edge
        self.status_message = ""
        self.panel.set_selected_vertex(None)
        self.panel.set_selected_edge(edge, self.active_graph)

    def remove_selected_edge(self):
        edge = self.selected_edge
        if edge is None:
            return

        graph = self._active_graph()
        vertex_a = graph.get_vertex(edge.a)
        vertex_b = graph.get_vertex(edge.b)
        vertex_a.connections.remove(edge)
        vertex_b.connections.remove(edge)
        del graph.edges[edge.id]
        self.select_edge(None)

    def remove_selected_vertex(self):
        vertex = self.selected_vertex
        if vertex is None:
            return

        graph = self._active_graph()
        for edge in list(vertex.connections):
            other_vertex = graph.get_vertex(edge.other_end(vertex.id))
            other_vertex.connections.remove(edge)
            del graph.edges[edge.id]
        vertex.connections.clear()
        del graph.vertices[vertex.id]

        if self.active_graph == "GE" and self.elevated_graph.base_id == vertex.id:
            self.elevated_graph.base_id = None
        elif self.active_graph == "GM":
            if self.maze_graph.entrance_id == vertex.id:
                self.maze_graph.entrance_id = None
            elif self.maze_graph.exit_id == vertex.id:
                self.maze_graph.exit_id = None

        self._active_sprites().sync_graph()
        self.select_vertex(None)

    def change_vertex_type(self, vertex_type):
        if self.selected_vertex is None:
            return

        graph = self._active_graph()
        if self.active_graph == "GM" and vertex_type == "none":
            vertex_type = None

        if vertex_type in ("base", "entrance", "exit"):
            for vertex in graph.vertices.values():
                if vertex is self.selected_vertex:
                    continue
                if vertex.vertex_type == vertex_type:
                    self.status_message = "Ese tipo de vertice ya esta en uso."
                    return

        previous_type = self.selected_vertex.vertex_type
        self.selected_vertex.vertex_type = vertex_type
        self.status_message = ""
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
            self.panel.set_tower_values(
                DEFAULT_WATCH_RADIUS,
                DEFAULT_TOWER_HEIGHT,
            )
        else:
            self.selected_vertex.watch_radius = None
            self.selected_vertex.height = None

    def update_candidate_values(self):
        vertex = self.selected_vertex
        if vertex is None or vertex.vertex_type != "tower_candidate":
            return

        values, error = self.panel.read_tower_values()
        if error:
            self.status_message = error
            return
        if values is None:
            self.status_message = "No se pudieron leer los valores de la torre."
            return

        vertex.watch_radius = values[0]
        vertex.height = values[1]
        self.status_message = ""

    def update_edge_values(self):
        edge = self.selected_edge
        if edge is None:
            return

        values, error = self.panel.read_edge_values(
            self.active_graph,
            self.panel.edge_is_bridge,
        )
        if error:
            self.status_message = error
            return
        if values is None:
            self.status_message = "No se pudieron leer los valores de la arista."
            return

        if self.active_graph == "GE":
            was_bridge = edge.is_bridge
            edge.is_bridge = self.panel.edge_is_bridge
            edge.walk_time = values["walk_time"]
            edge.moto_time = values["moto_time"]
            edge.max_resistance = values["max_resistance"]
            if edge.is_bridge:
                if was_bridge and edge.current_resistance is not None:
                    edge.current_resistance = min(
                        edge.current_resistance,
                        edge.max_resistance,
                    )
                else:
                    edge.current_resistance = edge.max_resistance
            else:
                edge.current_resistance = None
        else:
            edge.length = values["length"]
            edge.speed = values["speed"]

        self.status_message = ""

    def _active_graph(self):
        if self.active_graph == "GE":
            return self.elevated_graph
        return self.maze_graph

    def _active_sprites(self):
        """Returns the sprites of the graph that's currently active to be shown"""
        if self.active_graph == "GE":
            return self.elevated_sprites
        return self.maze_sprites

    def _next_vertex_id(self, graph):
        """Calculates the id for the next vertex"""
        vertex_id = 1
        while vertex_id in graph.vertices:
            vertex_id += 1
        return vertex_id

    def _next_edge_id(self, graph):
        """Calculates the id for the next edge"""
        edge_id = 1
        while edge_id in graph.edges:
            edge_id += 1
        return edge_id
