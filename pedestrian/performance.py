from ultralytics import YOLO
import cv2, time, numpy as np

modelo_pt  = YOLO("runs/detect/tmr_cruces/weights/best.pt")
modelo_ov  = YOLO("runs/detect/tmr_cruces/weights/best_int8_openvino_model/")

# Frame de prueba
frame = np.zeros((640, 640, 3), dtype=np.uint8)

def medir(modelo, device, n=20):
    # Warmup
    modelo(frame, device=device, verbose=False)
    t = time.time()
    for _ in range(n):
        modelo(frame, device=device, verbose=False)
    return (time.time() - t) / n * 1000  # ms por frame

print("Midiendo velocidades...")
print(f"PyTorch  CPU : {medir(modelo_pt,  'cpu'):.1f} ms")
print(f"OpenVINO CPU : {medir(modelo_ov,  'intel:CPU'):.1f} ms")
try:
    print(f"OpenVINO GPU : {medir(modelo_ov,  'intel:GPU'):.1f} ms")
except:
    print("OpenVINO GPU : no disponible")
try:
    print(f"OpenVINO NPU : {medir(modelo_ov,  'intel:NPU'):.1f} ms")
except:
    print("OpenVINO NPU : no disponible")