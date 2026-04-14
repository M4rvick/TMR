# reparar_dataset.py
import os
import shutil

LABELS_EXPORT = r"E:\cnnAutomodelCar\export\labels"
IMAGES_TRAIN  = r"E:\cnnAutomodelCar\dataset\images\train"
IMAGES_VAL    = r"E:\cnnAutomodelCar\dataset\images\val"
LABELS_TRAIN  = r"E:\cnnAutomodelCar\dataset\labels\train"
LABELS_VAL    = r"E:\cnnAutomodelCar\dataset\labels\val"

labels = os.listdir(LABELS_EXPORT)
encontrados = 0
no_encontrados = []

for label_file in labels:
    # De "0a74a679-frame_0077.txt" extraer "frame_0077"
    partes = label_file.split("-", 1)
    if len(partes) < 2:
        continue

    frame_name = os.path.splitext(partes[1])[0]  # frame_0077

    copiado = False
    for img_dir, lbl_dir in [
        (IMAGES_TRAIN, LABELS_TRAIN),
        (IMAGES_VAL,   IMAGES_VAL.replace("images", "labels"))
    ]:
        for ext in [".jpg", ".png", ".jpeg"]:
            img_path = os.path.join(img_dir, frame_name + ext)
            if os.path.exists(img_path):
                dst = os.path.join(lbl_dir, frame_name + ".txt")
                shutil.copy(os.path.join(LABELS_EXPORT, label_file), dst)
                encontrados += 1
                copiado = True
                break
        if copiado:
            break

    if not copiado:
        no_encontrados.append(frame_name)

print(f"Etiquetas copiadas: {encontrados}")
print(f"No encontradas:     {len(no_encontrados)}")
if no_encontrados:
    print("Ejemplos sin emparejar:", no_encontrados[:5])