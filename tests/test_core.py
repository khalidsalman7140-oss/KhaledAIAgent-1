import tempfile, unittest
from pathlib import Path
from khaled_ai.project_builder import safe_name, parse_response, BuildError
from khaled_ai.storage import Storage
from khaled_ai.windows_tools import open_website, ToolError
from khaled_ai.telegram_bot import TelegramService

class CoreTests(unittest.TestCase):
    def test_safe_name(self):
        self.assertEqual(safe_name('../My Website!'),'my-website')
        self.assertTrue(safe_name('!!!'))
    def test_parse_json(self):
        obj=parse_response('{"project_name":"demo","files":[{"path":"README.md","content":"hi"}]}')
        self.assertEqual(obj['project_name'],'demo')
    def test_reject_bad_json(self):
        with self.assertRaises(BuildError): parse_response('not json')
    def test_parse_response_rejects_oversized_file_count(self):
        import json
        obj={'project_name':'x','files':[{'path':f'{i}.txt','content':'x'} for i in range(81)]}
        with self.assertRaises(BuildError): parse_response(json.dumps(obj))
    def test_parse_response_rejects_non_text_content(self):
        import json
        with self.assertRaises(BuildError): parse_response(json.dumps({'project_name':'x','files':[{'path':'x.py','content':None}]}))
    def test_url_validation_does_not_open_invalid_url(self):
        with self.assertRaises(ToolError): open_website('javascript:alert(1)')
    def test_telegram_requires_token_and_allowlist(self):
        import os
        old={k:os.environ.get(k) for k in ('TELEGRAM_BOT_TOKEN','TELEGRAM_ALLOWED_USER_IDS','TELEGRAM_CHAT_ID')}
        try:
            os.environ.pop('TELEGRAM_BOT_TOKEN',None); os.environ.pop('TELEGRAM_ALLOWED_USER_IDS',None); os.environ.pop('TELEGRAM_CHAT_ID',None)
            service=TelegramService(lambda text,source='telegram':'ok')
            self.assertFalse(service.configured())
        finally:
            for k,v in old.items():
                if v is None: os.environ.pop(k,None)
                else: os.environ[k]=v
    def test_storage(self):
        with tempfile.TemporaryDirectory() as d:
            s=Storage(Path(d)/'test.sqlite3'); s.log('test','ok')
            self.assertEqual(s.recent(1)[0][1:3],('test','ok'))

if __name__=='__main__': unittest.main()
