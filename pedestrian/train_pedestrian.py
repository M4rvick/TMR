from ultralytics import YOLO

model = YOLO("yolov8s.pt")  

results = model.train(
    data="dataset_tmr/data.yaml",
    epochs=80,
    imgsz=640,
    batch=8,           # conservador para no saturar RAM
    freeze=10,         # fine-tuning: congela backbone
    patience=20,       # para si no mejora en 20 epochs
    name="tmr_cruces",

    # Augmentación agresiva — compensa las pocas imágenes
    fliplr=0.5,
    degrees=10,
    hsv_v=0.4,         # variación de brillo — importante por el reflejo de la pista
    scale=0.4,
    mosaic=1.0,        # combina 4 imágenes → multiplica variedad
)

print("Entrenamiento terminado")
print(f"Mejor modelo: runs/detect/tmr_cruces/weights/best.pt")