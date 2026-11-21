from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET_DIR = BASE_DIR.parent / "Tarea 6 - Crear Dataset Propio" / "dataset"
DEFAULT_MODEL_PATH = BASE_DIR / "modelo_rostros.keras"
DEFAULT_CLASSES_PATH = BASE_DIR / "clases.json"
DEFAULT_CURVES_PATH = BASE_DIR / "curvas_entrenamiento.png"
IMAGE_SIZE = (128, 128)
DEFAULT_BATCH_SIZE = 8
DEFAULT_EPOCHS = 30
SEED = 42


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entrena una CNN para reconocer rostros por clase.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR, help="Dataset organizado en subcarpetas")
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS, help="Épocas máximas de entrenamiento")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="Imágenes por lote")
    return parser.parse_args()


def cargar_datasets(dataset_dir: Path, batch_size: int):
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"No existe el dataset: {dataset_dir}")

    train_ds = tf.keras.utils.image_dataset_from_directory(
        str(dataset_dir),
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=True,
        seed=SEED,
        validation_split=0.2,
        subset="training",
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        str(dataset_dir),
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=True,
        seed=SEED,
        validation_split=0.2,
        subset="validation",
    )

    class_names = train_ds.class_names
    if len(class_names) < 2:
        raise ValueError("Se necesitan al menos dos carpetas/clases para entrenar el reconocedor.")

    counts = np.zeros(len(class_names), dtype=np.float32)
    for _, labels in train_ds.unbatch():
        counts[int(np.argmax(labels.numpy()))] += 1

    total = float(counts.sum())
    class_weight = {
        index: float(min(total / (len(class_names) * count), 4.0)) if count else 1.0
        for index, count in enumerate(counts)
    }

    autotune = tf.data.AUTOTUNE
    return (
        train_ds.prefetch(autotune),
        val_ds.prefetch(autotune),
        class_names,
        class_weight,
        counts.astype(int).tolist(),
    )


def construir_cnn(num_clases: int) -> tf.keras.Model:
    aumento = models.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.1),
            layers.RandomZoom(0.12),
        ],
        name="aumento_de_datos",
    )

    entradas = layers.Input(shape=(*IMAGE_SIZE, 3))
    x = aumento(entradas)
    x = layers.Rescaling(1.0 / 255.0)(x)

    for filtros in (32, 64, 128):
        x = layers.Conv2D(filtros, (3, 3), padding="same", use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.Activation("relu")(x)
        x = layers.MaxPooling2D((2, 2))(x)

    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(128, use_bias=False)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("relu")(x)
    x = layers.Dropout(0.35)(x)
    salidas = layers.Dense(num_clases, activation="softmax")(x)

    modelo = models.Model(entradas, salidas, name="cnn_reconocimiento_facial")
    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.0005),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return modelo


def guardar_curvas(history: tf.keras.callbacks.History, destino: Path) -> None:
    fig, (ax_accuracy, ax_loss) = plt.subplots(1, 2, figsize=(12, 5))
    epocas = range(1, len(history.history["accuracy"]) + 1)

    ax_accuracy.plot(epocas, history.history["accuracy"], label="Entrenamiento")
    ax_accuracy.plot(epocas, history.history["val_accuracy"], label="Validación")
    ax_accuracy.set_title("Precisión")
    ax_accuracy.set_xlabel("Épocas")
    ax_accuracy.grid(True)
    ax_accuracy.legend()

    ax_loss.plot(epocas, history.history["loss"], label="Entrenamiento")
    ax_loss.plot(epocas, history.history["val_loss"], label="Validación")
    ax_loss.set_title("Pérdida")
    ax_loss.set_xlabel("Épocas")
    ax_loss.grid(True)
    ax_loss.legend()

    fig.tight_layout()
    fig.savefig(destino, dpi=150)
    plt.close(fig)


def main() -> None:
    args = argumentos()
    if args.epochs < 1 or args.batch_size < 1:
        raise SystemExit("--epochs y --batch-size deben ser mayores que cero.")

    tf.keras.utils.set_random_seed(SEED)
    train_ds, val_ds, class_names, class_weight, counts = cargar_datasets(args.dataset_dir, args.batch_size)
    print("Dataset:", args.dataset_dir)
    print("Clases:", class_names)
    print("Imágenes por clase en entrenamiento:", dict(zip(class_names, counts)))

    modelo = construir_cnn(len(class_names))
    callbacks = [
        EarlyStopping(monitor="val_loss", patience=8, restore_best_weights=True, verbose=1),
        ModelCheckpoint(DEFAULT_MODEL_PATH, monitor="val_loss", save_best_only=True, verbose=1),
    ]

    history = modelo.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        class_weight=class_weight,
        callbacks=callbacks,
    )

    DEFAULT_CLASSES_PATH.write_text(json.dumps(class_names, indent=2, ensure_ascii=False), encoding="utf-8")
    guardar_curvas(history, DEFAULT_CURVES_PATH)
    print("Modelo:", DEFAULT_MODEL_PATH)
    print("Clases:", DEFAULT_CLASSES_PATH)
    print("Gráfica:", DEFAULT_CURVES_PATH)


if __name__ == "__main__":
    main()
