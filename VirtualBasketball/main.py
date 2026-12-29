"""Virtual Basketball: ponto de entrada.

Em cada frame: capturar -> detetar -> transformar em eventos -> atualizar o
jogo -> desenhar.
"""
import argparse
import time

import cv2

import config as cfg
import jogo as j
from gestos import Estabilizador, MaoParada, classificar_mao, classificar_pose
from interface import desenhar
from sprites import Sprites


class Aplicacao:
    def __init__(self, mao, pose, face, objetos, converter):
        self.det_mao, self.det_pose, self.det_face, self.det_objetos = mao, pose, face, objetos
        self.converter = converter
        self.jogo = j.Jogo()
        self.sprites = Sprites()
        self.est_mao = Estabilizador(cfg.N_GESTO_MAO)
        self.est_pose = Estabilizador(cfg.N_POSE)
        self.est_objeto = Estabilizador(cfg.N_OBJETO)
        self.mao_parada = MaoParada()
        self.n_frame = 0
        self.ultima_face = None
        self.fotografar = False
        self.visao = {"mao": None, "face": None, "objetos": [], "gesto": None,
                      "pose": None, "progresso_pausa": 0.0, "fps": 0.0}

        jg = self.jogo
        # Cada evento tem a sua reação: estas tabelas são o mapa completo.
        # "punho" e "aberta" (agarrar e lançar) estão em _ver_mao.
        self.reacoes_mao = {"polegar": jg.nova_ronda, "v": jg.mudar_nivel,
                            "indicador": jg.alternar_mira, "tres": jg.mudar_cor}
        self.reacoes_pose = {"bracos_levantados": jg.celebrar, "bracos_t": jg.reiniciar_partida,
                             "braco_esquerdo": lambda: jg.mover_cesto(-1),
                             "braco_direito": lambda: jg.mover_cesto(1),
                             "bracos_cruzados": jg.alternar_estatisticas}
        self.reacoes_objeto = {"bottle": jg.ativar_dobro, "cup": jg.ativar_lunar,
                               "banana": jg.ativar_gigante, "book": jg.alternar_ajuda,
                               "cell phone": self.pedir_foto}

    def pedir_foto(self):
        self.fotografar = True       # guardada depois de o frame estar desenhado

    # ---------------------------------------------------------- deteções
    def _ver_mao(self, imagem, ms, agora):
        jg, v = self.jogo, self.visao
        v["mao"] = self.det_mao.detetar(imagem, ms)
        gesto = classificar_mao(v["mao"]) if v["mao"] else None
        novo = self.est_mao.atualizar(gesto)
        v["gesto"] = self.est_mao.estavel
        pulso = v["mao"][0] if v["mao"] else None

        # Pausa: só com a bola parada e sem uma pose do corpo ao mesmo tempo
        pode_pausar = jg.estado == j.ESPERA and jg.jogador_presente and not v["pose"]
        v["progresso_pausa"], completo = self.mao_parada.atualizar(
            v["gesto"] if pode_pausar else None, pulso, agora)
        if completo:
            jg.alternar_pausa()

        if not jg.jogador_presente:
            return pulso
        if novo == "polegar" and jg.estado in (j.ESPERA, j.FIM):
            jg.nova_ronda()
        elif not jg.pausado:
            if v["gesto"] == "punho" and pulso:
                jg.agarrar(pulso)    # também agarra se o punho já vinha fechado
            elif novo == "aberta":
                jg.largar()
            elif novo in self.reacoes_mao and novo != "polegar" and jg.estado == j.ESPERA:
                self.reacoes_mao[novo]()
        return pulso

    def _ver_face(self, imagem, ms, agora):
        self.visao["face"] = self.det_face.detetar(imagem, ms)
        if self.visao["face"]:
            self.ultima_face = agora
            self.jogo.jogador_presente = True
        elif self.ultima_face is None or agora - self.ultima_face > cfg.SEGUNDOS_SEM_FACE:
            self.jogo.jogador_presente = False

    def _ver_pose(self, imagem, ms):
        r = self.det_pose.detetar(imagem, ms)
        novo = self.est_pose.atualizar(classificar_pose(*r) if r else None)
        self.visao["pose"] = self.est_pose.estavel
        if novo and not self.jogo.parado:
            self.reacoes_pose[novo]()

    def _ver_objetos(self, frame):
        self.visao["objetos"] = self.det_objetos.detetar(frame)
        nomes = [nome for nome, _ in self.visao["objetos"]]
        novo = self.est_objeto.atualizar(nomes[0] if nomes else None)
        # A ajuda (livro) funciona sempre; os outros só com o jogo a decorrer
        if novo and (novo == "book" or not self.jogo.parado):
            self.reacoes_objeto[novo]()

    # ------------------------------------------------------------- frame
    def processar(self, frame, agora, dt):
        """Recebe o frame já espelhado e devolve-o com o jogo desenhado."""
        self.n_frame += 1
        n, ms = self.n_frame, int(agora * 1000)
        imagem = self.converter(frame)
        pulso = self._ver_mao(imagem, ms, agora)

        # Com a bola na mão ou no ar só corre o detetor da mão: é aí que a
        # fluidez conta, e os outros eventos não fazem falta.
        if self.jogo.estado in (j.ESPERA, j.FIM):
            if n % cfg.FACE_A_CADA == 0:
                self._ver_face(imagem, ms, agora)
            if n % cfg.POSE_A_CADA == 0:
                self._ver_pose(imagem, ms)
            if n % cfg.YOLO_A_CADA == 1:
                self._ver_objetos(frame)
        else:
            self.ultima_face = agora     # não conta como ausência
            self.est_pose.reiniciar()
            self.visao.update(face=None, pose=None, objetos=[])

        self.jogo.atualizar(min(dt, 0.05), pulso)
        if dt > 0:
            self.visao["fps"] = 0.9 * self.visao["fps"] + 0.1 / dt
        desenhar(frame, self.jogo, self.sprites, self.visao)
        if self.fotografar:
            self.fotografar = False
            self._guardar_foto(frame)
        return frame

    def _guardar_foto(self, frame):
        cfg.CAPTURAS.mkdir(exist_ok=True)
        caminho = cfg.CAPTURAS / time.strftime("jogada_%Y%m%d_%H%M%S.png")
        # imencode + write_bytes funciona com acentos no caminho (Windows)
        caminho.write_bytes(cv2.imencode(".png", frame)[1].tobytes())
        self.jogo.avisar("Telemóvel: fotografia guardada")


