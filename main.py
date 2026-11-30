# IK Bodam - AI Assistant (Python + C++)
# IK Technology
# Pydroid 3:  pip install kivy plyer   -> main.py aur bodam_engine.cpp ek hi folder me rakho

import os, json, time, threading, subprocess, shutil, ast, operator, datetime, re, math
import urllib.request, urllib.error

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle, Ellipse
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(HERE, 'bodam_settings.json')
HISTORY_FILE = os.path.join(HERE, 'bodam_history.json')


def hexc(h, a=1):
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


BG, CARD, CARD2 = hexc('0b0816'), hexc('1a1433'), hexc('241b47')
ACCENT, GREEN, RED = hexc('8b5cf6'), hexc('16a34a'), hexc('b91c1c')
TEXT, MUTED, ORANGE, LIME = hexc('ffffff'), hexc('a59cc9'), hexc('f59e0b'), hexc('4ade80')

DEFAULTS = {
    'name': 'Bodam', 'personality': 'Dost', 'language': 'Auto', 'provider': 'Gemini',
    'gemini_key': '', 'gemini_model': 'gemini-2.5-flash',
    'groq_key': '', 'groq_model': 'llama-3.3-70b-versatile',
    'voice_reply': True, 'listen_on_open': False,
}

PERSONALITIES = {
    'Dost': 'Tum ek friendly dost ki tarah casual Hinglish me baat karte ho, thoda mazaak bhi.',
    'Caring': 'Tum warm aur caring ho, pyaar aur dhyan se baat karte ho, support karte ho.',
    'Teacher': 'Tum patient teacher ho, cheezein simple examples ke saath samjhate ho.',
    'Coder': 'Tum expert programmer ho (Python, C++, JS). Clean aur short code dete ho.',
    'Professional': 'Tum professional aur to-the-point ho.',
}

LANGS = {
    'Auto': 'User jis language me baat kare usi me jawab do.',
    'Hinglish': 'Hamesha Hinglish (Roman Hindi + English) me jawab do.',
    'English': 'Always reply in English.',
    'Hindi': 'Hamesha Hindi me jawab do (Roman script me).',
}


# ---------------- storage ----------------
def load_json(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception as e:
        print('save error', e)


# ---------------- Python fallback engine ----------------
GREETS = {'hi', 'hii', 'hello', 'helo', 'hey', 'namaste', 'salam', 'yo'}
INTENTS = {'GREET', 'TIME', 'DATE', 'CLEAR', 'MATH', 'CHAT'}


def py_clean(t):
    return ' '.join(t.split())


def is_math(s):
    ok = set('0123456789.+-*/%^() ')
    return bool(s) and set(s) <= ok and any(c.isdigit() for c in s) and any(c in '+-*/%^' for c in s)


def py_intent(t):
    l = py_clean(t).lower().strip(' ?!.=')
    if l in GREETS:
        return 'GREET'
    if l == 'time' or any(k in l for k in ('time kya', 'kitne baje', 'what time', 'time batao', 'current time')):
        return 'TIME'
    if l == 'date' or any(k in l for k in ('aaj ki date', 'date kya', 'tarikh', 'what is the date', 'today date')):
        return 'DATE'
    if l in ('clear', 'clear chat', 'new chat', 'chat saaf karo'):
        return 'CLEAR'
    if is_math(l):
        return 'MATH'
    return 'CHAT'


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def py_calc(expr):
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 1000:
                raise ValueError
            return OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.operand))
        raise ValueError
    try:
        v = ev(ast.parse(expr.strip(' ?!.=').replace('^', '**'), mode='eval').body)
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        return f'{v:.10g}' if isinstance(v, float) else str(v)
    except Exception:
        return None


