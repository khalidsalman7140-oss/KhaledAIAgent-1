"""Non-invasive diagnostics; does not access microphone/camera or execute OS actions."""
import importlib.util, platform, sys
from pathlib import Path
from khaled_ai.config import ROOT
from khaled_ai.model_gateway import ModelGateway

def main():
    print('Khaled AI health check')
    print('Python:',sys.version.split()[0]); print('OS:',platform.platform()); print('Root app.py:',(ROOT/'app.py').exists())
    for mod in ('tkinter','speech_recognition','pyaudio','pyttsx3','pyautogui','pyperclip','PIL','cv2','mediapipe','mss','numpy','sounddevice','soundfile'):
        print(f'{mod}:', 'available' if importlib.util.find_spec(mod) else 'not installed (optional)' if mod!='tkinter' else 'MISSING')
    g=ModelGateway(); print('Model provider:',g.provider); print('API key configured:',g.available())
    print('Workspace:',ROOT/'workspace'); print('No microphone, camera, Telegram, or API call was tested by this diagnostic.')
if __name__=='__main__': main()
