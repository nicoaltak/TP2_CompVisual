import math

import pytest

from gestos import Estabilizador, MaoParada, classificar_mao, classificar_pose


def mao(dedos, polegar_cima=False, angulo=0, espelho=False):
    """Mão sintética com o pulso em (400, 400). dedos: 4 valores 0/1."""
    p = [(0, 0)] * 21
    p[1], p[2], p[3], p[4] = (-20, -20), (-35, -45), (-30, -60), (-10, -70)
    for i, aberto in enumerate(dedos):
        x, b = -30 + 20 * i, 5 + 4 * i
        p[b], p[b + 1] = (x, -90), (x, -120)
        p[b + 2], p[b + 3] = ((x, -145), (x, -165)) if aberto else ((x, -95), (x, -70))
    if polegar_cima:             # punho deitado: os dedos apontam para o lado
        p = [(-y, x) for x, y in p]
        p[2], p[3], p[4] = (50, -60), (55, -90), (55, -115)
    a = math.radians(angulo)
    s = -1 if espelho else 1
    return [(400 + s * (x * math.cos(a) - y * math.sin(a)),
             400 + x * math.sin(a) + y * math.cos(a)) for x, y in p]


@pytest.mark.parametrize("dedos, nome", [
    ((0, 0, 0, 0), "punho"), ((1, 1, 1, 1), "aberta"), ((1, 0, 0, 0), "indicador"),
    ((1, 1, 0, 0), "v"), ((1, 1, 1, 0), "tres"), ((0, 1, 0, 1), None)])
@pytest.mark.parametrize("angulo", [-40, 0, 40])
@pytest.mark.parametrize("espelho", [False, True])
def test_gestos_da_mao(dedos, nome, angulo, espelho):
    assert classificar_mao(mao(dedos, angulo=angulo, espelho=espelho)) == nome


@pytest.mark.parametrize("espelho", [False, True])
def test_polegar(espelho):
    assert classificar_mao(mao((0, 0, 0, 0), polegar_cima=True, espelho=espelho)) == "polegar"


def corpo(pulso_esq, pulso_dir, escala=1.0):
    p = [(640, 360)] * 33
    pos = {0: (0, -120), 12: (-100, 0), 11: (100, 0), 16: pulso_esq, 15: pulso_dir}
    for i, (x, y) in pos.items():
        p[i] = (640 + escala * x, 360 + escala * y)
    return p


@pytest.mark.parametrize("esq, dir_, nome", [
    ((-120, -250), (120, -250), "bracos_levantados"), ((-330, 0), (330, 10), "bracos_t"),
    ((-330, 0), (120, 250), "braco_esquerdo"), ((-120, 250), (330, 0), "braco_direito"),
    ((70, 120), (-70, 130), "bracos_cruzados"), ((-120, 250), (120, 250), None),
    ((-120, 250), (130, -250), None)])
@pytest.mark.parametrize("escala", [0.4, 1.0, 1.5])
def test_poses(esq, dir_, nome, escala):
    assert classificar_pose(corpo(esq, dir_, escala), [1.0] * 33) == nome


def test_pose_pouco_visivel():
    assert classificar_pose(corpo((-330, 0), (330, 0)), [0.1] * 33) is None


def test_estabilizador_ignora_falhas_e_dispara_uma_vez():
    e = Estabilizador(3)
    assert [e.atualizar(v) for v in ["v", "v", None, "v", "v", "v", "v"]] == \
        [None] * 5 + ["v", None]


def test_mao_parada():
    m = MaoParada()
    assert m.atualizar("aberta", (0, 0), 0.0) == (0.0, False)
    assert m.atualizar("aberta", (5, 0), 2.1)[1]
    assert not m.atualizar("aberta", (5, 0), 5.0)[1]      # não repete
    m.atualizar("punho", (5, 0), 5.1)
    m.atualizar("aberta", (0, 0), 6.0)
    m.atualizar("aberta", (200, 0), 7.9)                  # mexeu: recomeça
    assert not m.atualizar("aberta", (200, 0), 8.1)[1]
