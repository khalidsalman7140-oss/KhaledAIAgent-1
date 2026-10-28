"""Opt-in hand-gesture mouse control. Press ESC or stop from the app to exit."""
import threading, time
class GestureError(RuntimeError): pass
class GestureController:
    def __init__(self): self._thread=None; self._stop=threading.Event(); self.last_error=''
    def start(self):
        if self._thread and self._thread.is_alive(): return 'التحكم بالإيماءات يعمل بالفعل.'
        self._stop.clear(); self.last_error=''; self._thread=threading.Thread(target=self._run,daemon=True); self._thread.start()
        return 'بدأ تشغيل التحكم بالإيماءات. ارفع يدًا واحدة أمام الكاميرا؛ اضغط ESC أو زر الإيقاف لإنهائه.'
    def stop(self):
        self._stop.set()
        if self._thread and self._thread.is_alive(): self._thread.join(timeout=3)
        return 'تم طلب إيقاف التحكم بالإيماءات.'
    def running(self): return bool(self._thread and self._thread.is_alive())
    def _run(self):
        cap=None; cv=None; mp=None; pyautogui=None
        try:
            import cv2 as cv, mediapipe as mp, pyautogui
            pyautogui.FAILSAFE=True
            cap=cv.VideoCapture(0)
            if not cap.isOpened(): raise GestureError('تعذر فتح الكاميرا للتحكم بالإيماءات.')
            hands=mp.solutions.hands.Hands(max_num_hands=1,min_detection_confidence=.65,min_tracking_confidence=.6)
            screen_w,screen_h=pyautogui.size(); last_click=0; was_pinched=False; dragging=False; last_scroll=0; two_fingers_was=False
            while not self._stop.is_set():
                ok,frame=cap.read()
                if not ok: raise GestureError('فشل قراءة الكاميرا.')
                frame=cv.flip(frame,1); h,w=frame.shape[:2]
                result=hands.process(cv.cvtColor(frame,cv.COLOR_BGR2RGB))
                if result.multi_hand_landmarks:
                    lm=result.multi_hand_landmarks[0].landmark
                    # Index finger tip controls cursor; smoothing reduces jitter.
                    x=max(0,min(screen_w-1,int(lm[8].x*screen_w))); y=max(0,min(screen_h-1,int(lm[8].y*screen_h)))
                    pyautogui.moveTo(x,y,duration=0.03)
                    pinch=((lm[4].x-lm[8].x)**2+(lm[4].y-lm[8].y)**2)**.5 < .045
                    index_up=lm[8].y < lm[6].y; middle_up=lm[12].y < lm[10].y; ring_up=lm[16].y < lm[14].y; pinky_up=lm[20].y < lm[18].y
                    now=time.time()
                    if pinch and not was_pinched and now-last_click>.5:
                        pyautogui.click(); last_click=now
                    was_pinched=pinch
                    # Two fingers up + downward/upward movement scrolls, throttled.
                    two_fingers=index_up and middle_up and not ring_up and not pinky_up
                    if two_fingers and not two_fingers_was and .35 <= lm[8].y <= .7 and now-last_click>.5:
                        pyautogui.rightClick(); last_click=now
                    if two_fingers and now-last_scroll>.35:
                        if lm[8].y < .35: pyautogui.scroll(2); last_scroll=now
                        elif lm[8].y > .7: pyautogui.scroll(-2); last_scroll=now
                    two_fingers_was=two_fingers
                    # Fist closes to hold mouse; opening releases it.
                    fist=not index_up and not middle_up and not ring_up and not pinky_up
                    if fist and not dragging: pyautogui.mouseDown(); dragging=True
                    elif not fist and dragging: pyautogui.mouseUp(); dragging=False
                else:
                    if dragging: pyautogui.mouseUp(); dragging=False
                if cv.waitKey(1) & 0xFF == 27: break
            if dragging and pyautogui: pyautogui.mouseUp()
            if 'hands' in locals(): hands.close()
        except Exception as e: self.last_error=str(e)
        finally:
            if cap: cap.release()
            if cv: cv.destroyAllWindows()
            try:
                if pyautogui: pyautogui.mouseUp()
            except Exception: pass
controller=GestureController()
