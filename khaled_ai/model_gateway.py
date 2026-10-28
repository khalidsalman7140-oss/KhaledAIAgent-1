"""Optional cloud model gateway. No API key is required for local tools."""
import json, os, urllib.request, urllib.error

class ModelError(RuntimeError): pass

class ModelGateway:
    def __init__(self):
        self.provider=os.getenv("MODEL_PROVIDER","openrouter").strip().lower()
    def available(self):
        if self.provider == "gemini": return bool(os.getenv("GEMINI_API_KEY"))
        return bool(os.getenv("OPENROUTER_API_KEY"))
    def generate(self, system_prompt, user_prompt, temperature=0.2):
        if self.provider == "gemini": return self._gemini(system_prompt,user_prompt,temperature)
        return self._openrouter(system_prompt,user_prompt,temperature)
    def _post(self,url,payload,headers):
        req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={**headers,"Content-Type":"application/json"},method="POST")
        try:
            with urllib.request.urlopen(req,timeout=90) as r: data=json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail=e.read().decode("utf-8",errors="replace")[:1000]
            raise ModelError(f"Model API HTTP {e.code}: {detail}") from e
        except Exception as e: raise ModelError(f"Model API request failed: {e}") from e
        return data
    def _openrouter(self,system,user,temperature):
        key=os.getenv("OPENROUTER_API_KEY")
        if not key: raise ModelError("Missing OPENROUTER_API_KEY in .env")
        model=os.getenv("OPENROUTER_MODEL","openai/gpt-4o-mini")
        data=self._post("https://openrouter.ai/api/v1/chat/completions",{"model":model,"temperature":temperature,"messages":[{"role":"system","content":system},{"role":"user","content":user}]},{"Authorization":"Bearer "+key,"HTTP-Referer":"http://localhost","X-Title":"Khaled AI"})
        try: return data["choices"][0]["message"]["content"]
        except Exception as e: raise ModelError("Unexpected OpenRouter response format") from e
    def _gemini(self,system,user,temperature):
        key=os.getenv("GEMINI_API_KEY")
        if not key: raise ModelError("Missing GEMINI_API_KEY in .env")
        model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
        url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        data=self._post(url,{"systemInstruction":{"parts":[{"text":system}]},"contents":[{"parts":[{"text":user}]}],"generationConfig":{"temperature":temperature}},{})
        try: return "".join(p.get("text","") for p in data["candidates"][0]["content"]["parts"])
        except Exception as e: raise ModelError("Unexpected Gemini response format") from e
