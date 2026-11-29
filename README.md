# BODAM 10.6 — Python + C++ (No HTML)

This project contains **no HTML, CSS, or JavaScript**.

## What it is
- Python runs BODAM's console chat and connects to Gemini.
- C++ provides a small native text-cleaning helper.
- The C++ helper is optional; Python has a fallback.
- This is a starter project, not a trained language model or finished Android app.

## Install
```bash
python -m pip install -r requirements.txt
```

Set your Gemini key as an environment variable called `GEMINI_API_KEY`.
Never paste API keys into source code or upload them to GitHub.

Linux/macOS:
```bash
export GEMINI_API_KEY="YOUR_KEY"
```
Windows PowerShell:
```powershell
$env:GEMINI_API_KEY="YOUR_KEY"
```

## Build the C++ helper (optional)
Install CMake and a C++17 compiler:
```bash
cmake -S . -B build
cmake --build build --config Release
```

## Run
```bash
python main.py
```
Type `exit` to quit.

## Android note
The Python part can run in a compatible Android Python environment. Building/loading
the C++ shared library depends on Android compiler/NDK support. This source project
is not yet an APK.

## GitHub
Upload all files and folders while preserving their structure. Do not upload API keys,
`.env` files, or build output.

## Not implemented yet
Voice interface, avatar, login, persistent memory, Android device controls, and APK
packaging are future tasks. This version is a console assistant starter.
