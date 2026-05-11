#!/usr/bin/env python3
"""
ARIA Android - Advanced Recon & Intelligence Assistant
Application Android Python (Kivy) orientée cybersécurité
Exécute des commandes Linux, répond vocalement, tourne en arrière-plan.
"""

import os
import sys
import json
import threading
import subprocess
import time
from datetime import datetime
from pathlib import Path

# ─── Kivy config (avant tout import kivy) ────────────────────────────────────
os.environ.setdefault("KIVY_NO_ENV_CONFIG", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty,
    ObjectProperty, StringProperty,
)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.utils import get_color_from_hex

# ─── Android-specific imports ─────────────────────────────────────────────────
try:
    from android import mActivity
    from android.permissions import request_permissions, Permission
    from jnius import autoclass
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False

try:
    from plyer import tts, stt, notification, vibrator
    HAS_PLYER = True
except ImportError:
    HAS_PLYER = False

try:
    import requests as req_lib
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# ─── Couleurs ─────────────────────────────────────────────────────────────────
COLORS = {
    "bg":        "#0a0e1a",
    "bg2":       "#0f1628",
    "bg3":       "#1a2240",
    "cyan":      "#00f5d4",
    "cyan_dim":  "#00c4aa",
    "purple":    "#7c3aed",
    "green":     "#10b981",
    "yellow":    "#f59e0b",
    "red":       "#ef4444",
    "blue":      "#3b82f6",
    "fg":        "#e2e8f0",
    "muted":     "#64748b",
    "border":    "#1e2d4a",
}

def c(name):
    return get_color_from_hex(COLORS[name])

# ─── KV Layout ────────────────────────────────────────────────────────────────
KV = """
#:import get_color_from_hex kivy.utils.get_color_from_hex
#:import dp kivy.metrics.dp

<CyberButton@ButtonBehavior+BoxLayout>:
    size_hint_y: None
    height: dp(44)
    padding: dp(12), dp(8)
    radius: [dp(10)]
    label_text: ''
    label_color: get_color_from_hex('#00f5d4')
    bg_color: get_color_from_hex('#1a2240')
    canvas.before:
        Color:
            rgba: root.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]
    Label:
        text: root.label_text
        color: root.label_color
        font_size: dp(13)
        bold: True

<MessageRow>:
    size_hint_y: None
    height: self.minimum_height
    padding: dp(8), dp(4)
    is_user: False
    canvas.before:
        Color:
            rgba: get_color_from_hex('#0f1628') if not self.is_user else get_color_from_hex('#1a2240')
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(8)]

<TermLine>:
    size_hint_y: None
    height: self.texture_size[1] + dp(4)
    text_size: self.width, None
    halign: 'left'
    font_name: 'RobotoMono' if 'RobotoMono' in app._fonts else 'Roboto'
    font_size: dp(12)
    padding: dp(4), dp(2)

<TabButton@ButtonBehavior+BoxLayout>:
    size_hint_y: None
    height: dp(56)
    orientation: 'vertical'
    spacing: dp(2)
    tab_name: ''
    tab_icon: ''
    is_active: False
    active_color: get_color_from_hex('#00f5d4')
    canvas.before:
        Color:
            rgba: get_color_from_hex('#0f1628')
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: self.active_color if self.is_active else (0,0,0,0)
        Rectangle:
            pos: self.x, self.top - dp(2)
            size: self.width, dp(2)
    Label:
        text: root.tab_icon
        font_size: dp(20)
        color: root.active_color if root.is_active else get_color_from_hex('#64748b')
    Label:
        text: root.tab_name
        font_size: dp(9)
        color: root.active_color if root.is_active else get_color_from_hex('#64748b')
        bold: root.is_active

<ARIARoot>:
    orientation: 'vertical'
    canvas.before:
        Color:
            rgba: get_color_from_hex('#0a0e1a')
        Rectangle:
            pos: self.pos
            size: self.size

    # Header
    BoxLayout:
        size_hint_y: None
        height: dp(52)
        padding: dp(14), dp(8)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: get_color_from_hex('#0f1628')
            Rectangle:
                pos: self.pos
                size: self.size
        Label:
            text: '[b][color=00f5d4]● ARIA[/color]  [color=7c3aed][size=11sp]CYBER AI[/size][/color][/b]'
            markup: True
            font_size: dp(17)
            size_hint_x: 1
            halign: 'left'
            text_size: self.size
        Label:
            id: status_label
            text: '[color=64748b]PRÊT[/color]'
            markup: True
            font_size: dp(10)
            size_hint_x: None
            width: dp(80)
            halign: 'right'
            text_size: self.size

    # Screen Manager
    ScreenManager:
        id: sm
        size_hint_y: 1
        transition: SlideTransition()

    # Tab Bar
    BoxLayout:
        size_hint_y: None
        height: dp(56)
        canvas.before:
            Color:
                rgba: get_color_from_hex('#0f1628')
            Rectangle:
                pos: self.pos
                size: self.size
        TabButton:
            id: tab_chat
            tab_name: 'CHAT'
            tab_icon: '💬'
            is_active: True
            on_press: app.switch_tab('chat')
        TabButton:
            id: tab_terminal
            tab_name: 'TERMINAL'
            tab_icon: '⬛'
            on_press: app.switch_tab('terminal')
        TabButton:
            id: tab_tools
            tab_name: 'ARSENAL'
            tab_icon: '🔧'
            on_press: app.switch_tab('tools')
        TabButton:
            id: tab_scanner
            tab_name: 'SCANNER'
            tab_icon: '📡'
            on_press: app.switch_tab('scanner')
        TabButton:
            id: tab_settings
            tab_name: 'CONFIG'
            tab_icon: '⚙️'
            on_press: app.switch_tab('settings')
"""

# ─── Données ──────────────────────────────────────────────────────────────────
HISTORY_PATH = Path.home() / ".aria" / "chat_history.jsonl"
CONFIG_PATH  = Path.home() / ".aria" / "config.json"
Path.home().joinpath(".aria").mkdir(parents=True, exist_ok=True)

DEFAULT_CONFIG = {
    "openrouter_key": "",
    "model": "meta-llama/llama-3.3-70b-instruct:free",
    "speak_responses": True,
    "voice_rate": 1.0,
    "max_history": 20,
    "wake_word": "aria",
}

