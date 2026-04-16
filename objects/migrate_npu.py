from ultralytics import YOLO

# 1. Utilizando "yolov8s.pt" (Small)
# Detecta exactamente las mismas 80 clases (COCO) que el Nano, pero con mucha mayor precisión.
model = YOLO("yolov8s.pt")

model.export(
    format="openvino",
    # 2. Exportar en FP16 (Mitad de precisión). 
    # Las NPU de Intel están optimizadas para ejecutarse en FP16 nativo. 
    # Si se exporta en FP32 (por defecto), la NPU puede perder precisión al forzar conversiones internas.
    half=True, 
    # 3. Tamaño de imagen. Especificar [352, 640] limitaba y deformaba bastante la imagen.
    # Pasar un entero (640) permite a YOLO usar 640x640 con 'letterbox' (padding) inteligente,
    # manteniendo el aspect ratio original de tu cámara sin perder detalle.
    imgsz=640
)

print("Exportado en: torneo")