# trial_birdseye.py  (opcional, se inserta antes de procesar)

import cv2
import numpy as np

class VistaPajaro:
    """
    Transforma el frame a vista cenital antes de pasarlo al detector.
    Los 4 puntos src se calibran una sola vez en pista.
    """
    def __init__(self, ancho_out=640, alto_out=480):
        self.ancho = ancho_out
        self.alto  = alto_out
        self.M     = None   # matriz de homografía

    def calibrar(self, src_pts):
        """
        src_pts: 4 puntos en el frame original que forman un rectángulo en la pista.
        Ejemplo:
            src = np.float32([[150,400],[490,400],[580,480],[60,480]])
        """
        dst = np.float32([
            [0,          0         ],
            [self.ancho, 0         ],
            [self.ancho, self.alto ],
            [0,          self.alto ],
        ])
        self.M = cv2.getPerspectiveTransform(src_pts, dst)
        print("[BirdsEye] Homografía calibrada.")

    def transformar(self, frame):
        if self.M is None:
            return frame   # si no está calibrada, pasa el frame sin cambios
        return cv2.warpPerspective(frame, self.M, (self.ancho, self.alto))