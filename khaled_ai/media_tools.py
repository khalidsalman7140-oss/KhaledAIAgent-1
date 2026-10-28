"""Explicitly-started audio/video recording and screenshot utilities."""
import threading, time
from pathlib import Path
from .config import ROOT
from .windows_tools import screenshot, ToolError

class MediaError(RuntimeError): pass
class MediaManager:
    def __init__(self): self._lock=threading.RLock(); self._screen=None; self._audio=None; self._camera=None
        
    def screen_snapshot(self):
        p=ROOT/'media'/'screenshots'/time.strftime('screen_%Y%m%d_%H%M%S.png')
        return screenshot(p)

    def start_screen_recording(self, fps=8):
        with self._lock:
            if self._screen and self._screen.is_alive(): raise MediaError('تسجيل الشاشة يعمل بالفعل.')
            try: import cv2, numpy as np, mss
            except ImportError as e: raise MediaError('تسجيل الشاشة يحتاج opencv-python وmss وnumpy.') from e
            out=ROOT/'media'/'recordings'; out.mkdir(parents=True,exist_ok=True)
            path=out/('screen_'+time.strftime('%Y%m%d_%H%M%S')+'.mp4'); stop=threading.Event()
            def worker():
                writer=None
                try:
                    with mss.mss() as cap:
                        mon=cap.monitors[1]; width=mon['width']; height=mon['height']
                        writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),fps,(width,height))
                        if not writer.isOpened(): raise MediaError('تعذر إنشاء ملف فيديو الشاشة؛ قد يكون ترميز MP4 غير متاح.')
                        while not stop.is_set():
                            frame=np.array(cap.grab(mon)); frame=cv2.cvtColor(frame,cv2.COLOR_BGRA2BGR); writer.write(frame); stop.wait(1/fps)
                except Exception as e: self._screen_error=str(e)
                finally:
                    if writer: writer.release()
            self._screen_error=''; self._screen_stop=stop; self._screen_path=path
            self._screen=threading.Thread(target=worker,daemon=True); self._screen.start()
            return str(path)

    def stop_screen_recording(self):
        with self._lock:
            if getattr(self,'_screen_error','') and self._screen and not self._screen.is_alive(): raise MediaError(self._screen_error)
            if not self._screen or not self._screen.is_alive(): raise MediaError('لا يوجد تسجيل شاشة نشط.')
            self._screen_stop.set(); thread=self._screen
        thread.join(timeout=8)
        if thread.is_alive(): raise MediaError('تعذر إيقاف التسجيل خلال المهلة.')
        if getattr(self,'_screen_error',''): raise MediaError(self._screen_error)
        if not self._screen_path.exists() or self._screen_path.stat().st_size < 1000: raise MediaError('ملف التسجيل غير موجود أو فارغ؛ لم أعتبره نجاحًا.')
        return str(self._screen_path)

    def start_audio_recording(self, samplerate=16000):
        with self._lock:
            if self._audio and self._audio.is_alive(): raise MediaError('تسجيل الصوت يعمل بالفعل.')
            try: import sounddevice as sd, soundfile as sf, numpy as np
            except ImportError as e: raise MediaError('تسجيل الصوت يحتاج sounddevice وsoundfile وnumpy.') from e
            out=ROOT/'media'/'recordings'; out.mkdir(parents=True,exist_ok=True)
            path=out/('audio_'+time.strftime('%Y%m%d_%H%M%S')+'.wav'); stop=threading.Event(); self._audio_error=''
            def worker():
                try:
                    with sf.SoundFile(str(path),mode='w',samplerate=samplerate,channels=1) as f:
                        def callback(indata,frames,time_info,status):
                            if status: self._audio_error=str(status)
                            f.write(indata.copy())
                        with sd.InputStream(samplerate=samplerate,channels=1,callback=callback):
                            while not stop.wait(.1): pass
                except Exception as e: self._audio_error=str(e)
            self._audio_stop=stop; self._audio_path=path; self._audio=threading.Thread(target=worker,daemon=True); self._audio.start(); time.sleep(.2)
            if self._audio_error: raise MediaError(self._audio_error)
            return str(path)

    def stop_audio_recording(self):
        if not self._audio or not self._audio.is_alive(): raise MediaError('لا يوجد تسجيل صوت نشط.')
        self._audio_stop.set(); self._audio.join(timeout=8)
        if self._audio.is_alive(): raise MediaError('تعذر إيقاف تسجيل الصوت.')
        if self._audio_error: raise MediaError(self._audio_error)
        if not self._audio_path.exists() or self._audio_path.stat().st_size < 1000: raise MediaError('ملف الصوت فارغ أو غير موجود.')
        return str(self._audio_path)


    def start_camera_recording(self, fps=20):
        with self._lock:
            if self._camera and self._camera.is_alive(): raise MediaError('تسجيل الكاميرا يعمل بالفعل.')
            try: import cv2
            except ImportError as e: raise MediaError('تسجيل الكاميرا يحتاج opencv-python.') from e
            out=ROOT/'media'/'recordings'; out.mkdir(parents=True,exist_ok=True)
            path=out/('camera_'+time.strftime('%Y%m%d_%H%M%S')+'.mp4'); stop=threading.Event(); self._camera_error=''
            def worker():
                cap=None; writer=None
                try:
                    cap=cv2.VideoCapture(0)
                    if not cap.isOpened(): raise MediaError('تعذر فتح الكاميرا.')
                    width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640; height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
                    writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),fps,(width,height))
                    if not writer.isOpened(): raise MediaError('تعذر إنشاء ملف فيديو الكاميرا.')
                    while not stop.is_set():
                        ok,frame=cap.read()
                        if not ok: raise MediaError('فشل التقاط إطار من الكاميرا.')
                        writer.write(frame); stop.wait(1/fps)
                except Exception as e: self._camera_error=str(e)
                finally:
                    if writer: writer.release()
                    if cap: cap.release()
            self._camera_stop=stop; self._camera_path=path
            self._camera=threading.Thread(target=worker,daemon=True,name='KhaledCameraRecorder'); self._camera.start(); time.sleep(.3)
            if self._camera_error: raise MediaError(self._camera_error)
            return str(path)

    def stop_camera_recording(self):
        if not self._camera or not self._camera.is_alive():
            if getattr(self,'_camera_error',''): raise MediaError(self._camera_error)
            raise MediaError('لا يوجد تسجيل كاميرا نشط.')
        self._camera_stop.set(); self._camera.join(timeout=8)
        if self._camera.is_alive(): raise MediaError('تعذر إيقاف تسجيل الكاميرا.')
        if self._camera_error: raise MediaError(self._camera_error)
        if not self._camera_path.exists() or self._camera_path.stat().st_size < 1000: raise MediaError('ملف فيديو الكاميرا فارغ أو غير موجود.')
        return str(self._camera_path)

media_manager=MediaManager()
