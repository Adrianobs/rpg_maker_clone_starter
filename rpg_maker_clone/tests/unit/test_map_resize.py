"""Testes unitários para redimensionamento de mapas em core/map_data.py."""

from __future__ import annotations

import pytest

from core.map_data import LAYER_COUNT, create_map, resize_map, validate_map_data


def test_expand_map_preserves_tiles_and_fills_new_cells_with_minus_one() -> None:
    mapa = create_map("m1", "Mapa Inicial", largura=3, altura=2)
    for layer_idx in range(LAYER_COUNT):
        mapa["camadas"][layer_idx]["dados"][0][0] = 10 + layer_idx
        mapa["camadas"][layer_idx]["dados"][1][2] = 20 + layer_idx

    resized = resize_map(mapa, nova_largura=5, nova_altura=4)

    assert resized["largura"] == 5
    assert resized["altura"] == 4
    assert len(resized["camadas"]) == LAYER_COUNT
    for layer_idx in range(LAYER_COUNT):
        dados = resized["camadas"][layer_idx]["dados"]
        assert len(dados) == 4
        assert all(len(row) == 5 for row in dados)
        assert dados[0][0] == 10 + layer_idx
        assert dados[1][2] == 20 + layer_idx
        # Novas células preenchidas com -1
        assert dados[0][3] == -1
        assert dados[2][0] == -1
        assert dados[3][4] == -1

    # Original não foi mutado
    assert mapa["largura"] == 3
    assert mapa["altura"] == 2
    validate_map_data(resized)


def test_shrink_map_crops_all_layers_and_preserves_remaining_tiles() -> None:
    mapa = create_map("m2", "Mapa Grande", largura=5, altura=4)
    for layer_idx in range(LAYER_COUNT):
        mapa["camadas"][layer_idx]["dados"][0][0] = 1 + layer_idx
        mapa["camadas"][layer_idx]["dados"][1][1] = 2 + layer_idx
        mapa["camadas"][layer_idx]["dados"][3][4] = 99

    resized = resize_map(mapa, nova_largura=3, nova_altura=2)

    assert resized["largura"] == 3
    assert resized["altura"] == 2
    for layer_idx in range(LAYER_COUNT):
        dados = resized["camadas"][layer_idx]["dados"]
        assert len(dados) == 2
        assert all(len(row) == 3 for row in dados)
        assert dados[0][0] == 1 + layer_idx
        assert dados[1][1] == 2 + layer_idx
    validate_map_data(resized)


def test_mixed_resize_expands_width_and_shrinks_height() -> None:
    mapa = create_map("m3", "Mapa Misto", largura=2, altura=4)
    mapa["camadas"][0]["dados"][1][1] = 7
    mapa["camadas"][4]["dados"][0][0] = 8

    resized = resize_map(mapa, nova_largura=4, nova_altura=2)

    assert resized["largura"] == 4
    assert resized["altura"] == 2
    assert resized["camadas"][0]["dados"][1][1] == 7
    assert resized["camadas"][0]["dados"][1][3] == -1
    assert resized["camadas"][4]["dados"][0][0] == 8
    validate_map_data(resized)


@pytest.mark.parametrize(
    ("largura", "altura"),
    [
        (0, 5),
        (5, 0),
        (-1, 3),
        (3, -2),
        (2.5, 3),
        (3, "4"),
        (True, 2),
        (2, False),
    ],
)
def test_resize_map_invalid_dimensions_raise_value_error(
    largura: object,
    altura: object,
) -> None:
    mapa = create_map("m4", "Mapa Inválido", largura=4, altura=4)
    with pytest.raises(ValueError):
        resize_map(mapa, largura, altura)  # type: ignore[arg-type]


def test_resize_map_preserves_collision_matrix_on_expand_and_shrink() -> None:
    mapa = create_map("m_col", "Mapa Colisão", largura=4, altura=3)
    mapa["colisao"][0][0] = 1
    mapa["colisao"][1][2] = 1
    mapa["colisao"][2][3] = 1

    expanded = resize_map(mapa, nova_largura=6, nova_altura=5)
    assert len(expanded["colisao"]) == 5
    assert all(len(row) == 6 for row in expanded["colisao"])
    assert expanded["colisao"][0][0] == 1
    assert expanded["colisao"][1][2] == 1
    assert expanded["colisao"][2][3] == 1
    assert expanded["colisao"][0][5] == 0
    assert expanded["colisao"][4][0] == 0
    validate_map_data(expanded)

    shrunk = resize_map(expanded, nova_largura=3, nova_altura=2)
    assert len(shrunk["colisao"]) == 2
    assert all(len(row) == 3 for row in shrunk["colisao"])
    assert shrunk["colisao"][0][0] == 1
    assert shrunk["colisao"][1][2] == 1
    validate_map_data(shrunk)


def test_resize_map_prunes_out_of_bounds_events_when_shrinking() -> None:
    mapa = create_map("m_ev", "Mapa Eventos", largura=8, altura=8)
    mapa["eventos"] = [
        {"id": "dentro", "position": [2, 2], "pages": []},
        {"id": "borda_fora_x", "position": [4, 1], "pages": []},
        {"id": "fora_xy", "position": [7, 6], "pages": []},
    ]

    shrunk = resize_map(mapa, nova_largura=4, nova_altura=3)
    assert [ev["id"] for ev in shrunk["eventos"]] == ["dentro"]
    # Mapa original permanece intacto
    assert len(mapa["eventos"]) == 3
    validate_map_data(shrunk)
