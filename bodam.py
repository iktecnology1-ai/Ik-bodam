"""
BODAM - single-file Python + C++ desktop app
Run: python bodam.py
Optional: if a C++ compiler (g++) is installed, BODAM builds and uses its tiny native text helper.
No HTML or JavaScript is used.
"""

import os
import sys
import ctypes
import tempfile
import subprocess
import threading
import json
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import scrolledtext, messagebox

APP_NAME = "BODAM"

CPP_SOURCE = r"""
#include <cstring>
#include <cctype>
extern "C" {
    int bodam_text_length(const char* s) {
        return s ? (int)std::strlen(s) : 0;
    }
    void bodam_make_upper(const char* input, char* output, int capacity) {
        if (!output || capacity <= 0) return;
        int i = 0;
        if (input) {
            for (; input[i] && i < capacity - 1; ++i)
                output[i] = (char)std::toupper((unsigned char)input[i]);
        }
        output[i] = '\0';
    }
}
"""

class NativeEngine:
    def __init__(self):
        self.lib = None
        self.status = "Python engine active"
        self._try_build()

    def _try_build(self):
        compiler = "g++"
        try:
            subprocess.run([compiler, "--version"], capture_output=True, check=True)
            folder = tempfile.mkdtemp(prefix="bodam_")
            source = os.path.join(folder, "bodam_engine.cpp")
            library = os.path.join(folder, "bodam_engine.dll" if os.name == "nt"
                                   else "libbodam_engine.dylib" if sys.platform == "darwin"
                                   else "libbodam_engine.so")
            with open(source, "w", encoding="utf-8") as f:
                f.write(CPP_SOURCE)
            command = ([compiler, "-shared", "-O2", "-o", library, source]
                       if os.name == "nt" else
                       [compiler, "-shared", "-fPIC", "-O2", "-o", library, source])
            subprocess.run(command, capture_output=True, check=True)
            self.lib = ctypes.CDLL(library)
            self.lib.bodam_text_length.argtypes = [ctypes.c_char_p]
            self.lib.bodam_text_length.restype = ctypes.c_int
            self.status = "Python + C++ engines active"
        except Exception:
            self.status = "Python engine active (C++ compiler not found)"

    def process(self, text):
        if self.lib:
            try:
                raw = text.encode("utf-8")
                size = self.lib.bodam_text_length(raw)
                return f"Message received ({size} bytes)."
            except Exception:
                pass
        return f"Message received ({len(text)} characters)."


class BodamApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        # Portrait phone-sized layout (approx. 390 x 780 logical pixels)
        self.root.geometry("390x780")
        self.root.minsize(320, 560)
        self.root.configure(bg="#080d18")
        self.engine = NativeEngine()
        self.groq_api_key = ""
        self.groq_model = "llama-3.3-70b-versatile"
        self._build_ui()
        self._add_message("BODAM", "Hello! Main BODAM hoon. Aap kya karna chahte hain?")

    def _build_ui(self):
        header = tk.Frame(self.root, bg="#101b2d", padx=18, pady=14)
        header.pack(fill="x")
        top_line = tk.Frame(header, bg="#101b2d")
        top_line.pack(fill="x")
        tk.Label(top_line, text="BODAM", bg="#101b2d", fg="#58d9ff",
                 font=("Arial", 22, "bold")).pack(side="left")
        tk.Button(
            top_line, text="SETTINGS", command=self.open_settings,
            bg="#18263b", fg="#d9efff", activebackground="#243a55",
            activeforeground="white", relief="flat", padx=10, pady=7,
            font=("Arial", 9, "bold")
        ).pack(side="right")

        self.chat = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, state="disabled",
            bg="#080d18", fg="#e8f2ff", insertbackground="white",
            font=("Arial", 12), padx=14, pady=14, relief="flat"
        )
        self.chat.pack(fill="both", expand=True, padx=12, pady=12)
        self.chat.tag_config("bot", foreground="#58d9ff", font=("Arial", 11, "bold"))
        self.chat.tag_config("user", foreground="#9de7b2", font=("Arial", 11, "bold"))
        self.chat.tag_config("body", foreground="#e8f2ff")

        bottom = tk.Frame(self.root, bg="#101b2d", padx=10, pady=10)
        bottom.pack(fill="x", side="bottom")
        self.entry = tk.Entry(
            bottom, bg="#18263b", fg="white", insertbackground="white",
            relief="flat", font=("Arial", 12)
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=12, padx=(0, 8))
        self.entry.bind("<Return>", lambda event: self.send())
        tk.Button(
            bottom, text="SEND", command=self.send,
            bg="#087da8", fg="white", activebackground="#0a9bcf",
            activeforeground="white", relief="flat", padx=18, pady=10,
            font=("Arial", 10, "bold")
        ).pack(side="right")
        self.entry.focus_set()

    def _add_message(self, sender, message):
        self.chat.configure(state="normal")
        tag = "user" if sender == "YOU" else "bot"
        self.chat.insert(tk.END, sender + "\n", tag)
        self.chat.insert(tk.END, message + "\n\n", "body")
        self.chat.configure(state="disabled")
        self.chat.see(tk.END)

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("BODAM Settings")
        win.geometry("340x290")
        win.configure(bg="#101b2d")
        win.resizable(False, False)
        tk.Label(win, text="SETTINGS", bg="#101b2d", fg="#58d9ff",
                 font=("Arial", 17, "bold")).pack(anchor="w", padx=18, pady=(18, 12))
        tk.Label(win, text="Groq API Key", bg="#101b2d", fg="#e8f2ff",
                 font=("Arial", 10, "bold")).pack(anchor="w", padx=18)
        key_entry = tk.Entry(win, show="*", bg="#18263b", fg="white",
                             insertbackground="white", relief="flat", font=("Arial", 11))
        key_entry.pack(fill="x", padx=18, pady=(6, 12), ipady=9)
        if self.groq_api_key:
            key_entry.insert(0, self.groq_api_key)
        tk.Label(win, text="Groq model", bg="#101b2d", fg="#e8f2ff",
                 font=("Arial", 10, "bold")).pack(anchor="w", padx=18)
        model_entry = tk.Entry(win, bg="#18263b", fg="white",
                               insertbackground="white", relief="flat", font=("Arial", 11))
        model_entry.pack(fill="x", padx=18, pady=(6, 10), ipady=8)
        model_entry.insert(0, self.groq_model)
        tk.Label(win, text="Key stays in app memory only; it is not saved to a file.",
                 bg="#101b2d", fg="#9aacc4", wraplength=300,
                 font=("Arial", 8)).pack(anchor="w", padx=18, pady=(0, 12))

        def save_settings():
            self.groq_api_key = key_entry.get().strip()
            self.groq_model = model_entry.get().strip() or "llama-3.3-70b-versatile"
            win.destroy()
            self._add_message("BODAM", "Groq settings saved for this session.")

        tk.Button(win, text="SAVE SETTINGS", command=save_settings,
                  bg="#087da8", fg="white", activebackground="#0a9bcf",
                  relief="flat", font=("Arial", 10, "bold"),
                  padx=14, pady=9).pack(pady=2)

    def _groq_request(self, message):
        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": "You are BODAM, a helpful AI assistant. Reply clearly and naturally."},
                {"role": "user", "content": message}
            ],
            "temperature": 0.7,
            "max_tokens": 800
        }
        request = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.groq_api_key,
                "Content-Type": "application/json"
            },
            method="POST"
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"].strip()

    def send(self):
        message = self.entry.get().strip()
        if not message:
            return
        self.entry.delete(0, tk.END)
        self._add_message("YOU", message)

        if not self.groq_api_key:
            self._add_message(
                "BODAM",
                "Groq AI connect karne ke liye SETTINGS mein apni Groq API key add karein. "
                "Key ke bina abhi AI chat available nahi hai."
            )
            return

        self._add_message("BODAM", "Soch raha hoon...")
        def worker():
            try:
                answer = self._groq_request(message)
            except urllib.error.HTTPError as e:
                try:
                    detail = e.read().decode("utf-8")[:300]
                except Exception:
                    detail = str(e)
                answer = "Groq API error: " + detail
            except Exception as e:
                answer = "Connection error: " + str(e)
            self.root.after(0, lambda: self._add_message("BODAM", answer))
        threading.Thread(target=worker, daemon=True).start()


def main():
    root = tk.Tk()
    BodamApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
