import os, shutil, glob

# ── Estructura final ────────────────────────────────────────
os.makedirs("dataset_tmr/images/train", exist_ok=True)
os.makedirs("dataset_tmr/images/val",   exist_ok=True)
os.makedirs("dataset_tmr/labels/train", exist_ok=True)
os.makedirs("dataset_tmr/labels/val",   exist_ok=True)

def copiar_dataset(origen, destino_split):
    """
    Copia imágenes y etiquetas de un dataset a la carpeta final.
    Renombra la clase a 0 (cruce_peatonal) sin importar el ID original.
    """
    for split in ["train", "valid", "test"]:  # Roboflow usa 'valid', ds2 usa 'test'
        split_destino = "val" if split == "valid" else "train"

        imgs = glob.glob(f"{origen}/{split}/images/*")
        for img_path in imgs:
            nombre = os.path.basename(img_path)
            shutil.copy(img_path,
                        f"dataset_tmr/images/{split_destino}/{nombre}")

            # Convertir a separador estandar para el replace o usar replace dual
            img_path_unix = img_path.replace("\\", "/")
            label_path = img_path_unix.replace("/images/", "/labels/")\
                                      .rsplit(".", 1)[0] + ".txt"
            if not os.path.exists(label_path):
                continue

            # Leer y renombrar clase a 0
            label_destino = f"dataset_tmr/labels/{split_destino}/{nombre.rsplit('.', 1)[0]}.txt"
            with open(label_path, "r") as f:
                lineas = f.readlines()

            with open(label_destino, "w") as f:
                for linea in lineas:
                    partes = linea.strip().split()
                    if partes:
                        partes[0] = "0"  # ← forzamos clase 0
                        f.write(" ".join(partes) + "\n")

# Copiar ambos datasets
copiar_dataset("ds1", "train")
copiar_dataset("ds2", "train")

# Contar resultado
total_train = len(glob.glob("dataset_tmr/images/train/*"))
total_val   = len(glob.glob("dataset_tmr/images/val/*"))
print(f"Dataset combinado: {total_train} train, {total_val} val")