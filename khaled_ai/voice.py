"""Optional speech I/O. Requires SpeechRecognition + PyAudio and pyttsx3."""
import threading, logging
log=logging.getLogger(__name__)
class VoiceService:
    def __init__(self,on_text,status_callback=lambda s:None,wake_phrase="يا خالد"):
        self.on_text=on_text; self.status=status_callback; self.wake_phrase=wake_phrase; self._stop=threading.Event(); self._thread=None; self._engine=None
    def speak(self,text):
        try:
            import pyttsx3
            if self._engine is None: self._engine=pyttsx3.init()
            self._engine.say(str(text)); self._engine.runAndWait(); return True
        except Exception as e: log.warning("TTS unavailable: %s",e); return False
    def start(self):
        if self._thread and self._thread.is_alive(): return
        self._stop.clear(); self._thread=threading.Thread(target=self._listen_loop,daemon=True); self._thread.start()
    def stop(self): self._stop.set()
    def _listen_loop(self):
        try:
            import speech_recognition as sr
            recognizer=sr.Recognizer()
            with sr.Microphone() as source:
                self.status("يستمع للصوت — قل يا خالد")
                recognizer.adjust_for_ambient_noise(source,duration=0.6)
                while not self._stop.is_set():
                    try:
                        audio=recognizer.listen(source,timeout=2,phrase_time_limit=8)
                        try: text=recognizer.recognize_google(audio,language="ar-YE")
                        except sr.UnknownValueError:
                            try: text=recognizer.recognize_google(audio,language="en-US")
                            except Exception: continue
                        text=text.strip()
                        wake_words=(self.wake_phrase, "ياخالد", "hey khaled", "okay khaled", "ok khaled")
                        matched=next((word for word in wake_words if word.lower() in text.lower()), None)
                        if matched:
                            command=text[text.lower().find(matched.lower())+len(matched):].strip(" ،,:؛")
                            self.status("تم اكتشاف كلمة التنبيه")
                            self.on_text(command or "__WAKE__")
                    except sr.WaitTimeoutError: continue
                    except Exception as e: log.warning("Speech recognition issue: %s",e)
        except Exception as e:
            self.status("الصوت غير متاح: تحقق من الميكروفون وثبّت SpeechRecognition وPyAudio")
            log.warning("Voice service failed to start: %s",e)
