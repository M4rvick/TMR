# trial_lanes.py
import os
import cv2
import numpy as np
from ultralytics import YOLO


class DetectorCarriles:
    """
    Módulo de segmentación de carriles (solo líneas sólidas).

    Estrategia de clasificación izq/der:
    - Si hay 2+ líneas: la de menor cx es izquierda, la de mayor cx es derecha.
      Esto es robusto aunque el robot esté descentrado: no importa donde caigan
      respecto a w//2, siempre la más a la izquierda ES la izquierda.
    - Si hay 1 línea: se usa memoria del frame anterior para decidir de qué lado es.
    - Si hay 0 líneas: se mantiene el último error válido conocido.
    """

    # Offset en píxeles desde la única línea visible para estimar el centro del carril.
    # Ajustar según el ancho real del carril en la pista.
    OFFSET_CARRIL = 100

    def __init__(self, modelo_path=None):
        if modelo_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            line_network_dir = os.path.abspath(
                os.path.join(base_dir, "..", "line_network"))
            modelo_path = os.path.join(
                line_network_dir,
                r"runs\segment\runs\lane\v80\v80\weights\best_openvino_model")

        print(f"[INFO] Cargando modelo de Carriles desde: {modelo_path}")
        self.model = YOLO(modelo_path)

        # Memoria para casos sin detección o con solo una línea
        self._ultimo_error_valido = 0.0
        self._ultima_side         = None   # "izq" o "der": lado de la última línea única vista

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _centroide_inferior(self, m_bin, fraccion=0.35):
        """
        Centroide calculado solo en el tercio inferior de la máscara.
        Reacciona antes a los cambios de dirección que el centroide global.
        Devuelve (0, 0) si no hay área en esa región.
        """
        h      = m_bin.shape[0]
        corte  = int(h * (1 - fraccion))
        m_inf  = m_bin.copy()
        m_inf[:corte, :] = 0

        momentos = cv2.moments(m_inf)
        if momentos["m00"] > 0:
            cx = int(momentos["m10"] / momentos["m00"])
            cy = int(momentos["m01"] / momentos["m00"])
            return cx, cy
        return 0, 0

    def _centroide_valido(self, cx, w, margen=60):
        """
        Descarta centroides pegados al borde del frame:
        probablemente la línea está saliendo de cuadro.
        """
        return margen < cx < (w - margen)

    # ── Procesamiento principal ───────────────────────────────────────────────

    def procesar(self, frame):
        h, w = frame.shape[:2]

        results = self.model(frame, device="intel:NPU", verbose=False)[0]

        mascaras       = []
        lineas_validas = []   # lista de dicts {cx, cy, clase, m_bin}

        if results.masks is not None:
            for xy_points, cls, conf in zip(results.masks.xy,
                                            results.boxes.cls,
                                            results.boxes.conf):
                if conf < 0.4:
                    continue

                clase = int(cls)

                m_bin = np.zeros((h, w), dtype=np.uint8)
                if len(xy_points) > 0:
                    poligono = np.array(xy_points, dtype=np.int32)
                    cv2.fillPoly(m_bin, [poligono], 1)

                cx, cy = self._centroide_inferior(m_bin, fraccion=0.35)

                # Ignorar centroides inválidos o pegados al borde
                if cx <= 0 or not self._centroide_valido(cx, w, margen=60):
                    # Guardar la máscara igual para visualización, pero sin centroide
                    mascaras.append({
                        "m_bin": m_bin, "color": (80, 80, 80),
                        "cx": 0, "cy": 0, "clase": clase, "lado": "?"
                    })
                    continue

                lineas_validas.append({
                    "cx": cx, "cy": cy,
                    "clase": clase, "m_bin": m_bin
                })

        # ── Clasificación por posición relativa (no contra w//2) ──────────────
        # Ordenar de izquierda a derecha por cx
        lineas_validas.sort(key=lambda l: l["cx"])

        left_cx  = None
        right_cx = None

        if len(lineas_validas) >= 2:
            # Con 2+ líneas: la más a la izq ES la izquierda, la más a la der ES la derecha
            left_cx  = lineas_validas[0]["cx"]
            right_cx = lineas_validas[-1]["cx"]
            # Actualizar memoria
            self._ultima_side = None   # tenemos ambas, no necesitamos memoria

        elif len(lineas_validas) == 1:
            cx = lineas_validas[0]["cx"]
            # Usar memoria del frame anterior para decidir el lado
            if self._ultima_side == "izq":
                left_cx = cx
            elif self._ultima_side == "der":
                right_cx = cx
            else:
                # Sin memoria: usar w//2 como referencia inicial
                if cx < w // 2:
                    left_cx = cx
                    self._ultima_side = "izq"
                else:
                    right_cx = cx
                    self._ultima_side = "der"

        # Asignar colores y lado a cada línea para el HUD
        for l in lineas_validas:
            if l["cx"] == left_cx:
                l["lado"]  = "Solida Izq"
                l["color"] = (100, 100, 255)   # azul
            elif l["cx"] == right_cx:
                l["lado"]  = "Solida Der"
                l["color"] = (0, 255, 100)     # verde
            else:
                l["lado"]  = "Extra"
                l["color"] = (80, 80, 80)

            mascaras.append({
                "m_bin": l["m_bin"],
                "color": l["color"],
                "cx":    l["cx"],
                "cy":    l["cy"],
                "clase": l["clase"],
                "lado":  l["lado"],
            })

        # ── Cálculo del error lateral ─────────────────────────────────────────
        lateral_error = 0.0
        centro_carril = None

        if left_cx and right_cx:
            # Caso ideal: veo las dos → centro entre ellas
            centro_carril = (left_cx + right_cx) // 2
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error
            self._ultima_side = None   # reset memoria, tenemos las dos

        elif left_cx:
            # Solo línea izquierda → estimar centro hacia la derecha
            centro_carril = left_cx + self.OFFSET_CARRIL
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error
            self._ultima_side = "izq"

        elif right_cx:
            # Solo línea derecha → estimar centro hacia la izquierda
            centro_carril = right_cx - self.OFFSET_CARRIL
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error
            self._ultima_side = "der"

        else:
            # Sin detección → mantener último error conocido
            lateral_error = self._ultimo_error_valido

        lateral_error = max(-1.0, min(1.0, lateral_error))

        return {
            "mascaras":      mascaras,
            "left_cx":       left_cx,
            "right_cx":      right_cx,
            "centro_carril": centro_carril,
            "lateral_error": lateral_error,
        }

    # ── Visualización ─────────────────────────────────────────────────────────

    def dibujar_debug(self, frame, estado_carriles):
        frame_anotado = frame.copy()
        h, w = frame_anotado.shape[:2]

        # Máscaras con overlay semitransparente
        for m_info in estado_carriles["mascaras"]:
            m_bin = m_info["m_bin"]
            color = m_info["color"]
            cx, cy = m_info["cx"], m_info["cy"]
            lado  = m_info.get("lado", "?")

            overlay = frame_anotado.copy()
            overlay[m_bin > 0] = color
            cv2.addWeighted(overlay, 0.4, frame_anotado, 0.6, 0, frame_anotado)

            if cx > 0 and cy > 0:
                cv2.circle(frame_anotado, (cx, cy), 8, color, -1)
                cv2.putText(frame_anotado, lado, (cx - 40, cy - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        left_cx       = estado_carriles["left_cx"]
        right_cx      = estado_carriles["right_cx"]
        centro_carril = estado_carriles["centro_carril"]
        lateral_error = estado_carriles["lateral_error"]

        # Línea entre las dos detecciones y punto de centro del carril
        if left_cx and right_cx and centro_carril:
            cv2.line(frame_anotado,
                     (left_cx, h - 40), (right_cx, h - 40), (255, 100, 0), 2)
            cv2.circle(frame_anotado, (centro_carril, h - 40), 10, (0, 0, 255), -1)
        elif centro_carril:
            # Solo una línea: mostrar el centro estimado en otro color
            cv2.circle(frame_anotado, (centro_carril, h - 40), 10, (0, 165, 255), -1)

        # Línea central ideal del robot
        cv2.line(frame_anotado, (w // 2, 0), (w // 2, h), (255, 255, 0), 1)

        color_err = (0, 255, 0)   if abs(lateral_error) < 0.2 else \
                    (0, 165, 255) if abs(lateral_error) < 0.5 else (0, 0, 255)

        cv2.putText(frame_anotado, f"Error: {lateral_error:+.3f}", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color_err, 2)

        # Indicador del modo de detección
        n = sum(1 for m in estado_carriles["mascaras"] if m["cx"] > 0)
        modo = "2 lineas" if (left_cx and right_cx) else \
               "1 linea (mem)" if (left_cx or right_cx) else "sin deteccion"
        cv2.putText(frame_anotado, modo, (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)

        return frame_anotado