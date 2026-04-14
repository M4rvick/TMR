from ultralytics import YOLO

if __name__ == '__main__':
    model = YOLO("yolov8n-seg.pt")

    results = model.train(
        data=r"E:\cnnAutomodelCar\dataset\data.yml",
        epochs=75,
        imgsz=640,
        batch=8,
        patience=10,
        device=0,
        project="runs/lane",
        name="v75"
    )