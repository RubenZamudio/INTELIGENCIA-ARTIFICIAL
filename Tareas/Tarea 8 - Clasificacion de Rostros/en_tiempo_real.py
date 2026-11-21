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


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reconoce rostros usando la cámara.")
    parser.add_argument("--camara", type=int, default=0, help="Índice de cámara; normalmente 0")
    parser.add_argument("--umbral", type=float, default=0.55, help="Confianza mínima para aceptar una predicción")
    return parser.parse_args()


def cargar_detector():
    ruta_xml = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(str(ruta_xml))
    if detector.empty():
        raise RuntimeError(f"No se pudo cargar el detector facial: {ruta_xml}")
    return detector


def abrir_camara(indice: int):
    if __import__("sys").platform == "darwin" and hasattr(cv2, "CAP_AVFOUNDATION"):
        camara = cv2.VideoCapture(indice, cv2.CAP_AVFOUNDATION)
    else:
        camara = cv2.VideoCapture(indice)
    if not camara.isOpened():
        raise RuntimeError("No se pudo abrir la cámara. Revisa los permisos de macOS.")
    return camara


def predecir(modelo, clases: list[str], frame, x: int, y: int, w: int, h: int):
    alto, ancho = frame.shape[:2]
    roi = frame[max(0, y) : min(alto, y + h), max(0, x) : min(ancho, x + w)]
    if roi.size == 0:
        return "No reconocida", 0.0, "", 0.0

    rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
    imagen = cv2.resize(rgb, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
    entrada = np.expand_dims(imagen.astype("float32"), axis=0)
    probabilidades = modelo.predict(entrada, verbose=0)[0]
    orden = np.argsort(probabilidades)[::-1]
    primero, segundo = int(orden[0]), int(orden[1]) if len(orden) > 1 else int(orden[0])
    return clases[primero], float(probabilidades[primero]), clases[segundo], float(probabilidades[segundo])


def main() -> None:
    args = argumentos()
    if not 0.0 <= args.umbral <= 1.0:
        raise SystemExit("--umbral debe estar entre 0 y 1.")
    if not MODEL_PATH.is_file() or not CLASSES_PATH.is_file():
        raise FileNotFoundError("Primero ejecuta entrenar_cnn.py para crear el modelo y clases.json.")

    modelo = tf.keras.models.load_model(MODEL_PATH)
    clases = json.loads(CLASSES_PATH.read_text(encoding="utf-8"))
    if modelo.output_shape[-1] != len(clases):
        raise ValueError("El número de clases no coincide con el modelo.")

    detector = cargar_detector()
    camara = abrir_camara(args.camara)
    print("Cámara iniciada. Presiona Q o Esc para salir.")

    try:
        while True:
            ok, frame = camara.read()
            if not ok:
                print("No se pudo leer un cuadro de la cámara.")
                break
            frame = cv2.flip(frame, 1)
            gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            rostros = detector.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=6, minSize=(60, 60))

            cv2.putText(frame, f"Rostros: {len(rostros)}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 0), 2)
            for x, y, w, h in rostros:
                nombre, confianza, segunda, confianza2 = predecir(modelo, clases, frame, x, y, w, h)
                aceptado = confianza >= args.umbral
                etiqueta = f"{nombre if aceptado else 'No reconocida'}: {confianza * 100:.1f}%"
                detalle = f"2da: {segunda} ({confianza2 * 100:.1f}%)"
                color = (0, 255, 0) if aceptado else (0, 165, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, etiqueta, (x, max(25, y - 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
                cv2.putText(frame, detalle, (x, max(45, y - 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)

            cv2.imshow("Reconocimiento facial - Tarea 8", frame)
            tecla = cv2.waitKey(1) & 0xFF
            if tecla in (ord("q"), 27):
                break
    finally:
        camara.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
