import config as cfg
import jogo as j

DT = 1 / 30


def novo_jogo():
    g = j.Jogo()
    g.jogador_presente = True
    return g


def lancar(g, vx, vy):
    """Agarra, move o pulso a velocidade constante e abre a mão."""
    x, y = cfg.POS_INICIAL
    g.agarrar((x, y))
    for i in range(6):
        g.atualizar(DT, (x + vx * DT * i, y + vy * DT * i))
    g.largar()


def ate_ao_fim(g):
    for _ in range(300):
        g.atualizar(DT, None)
        if g.estado in (j.ESPERA, j.FIM):
            return
    raise AssertionError("o lançamento nunca acabou")


def velocidade_certa(g):
    """Velocidade da mão que leva a bola ao centro do aro em 1,1 s."""
    t, (x0, y0) = 1.1, cfg.POS_INICIAL
    # Durante o gesto a bola já andou 4 passos (média das posições 3, 4 e 5)
    d = 4 * DT / cfg.FATOR_LANCAMENTO
    vx = (g.aro[0] - x0) / (t + d)
    vy = (g.aro[1] - y0 - 0.5 * cfg.GRAVIDADE * t * t) / (t + d)
    return vx / cfg.FATOR_LANCAMENTO, vy / cfg.FATOR_LANCAMENTO


def test_cesto():
    g = novo_jogo()
    lancar(g, *velocidade_certa(g))
    assert g.estado == j.EM_VOO
    ate_ao_fim(g)
    assert (g.pontos, g.cestos, g.lancamentos) == (1, 1, 1)


def test_garrafa_vale_a_dobrar_uma_vez():
    g = novo_jogo()
    g.ativar_dobro()
    for _ in range(2):
        lancar(g, *velocidade_certa(g))
        ate_ao_fim(g)
    assert g.pontos == 3


def test_falhanco():
    g = novo_jogo()
    lancar(g, 200, -300)
    ate_ao_fim(g)
    assert (g.pontos, g.lancamentos) == (0, 1)


def test_de_baixo_para_cima_nao_conta():
    g = novo_jogo()
    ax, ay = g.aro
    assert not g._atravessou_aro((ax, ay + 20), (ax, ay - 20))
    assert g._atravessou_aro((ax, ay - 20), (ax, ay + 20))


def test_longe_nao_agarra():
    g = novo_jogo()
    g.agarrar((1200, 100))
    assert g.estado == j.ESPERA


def test_largar_parado_nao_gasta_lancamento():
    g = novo_jogo()
    lancar(g, 0, 0)
    assert g.estado == j.ESPERA and g.lancamentos == 0


def test_mao_perdida():
    g = novo_jogo()
    g.agarrar(cfg.POS_INICIAL)
    for _ in range(cfg.FRAMES_MAO_PERDIDA):
        g.atualizar(DT, None)
    assert g.estado == j.ESPERA and g.bola == cfg.POS_INICIAL


def test_nao_agarra_em_voo():
    g = novo_jogo()
    lancar(g, 300, -700)
    g.agarrar(g.bola)
    assert g.estado == j.EM_VOO


def test_pausa_congela_a_bola():
    g = novo_jogo()
    lancar(g, 300, -700)
    antes = g.bola
    g.alternar_pausa()
    g.atualizar(DT, None)
    assert g.bola == antes


def test_ronda_acaba_e_recomeca():
    g = novo_jogo()
    for _ in range(cfg.LANCAMENTOS_POR_RONDA):
        lancar(g, 200, -300)
        ate_ao_fim(g)
    assert g.estado == j.FIM
    g.nova_ronda()
    assert g.estado == j.ESPERA and g.lancamentos == 0
