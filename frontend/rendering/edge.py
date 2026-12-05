import math

import pygame

GE_WORKING_COLOR = "#00C853"
GE_BROKEN_COLOR = "#FF1744"
GM_EDGE_COLOR = "#29B6F6"
VERTEX_RADIUS = 20


def draw_vertices(surface, visor, graph, color="#FFD54F", radius=10):
    if radius <= 0:
        raise ValueError("radius")
    if surface.get_size() != visor.screen:
        raise ValueError("surface")

    previous_clip = surface.get_clip()
    active_area = visor.get_active_screen_area()
    surface.set_clip(previous_clip.clip(active_area))
    scaled_radius = max(1, round(radius * visor.get_scaling_factor()))

    try:
        for vertex in graph.vertices.values():
            center = visor.world_to_screen((vertex.x, vertex.y))
            pygame.draw.circle(surface, color, center, scaled_radius)
    finally:
        surface.set_clip(previous_clip)


def get_edge_at_position(visor, graph, position):
    if not visor.screen_pos_in_active_area(position):
        return None

    tolerance = max(6, round(10 * visor.get_scaling_factor()))
    closest_edge = None
    closest_distance = tolerance + 1
    for edge in graph.edges.values():
        vertex_a = graph.get_vertex(edge.a)
        vertex_b = graph.get_vertex(edge.b)
        start = visor.world_to_screen((vertex_a.x, vertex_a.y))
        end = visor.world_to_screen((vertex_b.x, vertex_b.y))
        distance = _distance_to_segment(position, start, end)
        if distance <= tolerance and distance < closest_distance:
            closest_edge = edge
            closest_distance = distance
    return closest_edge


def draw_edge_preview(surface, visor, vertex, mouse_position, graph_type):
    if graph_type not in ("GE", "GM"):
        raise ValueError("graph_type")
    if surface.get_size() != visor.screen:
        raise ValueError("surface")

    previous_clip = surface.get_clip()
    active_area = visor.get_active_screen_area()
    surface.set_clip(previous_clip.clip(active_area))
    scale_factor = visor.get_scaling_factor()
    line_width = max(1, round(3 * scale_factor))
    start = visor.world_to_screen((vertex.x, vertex.y))
    if graph_type == "GE":
        color = GE_WORKING_COLOR
    else:
        color = GM_EDGE_COLOR

    try:
        pygame.draw.circle(
            surface,
            "#FFF176",
            start,
            max(1, round((VERTEX_RADIUS + 5) * scale_factor)),
            width=max(1, round(2 * scale_factor)),
        )
        pygame.draw.line(
            surface,
            color,
            start,
            mouse_position,
            line_width,
        )
        pygame.draw.circle(
            surface,
            color,
            mouse_position,
            max(2, line_width),
        )
    finally:
        surface.set_clip(previous_clip)


