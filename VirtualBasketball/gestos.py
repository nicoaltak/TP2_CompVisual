"""Classificação geométrica dos gestos da mão e das poses do corpo.

Só há contas com pontos (x, y) em pixels: não depende da câmara nem do
MediaPipe, por isso pode ser testado sozinho (ver pasta testes).
"""
import math

import config as cfg


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


# ------------------------------------------------------------------ mão
# (ponta, articulação do meio) de cada dedo, na numeração do MediaPipe Hands
DEDOS = {"indicador": (8, 6), "medio": (12, 10), "anelar": (16, 14), "mindinho": (20, 18)}


def dedos_estendidos(p):
    """Um dedo está estendido se a ponta está mais longe do pulso do que a
    articulação. Assim a regra serve para as duas mãos e qualquer rotação."""
    pulso = p[0]
    return [dist(p[ponta], pulso) > 1.1 * dist(p[meio], pulso)
            for ponta, meio in DEDOS.values()]


def polegar_para_cima(p):
    """A ponta do polegar está acima de todos os nós dos dedos e afastada da mão."""
    palma = dist(p[0], p[9])
    acima = p[4][1] < min(p[i][1] for i in (5, 6, 9, 10)) - 0.15 * palma
    return acima and dist(p[4], p[5]) > 0.5 * palma


def classificar_mao(p):
    """Recebe os 21 pontos e devolve o nome do gesto, ou None."""
    estendidos = dedos_estendidos(p)
    if estendidos == [False] * 4:
        return "polegar" if polegar_para_cima(p) else "punho"
    if estendidos == [True] * 4:
        return "aberta"
    if estendidos == [True, False, False, False]:
        return "indicador"
    if estendidos == [True, True, False, False]:
        return "v"
    if estendidos == [True, True, True, False]:
        return "tres"
    return None


# ---------------------------------------------------------------- corpo
def classificar_pose(p, visivel):
    """Recebe os 33 pontos do MediaPipe Pose e a visibilidade de cada um.

    As distâncias são medidas em larguras de ombros, para a regra não
    depender da distância do jogador à câmara.
    """
    if any(visivel[i] < 0.5 for i in (0, 11, 12, 15, 16)):
        return None

    # (ombro, pulso) de cada braço, ordenados pela posição do ombro na imagem
    esq, dir_ = sorted([(p[11], p[15]), (p[12], p[16])], key=lambda b: b[0][0])
    ombros = dist(esq[0], dir_[0])
    if ombros < 40:              # de lado ou muito longe
        return None

    def esticado(braco, sentido):
        ombro, pulso = braco
        return (sentido * (pulso[0] - ombro[0]) > 1.0 * ombros
                and abs(pulso[1] - ombro[1]) < 0.5 * ombros)

    nariz_y = p[0][1]
    if esq[1][1] < nariz_y - 0.2 * ombros and dir_[1][1] < nariz_y - 0.2 * ombros:
        return "bracos_levantados"

    esq_esticado, dir_esticado = esticado(esq, -1), esticado(dir_, 1)
    if esq_esticado and dir_esticado:
        return "bracos_t"
    if esq_esticado:
        return "braco_esquerdo"
    if dir_esticado:
        return "braco_direito"

    # Cruzados: o pulso esquerdo passou para a direita do outro, à altura do peito
    no_peito = all(o[1] - 0.2 * ombros < w[1] < o[1] + 1.3 * ombros for o, w in (esq, dir_))
    if no_peito and esq[1][0] > dir_[1][0] + 0.2 * ombros:
        return "bracos_cruzados"
    return None


# -------------------------------------------------------- estabilização
class Estabilizador:
    """Só aceita um valor depois de ele aparecer n vezes seguidas."""

    def __init__(self, n):
        self.n = n
        self.candidato = None
        self.contagem = 0
        self.estavel = None

    def atualizar(self, valor):
        """Devolve o novo valor no instante em que fica estável; senão None."""
        if valor == self.candidato:
            self.contagem += 1
        else:
            self.candidato, self.contagem = valor, 1
        if self.contagem >= self.n and valor != self.estavel:
            self.estavel = valor
            return valor
        return None

    def reiniciar(self):
        self.candidato, self.contagem, self.estavel = None, 0, None


class MaoParada:
    """Deteta a mão aberta e quieta durante alguns segundos."""

    def __init__(self):
        self.origem = None
        self.inicio = 0.0
        self.disparou = False

    def atualizar(self, gesto, pos, agora):
        """Devolve (progresso de 0 a 1, True no instante em que completa)."""
        if gesto != "aberta" or pos is None:
            self.origem, self.disparou = None, False
            return 0.0, False
        if self.origem is None or dist(pos, self.origem) > cfg.TOLERANCIA_PARADA:
            self.origem, self.inicio = pos, agora
        if self.disparou:        # é preciso mudar de gesto para voltar a disparar
            return 0.0, False
        progresso = min(1.0, (agora - self.inicio) / cfg.SEGUNDOS_PAUSA)
        if progresso >= 1.0:
            self.disparou = True
            return 0.0, True
        return progresso, False
