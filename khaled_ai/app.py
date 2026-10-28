import logging, threading, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from .config import ROOT, WORKSPACE_DIR
from .logging_setup import setup_logging
from .storage import Storage
from .model_gateway import ModelGateway
from .commands import CommandRouter
from .project_builder import create_project, run_python_tests, zip_project, BuildError
from .voice import VoiceService
from .telegram_bot import TelegramService
from .media_tools import media_manager, MediaError
from .gesture_control import controller as gesture_controller

class KhaledApp:
    def __init__(self,root):
        self.root=root; root.title('Khaled AI Desktop Agent'); root.geometry('1100x760'); root.minsize(850,620)
        self.storage=Storage(); self.gateway=ModelGateway()
        self.router=CommandRouter(self.storage,self.gateway,self.build_project)
        self.voice=VoiceService(self._voice_command,self._set_status)
        self.telegram=TelegramService(self._telegram_command,self._set_status)
        self.status=tk.StringVar(value='جاهز — بعض القدرات تحتاج تثبيت المتطلبات وإعداد .env')
        self._ui(); self._refresh_history(); root.protocol('WM_DELETE_WINDOW',self.close)
    def _ui(self):
        style=ttk.Style();
        try: style.theme_use('clam')
        except Exception: pass
        top=ttk.Frame(self.root,padding=14); top.pack(fill='x')
        ttk.Label(top,text='Khaled AI',font=('Segoe UI',22,'bold')).pack(side='left')
        ttk.Label(top,text='وكيل سطح مكتب — تنفيذ حقيقي مع إظهار الأخطاء',font=('Segoe UI',10)).pack(side='left',padx=18)
        self.status_label=ttk.Label(self.root,textvariable=self.status,relief='sunken',anchor='w',padding=8); self.status_label.pack(side='bottom',fill='x')
        main=ttk.Panedwindow(self.root,orient='horizontal'); main.pack(fill='both',expand=True,padx=12,pady=8)
        left=ttk.Frame(main,padding=8); right=ttk.Frame(main,padding=8); main.add(left,weight=3); main.add(right,weight=2)
        ttk.Label(left,text='الأوامر والمحادثة',font=('Segoe UI',13,'bold')).pack(anchor='w')
        self.output=tk.Text(left,wrap='word',height=20,state='disabled',font=('Segoe UI',10)); self.output.pack(fill='both',expand=True,pady=8)
        row=ttk.Frame(left); row.pack(fill='x')
        self.input=tk.Text(row,height=3,wrap='word',font=('Segoe UI',10)); self.input.pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='تنفيذ',command=self.send_command).pack(side='left',padx=6)
        quick=ttk.Frame(left); quick.pack(fill='x',pady=8)
        for label,cmd in [('اختبار المفكرة','افتح المفكرة'),('لقطة شاشة','التقط شاشة'),('صورة كاميرا','التقط صورة'),('حالة النظام','حالة النظام')]:
            ttk.Button(quick,text=label,command=lambda c=cmd:self._run(c)).pack(side='left',padx=3)
        ttk.Label(right,text='الخدمات والملفات',font=('Segoe UI',13,'bold')).pack(anchor='w')
        ttk.Button(right,text='تشغيل الاستماع الصوتي (يا خالد)',command=self.start_voice).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف الاستماع الصوتي',command=self.voice.stop).pack(fill='x',pady=4)
        ttk.Button(right,text='تشغيل Telegram',command=self.start_telegram).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف Telegram',command=self.telegram.stop).pack(fill='x',pady=4)
        ttk.Separator(right).pack(fill='x',pady=8)
        ttk.Button(right,text='بدء التحكم بإيماءات اليد',command=lambda:self._run('ابدأ التحكم باليد')).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف التحكم باليد',command=lambda:self._run('أوقف التحكم باليد')).pack(fill='x',pady=4)
        ttk.Button(right,text='بدء تسجيل الشاشة',command=lambda:self._run('ابدأ تسجيل الشاشة')).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف تسجيل الشاشة وإرسال الملف',command=lambda:self._run('أوقف تسجيل الشاشة')).pack(fill='x',pady=4)
        ttk.Button(right,text='بدء تسجيل الصوت',command=lambda:self._run('ابدأ تسجيل الصوت')).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف تسجيل الصوت',command=lambda:self._run('أوقف تسجيل الصوت')).pack(fill='x',pady=4)
        ttk.Button(right,text='إيقاف طارئ للخدمات',command=self.emergency_stop).pack(fill='x',pady=4)
        ttk.Button(right,text='فتح مجلد المشاريع',command=lambda:self._open_folder(WORKSPACE_DIR)).pack(fill='x',pady=4)
        ttk.Button(right,text='إنشاء مشروع بالذكاء الاصطناعي',command=self.ask_build).pack(fill='x',pady=4)
        ttk.Button(right,text='عرض سجل الأحداث',command=self.show_history).pack(fill='x',pady=4)
        ttk.Label(right,text='إعداد النموذج',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(18,4))
        ttk.Label(right,text=f'المزود: {self.gateway.provider}\nمفتاح API متاح: {"نعم" if self.gateway.available() else "لا — راجع .env"}\nقاعدة البيانات: data/khaled_ai.sqlite3',justify='left').pack(anchor='w')
        ttk.Label(right,text='تنبيه: الصوت والكاميرا والتحكم تعتمد على الجهاز وصلاحيات Windows والمكتبات الاختيارية.',wraplength=280).pack(anchor='w',pady=16)
    def _append(self,who,text):
        self.output.configure(state='normal'); self.output.insert('end',f'\n{who}: {text}\n'); self.output.see('end'); self.output.configure(state='disabled')
    def send_command(self):
        text=self.input.get('1.0','end').strip(); self.input.delete('1.0','end')
        if text: self._run(text)
    def _run(self,text,source='gui'):
        self._append('أنت',text); self.status.set('جارٍ التنفيذ...')
        def work():
            try:
                answer=self.router.handle(text,source)
            except Exception as exc:
                logging.exception('Command failed')
                answer=f'فشل الطلب بسبب خطأ غير متوقع: {exc}'
            self.root.after(0,lambda:(self._append('Khaled AI',answer),self.status.set('انتهى الطلب — راجع النتيجة أعلاه')))
            if source=='voice': self.voice.speak(answer)
        threading.Thread(target=work,daemon=True).start()
    def _voice_command(self,text): self.root.after(0,lambda:self._run(text,'voice'))
    def _telegram_command(self,text,source='telegram'):
        if text.startswith('/start'): return 'Khaled AI متصل. أرسل أمرًا نصيًا. الأوامر الحساسة لا تُنفذ تلقائيًا.'
        return self.router.handle(text,source='telegram')
    def _set_status(self,text): self.root.after(0,lambda:self.status.set(text))
    def start_voice(self): self.voice.start(); self.status.set('تم طلب تشغيل الاستماع؛ تحقق من سجل الحالة وصلاحية الميكروفون.')
    def start_telegram(self):
        ok=self.telegram.start()
        if ok: self.status.set('تم تشغيل خدمة Telegram في الخلفية.')
        else: messagebox.showwarning('إعداد Telegram','أضف TELEGRAM_BOT_TOKEN و TELEGRAM_ALLOWED_USER_IDS إلى .env ثم أعد التشغيل.')
    def build_project(self,request):
        if not self.gateway.available(): return 'تعذر بناء المشروع: لا يوجد مفتاح API مضبوط. أضف OPENROUTER_API_KEY أو GEMINI_API_KEY في .env.'
        project,files=create_project(request,self.gateway)
        # Static checks run without executing generated code. Executing model-generated tests is opt-in.
        import os, py_compile
        py_errors=[]
        for fp in files:
            if fp.suffix=='.py':
                try: py_compile.compile(str(fp),doraise=True)
                except Exception as exc: py_errors.append(f'{fp.name}: {exc}')
        if os.getenv('ALLOW_GENERATED_CODE_EXECUTION','false').lower()=='true':
            report=run_python_tests(project)
        else:
            report={'status':'NOT_RUN_FOR_SAFETY','reason':'لم تُشغّل اختبارات المشروع المولّد لأن الكود غير موثوق افتراضيًا. راجع الملفات ثم فعّل ALLOW_GENERATED_CODE_EXECUTION=true فقط إذا كنت تثق بالمشروع.'}
        archive=zip_project(project)
        self.storage.add_project(project.name,project)
        static='نجح فحص صياغة Python.' if not py_errors else 'أخطاء صياغة: '+'; '.join(py_errors)
        return f'أُنشئ المشروع: {project}\nعدد الملفات: {len(files)}\nفحص Python: {static}\nاختبارات المشروع: {report["status"]} — {report.get("reason", report.get("stderr", "راجع تقرير الاختبار"))}\nملف ZIP: {archive}\nلم يتم تشغيل أوامر shell تلقائيًا. راجع الكود قبل تشغيله.'
    def ask_build(self):
        win=tk.Toplevel(self.root); win.title('إنشاء مشروع'); win.geometry('520x260')
        ttk.Label(win,text='اكتب وصف الموقع أو التطبيق المطلوب:').pack(anchor='w',padx=12,pady=12)
        box=tk.Text(win,height=6,wrap='word'); box.pack(fill='both',expand=True,padx=12)
        def go():
            prompt=box.get('1.0','end').strip()
            if not prompt: return
            win.destroy(); self._run('أنشئ تطبيقًا: '+prompt)
        ttk.Button(win,text='إنشاء واختبار',command=go).pack(pady=10)
    def _open_folder(self,path):
        try:
            import os, platform, subprocess
            if platform.system()=='Windows': os.startfile(str(path))
            elif platform.system()=='Darwin': subprocess.Popen(['open',str(path)])
            else: subprocess.Popen(['xdg-open',str(path)])
        except Exception as e: messagebox.showerror('خطأ',str(e))
    def show_history(self):
        win=tk.Toplevel(self.root); win.title('سجل الأحداث'); win.geometry('760x420')
        text=tk.Text(win,wrap='word'); text.pack(fill='both',expand=True)
        for row in self.storage.recent(100): text.insert('end',f'{row[0]} | {row[1]} | {row[2]}\n\n')
        text.configure(state='disabled')
    def _refresh_history(self): pass
    def emergency_stop(self):
        try: self.voice.stop()
        except Exception: pass
        try: self.telegram.stop()
        except Exception: pass
        try: gesture_controller.stop()
        except Exception: pass
        try: media_manager.stop_screen_recording()
        except Exception: pass
        try: media_manager.stop_audio_recording()
        except Exception: pass
        self.status.set('تم طلب إيقاف الخدمات. تحقق من الحالة والسجلات.')
    def close(self):
        self.emergency_stop(); self.root.destroy()

def main():
    setup_logging(); logging.getLogger(__name__).info('Starting Khaled AI Desktop Agent')
    root=tk.Tk(); KhaledApp(root); root.mainloop()