SYSTEM_PROMPT = """Tu es ARIA (Advanced Recon & Intelligence Assistant), IA spécialisée en cybersécurité.
Tu réponds en français par défaut, tu t'adaptes à la langue de l'utilisateur.
Compétences: OSINT, pentest, forensics, cryptographie, sécurité réseau, CTF, malware analysis, wireless security.
Pour les commandes shell, donne des exemples concrets et exécutables.
Rappelle toujours la nécessité d'une autorisation légale pour les tests offensifs.
Réponds de façon concise et technique, adapté à un terminal mobile."""


# ─── Config ───────────────────────────────────────────────────────────────────
class Config:
    def __init__(self):
        self.data = DEFAULT_CONFIG.copy()
        self._load()

    def _load(self):
        if CONFIG_PATH.exists():
            try:
                self.data.update(json.loads(CONFIG_PATH.read_text()))
            except Exception:
                pass

    def save(self):
        CONFIG_PATH.write_text(json.dumps(self.data, indent=2))

    def get(self, key):
        return self.data.get(key, DEFAULT_CONFIG.get(key))

    def set(self, key, value):
        self.data[key] = value
        self.save()


# ─── Synthèse vocale ──────────────────────────────────────────────────────────
class VoiceOut:
    def __init__(self, config: Config):
        self.config = config

    def speak(self, text: str):
        if not self.config.get("speak_responses"):
            return
        clean = text[:400].replace("**", "").replace("*", "").replace("`", "").replace("#", "")
        if HAS_PLYER:
            try:
                tts.speak(clean)
                return
            except Exception:
                pass
        # Fallback Android TTS via pyjnius
        if IS_ANDROID:
            try:
                Locale = autoclass("java.util.Locale")
                TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
                ctx = mActivity.getApplicationContext()
                _tts = TextToSpeech(ctx, None)
                time.sleep(0.5)
                _tts.setLanguage(Locale.FRENCH)
                _tts.speak(clean, TextToSpeech.QUEUE_FLUSH, None, None)
            except Exception:
                pass


# ─── Exécuteur de commandes ───────────────────────────────────────────────────
class CommandRunner:
    DANGEROUS = ["rm -rf /", "mkfs", "dd if=/dev/zero", ":(){:|:&};:"]

    @staticmethod
    def run(cmd: str, timeout: int = 15) -> str:
        for danger in CommandRunner.DANGEROUS:
            if danger in cmd:
                return f"[ARIA] Commande dangereuse bloquée: {danger}"
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                timeout=timeout, env={**os.environ, "TERM": "xterm"}
            )
            out = (result.stdout or "") + (result.stderr or "")
            return out.strip() or "(aucune sortie)"
        except subprocess.TimeoutExpired:
            return f"[TIMEOUT] Commande expirée après {timeout}s"
        except Exception as e:
            return f"[ERREUR] {e}"


# ─── Client IA ────────────────────────────────────────────────────────────────
class AIClient:
    def __init__(self, config: Config):
        self.config = config
        self.history = []

    def chat(self, message: str, on_token=None, on_done=None):
        def _run():
            key = self.config.get("openrouter_key") or os.environ.get("OPENROUTER_API_KEY", "")
            if not key or not HAS_REQUESTS:
                result = self._offline(message)
                if on_done:
                    Clock.schedule_once(lambda dt: on_done(result), 0)
                return

            self.history.append({"role": "user", "content": message})
            msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
            msgs += self.history[-self.config.get("max_history"):]

            try:
                resp = req_lib.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://aria.cyberai",
                        "X-Title": "ARIA Android",
                    },
                    json={
                        "model": self.config.get("model"),
                        "messages": msgs,
                        "stream": True,
                        "max_tokens": 800,
                    },
                    stream=True,
                    timeout=30,
                )
                resp.raise_for_status()
                full = ""
                for line in resp.iter_lines():
                    if not line:
                        continue
                    s = line.decode("utf-8")
                    if s.startswith("data: "):
                        data = s[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0]["delta"].get("content", "")
                            if delta:
                                full += delta
                                if on_token:
                                    Clock.schedule_once(lambda dt, d=delta: on_token(d), 0)
                        except Exception:
                            pass
                self.history.append({"role": "assistant", "content": full})
                self._save(message, full)
                if on_done:
                    Clock.schedule_once(lambda dt: on_done(full), 0)
            except Exception as e:
                err = f"[ERREUR API] {e}"
                if on_done:
                    Clock.schedule_once(lambda dt: on_done(err), 0)

        threading.Thread(target=_run, daemon=True).start()

    def _offline(self, msg: str) -> str:
        m = msg.lower()
        if "nmap" in m:
            return "nmap -sV -sC -p- <ip>\nnmap -sn 192.168.1.0/24\nnmap --script vuln <ip>"
        if "sqlmap" in m:
            return "sqlmap -u 'http://cible/?id=1' --dbs\nsqlmap -u URL -D db --tables"
        if "hydra" in m:
            return "hydra -l admin -P rockyou.txt ssh://192.168.1.1"
        if "hashcat" in m:
            return "hashcat -m 0 hash.txt wordlist.txt\nhashcat -m 1000 hash.txt rockyou.txt"
        return "Mode hors-ligne. Configurez OPENROUTER_API_KEY pour l'IA complète.\nSite: https://openrouter.ai (gratuit)"

    def _save(self, user: str, aria: str):
        try:
            with open(HISTORY_PATH, "a") as f:
                f.write(json.dumps({
                    "ts": datetime.now().isoformat(),
                    "user": user, "aria": aria[:300]
                }, ensure_ascii=False) + "\n")
        except Exception:
            pass


