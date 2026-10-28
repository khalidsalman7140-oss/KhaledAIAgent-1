"""Windows desktop actions. Functions fail explicitly when unsupported."""
import os, platform, subprocess, webbrowser
from pathlib import Path

class ToolError(RuntimeError): pass

def _windows_only():
    if platform.system() != "Windows": raise ToolError("هذه الوظيفة تتطلب Windows؛ لم يتم تنفيذ أي إجراء.")

def open_notepad():
    _windows_only(); subprocess.Popen(["notepad.exe"]); return "تم طلب فتح المفكرة."

def open_calculator():
    _windows_only(); subprocess.Popen(["calc.exe"]); return "تم طلب فتح الآلة الحاسبة."

def open_app(name):
    _windows_only()
    aliases={"notepad":"notepad.exe","المفكرة":"notepad.exe","calc":"calc.exe","الحاسبة":"calc.exe","calculator":"calc.exe","explorer":"explorer.exe","الملفات":"explorer.exe","cmd":"cmd.exe","terminal":"wt.exe","powershell":"powershell.exe"}
    key=str(name).strip().lower()
    if key not in aliases: raise ToolError(f"التطبيق غير موجود في قائمة التطبيقات الآمنة: {name}")
    subprocess.Popen([aliases[key]]); return f"تم طلب فتح {name}."

def open_path(path):
    p=Path(path).expanduser().resolve()
    if not p.exists(): raise ToolError(f"المسار غير موجود: {p}")
    if platform.system()=="Windows": os.startfile(str(p))
    elif platform.system()=="Darwin": subprocess.Popen(["open",str(p)])
    else: subprocess.Popen(["xdg-open",str(p)])
    return f"تم فتح: {p}"

def type_text(text):
    _windows_only()
    try:
        import pyautogui
    except ImportError as e: raise ToolError("ثبت pyautogui لتفعيل الكتابة.") from e
    # Clipboard paste supports Arabic far better than simulated ASCII key presses.
    try:
        import pyperclip
        pyperclip.copy(str(text)); pyautogui.hotkey('ctrl','v')
    except ImportError:
        if not str(text).isascii(): raise ToolError("للكتابة العربية ثبّت pyperclip؛ لم تُكتب الرسالة.")
        pyautogui.write(str(text), interval=0.02)
    return "أُرسل النص إلى النافذة النشطة؛ تحقق بصريًا من النتيجة."

def press_hotkey(*keys):
    _windows_only()
    try: import pyautogui
    except ImportError as e: raise ToolError("ثبت pyautogui.") from e
    allowed={'ctrl','alt','shift','win','enter','esc','tab','space','f5','a','c','v','x','z','s','w'}
    normalized=[str(k).lower().strip() for k in keys]
    if not normalized or any(k not in allowed for k in normalized): raise ToolError("اختصار لوحة المفاتيح غير مسموح ضمن القائمة الآمنة.")
    pyautogui.hotkey(*normalized); return "تم إرسال اختصار لوحة المفاتيح."

def screenshot(save_path):
    try: import pyautogui
    except ImportError as e: raise ToolError("ثبت pyautogui وPillow لالتقاط الشاشة.") from e
    p=Path(save_path); p.parent.mkdir(parents=True,exist_ok=True)
    pyautogui.screenshot().save(p)
    return str(p)

def open_website(url):
    from urllib.parse import urlparse
    parsed=urlparse(str(url).strip())
    if parsed.scheme not in ("https","http") or not parsed.netloc: raise ToolError("رابط غير صالح؛ استخدم https://example.com")
    webbrowser.open(parsed.geturl()); return f"تم طلب فتح الرابط: {parsed.geturl()}"

def set_volume(action):
    _windows_only()
    try: import pyautogui
    except ImportError as e: raise ToolError("ثبت pyautogui للتحكم بالصوت.") from e
    keys={'up':'volumeup','down':'volumedown','mute':'volumemute'}
    if action not in keys: raise ToolError('عملية صوت غير معروفة')
    pyautogui.press(keys[action]); return {'up':'تم رفع الصوت.','down':'تم خفض الصوت.','mute':'تم تبديل كتم الصوت.'}[action]
