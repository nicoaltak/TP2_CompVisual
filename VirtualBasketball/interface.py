"""Desenha o jogo e a informação para o jogador."""
import math

import cv2
import numpy as np

import config as cfg
import jogo as j

BRANCO, CINZA, LARANJA, VERDE = (255, 255, 255), (190, 190, 190), (40, 125, 255), (110, 220, 110)
FONTE = cv2.FontFace("sans")     # tipo de letra do OpenCV 5, com acentos

AJUDA = [
    ("Punho junto à bola", "agarrar"), ("Abrir a mão", "lançar"),
    ("Mão aberta parada 2 s", "pausar / continuar"), ("Polegar para cima", "nova ronda"),
    ("Sinal V", "mudar de nível"), ("Só o indicador", "ligar / desligar a mira"),
    ("Três dedos", "cor da bola"), ("Braços levantados", "celebrar"),
    ("Braços em T", "reiniciar a partida"), ("Um braço esticado", "mover o cesto"),
    ("Braços cruzados", "estatísticas"), ("Garrafa", "próximo cesto a dobrar"),
    ("Copo", "gravidade lunar"), ("Banana", "cesto gigante"),
    ("Telemóvel", "guardar fotografia"), ("Livro", "abrir / fechar esta ajuda"),
]


def largura_texto(texto, tamanho, peso=500):
    ret = cv2.getTextSize((0, 0), texto, (0, 0), FONTE, tamanho, peso)
    return ret[2]


def escrever(frame, texto, x, y, tamanho=22, cor=BRANCO, peso=500, centrado=False):
    if centrado:
        x -= largura_texto(texto, tamanho, peso) // 2
    cv2.putText(frame, texto, (int(x), int(y)), cor, FONTE, tamanho, peso)


def texto_pontos(n):
    return f"{n} ponto" if n == 1 else f"{n} pontos"


def painel(frame, x, y, w, h, opacidade=0.65):
    """Escurece um retângulo para o texto se ler sobre qualquer fundo."""
    zona = frame[y:y + h, x:x + w]
    zona[:] = cv2.convertScaleAbs(zona, alpha=1 - opacidade)


