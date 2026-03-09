import torch
from ultralytics import YOLO
import multiprocessing

def main():
    path = "C:\\Users\\11696\\.cache\\kagglehub\\datasets\\merfarukgnaydn\\counter-strike-2-body-and-head-classification\\versions\\1\\custom_data.yaml"
    model = YOLO("yolo11n.pt")
    model.train(
        data=path,
        epochs=300,
        imgsz=640,
        device="cuda"
    )

    """ model = YOLO(r"C:\YOLO\CS2\runs\detect\train7\weights\best.pt")

    results = model.predict(
        source=r"C:\YOLO\CS2\test_images",  # folder or single image
        imgsz=640,
        conf=0.25,
        device="cuda",
        save=True
    )

    model.predict(
        source="screen",
        imgsz=640,
        conf=0.2,
        device="cuda",
        show=True
    ) """


if __name__ == "__main__":
    multiprocessing.freeze_support()  # optional but recommended on Windows
    main()