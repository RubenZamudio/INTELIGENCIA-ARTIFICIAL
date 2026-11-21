from __future__ import annotations

import argparse
from pathlib import Path

import cv2


IMAGE_SIZE = (128, 128)


def recortar_centrado(imagen):
    alto, ancho = imagen.shape[:2]
    lado = min(ancho, alto)
    x1 = (ancho - lado) // 2
    y1 = (alto - lado) // 2
    cuadro = imagen[y1 : y1 + lado, x1 : x1 + lado]
    return cv2.resize(cuadro, IMAGE_SIZE, interpolation=cv2.INTER_AREA)


def main() -> None:
    parser = argparse.ArgumentParser(description="Recorta una imagen cuadrada y la guarda en 128x128.")
    parser.add_argument("entrada", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()

    imagen = cv2.imread(str(args.entrada))
    if imagen is None:
        raise SystemExit(f"No se pudo abrir: {args.entrada}")
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    resultado = recortar_centrado(imagen)
    if not cv2.imwrite(str(args.salida), resultado):
        raise SystemExit(f"No se pudo guardar: {args.salida}")
    print(f"Guardado en 128x128: {args.salida}")


if __name__ == "__main__":
    main()
