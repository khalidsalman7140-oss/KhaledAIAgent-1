"""Intent routing: deterministic local actions first, AI project generation on request."""
from pathlib import Path
from .config import ROOT, WORKSPACE_DIR
from .windows_tools import open_notepad, open_calculator, open_website, screenshot, type_text, open_app, set_volume, ToolError
from .camera import take_photo, CameraError

class CommandRouter:
    def __init__(self,storage,model_gateway,project_callback=None):
        self.storage=storage; self.gateway=model_gateway; self.project_callback=project_callback
    def handle(self,text,source='gui'):
        original=str(text).strip(); low=original.lower(); result=''
        if not original or original=='__WAKE__': return 'أهلًا، أنا خالد AI. كيف أساعدك؟'
        try:
            if low in ('/start','/help','مساعدة','مساعده','help'):
                result='أستطيع: افتح المفكرة/الحاسبة، اكتب في المفكرة <النص>، افتح الرابط <URL>، التقط شاشة، التقط صورة، ابدأ/أوقف تسجيل الشاشة/الصوت/الكاميرا، ابدأ/أوقف التحكم باليد، أنشئ موقعًا/تطبيقًا، حالة النظام.'
            elif any(x in low for x in ('افتح المفكرة','open notepad','شغل المفكرة')): result=open_notepad()
            elif any(x in low for x in ('افتح الآلة الحاسبة','افتح الحاسبة','open calculator')): result=open_calculator()
            elif low.startswith(('افتح التطبيق ','open app ')):
                result=open_app(original.split(' ',2)[-1])
            elif low.startswith(('افتح الرابط ','افتح موقع ','open website ')):
                url=original.split(' ',2)[-1].strip(); result=open_website(url)
            elif any(x in low for x in ('التقط شاشة','لقطة شاشة','screenshot')):
                p=ROOT/'media'/'screenshots'/'screen_latest.png'; result=f'تم التقاط الشاشة: {screenshot(p)}\nMEDIA_PATH: {p}'
            elif any(x in low for x in ('التقط صورة','افتح الكاميرا','take photo','camera photo')):
                p=ROOT/'media'/'photos'/'camera_latest.jpg'; result=f'تم التقاط الصورة: {take_photo(p)}\nMEDIA_PATH: {p}'
            elif low.startswith(('اكتب في المفكرة ','type in notepad ')):
                payload=original.split(' ',3)[-1].strip()
                open_notepad()
                import time; time.sleep(1.0)
                result=type_text(payload)
            elif any(x in low for x in ('ابدأ تسجيل الشاشة','ابدأ تسجيل الشاشه','start screen recording')):
                from .media_tools import media_manager
                p=media_manager.start_screen_recording(); result=f'بدأ تسجيل الشاشة إلى: {p}. أرسل "أوقف تسجيل الشاشة" لإنهائه.'
            elif any(x in low for x in ('أوقف تسجيل الشاشة','اوقف تسجيل الشاشة','stop screen recording')):
                from .media_tools import media_manager
                p=media_manager.stop_screen_recording(); result=f'انتهى تسجيل الشاشة: {p}\nMEDIA_PATH: {p}'
            elif any(x in low for x in ('ابدأ تسجيل الكاميرا','ابدأ تسجيل الفيديو','start camera recording','record camera video')):
                from .media_tools import media_manager
                p=media_manager.start_camera_recording(); result=f'بدأ تسجيل الكاميرا: {p}. أرسل «أوقف تسجيل الكاميرا» لإنهائه.'
            elif any(x in low for x in ('أوقف تسجيل الكاميرا','اوقف تسجيل الكاميرا','أوقف تسجيل الفيديو','stop camera recording')):
                from .media_tools import media_manager
                p=media_manager.stop_camera_recording(); result=f'انتهى تسجيل الكاميرا: {p}\nMEDIA_PATH: {p}'
            elif any(x in low for x in ('ابدأ تسجيل الصوت','start audio recording')):
                from .media_tools import media_manager
                p=media_manager.start_audio_recording(); result=f'بدأ تسجيل الصوت: {p}. أرسل "أوقف تسجيل الصوت" لإنهائه.'
            elif any(x in low for x in ('أوقف تسجيل الصوت','اوقف تسجيل الصوت','stop audio recording')):
                from .media_tools import media_manager
                p=media_manager.stop_audio_recording(); result=f'انتهى تسجيل الصوت: {p}\nMEDIA_PATH: {p}'
            elif any(x in low for x in ('ابدأ التحكم باليد','شغل التحكم باليد','start hand control')):
                from .gesture_control import controller
                result=controller.start()
            elif any(x in low for x in ('أوقف التحكم باليد','اوقف التحكم باليد','stop hand control')):
                from .gesture_control import controller
                result=controller.stop()
            elif any(x in low for x in ('ارفع الصوت','رفع الصوت','volume up')): result=set_volume('up')
            elif any(x in low for x in ('اخفض الصوت','خفض الصوت','volume down')): result=set_volume('down')
            elif any(x in low for x in ('اكتم الصوت','كتم الصوت','mute volume')): result=set_volume('mute')
            elif low in ('حالة النظام','status','الحالة'):
                from .gesture_control import controller
                from .media_tools import media_manager
                result=(f'Khaled AI جاهز. Windows: يتطلب Windows للتنفيذ الفعلي. مجلد المشاريع: {WORKSPACE_DIR}. '
                        f'مزود النموذج: {self.gateway.provider}. API مضبوط: {self.gateway.available()}. '
                        f'التحكم باليد يعمل: {controller.running()}.')
            elif any(x in low for x in ('ابنِ موقع','ابني موقع','أنشئ موقع','أنشئ تطبيق','ابن تطبيق','build a website','create an app','build an app','أنشئ نظام','أنشئ مشروع','ابن لي')):
                if not self.project_callback: result='ميزة بناء المشاريع غير متاحة حاليًا.'
                else: result=self.project_callback(original)
            elif low.startswith(('سؤال:','اسأل النموذج:','ask ai:')):
                if not self.gateway.available(): result='لا يوجد مفتاح API مضبوط. أضف OPENROUTER_API_KEY أو GEMINI_API_KEY إلى .env.'
                else: result=self.gateway.generate('أجب بالعربية باختصار ووضوح. لا تدّعِ تنفيذ إجراءات على الكمبيوتر. أنت مساعد نصي فقط هنا.',original,temperature=.3)
            else:
                result='لم أنفذ الطلب لأنني لم أجد أداة آمنة مطابقة. استخدم «مساعدة» لعرض الأوامر المدعومة. للأسئلة العامة اكتب «سؤال: ...». لا أزعم تنفيذ أمر غير مدعوم.'
        except (ToolError,CameraError,Exception) as e:
            result=f'لم يكتمل التنفيذ: {e}'
        self.storage.log(source, f'{original} => {result}')
        return result
