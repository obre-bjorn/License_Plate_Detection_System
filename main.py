
from ultralytics import YOLO


# load a pretrained model (recommended for training)
model = YOLO("yolov8n.pt")

results = model.train(data="config.yaml", epochs=50, imgsz=640, batch=16)