# descargar_roboflow.py
from roboflow import Roboflow

rf = Roboflow(api_key="M54Yk9DjqKZHcb9a51Nr")
project = rf.workspace("catsneezews-iqs8j").project("line-wftpv")
version = project.version(7)
dataset = version.download("yolov8")