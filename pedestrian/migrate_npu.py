from ultralytics import YOLO

model = YOLO("runs/detect/tmr_cruces/weights/best.pt")

model.export(
    format="openvino",
    int8=True,
    imgsz=640,
)
print("Exportado en: runs/detect/tmr_cruces/weights/best_openvino_model/")