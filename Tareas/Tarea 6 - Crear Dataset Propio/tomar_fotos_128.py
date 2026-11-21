from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import cv2


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET_DIR = BASE_DIR / "dataset"
DEFAULT_CLASS_NAME = "IA"
DEFAULT_PREFIX = "zamudio_bernal"
IMAGE_SIZE = (128, 128)


def siguiente_numero(carpeta: Path) -> int:
    maximo = 0
    if carpeta.is_dir():
        for archivo in carpeta.iterdir():
            coincidencia = re.search(r"_(\d+)\.(jpg|jpeg|png)$", archivo.name, re.IGNORECASE)
            if coincidencia:
                maximo = max(maximo, int(coincidencia.group(1)))
    return maximo + 1


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Captura imágenes de la cámara en formato 128x128.")
    parser.add_argument("--clase", default=DEFAULT_CLASS_NAME, help="Nombre de la carpeta/clase")
    parser.add_argument("--prefijo", default=DEFAULT_PREFIX, help="Prefijo de los archivos")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR, help="Carpeta raíz del dataset")
    parser.add_argument("--camara", type=int, default=0, help="Índice de la cámara; normalmente 0 en la laptop")
    parser.add_argument("--max-fotos", type=int, default=0, help="Máximo de fotos; 0 significa sin límite")
    return parser.parse_args()


def main() -> None:
    args = argumentos()
    clase = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.clase.strip()) or DEFAULT_CLASS_NAME
    prefijo = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.prefijo or clase) or clase
    carpeta_salida = args.dataset_dir / clase
    carpeta_salida.mkdir(parents=True, exist_ok=True)

    if sys.platform == "darwin" and hasattr(cv2, "CAP_AVFOUNDATION"):
        cap = cv2.VideoCapture(args.camara, cv2.CAP_AVFOUNDATION)
    else:
        cap = cv2.VideoCapture(args.camara)
    if not cap.isOpened():
        raise SystemExit(
            "No se pudo abrir la cámara. Revisa Permisos del sistema > Privacidad y seguridad > Cámara."
        )

    numero = siguiente_numero(carpeta_salida)
    guardadas = 0
    print("Controles: [ESPACIO] guardar foto | [Q] o [ESC] salir")
    print(f"Salida: {carpeta_salida}")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("No se pudo leer un cuadro de la cámara.")
                break

            espejo = cv2.flip(frame, 1)
            alto, ancho = espejo.shape[:2]
            lado = min(ancho, alto)
            x1 = (ancho - lado) // 2
            y1 = (alto - lado) // 2

            vista = espejo.copy()
            cv2.rectangle(vista, (x1, y1), (x1 + lado, y1 + lado), (0, 255, 0), 2)
            cv2.putText(
                vista,
                f"Guardadas: {guardadas} | ESPACIO = foto | Q = salir",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )
            cv2.imshow("Capturar fotos 128x128", vista)

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord(" "):
                recorte = espejo[y1 : y1 + lado, x1 : x1 + lado]
                imagen = cv2.resize(recorte, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
                nombre = f"{prefijo}_{numero:04d}.jpg"
                ruta = carpeta_salida / nombre
                if cv2.imwrite(str(ruta), imagen, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                    numero += 1
                    guardadas += 1
                    print(f"  -> Guardada {ruta}")
                else:
                    print(f"No se pudo guardar {ruta}")

                if args.max_fotos and guardadas >= args.max_fotos:
                    break
            elif tecla in (ord("q"), 27):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print(f"Listo: {guardadas} fotos nuevas en '{carpeta_salida}'.")


if __name__ == "__main__":
    main()
