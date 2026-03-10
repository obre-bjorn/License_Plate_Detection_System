from ultralytics import YOLO




#The training took a week to complete on a custom dataset of 10000 images.


model = YOLO("yolov8n.pt")

results = model.train(data="config.yaml", epochs=50, imgsz=640, batch=16)