# combinar_datasets.py
import os
import shutil

# Dataset Roboflow
RF_TRAIN_IMG = r"E:\cnnAutomodelCar\line-7\train\images"
RF_TRAIN_LBL = r"E:\cnnAutomodelCar\line-7\train\labels"
RF_VAL_IMG   = r"E:\cnnAutomodelCar\line-7\valid\images"
RF_VAL_LBL   = r"E:\cnnAutomodelCar\line-7\valid\labels"

# Tu dataset
MI_TRAIN_IMG = r"E:\cnnAutomodelCar\dataset\images\train"
MI_TRAIN_LBL = r"E:\cnnAutomodelCar\dataset\labels\train"
MI_VAL_IMG   = r"E:\cnnAutomodelCar\dataset\images\val"
MI_VAL_LBL   = r"E:\cnnAutomodelCar\dataset\labels\val"

def copiar_todo(src_img, src_lbl, dst_img, dst_lbl, prefijo):
    copiados = 0
    for img in os.listdir(src_img):
        nombre = os.path.splitext(img)[0]
        ext    = os.path.splitext(img)[1]
        lbl    = nombre + ".txt"

        if not os.path.exists(os.path.join(src_lbl, lbl)):
            continue

        nuevo_nombre_img = f"{prefijo}_{img}"
        nuevo_nombre_lbl = f"{prefijo}_{lbl}"

        shutil.copy(os.path.join(src_img, img),
                    os.path.join(dst_img, nuevo_nombre_img))
        shutil.copy(os.path.join(src_lbl, lbl),
                    os.path.join(dst_lbl, nuevo_nombre_lbl))
        copiados += 1
    return copiados

n = 0
n += copiar_todo(RF_TRAIN_IMG, RF_TRAIN_LBL, MI_TRAIN_IMG, MI_TRAIN_LBL, "rf")
n += copiar_todo(RF_VAL_IMG,   RF_VAL_LBL,   MI_VAL_IMG,   MI_VAL_LBL,   "rf")
print(f"Agregadas {n} imágenes del dataset Roboflow")