def desenhar(frame, jogo, sprites, visao):
    """visao: dicionário com o que foi detetado neste frame (ver main.py)."""
    aro, escala = jogo.aro, jogo.escala
    sprites.desenhar_tabela(frame, aro, escala)
    desde = None if jogo.anim_inicio is None else jogo.tempo - jogo.anim_inicio
    # Depois do cesto a bola passa por trás da rede; antes disso, à frente
    if jogo.marcou:
        sprites.desenhar_bola(frame, jogo.bola, jogo.cor)
        sprites.desenhar_rede(frame, aro, escala, desde)
    else:
        sprites.desenhar_rede(frame, aro, escala, desde)
        if jogo.estado not in (j.RESULTADO, j.FIM):
            sprites.desenhar_bola(frame, jogo.bola, jogo.cor)

    if jogo.estado == j.AGARRADA and jogo.mostrar_mira:
        for x, y in jogo.trajetoria_prevista():
            cv2.circle(frame, (int(x), int(y)), 5, BRANCO, -1, cv2.LINE_AA)

    _desenhar_detecoes(frame, jogo, visao)
    _desenhar_marcador(frame, jogo, visao)
    if jogo.tempo < jogo.celebrar_ate:
        _confetes(frame, jogo.tempo)
    if jogo.mensagem and jogo.tempo < jogo.mensagem_ate:
        w = largura_texto(jogo.mensagem, 34, 700) + 50
        painel(frame, (cfg.LARGURA - w) // 2, 78, w, 56)
        escrever(frame, jogo.mensagem, cfg.LARGURA // 2, 118, 34, BRANCO, 700, True)
    if jogo.mostrar_estatisticas:
        _desenhar_estatisticas(frame, jogo)
    if jogo.mostrar_ajuda:
        _desenhar_ajuda(frame)
    elif not jogo.jogador_presente:
        _aviso_central(frame, "Virtual Basketball", "Mostre a face à câmara para jogar")
    elif jogo.pausado:
        _aviso_central(frame, "Pausa", "Mão aberta parada 2 s para continuar")
    elif jogo.estado == j.FIM:
        _aviso_central(frame, f"Fim da ronda: {texto_pontos(jogo.pontos)}",
                       "Polegar para cima para jogar outra vez")


def _desenhar_detecoes(frame, jogo, visao):
    if visao["mao"]:
        x, y = (int(v) for v in visao["mao"][0])
        perto = jogo.estado == j.ESPERA and math.dist((x, y), jogo.bola) < cfg.DIST_AGARRAR
        cv2.circle(frame, (x, y), 16, VERDE if perto else BRANCO, 3, cv2.LINE_AA)
        if visao["progresso_pausa"] > 0.25:
            cv2.ellipse(frame, (x, y), (30, 30), -90, 0, 360 * visao["progresso_pausa"],
                        LARANJA, 6, cv2.LINE_AA)
    if visao["face"]:
        x, y, w, h = visao["face"]
        cv2.rectangle(frame, (x, y), (x + w, y + h), CINZA, 1, cv2.LINE_AA)
    for nome, (x1, y1, x2, y2) in visao["objetos"]:
        cv2.rectangle(frame, (x1, y1), (x2, y2), LARANJA, 2, cv2.LINE_AA)
        escrever(frame, cfg.OBJETOS[nome], x1 + 6, max(y1 - 8, 20), 20, LARANJA, 700)


def _desenhar_marcador(frame, jogo, visao):
    painel(frame, 0, 0, cfg.LARGURA, 56)
    escrever(frame, texto_pontos(jogo.pontos), 24, 38, 28, BRANCO, 700)
    escrever(frame, f"Lançamento {jogo.lancamentos}/{cfg.LANCAMENTOS_POR_RONDA}", 210, 37)
    escrever(frame, f"Nível {jogo.nivel + 1}", 450, 37)
    escrever(frame, f"Recorde {jogo.recorde}", 570, 37)
    efeitos = []
    if jogo.dobro:
        efeitos.append("x2")
    if jogo.tempo < jogo.lunar_ate:
        efeitos.append(f"lua {jogo.lunar_ate - jogo.tempo:.0f} s")
    if jogo.gigante:
        efeitos.append(f"gigante {jogo.gigante_ate - jogo.tempo:.0f} s")
    escrever(frame, "   ".join(efeitos), 740, 37, 22, LARANJA, 700)
    escrever(frame, f"{visao['fps']:.0f} FPS", cfg.LARGURA - 100, 37, 18, CINZA)
    painel(frame, 0, cfg.ALTURA - 36, cfg.LARGURA, 36)
    escrever(frame, f"Mão: {visao['gesto'] or '-'}     Corpo: {visao['pose'] or '-'}"
             "     Livro ou tecla H: ajuda     Q: sair", 24, cfg.ALTURA - 11, 18, CINZA)


def _desenhar_estatisticas(frame, jogo):
    painel(frame, 24, 80, 290, 150)
    acerto = 100 * jogo.cestos / jogo.lancamentos if jogo.lancamentos else 0
    linhas = [f"Cestos: {jogo.cestos} em {jogo.lancamentos}", f"Acerto: {acerto:.0f}%",
              f"Sequência atual: {jogo.sequencia}", f"Melhor sequência: {jogo.melhor_sequencia}"]
    for i, linha in enumerate(linhas):
        escrever(frame, linha, 44, 114 + 32 * i)


def _desenhar_ajuda(frame):
    painel(frame, 290, 70, 700, 600, 0.85)
    escrever(frame, "Como jogar", 330, 118, 34, BRANCO, 700)
    for i, (gesto, efeito) in enumerate(AJUDA):
        escrever(frame, gesto, 330, 160 + 32 * i, 21, LARANJA, 600)
        escrever(frame, efeito, 640, 160 + 32 * i, 21)


def _aviso_central(frame, titulo, texto):
    painel(frame, 340, 270, 600, 150, 0.8)
    escrever(frame, titulo, 640, 335, 42, BRANCO, 700, True)
    escrever(frame, texto, 640, 385, 24, CINZA, 500, True)


def _confetes(frame, tempo):
    """90 papéis com posição fixa (semente) que caem com o tempo."""
    rng = np.random.default_rng(7)
    for x, y, v, c in zip(rng.integers(0, cfg.LARGURA, 90), rng.integers(0, cfg.ALTURA, 90),
                          rng.integers(250, 500, 90), rng.integers(0, len(cfg.CORES_BOLA), 90)):
        py = int((y + v * tempo) % cfg.ALTURA)
        cv2.rectangle(frame, (int(x), py), (int(x) + 9, py + 15), cfg.CORES_BOLA[c], -1)
