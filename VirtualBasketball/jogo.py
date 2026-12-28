"""Lógica do jogo: máquina de estados, física da bola e pontuação.

ESPERA -> AGARRADA -> EM_VOO -> RESULTADO -> ESPERA (ou FIM, no fim da ronda)
Não desenha nada nem conhece a câmara.
"""
import math
from collections import deque

import config as cfg
from gestos import dist

ESPERA, AGARRADA, EM_VOO, RESULTADO, FIM = "ESPERA", "AGARRADA", "EM_VOO", "RESULTADO", "FIM"
LARGURA_ARO = 331            # largura do aro no render original de 1920x1080


class Jogo:
    def __init__(self):
        self.recorde = 0
        self.jogador_presente = False   # só passa a True quando há uma face
        self.pausado = False
        self.mostrar_mira = True
        self.mostrar_ajuda = False
        self.mostrar_estatisticas = False
        self.cor = 0
        self.tempo = 0.0
        self.mensagem, self.mensagem_ate = "", 0.0
        self.celebrar_ate = 0.0
        self.reiniciar_partida()
        self.mensagem = ""

    # ------------------------------------------------ rondas e partida
    def reiniciar_partida(self):
        """Braços em T: volta tudo ao início, incluindo nível e recorde."""
        self.nivel = 0
        self.recorde = 0
        self.desvio = 0
        self.nova_ronda()
        self.avisar("Partida reiniciada")

    def nova_ronda(self):
        """Polegar para cima."""
        self.pontos = self.lancamentos = self.cestos = 0
        self.sequencia = self.melhor_sequencia = 0
        self.dobro = False
        self.lunar_ate = self.gigante_ate = 0.0
        self.pausado = False
        self.anim_inicio = None
        self.repor_bola()
        self.avisar("Nova ronda!")

    def repor_bola(self):
        self.estado = ESPERA
        self.bola = cfg.POS_INICIAL
        self.vel = (0.0, 0.0)
        self.historico = deque(maxlen=8)    # (tempo, posição) do pulso
        self.sem_mao = 0
        self.marcou = False

    def avisar(self, texto, segundos=2.0):
        self.mensagem, self.mensagem_ate = texto, self.tempo + segundos

    @property
    def parado(self):
        return self.pausado or not self.jogador_presente

    # ---------------------------------------------------------- cesto
    @property
    def gigante(self):
        return self.tempo < self.gigante_ate

    @property
    def escala(self):
        base = cfg.NIVEIS[self.nivel]["escala"]
        return base * cfg.AUMENTO_GIGANTE if self.gigante else base

    @property
    def aro(self):
        """Centro do aro; no nível 3 oscila na horizontal."""
        nivel = cfg.NIVEIS[self.nivel]
        x, y = nivel["aro"]
        return x + self.desvio + nivel["amplitude"] * math.sin(1.2 * self.tempo), y

    # ------------------------------------------- reações aos eventos
    def agarrar(self, pulso):
        if self.estado == ESPERA and dist(pulso, self.bola) < cfg.DIST_AGARRAR:
            self.estado = AGARRADA
            self.historico.clear()

    def largar(self):
        """A mão abriu: a bola sai com a velocidade da mão."""
        if self.estado != AGARRADA:
            return
        vx, vy = self.velocidade_mao()
        if math.hypot(vx, vy) < cfg.VELOCIDADE_MIN:
            self.repor_bola()               # largada sem lançar: não conta
            return
        self.vel = (vx, vy)
        self.gravidade = cfg.GRAVIDADE_LUNAR if self.tempo < self.lunar_ate else cfg.GRAVIDADE
        self.lancamentos += 1
        self.estado = EM_VOO

    def velocidade_mao(self):
        """Velocidade média do pulso em janelas de 4 amostras; fica a maior.

        A mão já vai a travar quando o gesto "aberta" é confirmado, por isso
        usar só as últimas amostras daria lançamentos fracos demais.
        """
        h = list(self.historico)
        melhor = (0.0, 0.0)
        for (t0, p0), (t1, p1) in zip(h, h[3:]):
            if t1 > t0:
                v = ((p1[0] - p0[0]) / (t1 - t0), (p1[1] - p0[1]) / (t1 - t0))
                if math.hypot(*v) > math.hypot(*melhor):
                    melhor = v
        vx, vy = (c * cfg.FATOR_LANCAMENTO for c in melhor)
        modulo = math.hypot(vx, vy)
        corte = min(1.0, cfg.VELOCIDADE_MAX / modulo) if modulo else 1.0
        return vx * corte, vy * corte

    def alternar_pausa(self):
        self.pausado = not self.pausado

    def mudar_nivel(self):
        self.nivel = (self.nivel + 1) % len(cfg.NIVEIS)
        self.desvio = 0
        self.avisar(f"Nível {self.nivel + 1}")

    def alternar_mira(self):
        self.mostrar_mira = not self.mostrar_mira
        self.avisar("Mira ligada" if self.mostrar_mira else "Mira desligada")

    def mudar_cor(self):
        self.cor = (self.cor + 1) % len(cfg.CORES_BOLA)
        self.avisar("Nova cor da bola")

    def celebrar(self):
        self.celebrar_ate = self.tempo + 2.5
        self.avisar("Boa!")

    def mover_cesto(self, sentido):
        self.desvio = max(-160, min(160, self.desvio + sentido * cfg.PASSO_CESTO))
        self.avisar("Cesto para a " + ("direita" if sentido > 0 else "esquerda"))

    def alternar_estatisticas(self):
        self.mostrar_estatisticas = not self.mostrar_estatisticas

    def alternar_ajuda(self):
        self.mostrar_ajuda = not self.mostrar_ajuda

    def ativar_dobro(self):
        self.dobro = True
        self.avisar("Garrafa: o próximo cesto vale a dobrar")

    def ativar_lunar(self):
        self.lunar_ate = self.tempo + cfg.SEGUNDOS_EFEITO
        self.avisar("Copo: gravidade lunar")

    def ativar_gigante(self):
        self.gigante_ate = self.tempo + cfg.SEGUNDOS_EFEITO
        self.avisar("Banana: cesto gigante")

    # ------------------------------------------------- ciclo principal
    def atualizar(self, dt, pulso):
        """Avança o jogo dt segundos. pulso é (x, y) ou None sem mão."""
        if self.parado:
            return
        self.tempo += dt
        if self.estado == AGARRADA:
            self._seguir_mao(pulso)
        elif self.estado == EM_VOO:
            self._voar(dt)
        elif self.estado == RESULTADO and self.tempo > self.resultado_ate:
            self._fechar_lancamento()

    def _seguir_mao(self, pulso):
        if pulso is None:
            self.sem_mao += 1
            if self.sem_mao >= cfg.FRAMES_MAO_PERDIDA:
                self.repor_bola()
                self.avisar("Mão perdida")
            return
        self.sem_mao = 0
        self.historico.append((self.tempo, pulso))
        # Média móvel das últimas 3 posições, para a bola não tremer
        ultimos = [p for _, p in list(self.historico)[-3:]]
        self.bola = (sum(p[0] for p in ultimos) / len(ultimos),
                     sum(p[1] for p in ultimos) / len(ultimos))

    def _voar(self, dt):
        x0, y0 = self.bola
        vx, vy = self.vel
        x = x0 + vx * dt
        y = y0 + vy * dt + 0.5 * self.gravidade * dt * dt
        self.bola = (x, y)
        self.vel = (vx, vy + self.gravidade * dt)

        if not self.marcou and self._atravessou_aro((x0, y0), (x, y)):
            self._registar_cesto()
        saiu = y > cfg.ALTURA + 60 or x < -200 or x > cfg.LARGURA + 200
        if saiu:
            if not self.marcou:
                self.sequencia = 0
                self.avisar("Falhou!")
            self.estado = RESULTADO
            self.resultado_ate = self.tempo + cfg.SEGUNDOS_RESULTADO

    def _atravessou_aro(self, antes, depois):
        """A bola passou a linha do aro de cima para baixo, dentro da largura."""
        ax, ay = self.aro
        if not antes[1] < ay <= depois[1]:
            return False
        # Ponto exato onde cruzou a linha (entre dois frames)
        t = (ay - antes[1]) / (depois[1] - antes[1])
        x = antes[0] + t * (depois[0] - antes[0])
        meia_largura = LARGURA_ARO * self.escala / 2
        return abs(x - ax) < meia_largura - 0.3 * cfg.RAIO_BOLA

    def _registar_cesto(self):
        ganhos = cfg.NIVEIS[self.nivel]["pontos"] * (2 if self.dobro else 1)
        self.dobro = False
        self.marcou = True
        self.pontos += ganhos
        self.cestos += 1
        self.sequencia += 1
        self.melhor_sequencia = max(self.melhor_sequencia, self.sequencia)
        self.recorde = max(self.recorde, self.pontos)
        self.anim_inicio = self.tempo
        # A rede trava a bola e deixa-a cair quase a direito
        self.bola = (self.aro[0], self.bola[1])
        self.vel = (0.0, 0.35 * self.vel[1])
        self.avisar(f"CESTO! +{ganhos}")

    def _fechar_lancamento(self):
        self.repor_bola()
        if self.lancamentos >= cfg.LANCAMENTOS_POR_RONDA:
            self.estado = FIM

    def trajetoria_prevista(self, n=14, passo=0.07):
        """Pontos da parábola que a bola faria se fosse largada agora."""
        vx, vy = self.velocidade_mao()
        if math.hypot(vx, vy) < cfg.VELOCIDADE_MIN:
            return []
        g = cfg.GRAVIDADE_LUNAR if self.tempo < self.lunar_ate else cfg.GRAVIDADE
        x, y = self.bola
        return [(x + vx * t, y + vy * t + 0.5 * g * t * t)
                for t in (passo * i for i in range(1, n + 1))]
