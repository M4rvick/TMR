# renombrar_clases.py
import os

# Mapa: clase roboflow -> clase mia
# crosswalk    (0) -> 2  (nueva clase)
# dotted_line  (1) -> 0  (linea_punteada)
# line         (2) -> 1  (linea_solida)
# traffic_sign (3) -> None (ignorar)

MAPA = {
    0: 2,
    1: 0,
    2: 1,
    3: None
}

def renombrar_labels(labels_dir):
    if not os.path.exists(labels_dir):
        print(f"No existe: {labels_dir}")
        return
    archivos = [f for f in os.listdir(labels_dir) if f.endswith(".txt")]
    for archivo in archivos:
        path = os.path.join(labels_dir, archivo)
        nuevas_lineas = []
        with open(path, "r") as f:
            for linea in f.readlines():
                partes = linea.strip().split()
                if not partes:
                    continue
                clase_original = int(partes[0])
                nueva_clase = MAPA.get(clase_original)
                if nueva_clase is None:
                    continue
                partes[0] = str(nueva_clase)
                nuevas_lineas.append(" ".join(partes))
        with open(path, "w") as f:
            f.write("\n".join(nuevas_lineas))
    print(f"Renombrados {len(archivos)} archivos en {labels_dir}")

#CAMBIAR POR RUTAS RELATIVAS
renombrar_labels(r"E:\cnnAutomodelCar\line-7\train\labels")
renombrar_labels(r"E:\cnnAutomodelCar\line-7\valid\labels")