# ─── Écran Chat ───────────────────────────────────────────────────────────────
class ChatScreen(Screen):
    def __init__(self, ai: AIClient, voice: VoiceOut, **kwargs):
        super().__init__(**kwargs)
        self.ai = ai
        self.voice = voice
        self._build()

    def _build(self):
        root = BoxLayout(orientation="vertical", padding=0, spacing=0)

        # Messages scroll
        self.scroll = ScrollView(size_hint=(1, 1))
        self.msg_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(6),
            padding=[dp(10), dp(10)],
        )
        self.msg_box.bind(minimum_height=self.msg_box.setter("height"))
        self.scroll.add_widget(self.msg_box)
        root.add_widget(self.scroll)

        # Quick chips
        chips_scroll = ScrollView(size_hint=(1, None), height=dp(44), do_scroll_y=False)
        chips = BoxLayout(size_hint_x=None, spacing=dp(8), padding=[dp(10), dp(4)])
        chips.bind(minimum_width=chips.setter("width"))
        quick = [
            ("Scan réseau", "Explique nmap pour scanner un réseau local, donne les commandes essentielles"),
            ("SQLi", "Explique les injections SQL et sqlmap avec des exemples"),
            ("OSINT", "Meilleures techniques OSINT: Google dorks, Shodan, theHarvester"),
            ("Hash crack", "Comment identifier et cracker un hash avec hashcat ou john"),
            ("Reverse shell", "Exemples de reverse shell bash, python, netcat pour pentest autorisé"),
            ("WiFi audit", "Guide aircrack-ng pour auditer un réseau WiFi WPA2"),
            ("Metasploit", "Guide rapide Metasploit: search, use, set RHOSTS, exploit"),
            ("XSS/CSRF", "Explique XSS et CSRF avec payloads et détection"),
        ]
        for label, prompt in quick:
            btn = self._chip(label, prompt)
            chips.add_widget(btn)
        chips_scroll.add_widget(chips)
        root.add_widget(chips_scroll)

        # Input bar
        input_bar = BoxLayout(
            size_hint_y=None, height=dp(54),
            padding=[dp(10), dp(6)], spacing=dp(8),
        )
        with input_bar.canvas.before:
            Color(rgba=c("bg2"))
            self._ib_rect = Rectangle(pos=input_bar.pos, size=input_bar.size)
        input_bar.bind(pos=self._update_ib, size=self._update_ib)

        self.text_in = TextInput(
            hint_text="Commande ou question...",
            hint_text_color=c("muted"),
            foreground_color=c("fg"),
            background_color=c("bg3"),
            cursor_color=c("cyan"),
            font_size=dp(13),
            multiline=False,
            size_hint_x=1,
        )
        self.text_in.bind(on_text_validate=self._send)

        mic_btn = self._icon_btn("🎙️", self._voice_input, c("bg3"))
        send_btn = self._icon_btn("➤", self._send, c("cyan"))

        input_bar.add_widget(mic_btn)
        input_bar.add_widget(self.text_in)
        input_bar.add_widget(send_btn)
        root.add_widget(input_bar)

        self.add_widget(root)
        self._add_system_msg("ARIA prête. Posez vos questions en cybersécurité.")

    def _update_ib(self, obj, val):
        self._ib_rect.pos = obj.pos
        self._ib_rect.size = obj.size

    def _chip(self, label, prompt):
        btn = ButtonBehavior.__new__(ButtonBehavior)
        box = BoxLayout(size_hint_x=None, width=dp(len(label) * 7 + 24), size_hint_y=None, height=dp(32))
        with box.canvas.before:
            Color(rgba=c("bg3"))
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(16)])
        lbl = Label(text=label, color=c("fg"), font_size=dp(11))
        box.add_widget(lbl)

        def on_press(*a):
            self.text_in.text = prompt
            self._send()
        box.bind(on_touch_down=lambda w, t: on_press() if w.collide_point(*t.pos) else None)
        return box

    def _icon_btn(self, icon, callback, bg):
        box = BoxLayout(size_hint_x=None, width=dp(40), size_hint_y=None, height=dp(40))
        with box.canvas.before:
            Color(rgba=bg)
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(20)])
        lbl = Label(text=icon, font_size=dp(18))
        box.add_widget(lbl)
        box.bind(on_touch_down=lambda w, t: callback() if w.collide_point(*t.pos) else None)
        return box

    def _add_system_msg(self, text: str):
        Clock.schedule_once(lambda dt: self._insert_msg(text, is_user=False, color=COLORS["muted"]), 0)

    def _insert_msg(self, text: str, is_user: bool = False, color: str = None):
        if color is None:
            color = COLORS["cyan"] if not is_user else COLORS["fg"]
        prefix = "[color=64748b]vous >[/color] " if is_user else "[color=00f5d4][b]ARIA >[/b][/color] "
        box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(10), dp(8)],
        )
        with box.canvas.before:
            Color(rgba=c("bg2") if not is_user else c("bg3"))
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(8)])
        lbl = Label(
            text=prefix + text,
            markup=True,
            color=get_color_from_hex(color),
            font_size=dp(13),
            text_size=(Window.width - dp(40), None),
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        lbl.bind(texture_size=lbl.setter("size"))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(lbl)
        self.msg_box.add_widget(box)
        Clock.schedule_once(lambda dt: self.scroll.scroll_to(box), 0.1)
        return lbl

    def _send(self, *args):
        text = self.text_in.text.strip()
        if not text:
            return
        self.text_in.text = ""
        self._insert_msg(text, is_user=True)
        app = App.get_running_app()
        app.set_status("⚡ ANALYSE...")

        # Streaming label
        stream_lbl = self._insert_msg("▋", is_user=False, color=COLORS["cyan"])
        stream_lbl.text = "[color=00f5d4][b]ARIA >[/b][/color] "
        full_text = [""]

        def on_token(token):
            full_text[0] += token
            stream_lbl.text = "[color=00f5d4][b]ARIA >[/b][/color] " + full_text[0]

        def on_done(response):
            stream_lbl.text = "[color=00f5d4][b]ARIA >[/b][/color] " + response
            app.set_status("✔ PRÊT")
            threading.Thread(target=lambda: self.voice.speak(response[:200]), daemon=True).start()

        self.ai.chat(text, on_token=on_token, on_done=on_done)

    def _voice_input(self):
        if not IS_ANDROID or not HAS_PLYER:
            self._add_system_msg("Voix disponible sur appareil Android avec Expo Go ou APK compilé.")
            return
        try:
            result = stt.listen()
            if result:
                self.text_in.text = result
                self._send()
        except Exception as e:
            self._add_system_msg(f"Erreur micro: {e}")


# ─── Écran Terminal ───────────────────────────────────────────────────────────
class TerminalScreen(Screen):
    def __init__(self, ai: AIClient, **kwargs):
        super().__init__(**kwargs)
        self.ai = ai
        self.cmd_history = []
        self.hist_idx = -1
        self._build()

    def _build(self):
        root = BoxLayout(orientation="vertical")

        # Top bar terminal style
        top = BoxLayout(size_hint_y=None, height=dp(32), padding=[dp(10), dp(4)])
        with top.canvas.before:
            Color(rgba=c("bg2"))
            Rectangle(pos=top.pos, size=top.size)
        top.bind(pos=lambda w, v: setattr(top.canvas.before.children[1], "pos", v),
                 size=lambda w, v: setattr(top.canvas.before.children[1], "size", v))
        dots = Label(text="● ● ●  ARIA Terminal — root@android", font_size=dp(10),
                     color=c("muted"), halign="left", text_size=(Window.width, None))
        top.add_widget(dots)
        root.add_widget(top)

        # Output scroll
        self.scroll = ScrollView(size_hint=(1, 1))
        self.out_box = BoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=0, padding=[dp(8), dp(8)],
        )
        self.out_box.bind(minimum_height=self.out_box.setter("height"))
        self.scroll.add_widget(self.out_box)
        root.add_widget(self.scroll)

        # Input row
        input_row = BoxLayout(size_hint_y=None, height=dp(46), padding=[dp(6), dp(4)], spacing=dp(6))
        with input_row.canvas.before:
            Color(rgba=c("bg2"))
            Rectangle(pos=input_row.pos, size=input_row.size)

        prompt_lbl = Label(text="[color=00f5d4]$[/color]", markup=True,
                           font_size=dp(16), size_hint_x=None, width=dp(20))
        self.cmd_input = TextInput(
            hint_text="commande linux...",
            hint_text_color=c("muted"),
            foreground_color=c("cyan"),
            background_color=(0, 0, 0, 0),
            cursor_color=c("cyan"),
            font_size=dp(13),
            multiline=False,
            size_hint_x=1,
        )
        self.cmd_input.bind(on_text_validate=self._run_cmd)

        run_btn = self._small_btn("▶", self._run_cmd)
        ai_btn = self._small_btn("🤖", self._ai_explain)
        clear_btn = self._small_btn("✕", self._clear)

        input_row.add_widget(prompt_lbl)
        input_row.add_widget(self.cmd_input)
        input_row.add_widget(run_btn)
        input_row.add_widget(ai_btn)
        input_row.add_widget(clear_btn)
        root.add_widget(input_row)
        self.add_widget(root)

        self._print("ARIA Terminal — Python Android Edition", color=COLORS["cyan"])
        self._print("Tapez une commande Linux ou '?' pour aide IA\n", color=COLORS["muted"])

    def _small_btn(self, label, cb):
        box = BoxLayout(size_hint_x=None, width=dp(36), size_hint_y=None, height=dp(36))
        with box.canvas.before:
            Color(rgba=c("bg3"))
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(8)])
        lbl = Label(text=label, font_size=dp(14), color=c("fg"))
        box.add_widget(lbl)
        box.bind(on_touch_down=lambda w, t: cb() if w.collide_point(*t.pos) else None)
        return box

    def _print(self, text: str, color: str = None):
        color = color or COLORS["fg"]
        lbl = Label(
            text=f"[color={color.lstrip('#')}]{text}[/color]",
            markup=True,
            font_size=dp(12),
            size_hint_y=None,
            halign="left",
            text_size=(Window.width - dp(20), None),
        )
        lbl.bind(texture_size=lbl.setter("size"))
        self.out_box.add_widget(lbl)
        Clock.schedule_once(lambda dt: self.scroll.scroll_to(lbl), 0.05)

    def _run_cmd(self, *args):
        cmd = self.cmd_input.text.strip()
        if not cmd:
            return
        self.cmd_input.text = ""
        self.cmd_history.insert(0, cmd)
        self.hist_idx = -1

        self._print(f"$ {cmd}", color=COLORS["cyan"])

        # Commandes internes
        if cmd == "clear":
            self.out_box.clear_widgets()
            return
        if cmd == "help" or cmd == "?":
            help_text = [
                "Commandes disponibles:",
                "  help/? — cette aide",
                "  clear  — effacer le terminal",
                "  whoami — infos système",
                "  ifconfig/ip addr — réseau",
                "  netstat -tnp — connexions",
                "  ps aux — processus",
                "  cat /etc/passwd — utilisateurs",
                "  ping <host> -c4 — ping",
                "  curl <url> — requête HTTP",
                "  nmap <ip> — scan (si installé)",
                "  [commande] — toute commande shell",
                "  ? [question] — demander à ARIA",
            ]
            for line in help_text:
                self._print(line, color=COLORS["green"])
            return
        if cmd.startswith("? "):
            self._ask_ai(cmd[2:])
            return

        # Exécution réelle
        def _exec():
            result = CommandRunner.run(cmd)
            Clock.schedule_once(lambda dt: self._print(result, color=COLORS["fg"]), 0)

        threading.Thread(target=_exec, daemon=True).start()

    def _ask_ai(self, question: str):
        self._print(f"[ARIA] {question}", color=COLORS["muted"])
        lbl_holder = [None]

        def on_token(token):
            if lbl_holder[0] is None:
                lbl_holder[0] = self._mk_streaming_lbl()
                lbl_holder[0][1][0] = ""
            lbl_holder[0][1][0] += token
            lbl_holder[0][0].text = f"[color=00f5d4]{lbl_holder[0][1][0]}[/color]"

        def on_done(resp):
            if lbl_holder[0] is None:
                self._print(resp, color=COLORS["cyan"])

        self.ai.chat(question, on_token=on_token, on_done=on_done)

    def _mk_streaming_lbl(self):
        text_holder = [""]
        lbl = Label(
            text="[color=00f5d4]▋[/color]",
            markup=True,
            font_size=dp(12),
            size_hint_y=None,
            halign="left",
            text_size=(Window.width - dp(20), None),
        )
        lbl.bind(texture_size=lbl.setter("size"))
        self.out_box.add_widget(lbl)
        return lbl, text_holder

    def _ai_explain(self):
        cmd = self.cmd_input.text.strip()
        if cmd:
            self._ask_ai(f"Explique cette commande Linux: {cmd}")
        else:
            self._ask_ai("Donne-moi les 10 commandes Linux essentielles pour la cybersécurité")

    def _clear(self):
        self.out_box.clear_widgets()
        self.cmd_input.text = ""


