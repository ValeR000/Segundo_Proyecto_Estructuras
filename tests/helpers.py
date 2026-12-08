# Helpers shared by the tests (this is not a test file: unittest does not run it)

from backend.model.tower import Tower


def use_manual_towers(game, vertex_ids):
    """Creates the towers asked for and leaves the proposal done with them, as if plan_defense had
    chosen them: so prepare_start() does not calculate it again and start() keeps these towers.
    Fab's tests use it to put towers by hand."""
    for vertex_id in vertex_ids:
        game.towers[vertex_id] = Tower(vertex_id)

    game.proposal = {
        "tree_edges": [],
        "towers": list(vertex_ids),
        "covered_edges": [],
        "total_coverage": 0,
    }
    game.proposal_outdated = False # the proposal is up to date, so it is not made again