def preparar_frame(frame):
    """Recorta ao centro para 16:9, redimensiona e espelha."""
    h, w = frame.shape[:2]
    alvo = cfg.LARGURA / cfg.ALTURA
    if w / h > alvo:
        novo = int(h * alvo)
        frame = frame[:, (w - novo) // 2:(w + novo) // 2]
    else:
        novo = int(w / alvo)
        frame = frame[(h - novo) // 2:(h + novo) // 2]
    return cv2.flip(cv2.resize(frame, (cfg.LARGURA, cfg.ALTURA)), 1)


def main():
    args = argparse.ArgumentParser(description="Virtual Basketball")
    args.add_argument("--camara", type=int, default=0, help="índice da câmara")
    args = args.parse_args()

    camara = cv2.VideoCapture(args.camara)
    camara.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.LARGURA)
    camara.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.ALTURA)
    if not camara.isOpened():
        raise SystemExit(f"Não consegui abrir a câmara {args.camara}. Tente --camara 1.")

    print("A carregar modelos e sprites...")
    import detetores as d        # só aqui: é a importação mais demorada
    try:
        app = Aplicacao(d.DetetorMao(), d.DetetorPose(), d.DetetorFace(),
                        d.DetetorObjetos(), d.para_mediapipe)
    except FileNotFoundError as erro:
        raise SystemExit(erro)

    anterior = time.perf_counter()
    falhas = 0
    while True:
        ok, frame = camara.read()
        if not ok:                   # tolera falhas pontuais da câmara
            falhas += 1
            if falhas > 30:
                print("A câmara deixou de responder.")
                break
            continue
        falhas = 0
        agora = time.perf_counter()
        # +1 ms no mínimo: o MediaPipe exige tempos sempre a crescer
        agora = max(agora, anterior + 0.001)
        saida = app.processar(preparar_frame(frame), agora, agora - anterior)
        anterior = agora
        cv2.imshow("Virtual Basketball", saida)
        tecla = cv2.waitKey(1) & 0xFF
        if tecla in (ord("q"), 27):
            break
        if tecla == ord("h"):
            app.jogo.alternar_ajuda()
    camara.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
