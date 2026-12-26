# Practise with Margaret

A voice prototype where an aged-care student talks to Margaret, a fictional 82-year-old with mild memory loss who does not want a shower.

## Run it
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # then add your own Groq API key
.venv/bin/python -m uvicorn app:app --port 8765
```
Open http://localhost:8765 in Safari, Chrome or Edge and allow the microphone.

## Files
| File | What it does |
|---|---|
| `margaret.py` | Safety check, trust, memory, Margaret's prompt, feedback |
| `llm.py` | The call to the AI, error handling and cost |
| `app.py` | Web server |
| `static/index.html` | The page: microphone, Margaret's voice, transcript, trainer view |
| `tests/` | Tests with a fake AI: `.venv/bin/python -m pytest` |
| `scripts/try_students.py` | Patient, rushed and distressed students against the real AI |

Built with the help of an AI coding assistant (Claude). No real student or resident data is used.
