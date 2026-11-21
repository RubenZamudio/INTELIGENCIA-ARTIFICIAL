from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET_DIR = BASE_DIR / "dataset"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verifica imágenes organizadas por clase.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR, help="Carpeta raíz del dataset")
    parser.add_argument("--ancho", type=int, default=128, help="Ancho esperado")
    parser.add_argument("--alto", type=int, default=128, help="Alto esperado")
    return parser.parse_args()


def main() -> None:
    args = argumentos()
    if not args.dataset_dir.is_dir():
        print(f"No existe la carpeta: {args.dataset_dir}")
        return

    tamano_esperado = (args.ancho, args.alto)
    subcarpetas = sorted(carpeta for carpeta in args.dataset_dir.iterdir() if carpeta.is_dir())
    if not subcarpetas:
        print("No hay subcarpetas dentro de dataset/.")
        return

    total_ok = 0
    total_ignoradas = 0
    problemas: list[str] = []

    print(f"{'Clase / Carpeta':<28} {'Fotos OK':>10} {'Problemas':>11}")
    print("-" * 52)

    for carpeta in subcarpetas:
        ok_clase = 0
        prob_clase = 0
        for archivo in sorted(carpeta.iterdir()):
            if archivo.name.startswith(".") or archivo.suffix.lower() not in IMAGE_EXTENSIONS:
                total_ignoradas += 1
                continue
            try:
                with Image.open(archivo) as imagen:
                    imagen.verify()
                with Image.open(archivo) as imagen:
                    if imagen.size != tamano_esperado:
                        prob_clase += 1
                        problemas.append(f"{carpeta.name}/{archivo.name}: tamaño {imagen.size} != {tamano_esperado}")
                    else:
                        ok_clase += 1
                        total_ok += 1
            except Exception as exc:
                prob_clase += 1
                problemas.append(f"{carpeta.name}/{archivo.name}: error al abrir ({exc})")
        print(f"{carpeta.name:<28} {ok_clase:>10} {prob_clase:>11}")

    print("-" * 52)
    print(f"Total de carpetas/clases: {len(subcarpetas)}")
    print(f"Total de imágenes válidas {args.ancho}x{args.alto}: {total_ok}")
    if total_ignoradas:
        print(f"Archivos ignorados: {total_ignoradas}")

    if problemas:
        print("\nDetalle de problemas encontrados:")
        for problema in problemas:
            print("  -", problema)
    else:
        print("\nTodo correcto: las imágenes revisadas están íntegras y tienen el tamaño esperado.")


if __name__ == "__main__":
    main()