# ---------------- C++ engine bridge ----------------
class CppEngine:
    def __init__(self, on_ready=None):
        self.bin = None
        self.status = 'C++ engine: checking...'
        self.on_ready = on_ready
        threading.Thread(target=self._setup, daemon=True).start()

    def _setup(self):
        src = os.path.join(HERE, 'bodam_engine.cpp')
        exe = os.path.join(os.path.expanduser('~'), 'bodam_engine')
        for c in (os.path.join(HERE, 'bodam_engine'), exe):
            if self._try(c):
                break
        else:
            comp = next((shutil.which(x) for x in ('clang++', 'g++', 'c++') if shutil.which(x)), None)
            if comp and os.path.isfile(src):
                try:
                    subprocess.run([comp, '-O2', '-std=c++17', src, '-o', exe],
                                   capture_output=True, timeout=180, check=True)
                    os.chmod(exe, 0o755)
                    self._try(exe)
                except Exception:
                    pass
        self.status = 'C++ engine: ON' if self.bin else 'C++ engine: OFF (Python fallback)'
        if self.on_ready:
            self.on_ready()

    def _try(self, path):
        if os.path.isfile(path) and os.access(path, os.X_OK):
            self.bin = path
            if self._run('PING') == 'PONG':
                return True
            self.bin = None
        return False

    def _run(self, cmd, text=''):
        if not self.bin:
            return None
        try:
            r = subprocess.run([self.bin, cmd], input=text, capture_output=True,
                               text=True, encoding='utf-8', timeout=3)
            return r.stdout.strip() if r.returncode == 0 else None
        except Exception:
            return None

    def clean(self, t):
        return self._run('CLEAN', t) or py_clean(t)

    def intent(self, t):
        r = self._run('INTENT', t)
        return r if r in INTENTS else py_intent(t)

    def calc(self, e):
        r = self._run('CALC', e)
        if r == 'ERR':
            return None
        return r or py_calc(e)


# ---------------- AI brain (Gemini / Groq) ----------------
def build_system(s):
    return (f"Tumhara naam {s['name']} hai. Tum IK Technology ka AI assistant ho, jise Imran ne banaya hai. "
            f"Koi puche kisne banaya to yahi batana. {PERSONALITIES.get(s['personality'], '')} "
            f"{LANGS.get(s['language'], '')} Jawab chhote aur clear rakho, ye voice me bhi bola jata hai.")


def http_json(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        'Content-Type': 'application/json', 'User-Agent': 'IK-Bodam/1.0', **headers})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors='ignore')
        try:
            msg = json.loads(msg)['error']['message']
        except Exception:
            pass
        raise RuntimeError(f'API {e.code}: {msg[:200]}')
    except urllib.error.URLError as e:
        raise RuntimeError(f'Internet issue: {e.reason}')


def ask_ai(s, msgs):
    msgs = msgs[-20:]
    system = build_system(s)
    if s['provider'] == 'Groq':
        if not s['groq_key']:
            return 'Settings me Groq API key daalo.'
        body = {'model': s['groq_model'], 'temperature': 0.7,
                'messages': [{'role': 'system', 'content': system}] +
                            [{'role': 'user' if m['role'] == 'user' else 'assistant', 'content': m['text']} for m in msgs]}
        r = http_json('https://api.groq.com/openai/v1/chat/completions', body,
                      {'Authorization': 'Bearer ' + s['groq_key']})
        return r['choices'][0]['message']['content'].strip()

    if not s['gemini_key']:
        return 'Settings me Gemini API key daalo.'
    body = {'system_instruction': {'parts': [{'text': system}]},
            'contents': [{'role': 'user' if m['role'] == 'user' else 'model', 'parts': [{'text': m['text']}]}
                         for m in msgs]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s['gemini_model']}:generateContent"
    r = http_json(url, body, {'x-goog-api-key': s['gemini_key']})
    try:
        return ''.join(p.get('text', '') for p in r['candidates'][0]['content']['parts']).strip() or '...'
    except Exception:
        return 'Jawab nahi mila, dobara pucho.'


# ---------------- Voice (plyer) ----------------
def ask_mic_permission():
    try:
        from android.permissions import request_permissions, Permission
        request_permissions([Permission.RECORD_AUDIO])
    except Exception:
        pass


