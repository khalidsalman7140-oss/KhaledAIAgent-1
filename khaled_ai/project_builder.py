"""AI-assisted project generator. Generated files are constrained to a dedicated workspace."""
import json, re, subprocess, sys, zipfile
from pathlib import Path
from .config import WORKSPACE_DIR
from .model_gateway import ModelGateway, ModelError

SYSTEM = "You are a senior software engineer. Return ONLY valid JSON, no markdown, schema: {project_name:safe-name, files:[{path:relative/path, content:complete file text}]}. Create a small coherent project matching the user request. Include README, dependency manifest and tests where practical. Never include secrets, credentials, telemetry, obfuscated code, persistence tricks, or destructive commands. Do not use absolute paths or .. path segments. Do not claim it was run or tested. Keep under 80 files and each file under 1 MiB. Prefer complete minimal implementation over fake buttons and placeholders."
class BuildError(RuntimeError): pass

def safe_name(name):
    name=re.sub(r'[^A-Za-z0-9_-]+','-',name).strip('-_').lower()
    return name[:60] or 'generated-project'

def parse_response(raw):
    raw=raw.strip()
    if raw.startswith('```'):
        raw=re.sub(r'^```(?:json)?\s*','',raw); raw=re.sub(r'\s*```$','',raw)
    start=raw.find('{'); end=raw.rfind('}')
    if start<0 or end<start: raise BuildError('النموذج لم يرجع JSON صالحًا.')
    try: obj=json.loads(raw[start:end+1])
    except json.JSONDecodeError as e: raise BuildError(f'JSON غير صالح: {e}') from e
    if not isinstance(obj.get('files'),list) or not obj['files']: raise BuildError('الاستجابة لا تحتوي ملفات مشروع.')
    if len(obj['files']) > 80: raise BuildError('رفض المشروع: تجاوز الحد الأقصى وهو 80 ملفًا.')
    for item in obj['files']:
        if not isinstance(item,dict) or not isinstance(item.get('path'),str) or not isinstance(item.get('content'),str): raise BuildError('تعريف ملف غير صالح.')
        if len(item['content'].encode('utf-8')) > 1_000_000: raise BuildError('رفض ملف يتجاوز 1 ميغابايت.')
    return obj

def create_project(request, gateway=None):
    gateway=gateway or ModelGateway()
    raw=gateway.generate(SYSTEM,request,temperature=0.15)
    obj=parse_response(raw)
    name=safe_name(str(obj.get('project_name','generated-project')))
    project=(WORKSPACE_DIR/name).resolve()
    if WORKSPACE_DIR.resolve() not in project.parents: raise BuildError('مسار المشروع غير آمن.')
    project.mkdir(parents=True,exist_ok=True)
    written=[]
    for item in obj['files']:
        rel=Path(str(item.get('path','')))
        if rel.is_absolute() or '..' in rel.parts or not rel.parts: raise BuildError(f'مسار ملف مرفوض: {rel}')
        dest=(project/rel).resolve()
        if project not in dest.parents: raise BuildError(f'مسار ملف خارج المشروع: {rel}')
        content=item.get('content','')
        if not isinstance(content,str): raise BuildError(f'محتوى الملف ليس نصًا: {rel}')
        dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(content,encoding='utf-8'); written.append(dest)
    return project,written

def run_python_tests(project):
    """Runs unittest discovery inside project; does not execute arbitrary model-suggested shell commands."""
    tests=project/'tests'
    if not tests.exists(): return {'status':'SKIPPED','reason':'لا يوجد مجلد tests في المشروع المنشأ.'}
    proc=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=project,capture_output=True,text=True,timeout=60)
    return {'status':'PASS' if proc.returncode==0 else 'FAIL','returncode':proc.returncode,'stdout':proc.stdout[-6000:],'stderr':proc.stderr[-6000:]}

def zip_project(project):
    dest=project.with_suffix('.zip')
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        for p in project.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and '.env' not in p.name:
                z.write(p,p.relative_to(project.parent))
    return dest
