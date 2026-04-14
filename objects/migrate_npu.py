from ultralytics import YOLO

model = YOLO("yolov8n.pt")

model.export(
    format="openvino",
    imgsz=[352, 640]
)

print("Exportado en: torneo")