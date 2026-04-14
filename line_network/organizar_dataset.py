# organizar_dataset.py
import os
import shutil
import random

# Cambia estas rutas a donde descomprimiste el export
EXPORT_DIR = "export"          # carpeta que exportaste de Label Studio
DATASET_DIR = "dataset"        # carpeta destino

random.seed(42)

# Crear estructura
for split in ["train", "val"]:
    os.makedirs(f"{DATASET_DIR}/images/{split}", exist_ok=True)
    os.makedirs(f"{DATASET_DIR}/labels/{split}", exist_ok=True)

# Obtener todos los archivos
imagenes = [f for f in os.listdir(f"{EXPORT_DIR}/images") 
            if f.endswith((".jpg", ".png"))]
random.shuffle(imagenes)

# 80% train, 20% val
corte = int(len(imagenes) * 0.8)
train = imagenes[:corte]
val   = imagenes[corte:]

for split, archivos in [("train", train), ("val", val)]:
    for img in archivos:
        nombre = os.path.splitext(img)[0]
        
        # Copiar imagen
        shutil.copy(
            f"{EXPORT_DIR}/images/{img}",
            f"{DATASET_DIR}/images/{split}/{img}"
        )
        
        # Copiar etiqueta si existe
        label = f"{nombre}.txt"
        label_path = f"{EXPORT_DIR}/labels/{label}"
        if os.path.exists(label_path):
            shutil.copy(label_path, f"{DATASET_DIR}/labels/{split}/{label}")

print(f"Train: {len(train)} imágenes")
print(f"Val:   {len(val)} imágenes")
print("Dataset listo!")