import os, glob, shutil, random

# Ver cuánto tienes actualmente
train_imgs = glob.glob("dataset_tmr/images/train/*")
val_imgs   = glob.glob("dataset_tmr/images/val/*")
print(f"Train actual: {len(train_imgs)} imágenes")
print(f"Val actual:   {len(val_imgs)} imágenes")

# Mover 20% de train a val (manteniendo sus labels)
random.seed(42)
mover = random.sample(train_imgs, k=int(len(train_imgs) * 0.20))

for img_path in mover:
    nombre     = os.path.basename(img_path)
    nombre_txt = os.path.splitext(nombre)[0] + ".txt"
    
    label_src = f"dataset_tmr/labels/train/{nombre_txt}"
    label_dst = f"dataset_tmr/labels/val/{nombre_txt}"
    img_dst   = f"dataset_tmr/images/val/{nombre}"

    shutil.move(img_path, img_dst)
    if os.path.exists(label_src):
        shutil.move(label_src, label_dst)

# Verificar resultado
train_final = glob.glob("dataset_tmr/images/train/*")
val_final   = glob.glob("dataset_tmr/images/val/*")
print(f"\nTrain nuevo: {len(train_final)} imágenes")
print(f"Val nuevo:   {len(val_final)} imágenes")