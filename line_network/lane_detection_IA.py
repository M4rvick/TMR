import cv2
import numpy as np

def detectar_carriles(frame):
    h, w = frame.shape[:2]

    # ── 1. PRE-PROCESADO ESPECIAL PARA PLÁSTICO BRILLANTE ──────────────────
    # Convertir a LAB — el canal L separa luminosidad del color
    # Esto ayuda a ignorar los reflejos del plástico
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    L   = lab[:, :, 0]

    # CLAHE: ecualización adaptativa — sube el contraste localmente
    # sin amplificar los reflejos globalmente
    clahe  = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    L_eq   = clahe.apply(L)

    # ── 2. MÁSCARA DE BLANCO ROBUSTA ────────────────────────────────────────
    # En lugar de threshold fijo, usar el canal L ecualizado
    # Umbral alto para capturar solo lo MUY blanco (cinta)
    _, mask_white = cv2.threshold(L_eq, 200, 255, cv2.THRESH_BINARY)

    # También buscar blanco en HSV para complementar
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # Blanco = saturación baja + valor alto
    mask_hsv = cv2.inRange(hsv, (0, 0, 180), (180, 40, 255))

    # Combinar ambas máscaras
    mask = cv2.bitwise_or(mask_white, mask_hsv)

    # ── 3. ELIMINAR REFLEJOS PUNTIALES DEL PLÁSTICO ─────────────────────────
    # Los reflejos son pequeños y redondos, las líneas son largas y delgadas
    # Erosión elimina puntos pequeños, dilatación recupera las líneas
    kernel_erode  = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    kernel_dilate = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask = cv2.erode(mask,  kernel_erode,  iterations=1)
    mask = cv2.dilate(mask, kernel_dilate, iterations=2)

    # ── 4. ROI — IGNORAR EL FONDO NARANJA ───────────────────────────────────
    # Solo procesar la parte donde está la pista (excluir bordes)
    roi_mask = np.zeros((h, w), dtype=np.uint8)
    polygon = np.array([[
    (int(w * 0.00), h),            # extremo izquierdo abajo
    (int(w * 0.05), int(h * 0.40)), # casi extremo izquierdo arriba
    (int(w * 0.95), int(h * 0.40)), # casi extremo derecho arriba
    (int(w * 1.00), h),            # extremo derecho abajo
]], np.int32)
    cv2.fillPoly(roi_mask, polygon, 255)
    mask = cv2.bitwise_and(mask, roi_mask)

    # ── 5. ENCONTRAR CONTORNOS EN LUGAR DE HOUGH ────────────────────────────
    # Los contornos funcionan mejor con cinta que con líneas perfectas
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)

    left_cx,  left_cy  = None, None
    right_cx, right_cy = None, None
    debug = frame.copy()

    # Dibujar ROI
    cv2.polylines(debug, polygon, True, (255, 255, 0), 1)

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 300:          # ignorar ruido pequeño
            continue

        # Bounding box para clasificar izquierda/derecha
        x, y, cw, ch = cv2.boundingRect(cnt)
        cx = x + cw // 2
        cy = y + ch // 2

        # Filtrar por proporción: las líneas son más largas que anchas
        aspect = max(cw, ch) / (min(cw, ch) + 1)
        if aspect < 1.5:        # muy cuadrado = probablemente reflejo
            continue

        cv2.drawContours(debug, [cnt], -1, (0, 255, 0), 2)
        cv2.circle(debug, (cx, cy), 5, (0, 200, 255), -1)

        # Clasificar izquierda / derecha por posición X
        if cx < w // 2:
            if left_cx is None or cy > left_cy:
                left_cx, left_cy = cx, cy
        else:
            if right_cx is None or cy > right_cy:
                right_cx, right_cy = cx, cy

    # ── 6. CALCULAR ERROR LATERAL ───────────────────────────────────────────
    centro_imagen = w // 2
    lateral_error = 0.0

    if left_cx and right_cx:
        centro_carril = (left_cx + right_cx) // 2
        lateral_error = (centro_carril - centro_imagen) / (w / 2)
        cv2.circle(debug, (centro_carril, h - 40), 10, (0, 0, 255), -1)
        cv2.line(debug, (left_cx,  left_cy),
                        (right_cx, right_cy), (255, 100, 0), 2)
    elif left_cx:
        lateral_error = -0.5   # solo veo izquierda, me fui a la derecha
    elif right_cx:
        lateral_error =  0.5   # solo veo derecha, me fui a la izquierda

    # Barra de error
    cv2.line(debug, (centro_imagen, 0), (centro_imagen, h), (255,255,0), 1)
    color = (0,255,0) if abs(lateral_error)<0.2 else \
            (0,165,255) if abs(lateral_error)<0.5 else (0,0,255)
    cv2.putText(debug, f"Error: {lateral_error:+.3f}",
                (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

    return lateral_error, debug, mask   # mask para debug visual


# ── LOOP PRINCIPAL ──────────────────────────────────────────────────────────
cap = cv2.VideoCapture("pista4.mp4")   # o 0 para webcam

while True:
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    frame = cv2.resize(frame, (640, 480))
    error, debug, mask = detectar_carriles(frame)

    cv2.imshow("Deteccion", debug)
    cv2.imshow("Mascara blanco", mask)   # IMPORTANTE: observa esta ventana

    key = cv2.waitKey(30) & 0xFF
    if key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()