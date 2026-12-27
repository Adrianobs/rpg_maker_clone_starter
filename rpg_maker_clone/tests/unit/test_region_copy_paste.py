"""Testes unitários para cópia e colagem retangular em múltiplas camadas."""

from __future__ import annotations

from core.drawing_tools import EMPTY_TILE, UndoRedoStack, copy_region, paste_region


def _make_multilayer_map(width: int = 6, height: int = 5, layers: int = 3) -> dict:
    return {
        "largura": width,
        "altura": height,
        "camadas": [
            {
                "nome": f"Camada {i + 1}",
                "dados": [[EMPTY_TILE for _ in range(width)] for _ in range(height)],
            }
            for i in range(layers)
        ],
        "eventos": [],
        "colisao": [[0 for _ in range(width)] for _ in range(height)],
    }


def test_copy_and_paste_multilayer_with_single_undo() -> None:
    map_data = _make_multilayer_map()
    map_data["camadas"][0]["dados"][0][0] = 1
    map_data["camadas"][0]["dados"][0][1] = 2
    map_data["camadas"][1]["dados"][1][0] = 7
    map_data["camadas"][1]["dados"][1][1] = 8

    region = copy_region(map_data, 0, 0, 1, 1)
    assert region["width"] == 2
    assert region["height"] == 2

    history = UndoRedoStack()
    changes = paste_region(map_data, region, dest_x=3, dest_y=2, history=history)
    assert len(changes) == 4
    assert map_data["camadas"][0]["dados"][2][3] == 1
    assert map_data["camadas"][0]["dados"][2][4] == 2
    assert map_data["camadas"][1]["dados"][3][3] == 7
    assert map_data["camadas"][1]["dados"][3][4] == 8

    # Um único undo reverte toda a colagem
    assert history.undo(map_data) is True
    assert map_data["camadas"][0]["dados"][2][3] == EMPTY_TILE
    assert map_data["camadas"][0]["dados"][2][4] == EMPTY_TILE
    assert map_data["camadas"][1]["dados"][3][3] == EMPTY_TILE
    assert map_data["camadas"][1]["dados"][3][4] == EMPTY_TILE
    assert history.can_undo is False


def test_paste_region_clips_outside_map_bounds_and_skips_locked_layers() -> None:
    map_data = _make_multilayer_map(width=4, height=4, layers=2)
    map_data["camadas"][0]["dados"][0][0] = 5
    map_data["camadas"][0]["dados"][0][1] = 6
    map_data["camadas"][1]["dados"][0][0] = 9

    region = copy_region(map_data, 0, 0, 1, 0)
    history = UndoRedoStack()

    # Cola parcialmente fora da borda direita e com camada 1 travada
    changes = paste_region(
        map_data,
        region,
        dest_x=3,
        dest_y=3,
        locked_layers={1},
        history=history,
    )
    assert len(changes) == 1
    assert map_data["camadas"][0]["dados"][3][3] == 5
    assert map_data["camadas"][1]["dados"][3][3] == EMPTY_TILE
