from ultralytics import YOLO
model = YOLO(r"C:\YOLO\CS2\runs\detect\train9\weights\best.pt")
out = model.export(
    format="onnx",
    imgsz=320,
    half=True,
    dynamic=False,
    simplify=True,
    nms=True,
    opset=12
)