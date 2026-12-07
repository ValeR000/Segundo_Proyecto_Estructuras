# Ayudas compartidas por las pruebas (no es un archivo de pruebas: unittest no lo ejecuta)

from backend.model.tower import Tower


def use_manual_towers(game, vertex_ids):
    """Crea las torres pedidas y deja la propuesta hecha con ellas, como si plan_defense las hubiera
    elegido: así prepare_start() no recalcula y start() respeta estas torres."""
    for vertex_id in vertex_ids:
        game.towers[vertex_id] = Tower(vertex_id)

    game.proposal = {
        "tree_edges": [],
        "towers": list(vertex_ids),
        "covered_edges": [],
        "total_coverage": 0,
    }
    game.proposal_outdated = False