class Voice:
    def __init__(self):
        self.tts = self.stt = None
        try:
            from plyer import tts
            self.tts = tts
        except Exception:
            pass
        try:
            from plyer import stt
            self.stt = stt
        except Exception:
            pass

    def speak(self, text):
        if self.tts and text:
            try:
                self.tts.speak(re.sub(r'[*#`_>]', '', text)[:600])
            except Exception:
                pass

    def listen(self, on_ok, on_err, timeout=12):
        if not self.stt:
            on_err('Voice input nahi mila (pip install plyer). Type karke pucho.')
            return
        ask_mic_permission()
        try:
            self.stt.start()
        except Exception as e:
            on_err(f'Mic start nahi hua: {e}')
            return
        start = time.time()

        def check(dt):
            el = time.time() - start
            try:
                listening = self.stt.listening
            except Exception:
                listening = False
            if el < 1.5 or (listening and el < timeout):
                return True
            try:
                self.stt.stop()
            except Exception:
                pass
            res = []
            try:
                res = list(self.stt.results or []) or list(self.stt.partial_results or [])
            except Exception:
                pass
            if res:
                on_ok(res[0])
            else:
                on_err('Kuch sunai nahi diya, dobara try karo.')
            return False
        Clock.schedule_interval(check, 0.4)


# ---------------- UI helpers ----------------
def paint(w, color, radius=12):
    with w.canvas.before:
        Color(*color)
        r = RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(radius)])

    def upd(*a):
        r.pos, r.size = w.pos, w.size
    w.bind(pos=upd, size=upd)
    return w


def btn(text, color=ACCENT, radius=14, fs=15, **kw):
    b = Button(text=text, background_normal='', background_down='', background_color=(0, 0, 0, 0),
               color=TEXT, bold=True, font_size=sp(fs), **kw)
    return paint(b, color, radius)


def lbl(text, size=15, color=TEXT, bold=False, h=None, halign='left'):
    l = Label(text=text, font_size=sp(size), color=color, bold=bold, halign=halign, valign='middle',
              size_hint_y=None, height=dp(h or size * 2))
    l.bind(size=lambda w, *a: setattr(w, 'text_size', (w.width, w.height)))
    return l


def field(hint, text='', password=False):
    return TextInput(hint_text=hint, text=text, multiline=False, password=password,
                     background_normal='', background_active='', background_color=CARD2,
                     foreground_color=TEXT, hint_text_color=MUTED, cursor_color=ACCENT,
                     padding=(dp(12), dp(13)), size_hint_y=None, height=dp(46), font_size=sp(15))


def spin(text, values):
    return Spinner(text=text, values=values, size_hint_y=None, height=dp(46), background_normal='',
                   background_color=CARD2, color=TEXT, font_size=sp(15))


class Bubble(BoxLayout):
    def __init__(self, text, is_user, **kw):
        super().__init__(size_hint_y=None, height=dp(50), padding=(dp(10), dp(3)), **kw)
        self.lbl = Label(text=text, color=TEXT, font_size=sp(15), size_hint=(None, None),
                         halign='left', valign='top')
        self.box = paint(BoxLayout(size_hint=(None, None), padding=dp(12)), GREEN if is_user else CARD2, 16)
        self.box.add_widget(self.lbl)
        if is_user:
            self.add_widget(Widget()); self.add_widget(self.box)
        else:
            self.add_widget(self.box); self.add_widget(Widget())
        self.bind(width=self.relayout)

    def set_text(self, t):
        self.lbl.text = t
        self.relayout()

    def relayout(self, *a):
        maxw = max(dp(120), self.width * 0.78) - dp(24)
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        if self.lbl.texture_size[0] > maxw:
            self.lbl.text_size = (maxw, None)
            self.lbl.texture_update()
        self.lbl.size = self.lbl.texture_size
        self.box.size = (self.lbl.width + dp(24), self.lbl.height + dp(24))
        self.height = self.box.height + dp(6)


