# Architecture

- Presentation: Tkinter desktop GUI.
- Command routing: deterministic allow-listed phrases; unsupported actions fail closed.
- Local tool adapters: Windows process launcher, clipboard-based typing, screenshots, OpenCV camera, recording and optional MediaPipe gestures.
- Model gateway: optional HTTP API client for OpenRouter or Gemini; credentials are read from `.env`.
- Project generator: constrained JSON response, path and size checks, project workspace, ZIP export. It is not a secure execution sandbox.
- Telegram bridge: long polling, explicit numeric user ID allow-list, incoming files saved without execution, outgoing artifact upload.
- Persistence: SQLite event/project records.

## Trust boundaries
The LLM output and Telegram attachments are untrusted input. They are stored under dedicated folders, never automatically executed, and generated-code tests are disabled by default. Camera/microphone/screen capture start only after explicit local or authorized Telegram commands.
