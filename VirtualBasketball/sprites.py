"""Carrega os renders do Blender e compõe-nos sobre o vídeo (alpha blending)."""
import cv2
import numpy as np

import config as cfg

# Os renders partilham a mesma tela de 1920x1080, por isso basta recortar
# todos pela mesma caixa para as peças ficarem alinhadas entre si.
X0, Y0, X1, Y1 = 575, 133, 1345, 990     # tabela + aro + rede
ARO = (959, 635)                         # centro do aro nessa tela
FPS_REDE = 30


def _ler(nome):
    imagem = cv2.imread(str(cfg.ASSETS / nome), cv2.IMREAD_UNCHANGED)
    if imagem is None:
        raise FileNotFoundError(f"Não encontrei assets/{nome}")
    return imagem


def pintar(sprite, cor):
    """Multiplica o render cinzento por uma cor (B, G, R)."""
    saida = sprite.copy()
    saida[..., :3] = (sprite[..., :3] * (np.array(cor) / 255.0)).astype(np.uint8)
    return saida


def sobrepor(frame, sprite, x, y):
    """Alpha blending: resultado = sprite * alfa + fundo * (1 - alfa)."""
    x, y = int(round(x)), int(round(y))
    h, w = sprite.shape[:2]
    # Recorta a parte do sprite que cai dentro da imagem
    ax, ay = max(x, 0), max(y, 0)
    bx, by = min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if ax >= bx or ay >= by:
        return
    recorte = sprite[ay - y:by - y, ax - x:bx - x]
    alfa = recorte[..., 3:4].astype(np.float32) / 255.0
    fundo = frame[ay:by, ax:bx]
    fundo[:] = (recorte[..., :3] * alfa + fundo * (1.0 - alfa)).astype(np.uint8)


class Sprites:
    def __init__(self):
        bola = _ler("ball.png")[370:604, 846:1080]
        lado = 2 * cfg.RAIO_BOLA
        bola = cv2.resize(bola, (lado, lado), interpolation=cv2.INTER_AREA)
        self.bolas = [pintar(bola, cor) for cor in cfg.CORES_BOLA]

        recortar = lambda img: img[Y0:Y1, X0:X1]
        self._tabela = recortar(_ler("board.png"))
        self._aro = pintar(recortar(_ler("hoop.png")), (40, 70, 255))
        nomes = ["net.png"] + [f"net_animation/{p.name}" for p in
                               sorted((cfg.ASSETS / "net_animation").glob("*.png"))]
        self._redes = [recortar(_ler(n)) for n in nomes]
        # Prepara já todos os tamanhos, para o jogo não parar a meio
        self._cestos = {}
        for nivel in cfg.NIVEIS:
            for fator in (1.0, cfg.AUMENTO_GIGANTE):
                self._preparar(nivel["escala"] * fator)

    def _preparar(self, escala):
        if escala not in self._cestos:
            reduzir = lambda img: cv2.resize(img, None, fx=escala, fy=escala,
                                             interpolation=cv2.INTER_AREA)
            self._cestos[escala] = (reduzir(self._tabela), reduzir(self._aro),
                                    [reduzir(r) for r in self._redes])
        return self._cestos[escala]

    @staticmethod
    def _canto(aro, escala):
        """Canto superior esquerdo do recorte para o aro ficar no sítio pedido."""
        return aro[0] - (ARO[0] - X0) * escala, aro[1] - (ARO[1] - Y0) * escala

    def desenhar_tabela(self, frame, aro, escala):
        sobrepor(frame, self._preparar(escala)[0], *self._canto(aro, escala))

    def desenhar_rede(self, frame, aro, escala, desde_cesto):
        """desde_cesto: segundos desde o último cesto, ou None (rede parada)."""
        _, sprite_aro, redes = self._preparar(escala)
        i = 0 if desde_cesto is None else 1 + int(desde_cesto * FPS_REDE)
        rede = redes[i] if i < len(redes) else redes[0]
        canto = self._canto(aro, escala)
        sobrepor(frame, rede, *canto)
        sobrepor(frame, sprite_aro, *canto)

    def desenhar_bola(self, frame, pos, cor):
        sobrepor(frame, self.bolas[cor], pos[0] - cfg.RAIO_BOLA, pos[1] - cfg.RAIO_BOLA)