# ─── Écran Arsenal ───────────────────────────────────────────────────────────
class ToolsScreen(Screen):
    TOOLS = [
        ("🔍", "OSINT", "Reconnaissance open source", "Explique les meilleures techniques OSINT: Google dorks, Shodan, theHarvester, Maltego, recon-ng"),
        ("📡", "Nmap", "Scanner de réseau et ports", "Donne-moi les commandes nmap essentielles: ping sweep, port scan, OS detection, scripts NSE vuln"),
        ("⚡", "SQLmap", "Injection SQL automatisée", "Guide sqlmap complet: détection, extraction DB, bypass WAF, exemples de commandes"),
        ("🔑", "Hydra", "Brute force authentification", "Commandes hydra pour SSH, FTP, HTTP, RDP: exemples avec wordlists et optimisation"),
        ("🐉", "Metasploit", "Framework d'exploitation", "Guide Metasploit: msfconsole, search, use, set RHOSTS/LHOST, exploit, meterpreter"),
        ("🌐", "Burp Suite", "Proxy HTTP & web attacks", "Workflow Burp Suite: proxy setup, scanner, intruder, repeater pour tester une appli web"),
        ("🔒", "Hashcat", "Crackage de hashes", "Hashcat: identifier hash, modes (-m), attaques (dict, brute, rule), commandes pratiques"),
        ("📻", "Aircrack-ng", "Sécurité WiFi", "Guide aircrack-ng: airodump, aireplay, handshake WPA2 capture et crack"),
        ("🔬", "Wireshark", "Analyse de trafic réseau", "Filtres Wireshark essentiels pour analyser le trafic: HTTP, DNS, TCP, détection d'anomalies"),
        ("🕷️", "Nikto", "Scanner de vulnérabilités web", "Utilisation de nikto pour scanner un serveur web: commandes, options, interprétation"),
        ("💀", "John the Ripper", "Crackage de mots de passe", "John the Ripper: formats supportés, wordlist attack, incremental, règles de transformation"),
        ("🛡️", "Hardening Linux", "Sécurisation système", "Guide hardening Linux complet: permissions, firewall iptables, fail2ban, SSH config, audit"),
        ("📱", "Android Security", "Sécurité mobile", "Sécurité Android: ADB, analyse APK avec APKTool/jadx, permissions, root detection, Frida"),
        ("🔐", "GPG / OpenSSL", "Cryptographie pratique", "GPG et OpenSSL: chiffrer/déchiffrer fichiers, clés RSA, certificats SSL, hash verification"),
        ("👁️", "Forensics", "Analyse d'incidents", "Forensics numérique: Autopsy, volatility, récupération fichiers supprimés, analyse de logs"),
    ]

    def __init__(self, ai: AIClient, voice: VoiceOut, chat_screen, **kwargs):
        super().__init__(**kwargs)
        self.ai = ai
        self.voice = voice
        self.chat_screen = chat_screen
        self._build()

    def _build(self):
        root = BoxLayout(orientation="vertical")

        header = Label(
            text="[b][color=00f5d4]ARSENAL[/color][/b]  [color=64748b]— Outils Cybersécurité[/color]",
            markup=True, font_size=dp(16),
            size_hint_y=None, height=dp(44),
            halign="left", text_size=(Window.width - dp(20), None),
        )
        root.add_widget(header)

        scroll = ScrollView(size_hint=(1, 1))
        grid = GridLayout(
            cols=1, size_hint_y=None, spacing=dp(8),
            padding=[dp(10), dp(4)],
        )
        grid.bind(minimum_height=grid.setter("height"))

        for icon, name, desc, prompt in self.TOOLS:
            row = self._tool_row(icon, name, desc, prompt)
            grid.add_widget(row)

        scroll.add_widget(grid)
        root.add_widget(scroll)
        self.add_widget(root)

    def _tool_row(self, icon, name, desc, prompt):
        box = BoxLayout(
            orientation="horizontal",
            size_hint_y=None, height=dp(64),
            padding=[dp(12), dp(8)], spacing=dp(12),
        )
        with box.canvas.before:
            Color(rgba=c("bg2"))
            self._rr = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(10)])
        box.bind(
            pos=lambda w, v: setattr(w.canvas.before.children[1], "pos", v),
            size=lambda w, v: setattr(w.canvas.before.children[1], "size", v),
        )

        ico_lbl = Label(text=icon, font_size=dp(24), size_hint_x=None, width=dp(40))
        info_box = BoxLayout(orientation="vertical", size_hint_x=1)
        name_lbl = Label(text=f"[b]{name}[/b]", markup=True, color=c("fg"),
                         font_size=dp(14), halign="left",
                         text_size=(Window.width - dp(130), None),
                         size_hint_y=None, height=dp(22))
        desc_lbl = Label(text=desc, color=c("muted"), font_size=dp(11),
                         halign="left",
                         text_size=(Window.width - dp(130), None),
                         size_hint_y=None, height=dp(18))
        info_box.add_widget(name_lbl)
        info_box.add_widget(desc_lbl)

        arrow = Label(text="[color=64748b]›[/color]", markup=True,
                      font_size=dp(22), size_hint_x=None, width=dp(24))

        box.add_widget(ico_lbl)
        box.add_widget(info_box)
        box.add_widget(arrow)

        def on_touch(w, t):
            if w.collide_point(*t.pos):
                self.chat_screen._insert_msg(prompt, is_user=True)
                App.get_running_app().switch_tab("chat")
                self.ai.chat(
                    prompt,
                    on_token=lambda tok: Clock.schedule_once(lambda dt: None, 0),
                    on_done=lambda resp: Clock.schedule_once(
                        lambda dt: self.chat_screen._insert_msg(resp), 0
                    ),
                )

        box.bind(on_touch_down=on_touch)
        return box


