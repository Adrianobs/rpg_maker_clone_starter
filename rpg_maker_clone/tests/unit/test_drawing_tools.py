"""Testes unitários para core/drawing_tools.py."""

from __future__ import annotations

import copy

import pytest

from core.drawing_tools import (
    EMPTY_TILE,
    CollisionChange,
    UndoRedoStack,
    apply_bucket,
    apply_circle,
    apply_eraser,
    apply_pencil,
    apply_polygon,
    apply_rectangle,
    apply_triangle,
    bresenham_line,
)
from core.map_data import create_map, resize_map


def test_pencil_and_eraser_only_active_layer() -> None:
    map_data = create_map("m1", "Teste", 10, 10)
    history = UndoRedoStack()

    apply_pencil(map_data, 1, 3, 4, 7, history=history)
    assert map_data["camadas"][1]["dados"][4][3] == 7
    assert map_data["camadas"][0]["dados"][4][3] == EMPTY_TILE
    assert map_data["camadas"][2]["dados"][4][3] == EMPTY_TILE

    apply_eraser(map_data, 1, 3, 4, history=history)
    assert map_data["camadas"][1]["dados"][4][3] == EMPTY_TILE

    assert history.undo(map_data) is True
    assert map_data["camadas"][1]["dados"][4][3] == 7
    assert history.redo(map_data) is True
    assert map_data["camadas"][1]["dados"][4][3] == EMPTY_TILE


def test_bucket_fills_region_closed_by_tile_5_preserving_border_and_layers() -> None:
    map_data = create_map("m2", "Balde", 8, 8)
    history = UndoRedoStack()

    # Cria borda fechada de valor 5 na camada 0 entre (2,2) e (5,5)
    apply_rectangle(map_data, 0, 2, 2, 5, 5, 5, filled=False)
    # Marca outra camada para garantir que não seja alterada
    apply_pencil(map_data, 3, 3, 3, 9)
    other_layers_before = [
        copy.deepcopy(map_data["camadas"][idx]["dados"]) for idx in range(1, 5)
    ]

    apply_bucket(map_data, 0, 3, 3, 2, history=history)

    grid = map_data["camadas"][0]["dados"]
    # Interior (3..4, 3..4) deve mudar para 2
    for y in (3, 4):
        for x in (3, 4):
            assert grid[y][x] == 2
    # Borda de valor 5 deve ser preservada
    for x in range(2, 6):
        assert grid[2][x] == 5
        assert grid[5][x] == 5
    for y in range(2, 6):
        assert grid[y][2] == 5
        assert grid[y][5] == 5
    # Lado de fora deve continuar vazio
    assert grid[0][0] == EMPTY_TILE
    assert grid[1][3] == EMPTY_TILE
    assert grid[6][4] == EMPTY_TILE
    # Demais camadas intactas
    for offset, idx in enumerate(range(1, 5)):
        assert map_data["camadas"][idx]["dados"] == other_layers_before[offset]


def test_rectangle_filled_and_outline() -> None:
    map_data = create_map("m3", "Retangulo", 8, 8)
    apply_rectangle(map_data, 0, 1, 1, 3, 3, 4, filled=True)
    grid = map_data["camadas"][0]["dados"]
    assert grid[2][2] == 4
    assert grid[1][1] == 4
    assert grid[3][3] == 4

    apply_rectangle(map_data, 1, 1, 1, 3, 3, 6, filled=False)
    grid1 = map_data["camadas"][1]["dados"]
    assert grid1[1][1] == 6
    assert grid1[3][3] == 6
    assert grid1[2][2] == EMPTY_TILE


def test_circle_filled_and_outline() -> None:
    map_data = create_map("m4", "Circulo", 11, 11)
    apply_circle(map_data, 0, 5, 5, 2, 3, filled=True)
    grid = map_data["camadas"][0]["dados"]
    assert grid[5][5] == 3
    assert grid[5][7] == 3
    assert grid[5][8] == EMPTY_TILE

    apply_circle(map_data, 1, 5, 5, 2, 8, filled=False)
    grid1 = map_data["camadas"][1]["dados"]
    assert grid1[5][5] == EMPTY_TILE
    assert grid1[5][7] == 8
    assert grid1[3][5] == 8


def test_triangle_by_3_vertices() -> None:
    map_data = create_map("m5", "Triangulo", 10, 10)
    apply_triangle(map_data, 0, (1, 1), (5, 1), (3, 5), 4, filled=True)
    grid = map_data["camadas"][0]["dados"]
    assert grid[1][1] == 4
    assert grid[1][5] == 4
    assert grid[5][3] == 4
    assert grid[2][3] == 4


def test_polygon_4_vertices_and_undo_restores_previous_matrix() -> None:
    map_data = create_map("m6", "Poligono", 12, 12)
    history = UndoRedoStack()

    apply_pencil(map_data, 2, 0, 0, 1, history=history)
    before_polygon = copy.deepcopy(map_data["camadas"][2]["dados"])

    vertices = [(2, 2), (7, 2), (7, 6), (2, 6)]
    changes = apply_polygon(map_data, 2, vertices, 8, filled=True, history=history)
    assert len(changes) > 0
    assert map_data["camadas"][2]["dados"][4][4] == 8
    assert map_data["camadas"][2]["dados"] != before_polygon

    assert history.undo(map_data) is True
    assert map_data["camadas"][2]["dados"] == before_polygon

    assert history.redo(map_data) is True
    assert map_data["camadas"][2]["dados"][4][4] == 8


def test_polygon_requires_at_least_3_vertices() -> None:
    map_data = create_map("m7", "Erro", 5, 5)
    with pytest.raises(ValueError, match="3 vértices"):
        apply_polygon(map_data, 0, [(0, 0), (1, 1)], 1)


def test_invalid_layer_index_raises() -> None:
    map_data = create_map("m8", "CamadaInvalida", 5, 5)
    with pytest.raises(IndexError):
        apply_pencil(map_data, 5, 0, 0, 1)


def test_undo_redo_collision_changes_and_map_snapshot_inplace() -> None:
    map_data = create_map("m9", "Histórico Completo", 6, 5)
    ref_inicial = map_data
    history = UndoRedoStack()

    apply_pencil(map_data, 0, 4, 3, 9, history=history)
    map_data["colisao"][1][1] = 1
    history.push([CollisionChange(1, 1, 0, 1)])

    before_resize = copy.deepcopy(map_data)
    resized = resize_map(map_data, 3, 3)
    history.push_snapshot(before_resize, resized)
    map_data.clear()
    map_data.update(resized)

    assert map_data is ref_inicial
    assert (map_data["largura"], map_data["altura"]) == (3, 3)

    # Desfaz resize -> restaura 6x5 e tile (4, 3) que havia sido cortado
    assert history.undo(map_data) is True
    assert map_data is ref_inicial
    assert (map_data["largura"], map_data["altura"]) == (6, 5)
    assert map_data["camadas"][0]["dados"][3][4] == 9
    assert map_data["colisao"][1][1] == 1

    # Desfaz alteração de colisão sem afetar tile
    assert history.undo(map_data) is True
    assert map_data["colisao"][1][1] == 0
    assert map_data["camadas"][0]["dados"][3][4] == 9

    # Refaz colisão e resize
    assert history.redo(map_data) is True
    assert map_data["colisao"][1][1] == 1
    assert history.redo(map_data) is True
    assert (map_data["largura"], map_data["altura"]) == (3, 3)


def test_bresenham_line_interpolates_all_intermediate_cells() -> None:
    pts = bresenham_line(1, 1, 5, 1)
    assert pts == [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1)]
