"""Constantes da aplicação. Tudo o que se costuma afinar está aqui."""
from pathlib import Path

PASTA = Path(__file__).parent
MODELOS = PASTA / "modelos"
ASSETS = PASTA / "assets"
CAPTURAS = PASTA / "capturas"

LARGURA, ALTURA = 1280, 720

# --- Estabilização: quantas deteções seguidas são precisas para aceitar ---
N_GESTO_MAO = 3
N_POSE = 6
N_OBJETO = 2

# --- Frequência dos modelos pesados (só correm quando a bola está parada) ---
POSE_A_CADA = 2
FACE_A_CADA = 5
YOLO_A_CADA = 10

# --- Mão ---
FRAMES_MAO_PERDIDA = 10      # frames sem mão até a bola cair
SEGUNDOS_PAUSA = 2.0         # mão aberta parada
TOLERANCIA_PARADA = 30       # pixels que a mão "parada" pode mexer
SEGUNDOS_SEM_FACE = 1.5      # tempo sem face até o jogo pausar

# --- Bola e física (pixels e segundos) ---
RAIO_BOLA = 38
POS_INICIAL = (260, 540)
DIST_AGARRAR = 110
GRAVIDADE = 1400.0
GRAVIDADE_LUNAR = 800.0
FATOR_LANCAMENTO = 1.3       # velocidade da bola = velocidade da mão * fator
VELOCIDADE_MIN = 250.0       # abaixo disto a bola é largada, não lançada
VELOCIDADE_MAX = 2400.0

# --- Regras do jogo ---
LANCAMENTOS_POR_RONDA = 10
SEGUNDOS_RESULTADO = 1.5
SEGUNDOS_EFEITO = 15.0       # duração da gravidade lunar e do cesto gigante

# Cada nível: centro do aro (x, y), escala do cesto, amplitude do movimento, pontos
NIVEIS = [
    {"aro": (940, 330), "escala": 0.50, "amplitude": 0, "pontos": 1},
    {"aro": (1040, 270), "escala": 0.42, "amplitude": 0, "pontos": 2},
    {"aro": (980, 290), "escala": 0.42, "amplitude": 110, "pontos": 3},
]
AUMENTO_GIGANTE = 1.4
PASSO_CESTO = 80             # quanto o cesto anda com um braço esticado

# Cores da bola (B, G, R)
CORES_BOLA = [(40, 125, 255), (230, 140, 60), (90, 200, 90), (200, 90, 200)]

# --- Objetos: nome da classe no COCO -> nome mostrado ---
OBJETOS = {
    "bottle": "garrafa",
    "cup": "copo",
    "cell phone": "telemóvel",
    "book": "livro",
    "banana": "banana",
}
CONFIANCA_OBJETO = 0.45
