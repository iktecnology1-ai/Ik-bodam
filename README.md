# BODAM 10.6 — GitHub starter project

A mobile-friendly voice assistant interface with a **Python FastAPI backend** and a small **C++ text-preparation core**. The frontend is based on the user's existing BODAM voice-assistant HTML design.

## Important architecture note

GitHub Pages hosts static files only. It cannot run Python or compile/run C++. Upload this repository to GitHub, publish `frontend/` with GitHub Pages, and deploy the Python API separately on a Python-capable host. The C++ helper is compiled on the backend host (or locally) and used by Python when present. The Gemini API key stays in the backend host's environment variables — never in `index.html`, GitHub, or the browser.

## 1. Run the backend locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux/Android terminal: source .venv/bin/activate
pip install -r requirements.txt
```

Set `GEMINI_API_KEY` in your terminal environment (or your hosting dashboard). Then run:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Health check: `http://127.0.0.1:8000/health`

## 2. Compile the optional C++ helper

```bash
cmake -S cpp -B cpp/build
cmake --build cpp/build --config Release
```

Copy the resulting executable to `cpp/bodam_core` (Linux/macOS) or adjust `CPP_BIN` in `backend/main.py` for your platform. If it is not present, Python automatically uses its own safe whitespace normalizer.

## 3. Publish the website on GitHub Pages

1. Upload the contents of this project to your GitHub repository.
2. In **Settings → Pages**, choose **Deploy from a branch**.
3. Select your branch and `/frontend` folder if GitHub Pages offers it; otherwise move `frontend/index.html` to the repository root or use a GitHub Actions Pages workflow.
4. Open the published website, open the menu → Settings, and enter your deployed backend URL (for example `https://your-service.example.com`).

## 4. Deploy the API

Deploy this repository on a Python web host. Use the start command:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

Add these environment variables in the host dashboard:

- `GEMINI_API_KEY`: your Google AI Studio API key
- `ALLOWED_ORIGINS`: exact GitHub Pages origin, e.g. `https://YOURNAME.github.io`

Do not commit `.env` or a real API key.

## Included features

- Existing BODAM mobile voice UI retained
- Browser speech recognition and speech playback where supported
- Hindi/English voice language settings
- Browser-side quick actions for supported links (YouTube, Maps, search, dialer)
- Python API proxy so provider keys are not exposed in the website
- C++ text preprocessing helper with Python fallback
- `/health` endpoint and API docs at `/docs`

## Honest limitations

- This is an application starter, not a newly trained foundation model. The AI responses come from the Gemini model selected on the backend request.
- The C++ file is a preprocessing helper, not a neural-network model.
- A GitHub Pages URL alone will not make the Python API live. The backend must be deployed separately and its URL saved in BODAM Settings.
- Browser voice features vary by browser and require HTTPS and microphone permission.
- A webpage cannot silently control the whole Android phone. Opening apps or the dialer is browser/Android dependent and requires user confirmation.