def draw_edges(surface, visor, graph, graph_type, selected_edge=None):
    if graph_type not in ("GE", "GM"):
        raise ValueError("graph_type")
    if surface.get_size() != visor.screen:
        raise ValueError("surface")

    previous_clip = surface.get_clip()
    active_area = visor.get_active_screen_area()
    surface.set_clip(previous_clip.clip(active_area))
    scale_factor = visor.get_scaling_factor()
    line_width = max(1, round(3 * scale_factor))
    arrow_size = max(4, round(12 * scale_factor))
    vertex_offset = max(1, round(VERTEX_RADIUS * scale_factor))

    try:
        for edge in graph.edges.values():
            vertex_a = graph.get_vertex(edge.a)
            vertex_b = graph.get_vertex(edge.b)
            center_a = visor.world_to_screen((vertex_a.x, vertex_a.y))
            center_b = visor.world_to_screen((vertex_b.x, vertex_b.y))
            line_start, line_end, direction = _line_endpoints(
                center_a,
                center_b,
                vertex_offset,
            )
            if direction is None:
                continue

            is_broken = graph_type == "GE" and not edge.enabled
            if graph_type == "GE":
                color = GE_BROKEN_COLOR if is_broken else GE_WORKING_COLOR
            else:
                color = GM_EDGE_COLOR

            if edge is selected_edge:
                highlight_width = line_width + max(2, round(4 * scale_factor))
                if is_broken:
                    _draw_dotted_line(
                        surface,
                        line_start,
                        line_end,
                        "#FFF176",
                        highlight_width,
                        scale_factor,
                    )
                else:
                    pygame.draw.line(
                        surface,
                        "#FFF176",
                        line_start,
                        line_end,
                        highlight_width,
                    )

            if is_broken:
                _draw_dotted_line(
                    surface,
                    line_start,
                    line_end,
                    color,
                    line_width,
                    scale_factor,
                )
            else:
                pygame.draw.line(
                    surface,
                    color,
                    line_start,
                    line_end,
                    line_width,
                )

            line_length = math.dist(line_start, line_end)
            if line_length < 4:
                continue
            scaled_arrow_size = min(arrow_size, max(2, round(line_length / 4)))
            _draw_arrowhead(
                surface,
                line_end,
                direction,
                color,
                scaled_arrow_size,
            )
            if graph_type == "GM":
                _draw_arrowhead(
                    surface,
                    line_start,
                    (-direction[0], -direction[1]),
                    color,
                    scaled_arrow_size,
                )
    finally:
        surface.set_clip(previous_clip)


def _line_endpoints(center_a, center_b, vertex_offset):
    delta_x = center_b[0] - center_a[0]
    delta_y = center_b[1] - center_a[1]
    distance = math.hypot(delta_x, delta_y)
    if distance == 0:
        return center_a, center_b, None

    direction = (delta_x / distance, delta_y / distance)
    offset = min(vertex_offset, distance / 4)
    start = (
        round(center_a[0] + direction[0] * offset),
        round(center_a[1] + direction[1] * offset),
    )
    end = (
        round(center_b[0] - direction[0] * offset),
        round(center_b[1] - direction[1] * offset),
    )
    return start, end, direction


def _draw_dotted_line(surface, start, end, color, width, scale_factor):
    delta_x = end[0] - start[0]
    delta_y = end[1] - start[1]
    distance = math.hypot(delta_x, delta_y)
    if distance == 0:
        return

    direction = (delta_x / distance, delta_y / distance)
    dash_length = max(1, round(8 * scale_factor))
    gap_length = max(1, round(6 * scale_factor))
    current_distance = 0
    while current_distance < distance:
        next_distance = min(current_distance + dash_length, distance)
        dash_start = (
            round(start[0] + direction[0] * current_distance),
            round(start[1] + direction[1] * current_distance),
        )
        dash_end = (
            round(start[0] + direction[0] * next_distance),
            round(start[1] + direction[1] * next_distance),
        )
        pygame.draw.line(surface, color, dash_start, dash_end, width)
        current_distance += dash_length + gap_length


def _draw_arrowhead(surface, tip, direction, color, size):
    perpendicular = (-direction[1], direction[0])
    base = (
        tip[0] - direction[0] * size,
        tip[1] - direction[1] * size,
    )
    half_width = size * 0.6
    points = (
        tip,
        (
            round(base[0] + perpendicular[0] * half_width),
            round(base[1] + perpendicular[1] * half_width),
        ),
        (
            round(base[0] - perpendicular[0] * half_width),
            round(base[1] - perpendicular[1] * half_width),
        ),
    )
    pygame.draw.polygon(surface, color, points)


def _distance_to_segment(point, start, end):
    delta_x = end[0] - start[0]
    delta_y = end[1] - start[1]
    length_squared = delta_x * delta_x + delta_y * delta_y
    if length_squared == 0:
        return math.dist(point, start)

    position = (
        (point[0] - start[0]) * delta_x
        + (point[1] - start[1]) * delta_y
    ) / length_squared
    position = max(0, min(1, position))
    closest_point = (
        start[0] + position * delta_x,
        start[1] + position * delta_y,
    )
    return math.dist(point, closest_point)