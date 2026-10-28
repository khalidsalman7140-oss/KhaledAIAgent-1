"""Camera snapshot helper using OpenCV; camera use starts only on explicit request."""
from pathlib import Path
class CameraError(RuntimeError): pass

def take_photo(path):
    try: import cv2
    except ImportError as e: raise CameraError("ثبت opencv-python لتفعيل الكاميرا") from e
    cam=cv2.VideoCapture(0)
    try:
        if not cam.isOpened(): raise CameraError("تعذر فتح الكاميرا. تحقق من صلاحيات Windows وعدم استخدام تطبيق آخر لها.")
        ok,frame=cam.read()
        if not ok: raise CameraError("فشل التقاط إطار من الكاميرا")
        p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
        if not cv2.imwrite(str(p),frame): raise CameraError("تعذر حفظ الصورة")
        return str(p)
    finally: cam.release()
