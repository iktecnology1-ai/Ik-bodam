# IK Bodam

An AI voice assistant by IK Technology, built with Python, C++, HTML and JavaScript, powered by the Groq API.

**Live web app:** https://iktecnology1-ai.github.io/Ik-bodam/

## Features

- Voice input and spoken replies
- Chat powered by Groq AI (Llama and other models)
- Saved chat history with search
- Settings for name, personality, reply language, reply length and voice
- Offline engine for time, date, greetings and math

## Files

- `index.html` - Web app (HTML + JavaScript)
- `main.py` - Android/desktop app (Python + Kivy)
- `bodam_engine.cpp` - Fast local engine (C++)

## Run the Python app (Pydroid 3)

```
pip install kivy plyer
```

Keep `main.py` and `bodam_engine.cpp` in the same folder, run `main.py`, then add your Groq API key in Settings.

## API key

Get a free key at https://console.groq.com/keys. The key is stored only on your device and is never part of this repository.

## License

Copyright (c) 2026 IK Technology. All rights reserved.
