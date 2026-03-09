import torch
from ultralytics import YOLO
import multiprocessing

def main():
    """ path = "./cs2v1/data.yaml"
    model = YOLO("yolo26n.pt")
    model.train(
        data=path,
        epochs=100,
        imgsz=640,
        device="cuda"
    )  """

    model = YOLO(r"C:\YOLO\CS2\runs\detect\train8\weights\best.pt")

    results = model.predict(
        source=r"C:\YOLO\CS2\cs2v1\test\images",  # folder or single image
        imgsz=640,
        conf=0.25,
        device="cuda",
        save=True
    )

    """ model.predict(
        source="screen",
        imgsz=640,
        conf=0.2,
        device="cuda",
        show=True
    ) """


if __name__ == "__main__":
    multiprocessing.freeze_support()  # optional but recommended on Windows
    main()