# ─── Écran Scanner ────────────────────────────────────────────────────────────
class ScannerScreen(Screen):
    SCANS = [
        ("🏓", "Ping Sweep", "nmap -sn {target}"),
        ("📡", "Port Scan", "nmap -sV -sC -p- {target}"),
        ("🔍", "Vuln Scan", "nmap --script vuln {target}"),
        ("🌐", "DNS Enum", "nmap --script dns-brute {target}"),
        ("🚪", "OS Detect", "nmap -O {target}"),
        ("⚡", "UDP Scan", "nmap -sU -p 53,67,161,500 {target}"),
    ]

    def __init__(self, ai: AIClient, **kwargs):
        super().__init__(**kwargs)
        self.ai = ai
        self.selected_scan = 0
        self._build()

    def _build(self):
        root = BoxLayout(orientation="vertical", padding=[dp(12), dp(8)], spacing=dp(10))

        header = Label(
            text="[b][color=00f5d4]SCANNER[/color][/b]  [color=64748b]— Analyse IA[/color]",
            markup=True, font_size=dp(16),
            size_hint_y=None, height=dp(36), halign="left",
            text_size=(Window.width - dp(24), None),
        )
        root.add_widget(header)

        # Target input
        target_lbl = Label(text="CIBLE (IP / domaine / CIDR)",
                           color=c("muted"), font_size=dp(10),
                           size_hint_y=None, height=dp(22),
                           halign="left", text_size=(Window.width, None))
        root.add_widget(target_lbl)

        self.target_in = TextInput(
            hint_text="192.168.1.0/24 ou example.com",
            hint_text_color=c("muted"),
            foreground_color=c("cyan"),
            background_color=c("bg3"),
            cursor_color=c("cyan"),
            font_size=dp(14),
            multiline=False,
            size_hint_y=None, height=dp(44),
        )
        root.add_widget(self.target_in)

        # Scan type grid
        type_lbl = Label(text="TYPE DE SCAN",
                         color=c("muted"), font_size=dp(10),
                         size_hint_y=None, height=dp(22),
                         halign="left", text_size=(Window.width, None))
        root.add_widget(type_lbl)

        self.scan_btns = []
        scan_grid = GridLayout(cols=3, size_hint_y=None, height=dp(110), spacing=dp(8))
        for i, (icon, name, cmd) in enumerate(self.SCANS):
            btn = self._scan_type_btn(i, icon, name)
            scan_grid.add_widget(btn)
            self.scan_btns.append(btn)
        root.add_widget(scan_grid)

        # Launch button
        self.launch_btn = BoxLayout(size_hint_y=None, height=dp(50))
        with self.launch_btn.canvas.before:
            Color(rgba=c("cyan"))
            self._lb_rr = RoundedRectangle(
                pos=self.launch_btn.pos, size=self.launch_btn.size, radius=[dp(12)]
            )
        self.launch_btn.bind(
            pos=lambda w, v: setattr(self._lb_rr, "pos", v),
            size=lambda w, v: setattr(self._lb_rr, "size", v),
        )
        self.launch_lbl = Label(
            text="[b][color=0a0e1a]▶  LANCER LE SCAN[/color][/b]",
            markup=True, font_size=dp(14),
        )
        self.launch_btn.add_widget(self.launch_lbl)
        self.launch_btn.bind(on_touch_down=lambda w, t: self._launch() if w.collide_point(*t.pos) else None)
        root.add_widget(self.launch_btn)

        # Results
        res_lbl = Label(text="RÉSULTATS", color=c("muted"), font_size=dp(10),
                        size_hint_y=None, height=dp(22),
                        halign="left", text_size=(Window.width, None))
        root.add_widget(res_lbl)

        self.results_scroll = ScrollView(size_hint=(1, 1))
        self.results_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.results_box.bind(minimum_height=self.results_box.setter("height"))
        self.results_scroll.add_widget(self.results_box)
        root.add_widget(self.results_scroll)

        self.add_widget(root)

    def _scan_type_btn(self, idx, icon, name):
        box = BoxLayout(
            orientation="vertical",
            size_hint_y=None, height=dp(50),
        )
        is_active = idx == self.selected_scan
        with box.canvas.before:
            Color(rgba=c("cyan") + [0.15] if is_active else c("bg3"))
            rr = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(8)])
        box.bind(
            pos=lambda w, v, r=rr: setattr(r, "pos", v),
            size=lambda w, v, r=rr: setattr(r, "size", v),
        )
        ico = Label(text=icon, font_size=dp(18))
        lbl = Label(text=name, color=c("cyan") if is_active else c("muted"),
                    font_size=dp(10))
        box.add_widget(ico)
        box.add_widget(lbl)

        def on_touch(w, t, i=idx):
            if w.collide_point(*t.pos):
                self.selected_scan = i
        box.bind(on_touch_down=on_touch)
        return box

    def _launch(self):
        target = self.target_in.text.strip()
        if not target:
            self._add_result("⚠ Entrez une cible valide", color=COLORS["yellow"])
            return

        icon, name, cmd_tpl = self.SCANS[self.selected_scan]
        cmd = cmd_tpl.format(target=target)
        self._add_result(f"$ {cmd}", color=COLORS["cyan"])
        self.launch_lbl.text = "[b][color=0a0e1a]⏳  EN COURS...[/color][/b]"

        def _run():
            # Demander à ARIA d'expliquer et simuler
            ai_query = (
                f"Simule l'exécution de cette commande sur la cible '{target}':\n"
                f"  {cmd}\n"
                f"Donne: 1) La commande exacte 2) Exemples de résultats typiques "
                f"3) Interprétation 4) Prochaines étapes recommandées"
            )
            result_text = [""]

            def on_token(tok):
                result_text[0] += tok

            def on_done(resp):
                Clock.schedule_once(
                    lambda dt: self._add_result(resp, color=COLORS["green"]), 0
                )
                Clock.schedule_once(
                    lambda dt: setattr(
                        self.launch_lbl, "text",
                        "[b][color=0a0e1a]▶  LANCER LE SCAN[/color][/b]"
                    ), 0
                )

            self.ai.chat(ai_query, on_token=on_token, on_done=on_done)

        threading.Thread(target=_run, daemon=True).start()

    def _add_result(self, text: str, color: str = None):
        color = color or COLORS["fg"]
        lbl = Label(
            text=f"[color={color.lstrip('#')}]{text}[/color]",
            markup=True,
            font_size=dp(11),
            size_hint_y=None,
            halign="left",
            text_size=(Window.width - dp(24), None),
        )
        lbl.bind(texture_size=lbl.setter("size"))
        self.results_box.add_widget(lbl)
        Clock.schedule_once(lambda dt: self.results_scroll.scroll_to(lbl), 0.05)


