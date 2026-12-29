"""Os quatro modelos usados: mão, corpo e face (MediaPipe) e objetos (YOLO).

Cada classe recebe um frame BGR e devolve só o que a aplicação precisa.
"""
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
from ultralytics import YOLO

import config as cfg

VIDEO = vision.RunningMode.VIDEO     # aproveita o seguimento entre frames


def _base(nome):
    caminho = cfg.MODELOS / nome
    if not caminho.exists():
        raise FileNotFoundError(f"Falta {caminho}. Corra: python descarregar_modelos.py")
    # Os bytes evitam um erro do MediaPipe com acentos no caminho (Windows)
    return BaseOptions(model_asset_buffer=caminho.read_bytes())


def para_mediapipe(frame):
    """O OpenCV usa BGR e o MediaPipe espera RGB."""
    return mp.Image(image_format=mp.ImageFormat.SRGB,
                    data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def _pixels(pontos):
    return [(p.x * cfg.LARGURA, p.y * cfg.ALTURA) for p in pontos]


class DetetorMao:
    def __init__(self):
        self.modelo = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=_base("hand_landmarker.task"), running_mode=VIDEO, num_hands=1,
            min_hand_detection_confidence=0.5, min_tracking_confidence=0.4))

    def detetar(self, imagem, ms):
        """21 pontos em pixels, ou None."""
        r = self.modelo.detect_for_video(imagem, ms)
        return _pixels(r.hand_landmarks[0]) if r.hand_landmarks else None


class DetetorPose:
    def __init__(self):
        self.modelo = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
            base_options=_base("pose_landmarker_lite.task"), running_mode=VIDEO))

    def detetar(self, imagem, ms):
        """(33 pontos em pixels, visibilidades), ou None."""
        r = self.modelo.detect_for_video(imagem, ms)
        if not r.pose_landmarks:
            return None
        pontos = r.pose_landmarks[0]
        return _pixels(pontos), [p.visibility for p in pontos]


class DetetorFace:
    def __init__(self):
        self.modelo = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
            base_options=_base("blaze_face_short_range.tflite"), running_mode=VIDEO))

    def detetar(self, imagem, ms):
        """Caixa (x, y, largura, altura) da maior face, ou None."""
        r = self.modelo.detect_for_video(imagem, ms)
        if not r.detections:
            return None
        c = max((d.bounding_box for d in r.detections), key=lambda b: b.width * b.height)
        return c.origin_x, c.origin_y, c.width, c.height


class DetetorObjetos:
    def __init__(self):
        caminho = cfg.MODELOS / "yolo11n.pt"
        if not caminho.exists():
            raise FileNotFoundError(f"Falta {caminho}. Corra: python descarregar_modelos.py")
        self.modelo = YOLO(str(caminho))
        # Só interessam as classes com uma reação no jogo
        self.classes = [i for i, nome in self.modelo.names.items() if nome in cfg.OBJETOS]

    def detetar(self, frame):
        """Lista de (nome COCO, caixa x1 y1 x2 y2), da mais para a menos confiante."""
        r = self.modelo.predict(frame, imgsz=416, conf=cfg.CONFIANCA_OBJETO,
                                classes=self.classes, verbose=False)[0]
        caixas = sorted(r.boxes, key=lambda b: -float(b.conf))
        return [(self.modelo.names[int(b.cls)], tuple(int(v) for v in b.xyxy[0]))
                for b in caixas]