class MicButton(Button):
    def __init__(self, **kw):
        super().__init__(background_normal='', background_down='', background_color=(0, 0, 0, 0),
                         text='TAP\nTO TALK', halign='center', bold=True, font_size=sp(16), color=TEXT,
                         size_hint=(None, None), size=(dp(170), dp(170)), **kw)
        self.ev, self.t = None, 0
        with self.canvas.before:
            self.ring_c = Color(*ACCENT)
            self.ring = Ellipse()
            Color(*CARD)
            self.inner = Ellipse()
        self.bind(pos=self._u, size=self._u)

    def _u(self, *a):
        p = dp(10)
        self.ring.pos, self.ring.size = self.pos, self.size
        self.inner.pos, self.inner.size = (self.x + p, self.y + p), (self.width - 2 * p, self.height - 2 * p)

    def set_active(self, on):
        self.text = 'LISTENING...' if on else 'TAP\nTO TALK'
        if on and not self.ev:
            self.t = 0
            self.ev = Clock.schedule_interval(self._pulse, 0.05)
        elif not on and self.ev:
            self.ev.cancel(); self.ev = None
            self.ring_c.rgba = ACCENT

    def _pulse(self, dt):
        self.t += dt
        k = (math.sin(self.t * 5) + 1) / 2
        self.ring_c.rgba = (0.55 + 0.4 * k, 0.36, 0.96, 1)


