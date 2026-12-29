"""Descarrega os pesos dos modelos para a pasta modelos/ (só é preciso uma vez)."""
from urllib.request import urlretrieve

from config import MODELOS

MP = "https://storage.googleapis.com/mediapipe-models"
FICHEIROS = {
    "hand_landmarker.task": f"{MP}/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
    "pose_landmarker_lite.task": f"{MP}/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
    "blaze_face_short_range.tflite": f"{MP}/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite",
    "yolo11n.pt": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt",
}

if __name__ == "__main__":
    MODELOS.mkdir(exist_ok=True)
    for nome, url in FICHEIROS.items():
        destino = MODELOS / nome
        if destino.exists():
            print(f"{nome}: já existe")
            continue
        print(f"{nome}: a descarregar...")
        temporario = destino.with_suffix(".tmp")   # evita ficheiros a meio
        urlretrieve(url, temporario)
        temporario.replace(destino)
    print("Modelos prontos.")
