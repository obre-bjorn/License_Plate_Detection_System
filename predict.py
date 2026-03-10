from ultralytics import YOLO


model = YOLO("runs/detect/train/weights/best.pt")


results = model.predict(
    source="tests/videos/cars_passing2.mp4",  # path to your video
    save=True,                         # save annotated video
    project="runs",                    # base results folder
    name="vid_results",
    stream = True               # custom subfolder name
)
