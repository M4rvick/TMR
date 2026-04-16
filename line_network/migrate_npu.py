from ultralytics import YOLO

model = YOLO("line_network/runs/segment/runs/lane/v80/v80/weights/best.pt")

# Exportación en FP32 (Máxima Precisión Pura)
model.export(
    format="openvino",
    imgsz=[352, 640]
)

print("Modelo exportado")