# ─── Écran Settings ───────────────────────────────────────────────────────────
class SettingsScreen(Screen):
    def __init__(self, config: Config, voice: VoiceOut, **kwargs):
        super().__init__(**kwargs)
        self.config = config
        self.voice = voice
        self._build()

    def _build(self):
        root = BoxLayout(orientation="vertical", padding=[dp(16), dp(8)], spacing=dp(12))

        header = Label(
            text="[b][color=00f5d4]CONFIG[/color][/b]",
            markup=True, font_size=dp(20),
            size_hint_y=None, height=dp(40),
            halign="left", text_size=(Window.width, None),
        )
        root.add_widget(header)

        # Profile card
        card = BoxLayout(
            orientation="vertical", size_hint_y=None, height=dp(90),
            padding=[dp(14), dp(12)],
        )
        with card.canvas.before:
            Color(rgba=c("bg2"))
            RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(12)])
        card.bind(
            pos=lambda w, v: setattr(w.canvas.before.children[1], "pos", v),
            size=lambda w, v: setattr(w.canvas.before.children[1], "size", v),
        )
        card.add_widget(Label(
            text="[b][color=7c3aed]🛡 ARIA[/color][/b]  Advanced Recon & Intelligence Assistant",
            markup=True, font_size=dp(14), halign="left",
            text_size=(Window.width - dp(60), None), size_hint_y=None, height=dp(28),
        ))
        card.add_widget(Label(
            text="[color=00f5d4]v2.0[/color] [color=64748b]— Python Kivy Android Edition[/color]",
            markup=True, font_size=dp(11), halign="left",
            text_size=(Window.width - dp(60), None), size_hint_y=None, height=dp(22),
        ))
        root.add_widget(card)

        # API Key
        root.add_widget(Label(
            text="CLÉ API OPENROUTER (gratuite: openrouter.ai)",
            color=c("muted"), font_size=dp(10),
            size_hint_y=None, height=dp(22),
            halign="left", text_size=(Window.width, None),
        ))
        key_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        self.key_in = TextInput(
            text=self.config.get("openrouter_key") or "",
            hint_text="sk-or-v1-...",
            hint_text_color=c("muted"),
            foreground_color=c("fg"),
            background_color=c("bg3"),
            font_size=dp(12),
            multiline=False,
            password=True,
        )
        save_btn = self._btn("💾", self._save_key)
        key_row.add_widget(self.key_in)
        key_row.add_widget(save_btn)
        root.add_widget(key_row)

        # Voice toggle
        voice_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(12))
        voice_lbl = Label(text="Synthèse vocale", color=c("fg"), font_size=dp(14),
                          size_hint_x=1, halign="left",
                          text_size=(Window.width - dp(80), None))
        self.voice_btn = self._toggle_btn(
            self.config.get("speak_responses"), self._toggle_voice
        )
        voice_row.add_widget(voice_lbl)
        voice_row.add_widget(self.voice_btn)
        root.add_widget(voice_row)

        # Sys info
        root.add_widget(Label(
            text="INFORMATIONS SYSTÈME",
            color=c("muted"), font_size=dp(10),
            size_hint_y=None, height=dp(22),
            halign="left", text_size=(Window.width, None),
        ))
        sys_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(80),
                            padding=[dp(12), dp(8)])
        with sys_box.canvas.before:
            Color(rgba=c("bg2"))
            RoundedRectangle(pos=sys_box.pos, size=sys_box.size, radius=[dp(10)])

        import platform
        info = [
            f"OS: {platform.system()} {platform.release()}",
            f"Python: {platform.python_version()}",
            f"Android: {'Oui' if IS_ANDROID else 'Non (simulateur)'}",
        ]
        sys_box.bind(
            pos=lambda w, v: setattr(w.canvas.before.children[1], "pos", v),
            size=lambda w, v: setattr(w.canvas.before.children[1], "size", v),
        )
        for line in info:
            sys_box.add_widget(Label(
                text=f"[color=64748b]{line}[/color]", markup=True,
                font_size=dp(11), halign="left",
                text_size=(Window.width - dp(60), None),
                size_hint_y=None, height=dp(20),
            ))
        root.add_widget(sys_box)

        # Legal warning
        warn_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(100),
                             padding=[dp(12), dp(8)])
        with warn_box.canvas.before:
            Color(rgba=get_color_from_hex("#f59e0b") + [0.1])
            RoundedRectangle(pos=warn_box.pos, size=warn_box.size, radius=[dp(10)])
        warn_box.bind(
            pos=lambda w, v: setattr(w.canvas.before.children[1], "pos", v),
            size=lambda w, v: setattr(w.canvas.before.children[1], "size", v),
        )
        warn_box.add_widget(Label(
            text="[b][color=f59e0b]⚠ AVERTISSEMENT LÉGAL[/color][/b]",
            markup=True, font_size=dp(11), halign="left",
            text_size=(Window.width - dp(60), None), size_hint_y=None, height=dp(22),
        ))
        warn_box.add_widget(Label(
            text=("[color=64748b]Cet outil est uniquement pour la recherche "
                  "et l'éducation en cybersécurité. Toute utilisation "
                  "sans autorisation explicite est illégale.[/color]"),
            markup=True, font_size=dp(10), halign="left",
            text_size=(Window.width - dp(60), None), size_hint_y=None, height=dp(60),
        ))
        root.add_widget(warn_box)

        self.add_widget(root)

    def _btn(self, label, cb):
        box = BoxLayout(size_hint_x=None, width=dp(44))
        with box.canvas.before:
            Color(rgba=c("bg3"))
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(8)])
        box.add_widget(Label(text=label, font_size=dp(16)))
        box.bind(on_touch_down=lambda w, t: cb() if w.collide_point(*t.pos) else None)
        return box

    def _toggle_btn(self, active, cb):
        lbl_text = "[color=00f5d4]ON[/color]" if active else "[color=64748b]OFF[/color]"
        box = BoxLayout(size_hint_x=None, width=dp(60), size_hint_y=None, height=dp(32))
        with box.canvas.before:
            Color(rgba=c("cyan") + [0.2] if active else c("bg3"))
            RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(16)])
        lbl = Label(text=lbl_text, markup=True, font_size=dp(12))
        box.add_widget(lbl)
        box.bind(on_touch_down=lambda w, t: cb(w, lbl) if w.collide_point(*t.pos) else None)
        return box

    def _save_key(self):
        key = self.key_in.text.strip()
        self.config.set("openrouter_key", key)

    def _toggle_voice(self, box, lbl):
        current = self.config.get("speak_responses")
        new_val = not current
        self.config.set("speak_responses", new_val)
        lbl.text = "[color=00f5d4]ON[/color]" if new_val else "[color=64748b]OFF[/color]"


