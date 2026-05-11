[app]
title = ARIA CyberAI
package.name = aria
package.domain = com.cyberai

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 2.0

requirements = python3,kivy==2.3.0,requests,plyer

orientation = portrait
fullscreen = 0

android.permissions = INTERNET, RECORD_AUDIO, ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, FOREGROUND_SERVICE

android.api = 33
android.minapi = 24
android.ndk = 25b
android.sdk = 33
android.arch = arm64-v8a

android.enable_androidx = True

# Service arrière-plan
services = ARIAService:service/service.py:foreground

android.meta_data = android.app.default_notification_channel_id:aria_channel

presplash.filename = %(source.dir)s/assets/splash.png
icon.filename = %(source.dir)s/assets/icon.png

[buildozer]
log_level = 2
warn_on_root = 1
