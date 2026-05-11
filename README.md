# ARIA Android — Python Kivy

Application Android Python orientée cybersécurité.

## Fonctionnalités
- Chat IA (OpenRouter, gratuit)
- Terminal Linux complet (subprocess)
- Arsenal de 15 outils cybersécurité
- Scanner assisté par IA
- Synthèse vocale (TTS Android natif)
- Service arrière-plan
- Mode hors-ligne

## Méthode 1 — GitHub Actions (recommandé, automatique)

1. Forkez ce dépôt sur GitHub
2. Allez dans Actions → "Build ARIA Android APK"
3. Cliquez "Run workflow"
4. Téléchargez l'APK dans les artefacts (5-20 min)

## Méthode 2 — Compiler avec Termux (sur votre Android)

```bash
# 1. Installer Termux depuis F-Droid (pas Play Store)
# 2. Dans Termux:
pkg update && pkg upgrade
pkg install python git
pip install buildozer cython==0.29.37
git clone <ce-repo>
cd aria_android
buildozer android debug
# L'APK sera dans bin/
```

## Méthode 3 — Compiler sur PC Linux/Mac

```bash
# Prérequis: Java 17, Python 3.11
pip install buildozer cython==0.29.37
sudo apt install git zip unzip openjdk-17-jdk  # Ubuntu
cd aria_android
buildozer android debug
# L'APK sera dans bin/
```

## Configuration

Après installation de l'APK:
1. Ouvrez l'app → onglet CONFIG
2. Obtenez une clé gratuite sur https://openrouter.ai
3. Entrez la clé → Sauvegarder

## Clé API (gratuite)

1. Allez sur https://openrouter.ai
2. Créez un compte gratuit
3. Créez une clé API
4. Collez-la dans CONFIG

Sans clé API, ARIA fonctionne en mode hors-ligne avec des réponses prédéfinies.

## Commandes Terminal

Dans l'onglet TERMINAL:
- Toutes les commandes shell Android disponibles
- `?  <question>` → demander à l'IA
- Bouton 🤖 → ARIA explique la commande tapée
- Exemples: `ip addr`, `netstat`, `ps`, `cat /proc/net/dev`

## Note légale

Cet outil est fourni à des fins éducatives uniquement.
L'utilisation contre des systèmes sans autorisation est illégale.