# ─── Widget racine ────────────────────────────────────────────────────────────
class ARIARoot(BoxLayout):
    pass


# ─── Application principale ───────────────────────────────────────────────────
class ARIAApp(App):
    title = "ARIA — CyberAI"
    _fonts = []

    def build(self):
        Window.clearcolor = c("bg")
        Builder.load_string(KV)

        # Permissions Android
        if IS_ANDROID:
            request_permissions([
                Permission.INTERNET,
                Permission.RECORD_AUDIO,
                Permission.ACCESS_NETWORK_STATE,
                Permission.ACCESS_WIFI_STATE,
            ])

        self.config_mgr = Config()
        self.voice = VoiceOut(self.config_mgr)
        self.ai = AIClient(self.config_mgr)

        self.sm = ScreenManager(transition=SlideTransition())

        self.chat_scr = ChatScreen(self.ai, self.voice, name="chat")
        self.term_scr = TerminalScreen(self.ai, name="terminal")
        self.tools_scr = ToolsScreen(self.ai, self.voice, self.chat_scr, name="tools")
        self.scan_scr = ScannerScreen(self.ai, name="scanner")
        self.sett_scr = SettingsScreen(self.config_mgr, self.voice, name="settings")

        for scr in [self.chat_scr, self.term_scr, self.tools_scr, self.scan_scr, self.sett_scr]:
            self.sm.add_widget(scr)

        self.root_widget = ARIARoot()
        self.root_widget.ids.sm.add_widget(self.sm.children[0] if False else self.sm)

        # Rebuild root manually
        root = BoxLayout(orientation="vertical")
        root.canvas.before.add(Color(rgba=c("bg")))
        root.canvas.before.add(Rectangle(pos=root.pos, size=root.size))

        # Header
        header = self._build_header()
        root.add_widget(header)
        root.add_widget(self.sm)
        root.add_widget(self._build_tabbar())

        self._tabs = {
            "chat": self.chat_scr,
            "terminal": self.term_scr,
            "tools": self.tools_scr,
            "scanner": self.scan_scr,
            "settings": self.sett_scr,
        }
        self._tab_btns = {}
        return root

    def _build_header(self):
        header = BoxLayout(size_hint_y=None, height=dp(52), padding=[dp(14), dp(8)])
        with header.canvas.before:
            Color(rgba=c("bg2"))
            rect = Rectangle(pos=header.pos, size=header.size)
        header.bind(
            pos=lambda w, v: setattr(rect, "pos", v),
            size=lambda w, v: setattr(rect, "size", v),
        )
        title = Label(
            text="[b][color=00f5d4]● ARIA[/color]  [color=7c3aed][size=12sp]CYBER AI[/size][/color][/b]",
            markup=True, font_size=dp(18), size_hint_x=1,
            halign="left", text_size=(Window.width - dp(120), None),
        )
        self.status_lbl = Label(
            text="[color=64748b]PRÊT[/color]",
            markup=True, font_size=dp(10),
            size_hint_x=None, width=dp(100),
            halign="right", text_size=(dp(100), None),
        )
        header.add_widget(title)
        header.add_widget(self.status_lbl)
        return header

    def _build_tabbar(self):
        bar = BoxLayout(size_hint_y=None, height=dp(58))
        with bar.canvas.before:
            Color(rgba=c("bg2"))
            rect = Rectangle(pos=bar.pos, size=bar.size)
        bar.bind(
            pos=lambda w, v: setattr(rect, "pos", v),
            size=lambda w, v: setattr(rect, "size", v),
        )
        tabs = [
            ("chat",     "💬", "CHAT"),
            ("terminal", "⬛", "TERMINAL"),
            ("tools",    "🔧", "ARSENAL"),
            ("scanner",  "📡", "SCANNER"),
            ("settings", "⚙️", "CONFIG"),
        ]
        for key, icon, label in tabs:
            btn = self._tab_btn(key, icon, label)
            bar.add_widget(btn)
            self._tab_btns[key] = btn
        return bar

    def _tab_btn(self, key, icon, label):
        box = BoxLayout(orientation="vertical", size_hint_y=1, spacing=dp(2))
        ico_lbl = Label(text=icon, font_size=dp(20),
                        color=c("cyan") if key == "chat" else c("muted"))
        txt_lbl = Label(text=label, font_size=dp(8),
                        color=c("cyan") if key == "chat" else c("muted"))
        box.add_widget(ico_lbl)
        box.add_widget(txt_lbl)

        def on_touch(w, t, k=key, il=ico_lbl, tl=txt_lbl):
            if w.collide_point(*t.pos):
                self.switch_tab(k)

        box.bind(on_touch_down=on_touch)
        box._ico = ico_lbl
        box._txt = txt_lbl
        return box

    def switch_tab(self, tab_name: str):
        # Désactiver tous les onglets
        for key, btn in self._tab_btns.items():
            active = key == tab_name
            btn._ico.color = c("cyan") if active else c("muted")
            btn._txt.color = c("cyan") if active else c("muted")

        self.sm.current = tab_name

    def set_status(self, text: str):
        color = "00f5d4" if "PRÊT" in text or "✔" in text else "7c3aed"
        self.status_lbl.text = f"[color={color}]{text}[/color]"


if __name__ == "__main__":
    ARIAApp().run()
