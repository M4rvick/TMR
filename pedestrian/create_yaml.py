yaml_content = """
path: ./dataset_tmr
train: images/train
val:   images/val

nc: 1
names:
  0: cruce_peatonal
"""

with open("dataset_tmr/data.yaml", "w") as f:
    f.write(yaml_content)
print("data.yaml creado")