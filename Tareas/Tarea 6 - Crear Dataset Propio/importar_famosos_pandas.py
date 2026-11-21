from __future__ import annotations

import argparse
import re
import unicodedata
from io import BytesIO
from pathlib import Path

import pandas as pd
from huggingface_hub import HfApi
from PIL import Image


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET_DIR = BASE_DIR / "dataset"
DEFAULT_REPO_ID = "pittisl/famous-figures-25"
IMAGE_SIZE = (128, 128)


def limpiar_nombre(texto: object) -> str:
    """Convierte una etiqueta en un nombre de carpeta seguro."""
    limpio = unicodedata.normalize("NFKD", str(texto))
    limpio = limpio.encode("ascii", "ignore").decode("ascii")
    limpio = re.sub(r"[^a-zA-Z0-9]+", "_", limpio.strip().lower())
    return limpio.strip("_")


def siguiente_numero(carpeta: Path) -> int:
    maximo = 0
    if carpeta.is_dir():
        for archivo in carpeta.iterdir():
            coincidencia = re.search(r"_(\d+)\.(jpg|jpeg|png)$", archivo.name, re.IGNORECASE)
            if coincidencia:
                maximo = max(maximo, int(coincidencia.group(1)))
    return maximo + 1


def extraer_imagen_pil(valor_imagen: object) -> Image.Image:
    if isinstance(valor_imagen, Image.Image):
        return valor_imagen.convert("RGB")
    if isinstance(valor_imagen, dict):
        if valor_imagen.get("bytes"):
            return Image.open(BytesIO(valor_imagen["bytes"])).convert("RGB")
        if valor_imagen.get("path"):
            return Image.open(valor_imagen["path"]).convert("RGB")
    if isinstance(valor_imagen, (bytes, bytearray)):
        return Image.open(BytesIO(valor_imagen)).convert("RGB")
    raise ValueError("Formato de imagen no reconocido en la columna 'image'.")


def detectar_columna_etiqueta(df: pd.DataFrame) -> str:
    for columna in ("name", "label", "person", "identity"):
        if columna in df.columns:
            return columna
    if len(df.columns) < 2:
        raise ValueError("El archivo no contiene una columna de etiquetas reconocible.")
    return str(df.columns[1])


def obtener_parquets_train(repo_id: str) -> list[str]:
    api = HfApi()
    archivos = api.list_repo_files(repo_id=repo_id, repo_type="dataset")
    parquets = [ruta for ruta in archivos if ruta.endswith(".parquet")]
    de_entrenamiento = [ruta for ruta in parquets if "train" in ruta.lower()]
    seleccionados = de_entrenamiento or parquets
    return [f"hf://datasets/{repo_id}/{ruta}" for ruta in seleccionados]


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Descarga imágenes de un dataset de Hugging Face y las prepara en 128x128."
    )
    parser.add_argument("--repo-id", default=DEFAULT_REPO_ID, help="Dataset de Hugging Face, por ejemplo usuario/dataset")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR, help="Carpeta de salida del dataset")
    parser.add_argument("--max-famosos", type=int, default=5, help="Número máximo de clases")
    parser.add_argument("--max-por-famoso", type=int, default=25, help="Imágenes máximas por clase")
    return parser.parse_args()


def main() -> None:
    args = argumentos()
    if args.max_famosos < 1 or args.max_por_famoso < 1:
        raise SystemExit("--max-famosos y --max-por-famoso deben ser mayores que cero.")

    args.dataset_dir.mkdir(parents=True, exist_ok=True)
    parquets = obtener_parquets_train(args.repo_id)
    if not parquets:
        raise RuntimeError(f"No se encontraron archivos parquet en el dataset '{args.repo_id}'.")

    famosos_seleccionados: list[str] = []
    conteo_por_famoso: dict[str, int] = {}
    guardados_total = 0

    for url_parquet in parquets:
        try:
            df = pd.read_parquet(url_parquet)
        except ImportError as exc:
            raise RuntimeError(
                "Falta un motor Parquet. Instala las dependencias con: pip install pyarrow fsspec"
            ) from exc

        columna_etiqueta = detectar_columna_etiqueta(df)
        for etiqueta in df[columna_etiqueta]:
            nombre = limpiar_nombre(etiqueta)
            if nombre and nombre not in famosos_seleccionados and len(famosos_seleccionados) < args.max_famosos:
                famosos_seleccionados.append(nombre)

        for _, fila in df.iterrows():
            famoso = limpiar_nombre(fila[columna_etiqueta])
            if famoso not in famosos_seleccionados:
                continue

            actual = conteo_por_famoso.get(famoso, 0)
            if actual >= args.max_por_famoso:
                continue

            carpeta_salida = args.dataset_dir / famoso
            carpeta_salida.mkdir(parents=True, exist_ok=True)
            numero = siguiente_numero(carpeta_salida)
            imagen = extraer_imagen_pil(fila["image"]).resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
            imagen.save(carpeta_salida / f"{famoso}_{numero:04d}.jpg", format="JPEG", quality=95)
            conteo_por_famoso[famoso] = actual + 1
            guardados_total += 1

        if len(famosos_seleccionados) == args.max_famosos and all(
            conteo_por_famoso.get(famoso, 0) >= args.max_por_famoso for famoso in famosos_seleccionados
        ):
            break

    print(f"Clases seleccionadas ({len(famosos_seleccionados)}): {famosos_seleccionados}")
    print("Imágenes guardadas por clase:", conteo_por_famoso)
    print(f"Listo. Se guardaron {guardados_total} imágenes en: {args.dataset_dir}")


if __name__ == "__main__":
    main()
