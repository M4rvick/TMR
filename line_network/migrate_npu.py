from ultralytics import YOLO

model = YOLO("line_network/runs/segment/runs/lane/v80/v80/weights/best.pt")

model.export(
    format="openvino",
    int8=True,
    data="c:/xampp/htdocs/torneo/line_network/dataset/data.yml",
    imgsz=[352, 640]
)

print("Modelo exportado en: line_network/runs/segment/runs/lane/v80/v80/weights/best_openvino_model/")