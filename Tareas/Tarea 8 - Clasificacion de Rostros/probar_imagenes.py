from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "modelo_rostros.keras"
CLASSES_PATH = BASE_DIR / "clases.json"
IMAGE_SIZE = (128, 128)


def main() -> None:
    parser = argparse.ArgumentParser(description="Clasifica un rostro en una imagen.")
    parser.add_argument("imagen", type=Path, help="Ruta de la imagen a clasificar")
    args = parser.parse_args()

    imagen_bgr = cv2.imread(str(args.imagen))
    if imagen_bgr is None:
        raise SystemExit(f"No se pudo leer la imagen: {args.imagen}")
    if not MODEL_PATH.is_file() or not CLASSES_PATH.is_file():
        raise SystemExit("Primero ejecuta entrenar_cnn.py para crear el modelo.")

    modelo = tf.keras.models.load_model(MODEL_PATH)
    clases = json.loads(CLASSES_PATH.read_text(encoding="utf-8"))
    rgb = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2RGB)
    redimensionada = cv2.resize(rgb, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
    entrada = np.expand_dims(redimensionada.astype("float32"), axis=0)
    probabilidades = modelo.predict(entrada, verbose=0)[0]
    orden = np.argsort(probabilidades)[::-1]

    print(f"Predicción principal: {clases[int(orden[0])]} ({probabilidades[int(orden[0])] * 100:.1f}%)")
    for indice in orden:
        indice = int(indice)
        print(f"  - {clases[indice]}: {probabilidades[indice] * 100:.1f}%")


if __name__ == "__main__":
    main()
