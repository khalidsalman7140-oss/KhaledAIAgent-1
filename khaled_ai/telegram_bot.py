"""Telegram Bot API polling with strict sender allow-list and explicit media transfer."""
import json, logging, os, threading, time, urllib.parse, urllib.request, mimetypes
from pathlib import Path
from .config import ROOT
log=logging.getLogger(__name__)

class TelegramService:
    def __init__(self,handle_text,status=lambda s:None):
        self.handle_text=handle_text; self.status=status; self.stop_event=threading.Event(); self.thread=None
        self.token=os.getenv('TELEGRAM_BOT_TOKEN','').strip()
        self.allowed={x.strip() for x in os.getenv('TELEGRAM_ALLOWED_USER_IDS',os.getenv('TELEGRAM_CHAT_ID','')).split(',') if x.strip()}
        self.offset=0; self._started=False
    def configured(self): return bool(self.token and self.allowed)
    def start(self):
        if not self.configured(): self.status('Telegram غير مهيأ: أضف التوكن ومعرّف المستخدم الرقمي المصرح به إلى .env'); return False
        if self.thread and self.thread.is_alive(): self.status('Telegram يعمل بالفعل.'); return True
        self.stop_event.clear(); self.thread=threading.Thread(target=self._loop,daemon=True,name='KhaledTelegram'); self.thread.start(); return True
    def stop(self): self.stop_event.set(); return True
    def _api(self,method,data=None):
        url=f'https://api.telegram.org/bot{self.token}/{method}'
        body=urllib.parse.urlencode(data or {}).encode() if data is not None else None
        req=urllib.request.Request(url,data=body)
        with urllib.request.urlopen(req,timeout=35) as r: result=json.loads(r.read().decode('utf-8'))
        if not result.get('ok'): raise RuntimeError(f'Telegram API error in {method}')
        return result.get('result')
    def _send(self,chat,text):
        try:
            text=str(text or 'انتهى الطلب دون نص نتيجة.')
            media=None
            for line in text.splitlines():
                if line.startswith('MEDIA_PATH: '): media=Path(line[len('MEDIA_PATH: '):].strip()); break
            clean='\n'.join(x for x in text.splitlines() if not x.startswith('MEDIA_PATH: ')).strip()
            if clean: self._api('sendMessage',{'chat_id':chat,'text':clean[:4000]})
            if media:
                if media.is_file() and media.stat().st_size > 45*1024*1024: self._api('sendMessage',{'chat_id':chat,'text':'الملف أكبر من حد الإرسال الآمن الحالي (45 ميغابايت). احتفظت به محليًا.'})
                elif media.is_file(): self._send_file(chat,media)
                else: self._api('sendMessage',{'chat_id':chat,'text':f'الملف غير موجود للإرسال: {media}'})
        except Exception: log.exception('Telegram send failed')
    def _send_file(self,chat,path):
        # Telegram's multipart upload; media stays local until explicitly requested.
        boundary='----KhaledAIFormBoundary7MA4YWxkTrZu0gW'
        mime=mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        body=(f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'
              f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{path.name}"\r\nContent-Type: {mime}\r\n\r\n').encode()+path.read_bytes()+f'\r\n--{boundary}--\r\n'.encode()
        req=urllib.request.Request(f'https://api.telegram.org/bot{self.token}/sendDocument',data=body,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
        with urllib.request.urlopen(req,timeout=60) as r: result=json.loads(r.read().decode())
        if not result.get('ok'): raise RuntimeError('Telegram rejected file upload')
    def _download_incoming(self,msg,chat):
        doc=msg.get('document') or msg.get('video') or msg.get('audio') or msg.get('voice')
        if doc:
            file_id=doc.get('file_id'); raw_name=doc.get('file_name') or ('voice.ogg' if msg.get('voice') else 'telegram_upload.bin')
            size=int(doc.get('file_size') or 0)
        elif msg.get('photo'):
            photo=msg['photo'][-1]; file_id=photo.get('file_id'); raw_name=f"telegram_photo_{int(time.time())}.jpg"; size=int(photo.get('file_size') or 0)
        else: return None
        name=Path(str(raw_name)).name
        if not name or name in ('.','..'): name='telegram_upload.bin'
        if size>20*1024*1024: self._api('sendMessage',{'chat_id':chat,'text':'تم رفض الملف: الحد المسموح 20 ميغابايت.'}); return None
        meta=self._api('getFile',{'file_id':file_id}); file_path=meta.get('file_path')
        if not file_path or '..' in Path(file_path).parts: raise RuntimeError('Invalid Telegram file path')
        req=urllib.request.Request(f'https://api.telegram.org/file/bot{self.token}/{file_path}')
        with urllib.request.urlopen(req,timeout=45) as r: data=r.read(20*1024*1024+1)
        if len(data)>20*1024*1024: raise RuntimeError('Incoming file exceeds size limit')
        inbox=ROOT/'inbox'; inbox.mkdir(parents=True,exist_ok=True)
        dest=(inbox/f'{int(time.time())}_{name}').resolve()
        if inbox.resolve() not in dest.parents: raise RuntimeError('Unsafe incoming filename')
        dest.write_bytes(data)
        self._api('sendMessage',{'chat_id':chat,'text':f'حُفظ الملف الوارد دون تشغيله: {dest}'})
        return dest
    def _loop(self):
        self.status('Telegram: جارٍ الاتصال...')
        while not self.stop_event.is_set():
            try:
                updates=self._api('getUpdates',{'timeout':25,'offset':self.offset,'allowed_updates':json.dumps(['message'])}) or []
                for update in updates:
                    self.offset=max(self.offset,int(update['update_id'])+1)
                    msg=update.get('message') or {}; chat=msg.get('chat',{}).get('id'); sender=str(msg.get('from',{}).get('id',''))
                    if not chat: continue
                    if sender not in self.allowed:
                        log.warning('Rejected Telegram sender %s',sender); continue
                    if any(msg.get(k) for k in ('document','photo','video','audio','voice')):
                        try: self._download_incoming(msg,chat)
                        except Exception as e: self._api('sendMessage',{'chat_id':chat,'text':f'تعذر استقبال الملف: {e}'})
                        continue
                    text=(msg.get('text') or '').strip()
                    if not text: continue
                    try: answer=self.handle_text(text,source='telegram')
                    except Exception as e: log.exception('Telegram command failed'); answer=f'فشل تنفيذ الطلب: {e}'
                    self._send(chat,answer)
            except Exception as e:
                log.warning('Telegram polling error: %s',e); self.status(f'Telegram: تعذر الاتصال ({e})'); self.stop_event.wait(3)
        self.status('Telegram: متوقف')