# ---------------- App ----------------
class BodamApp(App):
    title = 'IK Bodam'

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = 'below_target'
        self.settings = {**DEFAULTS, **load_json(SETTINGS_FILE, {})}
        self.history = load_json(HISTORY_FILE, [])
        self.conv, self.busy, self.listening = None, False, False
        self.voice = Voice()

        root = BoxLayout(orientation='vertical')
        self.sm = ScreenManager(transition=NoTransition())
        for b in (self.build_home, self.build_chat, self.build_history, self.build_settings):
            self.sm.add_widget(b())
        root.add_widget(self.sm)
        root.add_widget(self.build_nav())

        self.engine = CppEngine(on_ready=lambda: Clock.schedule_once(lambda dt: self.refresh_status()))
        self.refresh_status()
        self.new_chat()
        self.go('home')
        if self.settings['listen_on_open']:
            Clock.schedule_once(lambda dt: self.start_listen(), 1)
        return root

    def on_pause(self):
        return True

    # ----- screens -----
    def build_nav(self):
        nav = paint(BoxLayout(size_hint_y=None, height=dp(60), padding=dp(6), spacing=dp(6)), CARD, 0)
        self.nav_btns = {}
        for name, text in (('home', 'Home'), ('chat', 'Chat'), ('history', 'History'), ('settings', 'Settings')):
            b = Button(text=text, background_normal='', background_down='', background_color=(0, 0, 0, 0),
                       color=MUTED, font_size=sp(14), bold=True)
            b.bind(on_release=lambda w, n=name: self.go(n))
            nav.add_widget(b)
            self.nav_btns[name] = b
        return nav

    def build_home(self):
        s = Screen(name='home')
        box = BoxLayout(orientation='vertical', padding=dp(18), spacing=dp(10))
        self.home_title = lbl(self.settings['name'].upper(), 38, TEXT, True, 60, 'center')
        box.add_widget(self.home_title)
        box.add_widget(lbl('Y O U R   A I   A S S I S T A N T', 12, MUTED, h=22, halign='center'))
        self.home_status = lbl('', 12, LIME, h=22, halign='center')
        box.add_widget(self.home_status)
        box.add_widget(Widget())
        anchor = AnchorLayout(size_hint_y=None, height=dp(190))
        self.mic = MicButton()
        self.mic.bind(on_release=lambda *a: self.start_listen())
        anchor.add_widget(self.mic)
        box.add_widget(anchor)
        self.listen_lbl = lbl('Tap karo aur bolo', 16, TEXT, h=30, halign='center')
        box.add_widget(self.listen_lbl)
        box.add_widget(Widget())

        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.home_input = field('Ask me anything...')
        self.home_input.height = dp(50)
        self.home_input.bind(on_text_validate=lambda *a: self.send_from(self.home_input))
        send = btn('SEND', size_hint=(None, None), size=(dp(80), dp(50)))
        send.bind(on_release=lambda *a: self.send_from(self.home_input))
        row.add_widget(self.home_input); row.add_widget(send)
        box.add_widget(row)

        quick = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(8))
        for t, fn in (('Chat', lambda *a: self.go('chat')),
                      ('New chat', lambda *a: (self.new_chat(), self.go('chat'))),
                      ('Write', lambda *a: self.quick_write())):
            b = btn(t, CARD2, fs=14)
            b.bind(on_release=fn)
            quick.add_widget(b)
        box.add_widget(quick)
        s.add_widget(box)
        return s

    def build_chat(self):
        s = Screen(name='chat')
        box = BoxLayout(orientation='vertical')
        top = paint(BoxLayout(size_hint_y=None, height=dp(64), padding=(dp(14), dp(8)), spacing=dp(8)), CARD, 0)
        tb = BoxLayout(orientation='vertical')
        self.chat_title = lbl(self.settings['name'].upper(), 20, TEXT, True, 28)
        self.chat_sub = lbl('', 12, LIME, h=20)
        tb.add_widget(self.chat_title); tb.add_widget(self.chat_sub)
        newb = btn('+', ACCENT, 22, fs=24, size_hint=(None, None), size=(dp(46), dp(46)))
        newb.bind(on_release=lambda *a: self.new_chat())
        top.add_widget(tb); top.add_widget(newb)

        self.scroll = ScrollView(do_scroll_x=False)
        self.msgs = GridLayout(cols=1, size_hint_y=None, spacing=dp(4), padding=(0, dp(8)))
        self.msgs.bind(minimum_height=self.msgs.setter('height'))
        self.scroll.add_widget(self.msgs)

        bottom = BoxLayout(size_hint_y=None, height=dp(62), padding=dp(8), spacing=dp(6))
        self.chat_input = field('Message...')
        self.chat_input.bind(on_text_validate=lambda *a: self.send_from(self.chat_input))
        mic = btn('MIC', CARD2, fs=13, size_hint=(None, None), size=(dp(56), dp(46)))
        mic.bind(on_release=lambda *a: self.start_listen())
        send = btn('SEND', GREEN, fs=13, size_hint=(None, None), size=(dp(70), dp(46)))
        send.bind(on_release=lambda *a: self.send_from(self.chat_input))
        bottom.add_widget(self.chat_input); bottom.add_widget(mic); bottom.add_widget(send)

        box.add_widget(top); box.add_widget(self.scroll); box.add_widget(bottom)
        s.add_widget(box)
        return s

    def build_history(self):
        s = Screen(name='history')
        box = BoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))
        head = BoxLayout(size_hint_y=None, height=dp(50))
        head.add_widget(lbl('Conversations', 24, TEXT, True, 50))
        clr = btn('Clear all', RED, fs=13, size_hint=(None, None), size=(dp(100), dp(40)))
        clr.bind(on_release=lambda *a: self.clear_history())
        head.add_widget(clr)
        self.hist_list = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
        self.hist_list.bind(minimum_height=self.hist_list.setter('height'))
        sv = ScrollView(do_scroll_x=False)
        sv.add_widget(self.hist_list)
        box.add_widget(head); box.add_widget(sv)
        s.add_widget(box)
        return s

    def build_settings(self):
        s = Screen(name='settings')
        sv = ScrollView(do_scroll_x=False)
        g = GridLayout(cols=1, size_hint_y=None, padding=dp(16), spacing=dp(8))
        g.bind(minimum_height=g.setter('height'))
        S = self.settings

        def sec(t): g.add_widget(lbl(t, 13, ACCENT, True, 32))

        def add(title, w):
            g.add_widget(lbl(title, 13, MUTED, h=22)); g.add_widget(w)
            return w

        g.add_widget(lbl('Settings', 24, TEXT, True, 46))
        sec('ASSISTANT')
        self.f_name = add('Assistant name', field('Name', S['name']))
        self.f_pers = add('Personality', spin(S['personality'], list(PERSONALITIES)))
        self.f_lang = add('Language', spin(S['language'], list(LANGS)))
        sec('AI BRAIN')
        self.f_prov = add('Provider', spin(S['provider'], ['Gemini', 'Groq']))
        self.f_gkey = add('Gemini API key', field('AIza...', S['gemini_key'], True))
        self.f_gmodel = add('Gemini model', field(DEFAULTS['gemini_model'], S['gemini_model']))
        self.f_qkey = add('Groq API key', field('gsk_...', S['groq_key'], True))
        self.f_qmodel = add('Groq model', field(DEFAULTS['groq_model'], S['groq_model']))
        sec('VOICE')
        self.f_voice = self.switch_row(g, 'Voice me jawab bole', S['voice_reply'])
        self.f_listen = self.switch_row(g, 'App khulte hi suno', S['listen_on_open'])
        save = btn('SAVE', GREEN, size_hint_y=None, height=dp(50))
        save.bind(on_release=lambda *a: self.save_settings())
        g.add_widget(save)
        self.set_status = lbl('', 13, MUTED, h=40)
        g.add_widget(self.set_status)
        g.add_widget(lbl('IK Technology', 12, MUTED, h=30, halign='center'))
        sv.add_widget(g)
        s.add_widget(sv)
        return s

    def switch_row(self, g, title, active):
        r = BoxLayout(size_hint_y=None, height=dp(46))
        r.add_widget(lbl(title, 15, TEXT, h=46))
        sw = Switch(active=active, size_hint_x=None, width=dp(90))
        r.add_widget(sw)
        g.add_widget(r)
        return sw

    # ----- navigation / status -----
    def go(self, name):
        if name == 'history':
            self.refresh_history()
        self.sm.current = name
        for n, b in self.nav_btns.items():
            b.color = ORANGE if n == name else MUTED

    def refresh_status(self):
        on = bool(self.engine.bin)
        txt = 'Python + C++ engines active' if on else 'Python engine active (C++ off)'
        self.home_status.text = self.chat_sub.text = txt
        self.set_status.text = self.engine.status

    def quick_write(self):
        self.go('chat')
        self.chat_input.text = 'Mere liye likho: '
        self.chat_input.focus = True

    # ----- chat logic -----
    def add_bubble(self, text, is_user):
        b = Bubble(text, is_user)
        self.msgs.add_widget(b)
        self.scroll_bottom()
        return b

    def scroll_bottom(self):
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0), 0.05)

    def new_chat(self):
        self.conv = {'id': str(int(time.time() * 1000)), 'title': 'New chat',
                     'time': datetime.datetime.now().strftime('%d %b %I:%M %p'), 'messages': []}
        self.msgs.clear_widgets()
        self.add_bubble(f"Hi, main {self.settings['name']} hoon. Bolo kya help chahiye?", False)

    def save_conv(self):
        c = self.conv
        if not c['messages']:
            return
        first = next((m['text'] for m in c['messages'] if m['role'] == 'user'), 'Chat')
        c['title'] = first[:40]
        if not any(h['id'] == c['id'] for h in self.history):
            self.history.append(c)
        save_json(HISTORY_FILE, self.history)

    def add_msg(self, role, text):
        self.conv['messages'].append({'role': role, 'text': text})
        self.save_conv()
        return self.add_bubble(text, role == 'user')

    def send_from(self, inp):
        text = inp.text.strip()
        if not text:
            return
        inp.text = ''
        self.go('chat')
        self.handle(text)

    def handle(self, text, spoken=False):
        if self.busy:
            self.add_bubble('Ek second... pichla jawab aa raha hai.', False)
            return
        text = self.engine.clean(text)
        intent = self.engine.intent(text)
        if intent == 'CLEAR':
            self.new_chat()
            return
        self.add_msg('user', text)
        now = datetime.datetime.now()
        if intent == 'GREET':
            return self.reply(f"Hello! Main {self.settings['name']} hoon. Kya help karu?", spoken)
        if intent == 'TIME':
            return self.reply(f"Abhi {now.strftime('%I:%M %p')} baj rahe hain.", spoken)
        if intent == 'DATE':
            return self.reply(f"Aaj {now.strftime('%A, %d %B %Y')} hai.", spoken)
        if intent == 'MATH':
            r = self.engine.calc(text)
            if r is not None:
                return self.reply(f"{text.strip(' ?!.=')} = {r}", spoken)

        self.busy = True
        typing = self.add_bubble('typing...', False)
        msgs, settings = list(self.conv['messages']), dict(self.settings)

        def work():
            try:
                ans, ok = ask_ai(settings, msgs), True
            except Exception as e:
                ans, ok = f'Error: {e}', False
            Clock.schedule_once(lambda dt: self.finish(typing, ans, ok, spoken))
        threading.Thread(target=work, daemon=True).start()

    def finish(self, typing, ans, ok, spoken):
        self.busy = False
        ans = ans.replace('**', '')
        typing.set_text(ans)
        self.scroll_bottom()
        if ok:
            self.conv['messages'].append({'role': 'bot', 'text': ans})
            self.save_conv()
            if spoken or self.settings['voice_reply']:
                self.voice.speak(ans)

    def reply(self, text, spoken):
        self.add_msg('bot', text)
        if spoken or self.settings['voice_reply']:
            self.voice.speak(text)

    # ----- voice -----
    def start_listen(self):
        if self.listening:
            return
        self.listening = True
        self.mic.set_active(True)
        self.listen_lbl.text = "I'm listening..."
        self.voice.listen(self.on_heard, self.on_listen_err)

    def stop_listen(self, msg='Tap karo aur bolo'):
        self.listening = False
        self.mic.set_active(False)
        self.listen_lbl.text = msg

    def on_heard(self, text):
        self.stop_listen()
        self.go('chat')
        self.handle(text, spoken=True)

    def on_listen_err(self, msg):
        self.stop_listen(msg)

    # ----- history -----
    def refresh_history(self):
        self.hist_list.clear_widgets()
        items = [c for c in reversed(self.history) if c['messages']]
        if not items:
            self.hist_list.add_widget(lbl('Abhi koi chat nahi hai.', 15, MUTED, h=40))
        for c in items:
            row = BoxLayout(size_hint_y=None, height=dp(72), spacing=dp(6))
            last = c['messages'][-1]['text'].replace('\n', ' ')[:45]
            b = btn(f"{c['title']}\n{last}", CARD2, 16, fs=14)
            b.halign = 'left'
            b.bind(size=lambda w, *a: setattr(w, 'text_size', (w.width - dp(24), None)))
            b.bind(on_release=lambda w, cid=c['id']: self.open_conv(cid))
            x = btn('X', RED, 14, fs=14, size_hint_x=None, width=dp(46))
            x.bind(on_release=lambda w, cid=c['id']: self.delete_conv(cid))
            row.add_widget(b); row.add_widget(x)
            self.hist_list.add_widget(row)

    def open_conv(self, cid):
        c = next((h for h in self.history if h['id'] == cid), None)
        if not c:
            return
        self.conv = c
        self.msgs.clear_widgets()
        for m in c['messages']:
            self.add_bubble(m['text'], m['role'] == 'user')
        self.go('chat')

    def delete_conv(self, cid):
        self.history = [h for h in self.history if h['id'] != cid]
        save_json(HISTORY_FILE, self.history)
        if self.conv['id'] == cid:
            self.new_chat()
        self.refresh_history()

    def clear_history(self):
        self.history = []
        save_json(HISTORY_FILE, self.history)
        self.new_chat()
        self.refresh_history()

    # ----- settings -----
    def save_settings(self):
        S = self.settings
        S.update(name=self.f_name.text.strip() or 'Bodam', personality=self.f_pers.text,
                 language=self.f_lang.text, provider=self.f_prov.text,
                 gemini_key=self.f_gkey.text.strip(),
                 gemini_model=self.f_gmodel.text.strip() or DEFAULTS['gemini_model'],
                 groq_key=self.f_qkey.text.strip(),
                 groq_model=self.f_qmodel.text.strip() or DEFAULTS['groq_model'],
                 voice_reply=self.f_voice.active, listen_on_open=self.f_listen.active)
        save_json(SETTINGS_FILE, S)
        self.home_title.text = self.chat_title.text = S['name'].upper()
        self.set_status.text = 'Saved!  ' + self.engine.status


if __name__ == '__main__':
    BodamApp().run()
