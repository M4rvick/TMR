from roboflow import Roboflow
import os, shutil, glob

API_KEY = "idBLvszeFimciVoqsL7w" 

rf = Roboflow(api_key=API_KEY)

print("Descargando dataset 1...")
ds1 = rf.workspace("phd-project-iydui")\
        .project("pedestrian-crossing-detector")\
        .version(4)\
        .download("yolov8", location="ds1")

print("Descargando dataset 2...")
ds2 = rf.workspace("project-wdkej")\
        .project("crosswalk-others")\
        .version(2)\
        .download("yolov8", location="ds2")

print("Datasets descargados")