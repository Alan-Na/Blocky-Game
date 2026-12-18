"""Seeded property tests for Blocky boards.

Each test rebuilds a board from a fixed random seed and checks a property that
must hold for every board: the representation invariants, rotations and swaps
that undo each other, goal scores that stay within their bounds, and so on.
The seed and depth are part of the test name, so a failure can be reproduced
with ``_board(seed, depth)``.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Iterator

from block import Block, generate_board, ROT_CW, ROT_CCW, SWAP_HORZ, SWAP_VERT
from goal import BlobGoal, PerimeterGoal, flatten
from settings import BOARD_SIZE, COLOUR_LIST


def _board(seed: int, max_depth: int) -> Block:
    """Return the board generate_board builds after seeding random with <seed>.
    """
    random.seed(seed)
    return generate_board(max_depth, BOARD_SIZE)


def _blocks(block: Block) -> Iterator[Block]:
    """Yield <block> and all of its descendants, parents before children."""
    yield block
    for child in block.children:
        yield from _blocks(child)


def _leaves(block: Block) -> list[Block]:
    """Return every undivided block inside <block>."""
    return [b for b in _blocks(block) if not b.children]


def _colour_counts(block: Block) -> Counter:
    """Return how many unit cells of each colour <block> contains."""
    return Counter(cell for column in flatten(block) for cell in column)


def _check_invariants(block: Block) -> None:
    """Assert the Block representation invariants for <block> and all of its
    descendants.
    """
    assert 0 <= block.level <= block.max_depth
    assert len(block.children) in (0, 4)
    if block.children:
        assert block.colour is None
        positions = block.children_positions()
        for child, position in zip(block.children, positions):
            assert child.max_depth == block.max_depth
            assert child.level == block.level + 1
            assert child.size == block.child_size()
            assert child.position == position
            _check_invariants(child)
    else:
        assert block.colour in COLOUR_LIST


def test_double_swap_seed810097_depth3() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(810097, 3)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_combine_majority_seed379940_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(379940, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_rotation_cycle_seed452286_depth3() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(452286, 3)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_rotation_cycle_seed52940_depth3() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(52940, 3)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_combine_majority_seed726049_depth5() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(726049, 5)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_leaf_actions_seed870401_depth3() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(870401, 3)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 3:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_perimeter_total_seed476167_depth2() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(476167, 2)
    cells = 2 ** 2
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_rotation_cycle_seed717715_depth2() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(717715, 2)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_colour_conservation_seed182301_depth3() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(182301, 3)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_rotation_undo_seed604759_depth4() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(604759, 4)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_flatten_shape_seed522639_depth2() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(522639, 2))
    cells = 2 ** 2
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_double_swap_seed476238_depth3() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(476238, 3)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_flatten_shape_seed33777_depth2() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(33777, 2))
    cells = 2 ** 2
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_perimeter_total_seed494713_depth4() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(494713, 4)
    cells = 2 ** 4
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_rotation_undo_seed218506_depth5() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(218506, 5)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_rotation_cycle_seed406755_depth3() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(406755, 3)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_flatten_shape_seed947782_depth2() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(947782, 2))
    cells = 2 ** 2
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_double_swap_seed319219_depth4() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(319219, 4)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_copy_independence_seed444103_depth4() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(444103, 4)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(444103, 4)


def test_combine_majority_seed348543_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(348543, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_rotation_undo_seed710832_depth3() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(710832, 3)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_perimeter_total_seed165701_depth5() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(165701, 5)
    cells = 2 ** 5
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_double_swap_seed120405_depth4() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(120405, 4)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_copy_independence_seed585787_depth2() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(585787, 2)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(585787, 2)


def test_combine_majority_seed205560_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(205560, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_invariants_seed935675_depth4() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(935675, 4)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 4


def test_colour_conservation_seed337794_depth2() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(337794, 2)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_rotation_cycle_seed253779_depth3() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(253779, 3)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_rotation_scores_seed723462_depth2() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(723462, 2)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_leaf_actions_seed842748_depth5() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(842748, 5)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 5:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_rotation_scores_seed763524_depth2() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(763524, 2)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_combine_majority_seed98532_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(98532, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_rotation_undo_seed667596_depth5() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(667596, 5)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_rotation_scores_seed758753_depth2() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(758753, 2)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_copy_independence_seed718866_depth2() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(718866, 2)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(718866, 2)


def test_combine_majority_seed711147_depth2() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(711147, 2)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_leaf_actions_seed253379_depth3() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(253379, 3)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 3:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_rotation_cycle_seed22146_depth2() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(22146, 2)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_rotation_cycle_seed118955_depth2() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(118955, 2)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_perimeter_total_seed640035_depth2() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(640035, 2)
    cells = 2 ** 2
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_flatten_shape_seed587101_depth5() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(587101, 5))
    cells = 2 ** 5
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_colour_conservation_seed36552_depth4() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(36552, 4)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_perimeter_total_seed356665_depth3() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(356665, 3)
    cells = 2 ** 3
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_blob_bound_seed444568_depth2() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(444568, 2)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_flatten_shape_seed888270_depth2() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(888270, 2))
    cells = 2 ** 2
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_invariants_seed297432_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(297432, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_double_swap_seed268443_depth3() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(268443, 3)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_colour_conservation_seed75238_depth3() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(75238, 3)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_copy_independence_seed404824_depth3() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(404824, 3)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(404824, 3)


def test_colour_conservation_seed154000_depth4() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(154000, 4)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_flatten_shape_seed588651_depth5() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(588651, 5))
    cells = 2 ** 5
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_blob_bound_seed165492_depth3() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(165492, 3)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_flatten_shape_seed66896_depth4() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(66896, 4))
    cells = 2 ** 4
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_rotation_cycle_seed652967_depth5() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(652967, 5)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_rotation_scores_seed42828_depth3() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(42828, 3)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_invariants_seed690116_depth3() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(690116, 3)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 3


def test_double_swap_seed441339_depth2() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(441339, 2)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_blob_bound_seed803083_depth2() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(803083, 2)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_rotation_undo_seed375387_depth3() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(375387, 3)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_colour_conservation_seed492958_depth4() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(492958, 4)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_copy_independence_seed493663_depth4() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(493663, 4)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(493663, 4)


def test_flatten_shape_seed629925_depth5() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(629925, 5))
    cells = 2 ** 5
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_double_swap_seed815230_depth4() -> None:
    """Swapping twice in the same direction leaves the board unchanged."""
    for direction in (SWAP_HORZ, SWAP_VERT):
        board = _board(815230, 4)
        original = board.create_copy()
        assert board.swap(direction)
        _check_invariants(board)
        assert board.swap(direction)
        assert board == original


def test_copy_independence_seed628674_depth3() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(628674, 3)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(628674, 3)


def test_rotation_scores_seed818828_depth2() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(818828, 2)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_invariants_seed2712_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(2712, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_combine_majority_seed62494_depth4() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(62494, 4)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_colour_conservation_seed115547_depth5() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(115547, 5)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_leaf_actions_seed842140_depth3() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(842140, 3)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 3:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_leaf_actions_seed709260_depth2() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(709260, 2)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 2:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_copy_independence_seed39419_depth4() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(39419, 4)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(39419, 4)


def test_rotation_undo_seed63529_depth4() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(63529, 4)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_invariants_seed47642_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(47642, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_combine_majority_seed898322_depth4() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(898322, 4)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_leaf_actions_seed230839_depth2() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(230839, 2)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 2:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_rotation_cycle_seed494535_depth4() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(494535, 4)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_combine_majority_seed591998_depth5() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(591998, 5)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_rotation_undo_seed251223_depth2() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(251223, 2)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_flatten_shape_seed183699_depth5() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(183699, 5))
    cells = 2 ** 5
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_colour_conservation_seed108710_depth5() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(108710, 5)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_invariants_seed577910_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(577910, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_copy_independence_seed996656_depth2() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(996656, 2)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(996656, 2)


def test_flatten_shape_seed648595_depth3() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(648595, 3))
    cells = 2 ** 3
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_combine_majority_seed671020_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(671020, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_flatten_shape_seed119591_depth5() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(119591, 5))
    cells = 2 ** 5
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_rotation_undo_seed147192_depth2() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(147192, 2)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_flatten_shape_seed336128_depth2() -> None:
    """Flattening gives a square grid of palette colours, 2**depth wide."""
    grid = flatten(_board(336128, 2))
    cells = 2 ** 2
    assert len(grid) == cells
    for column in grid:
        assert len(column) == cells
        assert all(cell in COLOUR_LIST for cell in column)


def test_combine_majority_seed882444_depth3() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(882444, 3)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)


def test_rotation_cycle_seed465845_depth3() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(465845, 3)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_leaf_actions_seed351245_depth3() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(351245, 3)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 3:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_copy_independence_seed876947_depth4() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(876947, 4)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(876947, 4)


def test_invariants_seed760177_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(760177, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_colour_conservation_seed999830_depth5() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(999830, 5)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_rotation_scores_seed391352_depth2() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(391352, 2)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_copy_independence_seed240245_depth4() -> None:
    """A copy equals the board but shares none of its blocks."""
    board = _board(240245, 4)
    duplicate = board.create_copy()
    assert duplicate == board
    assert not ({id(b) for b in _blocks(board)}
                & {id(b) for b in _blocks(duplicate)})
    duplicate.rotate(ROT_CW)
    duplicate.swap(SWAP_HORZ)
    assert board == _board(240245, 4)


def test_rotation_undo_seed514425_depth4() -> None:
    """A counter-clockwise rotation undoes a clockwise one."""
    board = _board(514425, 4)
    original = board.create_copy()
    assert board.rotate(ROT_CW)
    _check_invariants(board)
    assert board.rotate(ROT_CCW)
    assert board == original


def test_colour_conservation_seed897494_depth4() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(897494, 4)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_perimeter_total_seed666824_depth3() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(666824, 3)
    cells = 2 ** 3
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_leaf_actions_seed656782_depth2() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(656782, 2)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 2:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_blob_bound_seed614492_depth2() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(614492, 2)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_blob_bound_seed506209_depth2() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(506209, 2)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_leaf_actions_seed914584_depth5() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(914584, 5)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 5:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_leaf_actions_seed64501_depth4() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(64501, 4)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 4:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_invariants_seed387751_depth4() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(387751, 4)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 4


def test_invariants_seed519519_depth5() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(519519, 5)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 5


def test_blob_bound_seed66101_depth4() -> None:
    """No blob is larger than the number of cells of its colour."""
    board = _board(66101, 4)
    counts = _colour_counts(board)
    for colour in COLOUR_LIST:
        score = BlobGoal(colour).score(board)
        assert score <= counts[colour]
        assert (score > 0) == (counts[colour] > 0)


def test_rotation_cycle_seed55230_depth5() -> None:
    """Four clockwise rotations bring the board back to where it started."""
    board = _board(55230, 5)
    original = board.create_copy()
    for _ in range(4):
        assert board.rotate(ROT_CW)
    assert board == original
    _check_invariants(board)


def test_invariants_seed28427_depth3() -> None:
    """A freshly generated board satisfies every Block invariant."""
    board = _board(28427, 3)
    _check_invariants(board)
    assert board.position == (0, 0)
    assert board.size == BOARD_SIZE
    assert board.max_depth == 3


def test_perimeter_total_seed671530_depth2() -> None:
    """Perimeter scores over the whole palette add up to the perimeter length."""
    board = _board(671530, 2)
    cells = 2 ** 2
    scores = [PerimeterGoal(colour).score(board) for colour in COLOUR_LIST]
    assert all(0 <= score <= 4 * cells for score in scores)
    assert sum(scores) == 4 * cells


def test_colour_conservation_seed370197_depth4() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(370197, 4)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_leaf_actions_seed477991_depth3() -> None:
    """Only max-depth leaves take paint; shallower leaves can still be smashed."""
    board = _board(477991, 3)
    for leaf in _leaves(board):
        other = next(c for c in COLOUR_LIST if c != leaf.colour)
        if leaf.level == 3:
            assert not leaf.smashable()
            assert not leaf.smash()
            assert leaf.paint(other)
            assert leaf.colour == other
            assert not leaf.paint(other)
        else:
            assert leaf.smashable()
            assert not leaf.paint(other)


def test_colour_conservation_seed979754_depth2() -> None:
    """Swaps and rotations move cells around without changing colour counts."""
    board = _board(979754, 2)
    before = _colour_counts(board)
    assert board.swap(SWAP_HORZ)
    assert board.rotate(ROT_CW)
    assert board.swap(SWAP_VERT)
    assert board.rotate(ROT_CCW)
    assert _colour_counts(board) == before
    _check_invariants(board)


def test_rotation_scores_seed159480_depth3() -> None:
    """Rotating the whole board leaves every goal score unchanged."""
    board = _board(159480, 3)
    goals = [goal(colour) for goal in (PerimeterGoal, BlobGoal)
             for colour in COLOUR_LIST]
    before = [goal.score(board) for goal in goals]
    assert board.rotate(ROT_CW)
    assert [goal.score(board) for goal in goals] == before


def test_combine_majority_seed597796_depth2() -> None:
    """Combining keeps the most common child colour and refuses ties."""
    board = _board(597796, 2)
    parents = [b for b in _blocks(board)
               if b.children and all(not c.children for c in b.children)]
    assert parents
    for block in parents:
        counts = Counter(child.colour for child in block.children)
        top = max(counts.values())
        winners = [colour for colour, n in counts.items() if n == top]
        assert block.combine() == (len(winners) == 1)
        if len(winners) == 1:
            assert block.colour == winners[0]
            assert not block.children
    _check_invariants(board)
