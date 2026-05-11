"""
ARIA Service arrière-plan Android
Écoute le mot de réveil et maintient l'IA active même quand l'app est en veille.
"""
import os
import time
import json
import threading
from pathlib import Path

try:
    from android import mActivity
    from android.permissions import request_permissions, Permission
    from jnius import autoclass
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False

WAKE_WORD = "aria"
CONFIG_PATH = Path.home() / ".aria" / "config.json"
LOG_PATH = Path.home() / ".aria" / "service.log"


def log(msg: str):
    try:
        with open(LOG_PATH, "a") as f:
            from datetime import datetime
            f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def get_config():
    try:
        if CONFIG_PATH.exists():
            return json.loads(CONFIG_PATH.read_text())
    except Exception:
        pass
    return {"wake_word": "aria", "speak_responses": True}


def android_tts(text: str):
    if not IS_ANDROID:
        return
    try:
        Locale = autoclass("java.util.Locale")
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        ctx = mActivity.getApplicationContext()
        engine = TextToSpeech(ctx, None)
        time.sleep(0.5)
        engine.setLanguage(Locale.FRENCH)
        engine.speak(text[:300], TextToSpeech.QUEUE_FLUSH, None, None)
    except Exception as e:
        log(f"TTS error: {e}")


def android_notification(title: str, text: str):
    if not IS_ANDROID:
        return
    try:
        Context = autoclass("android.content.Context")
        NotificationBuilder = autoclass("android.app.Notification$Builder")
        NotificationManager = autoclass("android.app.NotificationManager")
        NotificationChannel = autoclass("android.app.NotificationChannel")
        PendingIntent = autoclass("android.app.PendingIntent")

        ctx = mActivity.getApplicationContext()
        nm = ctx.getSystemService(Context.NOTIFICATION_SERVICE)

        channel = NotificationChannel(
            "aria_channel", "ARIA Service",
            NotificationManager.IMPORTANCE_LOW
        )
        nm.createNotificationChannel(channel)

        builder = NotificationBuilder(ctx, "aria_channel")
        builder.setSmallIcon(ctx.getApplicationInfo().icon)
        builder.setContentTitle(title)
        builder.setContentText(text)
        builder.setOngoing(True)
        nm.notify(1, builder.build())
    except Exception as e:
        log(f"Notification error: {e}")


class ARIABackgroundService:
    def __init__(self):
        self.config = get_config()
        self.running = True

    def start(self):
        log("ARIA Service démarré")
        android_notification("ARIA Active", "En attente du mot de réveil...")

        # Thread de surveillance
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()

        # Maintenir le service actif
        while self.running:
            time.sleep(5)
            self.config = get_config()  # Recharger la config

    def _monitor_loop(self):
        """Vérifie périodiquement les commandes entrantes via fichier partagé."""
        cmd_file = Path.home() / ".aria" / "pending_command.txt"
        while self.running:
            try:
                if cmd_file.exists():
                    cmd = cmd_file.read_text().strip()
                    cmd_file.unlink()
                    if cmd:
                        log(f"Commande reçue: {cmd}")
                        self._handle_command(cmd)
            except Exception as e:
                log(f"Monitor error: {e}")
            time.sleep(1)

    def _handle_command(self, command: str):
        import subprocess
        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, timeout=10
            )
            output = (result.stdout or result.stderr or "").strip()
            if output:
                android_notification("ARIA", output[:100])
                android_tts(f"Résultat: {output[:100]}")
            log(f"Résultat: {output[:200]}")
        except Exception as e:
            log(f"Erreur commande: {e}")


if __name__ == "__main__":
    service = ARIABackgroundService()
    service.start()
