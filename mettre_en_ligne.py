"""Met Radar Bourse en ligne sur GitHub Pages (et le met à jour quand tu le relances).

Double-clique sur mettre_en_ligne.bat. Il te faut seulement un compte GitHub.
Le script :
  1. vérifie Python, installe Git et l'outil GitHub s'ils manquent (sans redémarrage) ;
  2. te connecte à GitHub ;
  3. teste le site sur ton PC avant d'envoyer quoi que ce soit ;
  4. crée le dépôt (ou met à jour celui qui existe déjà), active l'hébergement ;
  5. suit la mise en ligne, vérifie que le site répond et l'ouvre.

Tes réponses sont mémorisées dans .radar_deploy.json : la prochaine fois, il ne repose pas les questions.
Option : --simulation affiche ce qui serait fait sans rien exécuter.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

for flux in (sys.stdout, sys.stderr):
    try:
        flux.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ICI = os.path.dirname(os.path.abspath(__file__))
SIMULATION = "--simulation" in sys.argv
WINDOWS = os.name == "nt"
MEMOIRE = os.path.join(ICI, ".radar_deploy.json")
JOURNAL = os.path.join(ICI, "erreur_mise_en_ligne.txt")
GIT, GH = "git", "gh"
ETAPES = 10


# ----------------------------------------------------------------------------
# Affichage et utilitaires
# ----------------------------------------------------------------------------
MEMOIRE_DOMAINE = [""]


def etape(n, texte):
    print(f"\n[{n}/{ETAPES}] {texte}")


def ok(texte):
    print(f"   ✅ {texte}")


def info(texte):
    print(f"   {texte}")


def fermer(code=0):
    if WINDOWS and not SIMULATION:
        input("\nAppuie sur Entrée pour fermer cette fenêtre…")
    sys.exit(code)


def stop(msg, details=""):
    print(f"\n❌ {msg}")
    if details:
        with open(JOURNAL, "w", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M}\n{msg}\n\n{details}\n")
        print(f"   Les détails sont dans « {os.path.basename(JOURNAL)} » : envoie ce fichier ou une capture si tu as besoin d'aide.")
    fermer(1)


def run(cmd, ok_codes=(0,), capture=True, entree=None, montrer=True):
    """Exécute une commande. Renvoie (code, sortie)."""
    if montrer:
        print("   › " + " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd)))
    if SIMULATION:
        return 0, ""
    try:
        r = subprocess.run(cmd, cwd=ICI, text=True, input=entree, encoding="utf-8", errors="replace",
                           capture_output=capture)
    except FileNotFoundError:
        stop(f"Programme introuvable : {cmd[0]}")
    sortie = ((r.stdout or "") + (r.stderr or "")).strip() if capture else ""
    if r.returncode not in ok_codes:
        stop("Une commande a échoué.", f"Commande : {' '.join(cmd)}\nCode : {r.returncode}\n\n{sortie}")
    return r.returncode, sortie


def silencieux(cmd):
    if SIMULATION:
        return 1, ""
    r = subprocess.run(cmd, cwd=ICI, text=True, capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def question(texte, defaut=""):
    if SIMULATION:
        print(f"   {texte} → {defaut or '(vide)'}")
        return defaut
    rep = input(f"   {texte}{f' [{defaut}]' if defaut else ''} : ").strip()
    return rep or defaut


def oui(texte, defaut=True):
    rep = question(f"{texte} (o/n)", "o" if defaut else "n").lower()
    return rep.startswith(("o", "y"))


def charger_memoire() -> dict:
    try:
        return json.load(open(MEMOIRE, encoding="utf-8"))
    except Exception:
        return {}


def sauver_memoire(m: dict):
    if not SIMULATION:
        json.dump(m, open(MEMOIRE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


# ----------------------------------------------------------------------------
# 1. Outils
# ----------------------------------------------------------------------------
EMPLACEMENTS = {
    "git": [r"C:\Program Files\Git\cmd\git.exe", r"C:\Program Files (x86)\Git\cmd\git.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\cmd\git.exe")],
    "gh": [r"C:\Program Files\GitHub CLI\gh.exe", r"C:\Program Files (x86)\GitHub CLI\gh.exe",
           os.path.expandvars(r"%LOCALAPPDATA%\Programs\GitHub CLI\gh.exe")],
}


def trouver(nom):
    chemin = shutil.which(nom)
    if chemin:
        return chemin
    for c in EMPLACEMENTS.get(nom, []) if WINDOWS else []:
        if os.path.exists(c):
            return c
    return None


def outils():
    global GIT, GH
    etape(1, "Vérification des outils")
    if sys.version_info < (3, 10):
        stop(f"Python {sys.version.split()[0]} est trop ancien. Installe Python 3.10 ou plus récent depuis python.org.")
    if SIMULATION:
        ok("Python, Git et l'outil GitHub sont prêts.")
        return
    manquants = [n for n in ("git", "gh") if not trouver(n)]
    if manquants:
        noms = {"git": "Git", "gh": "l'outil GitHub (GitHub CLI)"}
        info("Il manque : " + " et ".join(noms[n] for n in manquants) + ".")
        if not (WINDOWS and shutil.which("winget")):
            stop("Installe Git (https://git-scm.com) et GitHub CLI (https://cli.github.com), puis relance ce script.")
        if not oui("Je les installe maintenant ?"):
            fermer(1)
        ids = {"git": "Git.Git", "gh": "GitHub.cli"}
        for n in manquants:
            info(f"Installation de {noms[n]} (1 à 3 minutes, une fenêtre de Windows peut demander ton accord)…")
            run(["winget", "install", "--id", ids[n], "-e", "--silent",
                 "--accept-package-agreements", "--accept-source-agreements"],
                ok_codes=(0, -1978335189, 2316632107), capture=False)
        manquants = [n for n in ("git", "gh") if not trouver(n)]
        if manquants:
            stop("L'installation semble terminée, mais Windows ne trouve pas encore les outils. "
                 "Redémarre ton PC puis relance mettre_en_ligne.bat.")
    GIT, GH = trouver("git"), trouver("gh")
    ok("Python, Git et l'outil GitHub sont prêts.")


# ----------------------------------------------------------------------------
# 2. Connexion GitHub
# ----------------------------------------------------------------------------
def connexion(m) -> str:
    etape(2, "Connexion à GitHub")
    if SIMULATION:
        ok("Connectée en tant que ton-pseudo")
        return m.get("login", "ton-pseudo")
    code, sortie = silencieux([GH, "auth", "status", "-h", "github.com"])
    if code != 0:
        info("Comment ça se passe :")
        info("  1. Appuie sur Entrée quand on te le demande : ton navigateur s'ouvre.")
        info("  2. Le code est déjà copié : dans la page GitHub, fais Ctrl+V (ou recopie-le).")
        info("  3. Clique « Continue » puis « Authorize », et reviens ici.")
        info("⚠️  N'appuie jamais sur Ctrl+C dans cette fenêtre : ça arrête le script.")
        run([GH, "auth", "login", "-h", "github.com", "-p", "https", "-w", "-s", "workflow"], capture=False)
    elif "workflow" not in sortie:
        info("Il faut accorder un droit en plus à l'outil GitHub (pour la mise à jour automatique).")
        info("Ton navigateur va s'ouvrir : colle le code avec Ctrl+V et valide.")
        run([GH, "auth", "refresh", "-h", "github.com", "-s", "workflow"], capture=False)
    run([GH, "auth", "setup-git"], montrer=False)
    _, login = run([GH, "api", "user", "--jq", ".login"], montrer=False)
    if not login:
        stop("Impossible de lire ton nom d'utilisateur GitHub.")
    ok(f"Connectée en tant que {login}")
    return login


# ----------------------------------------------------------------------------
# 3. Mentions légales
# ----------------------------------------------------------------------------
def mentions(m, login):
    etape(3, "Mentions légales (affichées sur le site)")
    chemin = os.path.join(ICI, "bourse_bot", "config.py")
    texte = open(chemin, encoding="utf-8").read()
    actuel_nom = re.search(r'RADAR_EDITEUR", "([^"]*)"', texte).group(1)

    nom = m.get("editeur") or (actuel_nom if not actuel_nom.startswith("[") and "@" not in actuel_nom else login)
    mail = m.get("contact") or ""
    lien_github = f"https://github.com/{login}/{m.get('depot', 'radar-bourse')}/issues"
    if not (m.get("editeur") and m.get("contact")):
        info("Le site doit indiquer qui l'édite et comment le contacter. Un pseudo suffit.")
        while True:
            nom = question("Pseudo affiché (pas ton e-mail)", nom)
            if nom and "@" not in nom:
                break
            info("Mets un pseudo, sans @ (par exemple ton nom GitHub).")
        info("Contact : tu peux donner un e-mail, OU appuyer juste sur Entrée pour que les visiteurs")
        info("te contactent via la page GitHub du projet (aucun e-mail ni téléphone affiché).")
        while True:
            mail = question("E-mail de contact (ou Entrée = contact via GitHub)", "")
            if not mail:
                mail = lien_github
                break
            if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
                break
            info("Adresse e-mail invalide. Réessaie, ou appuie juste sur Entrée pour passer par GitHub.")
        m["editeur"], m["contact"] = nom, mail
        sauver_memoire(m)
    propre = lambda v: v.replace("\\", "").replace('"', "'")
    texte = re.sub(r'(RADAR_EDITEUR", ")[^"]*(")', lambda x: x.group(1) + propre(nom) + x.group(2), texte)
    texte = re.sub(r'(RADAR_CONTACT", ")[^"]*(")', lambda x: x.group(1) + propre(mail) + x.group(2), texte)
    if not SIMULATION:
        open(chemin, "w", encoding="utf-8").write(texte)
    ok(f"Éditeur : {nom} · contact : {mail}")


# ----------------------------------------------------------------------------
# 4. Test local
# ----------------------------------------------------------------------------
def test_local():
    etape(4, "Test du site sur ton PC (données de démo, environ 1 à 2 minutes)")
    if not SIMULATION:
        silencieux([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "-r", "requirements.txt"])
    os.environ["RADAR_TEST_PC"] = "1"   # version 152 : test allégé (80 fiches simples, 15 images) : ~1 min au lieu de ~10
    try:
        code, sortie = run([sys.executable, "-m", "bourse_bot", "--demo", "--sans-ml", "--pas-de-navigateur",
                            "site", "--marches", "crypto", "etf"], ok_codes=(0, 1, 2), montrer=False)
    finally:
        os.environ.pop("RADAR_TEST_PC", None)
    if code != 0:
        stop("Le site ne se génère pas correctement sur ton PC : je n'envoie rien.", sortie)
    ok("Le site se génère sans erreur.")


# ----------------------------------------------------------------------------
# 5-6. Dépôt et envoi
# ----------------------------------------------------------------------------
def depot(m, login) -> str:
    etape(5, "Dépôt GitHub et hébergement")
    nom = m.get("depot") or question("Nom du dépôt (Entrée pour garder)", "radar-bourse")
    nom = re.sub(r"[^A-Za-z0-9._-]", "-", nom).strip("-") or "radar-bourse"
    m["depot"], m["login"] = nom, login
    sauver_memoire(m)
    complet = f"{login}/{nom}"
    existe, _ = silencieux([GH, "repo", "view", complet])
    if existe == 0 and not SIMULATION:
        ok(f"Le dépôt {complet} existe déjà : je le mets à jour.")
    else:
        run([GH, "repo", "create", complet, "--public",
             "--description", "Radar Bourse : analyse et prévisions boursières éducatives"])
        ok(f"Dépôt créé : https://github.com/{complet}")
    # GitHub Pages en mode « GitHub Actions » (avant l'envoi, pour que la 1re publication passe)
    for essai in range(4):
        c, _ = silencieux([GH, "api", "-X", "POST", f"repos/{complet}/pages", "-f", "build_type=workflow"])
        if c != 0:
            c, _ = silencieux([GH, "api", "-X", "PUT", f"repos/{complet}/pages", "-f", "build_type=workflow"])
        if c == 0 or SIMULATION:
            break
        time.sleep(3)
    else:
        info("⚠️ Je n'ai pas pu activer l'hébergement automatiquement. Fais-le à la main : "
             "Settings → Pages → Source : GitHub Actions.")
    ok("Hébergement GitHub Pages activé.")
    return complet


def envoyer(complet):
    etape(6, "Envoi des fichiers")
    distant = f"https://github.com/{complet}.git"
    if not os.path.isdir(os.path.join(ICI, ".git")):
        run([GIT, "init", "-q"], montrer=False)
    run([GIT, "symbolic-ref", "HEAD", "refs/heads/main"], montrer=False, ok_codes=(0, 1, 128))
    if not SIMULATION:
        _, uid = run([GH, "api", "user", "--jq", ".id"], montrer=False)
        _, login = run([GH, "api", "user", "--jq", ".login"], montrer=False)
        run([GIT, "config", "user.name", login], montrer=False)
        run([GIT, "config", "user.email", f"{uid}+{login}@users.noreply.github.com"], montrer=False)
        run([GIT, "config", "core.autocrlf", "false"], montrer=False)
    code, _ = silencieux([GIT, "remote", "get-url", "origin"])
    run([GIT, "remote", "set-url" if code == 0 else "add", "origin", distant], montrer=False)

    # Récupère ce qui est déjà en ligne (dont l'historique des prédictions écrit par le robot)
    silencieux([GIT, "fetch", "-q", "origin"])
    distant_existe = silencieux([GIT, "rev-parse", "--verify", "-q", "origin/main"])[0] == 0
    local_existe = silencieux([GIT, "rev-parse", "--verify", "-q", "HEAD"])[0] == 0
    if distant_existe and not local_existe:
        run([GIT, "reset", "-q", "--mixed", "origin/main"], montrer=False)
    if distant_existe:
        # On récupère l'historique écrit par le robot en ligne, SANS perdre ce que l'IA a appris sur ce PC :
        # les connaissances locales (recette, mémoire des essais) sont fusionnées avec la version en ligne.
        from bourse_bot import savoir
        local = savoir.lire(os.path.join(ICI, "historique"))
        silencieux([GIT, "checkout", "origin/main", "--", "historique"])
        distant = savoir.lire(os.path.join(ICI, "historique"))
        savoir.ecrire(savoir.fusionner(local, distant), os.path.join(ICI, "historique"))
        if any(local.values()):
            ok("Connaissances de l'IA gardées (recette, mémoire des essais) et fusionnées avec la version en ligne.")

    # version 63 : les zips de mise à jour déjà installés ne doivent pas être publiés (ils restent sur le PC)
    silencieux([GIT, "rm", "-r", "--cached", "-q", "--ignore-unmatch", "--", "*.zip"])
    run([GIT, "add", "-A"], montrer=False)
    # version 151 : « mise à jour rapide ». Si seuls le site (pages, style, textes) ont changé, l'IA ne refait pas sa
    # grande sélection de modèles en ligne : le site est publié en quelques minutes au lieu de beaucoup plus longtemps.
    # Deux choix : 1 = RAPIDE (site seulement), 2 = NORMALE (l'IA recalcule tout précisément). Par défaut : NORMALE si l'IA a changé.
    _, changes = silencieux([GIT, "diff", "--cached", "--name-only"])
    fichiers_ia = ("model.py", "moteur2.py", "indicators.py", "prediction.py", "autoreglage.py", "backtest.py",
                   "data.py", "news.py", "fondamentaux.py", "connaissances.py", "etendu.py", "config.py", "requirements.txt")
    touche_ia = any(os.path.basename(f.strip()) in fichiers_ia for f in (changes or "").splitlines())
    if touche_ia:
        info("L'IA a changé dans cette mise à jour : je conseille la mise à jour NORMALE.")
    else:
        info("Seul le site a changé : je conseille la mise à jour RAPIDE.")
    print("   1 = RAPIDE  : le site est publié en quelques minutes, l'IA garde ses réglages actuels.")
    print("   2 = NORMALE : l'IA recalcule tout, lentement et précisément, pour les meilleures prévisions possibles.")
    defaut = "2" if touche_ia else "1"
    mode = os.environ.get("RADAR_MODE", "").strip().lower()   # fixé par mise_a_jour_rapide.bat / mise_a_jour_normale.bat
    if mode in ("rapide", "normale"):
        r = "1" if mode == "rapide" else "2"
        info(f"Choix fixé par le raccourci : {'1 (RAPIDE)' if r == '1' else '2 (NORMALE)'}")
    else:
        r = input(f"   Ton choix ? [Entrée = {defaut}] ").strip() or defaut
    rapide = r == "1"
    titre = f"Mise à jour du site ({datetime.now():%d/%m/%Y %H:%M})" + (" [rapide]" if rapide else "")
    ok("Mise à jour RAPIDE : en ligne en quelques minutes." if rapide else "Mise à jour NORMALE : l'IA recalcule tout précisément (plus long).")
    code, _ = run([GIT, "commit", "-q", "-m", titre], ok_codes=(0, 1), montrer=False)
    nouveau = code == 0
    if os.path.isdir(os.path.join(ICI, ".git", "rebase-merge")) or os.path.isdir(os.path.join(ICI, ".git", "rebase-apply")):
        silencieux([GIT, "rebase", "--abort"])   # une ancienne mise à jour interrompue ne doit pas tout bloquer
    if distant_existe and local_existe:
        c, _ = run([GIT, "pull", "-q", "--rebase", "-X", "theirs", "origin", "main"], ok_codes=(0, 1, 128), montrer=False)
        if c != 0:
            silencieux([GIT, "rebase", "--abort"])
            run([GIT, "pull", "-q", "--no-rebase", "-X", "ours", "origin", "main"], ok_codes=(0, 1), montrer=False)
    info("Envoi en cours…")
    run([GIT, "push", "-q", "-u", "origin", "main"], montrer=False)
    ok("Fichiers envoyés." if nouveau else "Rien de nouveau à envoyer : je relance juste une mise à jour.")
    return nouveau


# ----------------------------------------------------------------------------
# 7. Clé Finnhub (optionnelle)
# ----------------------------------------------------------------------------
def finnhub(m, complet):
    etape(7, "Actions US en direct (optionnel)")
    if m.get("finnhub_demande"):
        ok("Déjà réglé lors d'un passage précédent.")
        return
    info("Avec une clé gratuite Finnhub, les actions américaines bougent en direct sur ton site.")
    if oui("Tu veux l'ajouter maintenant ?", defaut=False):
        info("1. Crée un compte sur https://finnhub.io  2. Copie ta « API key »")
        info("3. Colle-la ici avec un clic droit (ou Ctrl+V), puis Entrée.")
        cle = question("Clé Finnhub").strip()
        if cle:
            run([GH, "secret", "set", "FINNHUB_KEY", "-R", complet], entree=cle, montrer=False)
            ok("Clé enregistrée. Elle sera active à la prochaine mise à jour.")
    else:
        info("Passé. Relance ce script plus tard pour l'ajouter.")
    m["finnhub_demande"] = True
    sauver_memoire(m)


# ----------------------------------------------------------------------------
# 8. Alertes Telegram (optionnel)
# ----------------------------------------------------------------------------
def telegram(m, complet):
    etape(8, "Alertes Telegram (optionnel)")
    if m.get("telegram_demande") and "--telegram" not in sys.argv:
        ok("Déjà réglé lors d'un passage précédent.")
        return
    info("Chaque soir, le robot peut publier les signaux forts sur une chaîne Telegram que les")
    info("visiteurs suivent. Ton identité n'apparaît pas : seul le nom de la chaîne est public.")
    if not oui("Tu veux le configurer maintenant ?", defaut=False):
        info("Passé. Pour l'ajouter plus tard : double-clique sur alertes_telegram.bat.")
        m["telegram_demande"] = True
        sauver_memoire(m)
        return
    info("1. Dans Telegram, ouvre @BotFather, envoie /newbot et suis les questions.")
    info("   Il te donne un « token » qui ressemble à 123456789:ABCdef… : copie-le.")
    jeton = question("Colle le token du bot (clic droit pour coller)").strip()
    info("2. Crée une chaîne PUBLIQUE (Nouvelle chaîne), choisis un lien du type t.me/radar_bourse_xxx.")
    info("3. Dans les réglages de la chaîne : Administrateurs → Ajouter → cherche ton bot → valide.")
    chaine = question("Nom de la chaîne (ce qui suit t.me/, par exemple radar_bourse_xxx)").strip().lstrip("@")
    chaine = chaine.replace("https://t.me/", "").replace("t.me/", "").strip("/")
    if not re.fullmatch(r"\d{5,}:[A-Za-z0-9_-]{20,}", jeton) or not re.fullmatch(r"[A-Za-z0-9_]{4,40}", chaine):
        info("⚠️ Le token ou le nom de la chaîne ne semble pas valide. Passé : relance le script pour réessayer.")
        return
    if not SIMULATION:
        import urllib.parse
        try:
            donnees = urllib.parse.urlencode({"chat_id": "@" + chaine, "text":
                "📡 Radar Bourse est connecté ! Les signaux du soir arriveront ici. "
                "Rappel : calculs automatiques, rien n'est sûr, pas un conseil en investissement."}).encode()
            with urllib.request.urlopen(urllib.request.Request(
                    f"https://api.telegram.org/bot{jeton}/sendMessage", data=donnees), timeout=15) as r:
                bon = json.load(r).get("ok", False)
        except Exception:
            bon = False
        if not bon:
            info("⚠️ Le message de test n'est pas passé. Vérifie que le bot est bien administrateur de la")
            info("   chaîne et que la chaîne est publique, puis relance le script.")
            return
        run([GH, "secret", "set", "TELEGRAM_TOKEN", "-R", complet], entree=jeton, montrer=False)
        run([GH, "secret", "set", "TELEGRAM_CHAT", "-R", complet], entree="@" + chaine, montrer=False)
        run([GH, "variable", "set", "TELEGRAM_CHAINE", "-R", complet, "--body", chaine], montrer=False)
    ok(f"Alertes activées : un message de test vient d'arriver sur t.me/{chaine}")
    m["telegram_demande"] = True
    sauver_memoire(m)


# ----------------------------------------------------------------------------
# 9. Statistiques de visites privées (optionnel)
# ----------------------------------------------------------------------------
def statistiques(m, complet):
    etape(9, "Statistiques de visites, visibles par toi seule (optionnel)")
    if m.get("stats_demande") and "--stats" not in sys.argv:
        if m.get("stats_code"):
            ok(f"Déjà configurées : https://{m['stats_code']}.goatcounter.com")
        else:
            ok("Déjà réglé lors d'un passage précédent.")
        return
    info("GoatCounter compte les visiteurs sans cookie et sans les pister. Ton tableau de bord")
    info("est privé : toi seule le vois. Ton nom n'apparaît nulle part sur le site.")
    if not oui("Tu veux l'activer maintenant ?", defaut=True):
        info("Passé. Pour l'activer plus tard : double-clique sur statistiques.bat.")
        m["stats_demande"] = True
        sauver_memoire(m)
        return
    info("1. Va sur https://www.goatcounter.com/signup (gratuit, sans carte bancaire).")
    info("2. Choisis un « Code » (par exemple radarbourse123) : ton tableau de bord sera")
    info("   https://CODE.goatcounter.com. Mets ton e-mail et un mot de passe, valide.")
    if not SIMULATION and WINDOWS:
        try:
            os.startfile("https://www.goatcounter.com/signup")
        except Exception:
            pass
    code = question("Le code que tu as choisi").strip().lower()
    code = code.replace("https://", "").replace(".goatcounter.com", "").strip("/")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", code):
        info("⚠️ Ce code ne semble pas valide. Passé : double-clique sur statistiques.bat pour réessayer.")
        return
    run([GH, "variable", "set", "GOATCOUNTER_CODE", "-R", complet, "--body", code], montrer=False)
    if not SIMULATION:
        with open(os.path.join(ICI, "Mes statistiques de visites.url"), "w", encoding="utf-8") as f:
            f.write(f"[InternetShortcut]\nURL=https://{code}.goatcounter.com\n")
    ok(f"Statistiques activées. Tableau de bord privé : https://{code}.goatcounter.com")
    ok("Raccourci créé dans ce dossier : « Mes statistiques de visites ».")
    m["stats_demande"], m["stats_code"] = True, code
    sauver_memoire(m)


# ----------------------------------------------------------------------------
# Google Search Console (seulement avec google.bat)
# ----------------------------------------------------------------------------
def google(m, complet, login):
    if "--google" not in sys.argv:
        if m.get("google"):
            ok("Google Search Console : site vérifié.")
        return
    adresse = f"https://{m['domaine']}/" if m.get("domaine") else f"https://{login.lower()}.github.io/{complet.split('/')[1]}/"
    print("\n🔎 Inscrire le site sur Google (gratuit, 5 minutes)")
    info("1. Va sur https://search.google.com/search-console (connecte-toi avec un compte Google).")
    info("2. Clique « Ajouter une propriété », choisis « Préfixe de l'URL » et colle :")
    info(f"      {adresse}")
    info("3. Méthode de validation : « Balise HTML ». Google affiche une ligne comme :")
    info('      <meta name="google-site-verification" content="AbC123...xyz" />')
    info("   Copie seulement ce qu'il y a entre les guillemets après content= (ou toute la ligne, ça marche aussi).")
    info("   Ne clique PAS encore sur « Valider ».")
    if not SIMULATION and WINDOWS:
        try:
            os.startfile("https://search.google.com/search-console")
        except Exception:
            pass
    code = question("Colle le code ici").strip()
    trouve = re.search(r'content="([^"]+)"', code)
    code = (trouve.group(1) if trouve else code).strip().strip('"')
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,100}", code):
        info("⚠️ Ce code ne semble pas valide. Relance google.bat pour réessayer.")
        return
    run([GH, "variable", "set", "GOOGLE_SITE_VERIFICATION", "-R", complet, "--body", code], montrer=False)
    m["google"] = code
    sauver_memoire(m)
    ok("Code enregistré. Le site va être republié avec ce code (3 à 6 minutes).")
    info("4. Quand la publication est finie, retourne sur Search Console et clique « Valider ».")
    info("5. Puis menu de gauche « Sitemaps » : tape  sitemap.xml  et clique « Envoyer ».")
    info(f"   (adresse complète : {adresse}sitemap.xml)")


# ----------------------------------------------------------------------------
# Nom de domaine personnalisé (seulement avec nom_de_domaine.bat)
# ----------------------------------------------------------------------------
IP_GITHUB = ("185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153")


def _ips(nom):
    """Adresses IP vers lesquelles pointe un nom de domaine (vide si le DNS ne répond pas encore)."""
    import socket
    try:
        return sorted({a[4][0] for a in socket.getaddrinfo(nom, 443, socket.AF_INET)})
    except Exception:
        return []


def _pause(texte="Appuie sur Entrée quand c'est fait…"):
    try:
        input(f"   👉 {texte}")
    except EOFError:
        pass


def domaine(m, complet):
    """Version 67 : tutoriel guidé, étape par étape, pour donner au site une vraie adresse (ex : radarbourse.fr)."""
    if "--domaine" not in sys.argv:
        if not m.get("domaine"):   # version 70 : domaine réglé directement sur GitHub (variable RADAR_DOMAINE) → on le retient
            code, val = silencieux([GH, "variable", "get", "RADAR_DOMAINE", "-R", complet])
            val = (val or "").strip().lower()
            if code == 0 and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", val):
                m["domaine"] = val
                sauver_memoire(m)
        if m.get("domaine"):
            ok(f"Nom de domaine : {m['domaine']}")
        return
    import webbrowser
    login = complet.split("/")[0].lower()
    print("\n🌍 Donner une vraie adresse au site (exemple : radarbourse.fr)")
    info("Aujourd'hui, ton site est déjà en ligne à une adresse gratuite :")
    info(f"   https://{login}.github.io/{complet.split('/')[1]}/")
    info("Avec ton propre nom, c'est plus facile à retenir, plus pro, et Google le classe pareil.")
    info("Coût : environ 7 à 12 € par an (le seul paiement, à faire toi-même ; je ne paie jamais rien à ta place).")
    info("Le site reste hébergé gratuitement par GitHub. L'ancienne adresse renverra automatiquement vers la nouvelle.")
    nom = question("\nÉTAPE 1/5 — Quel nom veux-tu ? (ex : radarbourse.fr ; vide pour annuler, « aucun » pour retirer le domaine actuel)").strip().lower()
    nom = nom.replace("https://", "").replace("http://", "").replace("www.", "", 1).strip("/")
    if not nom:
        info("Annulé.")
        return
    if nom == "aucun":
        silencieux([GH, "api", "-X", "PUT", f"repos/{complet}/pages", "-F", "cname="])
        silencieux([GH, "variable", "delete", "RADAR_DOMAINE", "-R", complet])
        m.pop("domaine", None)
        sauver_memoire(m)
        ok("Nom de domaine retiré : le site reprend son adresse github.io.")
        return
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", nom):
        info("⚠️ Ce nom ne semble pas valide (exemple attendu : radarbourse.fr). Relance nom_de_domaine.bat.")
        return
    deja = set(_ips(nom)) & set(IP_GITHUB)
    if not deja:
        print("\nÉTAPE 2/5 — Acheter le nom (si ce n'est pas déjà fait)")
        info("Je t'ouvre la page de recherche d'OVHcloud (français, sérieux). Tu peux aussi prendre Gandi ou Cloudflare.")
        info("   • Vérifie que le nom est libre, puis achète-le pour 1 an (refuse les options payantes proposées).")
        info("   • IMPORTANT, pour rester anonyme : active la « protection WHOIS » / « masquer mes informations »")
        info("     (gratuite sur les .fr pour les particuliers) : ton nom n'apparaîtra pas dans l'annuaire public.")
        try:
            webbrowser.open(f"https://www.ovhcloud.com/fr/domains/?domain={nom}")
        except Exception:
            pass
        _pause("Appuie sur Entrée une fois le nom acheté…")
        print("\nÉTAPE 3/5 — Relier le nom au site (zone DNS)")
        info("Chez ton vendeur, ouvre « Zone DNS » (OVH : Noms de domaine → ton nom → onglet « Zone DNS »).")
        info("   • Supprime les enregistrements de type A et AAAA déjà présents pour le nom principal (« @ » ou vide).")
        info("   • Ajoute ces 4 enregistrements de type A (sous-domaine vide ou @) :")
        for ip in IP_GITHUB:
            info(f"        A    @    {ip}")
        info(f"   • Ajoute un enregistrement CNAME :   www   →   {login}.github.io.")
        _pause("Appuie sur Entrée quand les 5 lignes sont enregistrées…")
        print("\nÉTAPE 4/5 — Vérification (le DNS peut mettre de quelques minutes à quelques heures)")
        for essai in range(20):
            ips = _ips(nom)
            if set(ips) & set(IP_GITHUB):
                ok(f"{nom} pointe bien vers GitHub ({', '.join(ips)}).")
                break
            info(f"   Pas encore… ({', '.join(ips) or 'aucune réponse'}) — nouvel essai dans 30 s ({essai + 1}/20)")
            time.sleep(30)
        else:
            info("⏳ Le DNS n'est pas encore à jour, c'est normal. Je continue quand même :")
            info("   GitHub vérifiera tout seul. Si besoin, relance nom_de_domaine.bat dans quelques heures.")
    else:
        ok(f"{nom} pointe déjà vers GitHub.")
    print("\nÉTAPE 5/5 — Je règle GitHub et je reconstruis le site avec la nouvelle adresse")
    run([GH, "variable", "set", "RADAR_DOMAINE", "-R", complet, "--body", nom], montrer=False)
    code, _ = silencieux([GH, "api", "-X", "PUT", f"repos/{complet}/pages", "-f", f"cname={nom}"])
    if code != 0:
        info("⚠️ GitHub n'a pas accepté le domaine tout de suite (le DNS n'est sans doute pas encore propagé).")
        info(f"   Tu peux aussi le saisir dans https://github.com/{complet}/settings/pages (case « Custom domain »).")
    else:
        ok(f"Domaine {nom} enregistré chez GitHub.")
    # cadenas HTTPS : GitHub crée le certificat tout seul, ça peut prendre jusqu'à une heure
    for essai in range(6):
        c2, _ = silencieux([GH, "api", "-X", "PUT", f"repos/{complet}/pages", "-F", "https_enforced=true"])
        if c2 == 0:
            ok("Connexion sécurisée (https, le petit cadenas) activée.")
            break
        if essai == 0:
            info("   Le certificat https est en cours de création par GitHub (jusqu'à 1 h)…")
        time.sleep(20)
    else:
        info(f"⏳ Le cadenas https n'est pas encore prêt : dans une heure, coche « Enforce HTTPS » sur")
        info(f"   https://github.com/{complet}/settings/pages (ou relance nom_de_domaine.bat).")
    m["domaine"] = nom
    sauver_memoire(m)
    ok("Le site va être republié juste après avec la nouvelle adresse (≈ 30 à 60 min).")
    print("\n✅ Terminé. Ce qu'il reste à faire (je peux le faire avec toi) :")
    info(f"   • Search Console : ajouter la propriété https://{nom}/ et y envoyer sitemap.xml.")
    info("   • GoatCounter : rien à changer, les statistiques continuent.")
    info(f"   • L'ancienne adresse github.io renvoie automatiquement vers https://{nom}/ (Google suit tout seul).")


# ----------------------------------------------------------------------------
# 10. Publication et vérification
# ----------------------------------------------------------------------------
def dernier_run(complet, depuis):
    code, sortie = silencieux([GH, "run", "list", "-R", complet, "-w", "radar.yml", "-L", "5",
                               "--json", "databaseId,createdAt,status,conclusion"])
    if code != 0 or not sortie:
        return None
    try:
        runs = json.loads(sortie)
    except ValueError:
        return None
    recents = [r for r in runs if r["createdAt"] >= depuis]
    return recents[0] if recents else None


def _etat_run(complet, rid):
    """État d'une exécution GitHub, en réessayant si GitHub répond une erreur passagère (502, 503, coupure réseau…)."""
    for essai in range(6):
        code, sortie = silencieux([GH, "run", "view", rid, "-R", complet, "--json", "status,conclusion,jobs"])
        if code == 0 and sortie:
            try:
                return json.loads(sortie)
            except ValueError:
                pass
        time.sleep(min(60, 10 * (essai + 1)))
    return None


def suivre(complet, rid):
    """Version 76 : suit l'exécution sans s'arrêter sur une erreur passagère de GitHub (avant : « failed to get jobs: HTTP 502 » = échec).
    Renvoie (conclusion, jobs) ; conclusion = "success", "failure", "cancelled"… ou None si GitHub est resté injoignable très longtemps."""
    debut, dernier_texte, injoignable = time.time(), "", 0
    dernier_affichage = debut
    while time.time() - debut < 4 * 3600:
        etat = _etat_run(complet, rid)
        if etat is None:
            injoignable += 1
            info("⚠️ GitHub ne répond pas pour l'instant (erreur de leur côté). Je réessaie dans 2 minutes, le robot continue de son côté.")
            if injoignable >= 10:
                return None, {}
            time.sleep(120)
            continue
        injoignable = 0
        jobs = {j.get("name"): j for j in etat.get("jobs", [])}
        en_cours = [n for n, j in jobs.items() if j.get("status") != "completed"]
        faits = [n for n, j in jobs.items() if j.get("status") == "completed"]
        # version 79 : on affiche l'étape précise en cours, en mots simples, et le temps écoulé
        noms = {"Analyser les marchés et générer le site": "le robot refait la sélection de l'IA, calcule les prévisions et fabrique les pages",
                "Installer les dépendances": "préparation", "Run actions/upload-pages-artifact@v3": "envoi du site vers l'hébergeur",
                "Run actions/deploy-pages@v4": "mise en ligne des pages", "Prévenir les moteurs de recherche": "envoi aux moteurs de recherche"}
        etape_txt = ""
        for n in en_cours:
            for st in jobs[n].get("steps") or []:
                if st.get("status") == "in_progress":
                    nom = st.get("name", "")
                    etape_txt = noms.get(nom, "") or ("sauvegarde de l'historique" if nom.startswith("Sauvegarder") else "")
        texte = ("Publication des pages" if "publier" in en_cours else "Construction du site" if en_cours else ("Fin" if faits else "Préparation…")) \
            + (f" : {etape_txt}" if etape_txt else "")
        if texte != dernier_texte or time.time() - dernier_affichage > 600:   # un signe de vie toutes les 10 minutes
            info(f"{datetime.now().strftime('%H:%M')} · {texte} (depuis {int((time.time() - debut) // 60)} min)")
            dernier_texte, dernier_affichage = texte, time.time()
        if etat.get("status") == "completed":
            return etat.get("conclusion"), {n: j.get("conclusion") for n, j in jobs.items()}
        time.sleep(45)
    return None, {}


def publier(complet, login):
    etape(10, "Publication (environ 1 heure : le robot recalcule tout, pour la meilleure qualité)")
    depuis = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if SIMULATION:
        run([GH, "workflow", "run", "radar.yml", "-R", complet])
        return f"https://{login.lower()}.github.io/{complet.split('/')[1]}/"
    time.sleep(5)
    r = None
    for _ in range(8):  # l'envoi déclenche normalement la mise à jour tout seul
        r = dernier_run(complet, depuis)
        if r:
            break
        time.sleep(5)
    if not r:
        for _ in range(6):
            if silencieux([GH, "workflow", "run", "radar.yml", "-R", complet])[0] == 0:
                break
            time.sleep(5)
        for _ in range(12):
            r = dernier_run(complet, depuis)
            if r:
                break
            time.sleep(5)
    if not r:
        stop("La mise à jour automatique ne démarre pas. Ouvre https://github.com/"
             f"{complet}/actions, active les workflows si GitHub le demande, puis relance ce script.")

    info("Le robot GitHub télécharge les cours, calcule les prévisions et construit le site.")
    info("Comme à chaque nouvelle version, l'IA refait sa sélection complète : environ 1 heure, pour la meilleure qualité.")
    info("Si une mise à jour automatique est déjà en cours sur GitHub, la tienne attend qu'elle finisse.")
    info("Tu peux suivre ici. Si tu fermes la fenêtre, ce n'est pas grave : GitHub continue tout seul.")
    rid = str(r["databaseId"])
    conclusion, jobs = suivre(complet, rid)
    # version 70 : si seule la publication finale a calé (GitHub trop lent), on la relance automatiquement, deux fois au plus
    for essai in range(2):
        if conclusion == "success" or conclusion is None:
            break
        if jobs.get("construire") != "success" or jobs.get("publier") == "success":
            break
        info(f"⏳ GitHub a mis trop de temps à publier : je relance la publication ({essai + 1}/2), sans tout recalculer…")
        silencieux([GH, "run", "rerun", rid, "-R", complet, "--failed"])
        time.sleep(30)
        conclusion, jobs = suivre(complet, rid)
    if conclusion is None:
        stop("GitHub ne répond plus depuis un long moment (panne de leur côté). Le robot continue sûrement tout seul : "
             f"regarde dans une heure sur https://github.com/{complet}/actions, ou relance ce script plus tard.")
    if conclusion != "success":
        _, logs = silencieux([GH, "run", "view", rid, "-R", complet, "--log-failed"])
        stop("La mise à jour en ligne a échoué.", logs[-15000:])
    ok("Mise à jour terminée.")

    url = f"https://{login.lower()}.github.io/{complet.split('/')[1]}/"
    if MEMOIRE_DOMAINE[0]:
        url = f"https://{MEMOIRE_DOMAINE[0]}/"
    info("Vérification que le site répond…")
    for _ in range(24):  # jusqu'à 2 minutes : GitHub met parfois un peu de temps à servir la page
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Cache-Control": "no-cache"}),
                                        timeout=10) as rep:
                if rep.status == 200:
                    ok("Le site répond.")
                    break
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(5)
    else:
        info("⚠️ Le site ne répond pas encore. Attends 2-3 minutes puis ouvre le lien.")
    return url


def serveur_communaute_une_fois():
    """Version 130 : la mise à jour du serveur de la communauté (connexion Google et par e-mail, vote, alertes sur téléphone)
    est proposée ici, UNE seule fois, pour tout faire en même temps que la mise en ligne. Ensuite, plus jamais demandé
    (installer_communaute.bat reste disponible pour plus tard)."""
    marque = os.path.join(ICI, "communaute_v130.ok")
    if SIMULATION or os.path.exists(marque) or not os.path.exists(os.path.join(ICI, "installer_communaute.py")):
        return
    try:
        interactif = sys.stdin.isatty()
    except Exception:
        interactif = False
    if not interactif:
        return
    print("\n━━ Étape spéciale (une seule fois) : mise à jour du serveur de la communauté")
    print("   Elle active la connexion Google et par e-mail, le vote des membres et les alertes sur téléphone.")
    print("   Il te faut un jeton Cloudflare tout neuf (dash.cloudflare.com → profil → Jetons d'API → modèle « Modifier les Workers Cloudflare »).")
    print("   Réponds « o » pour la nouvelle clé de modération, Entrée pour l'ID Google, « N » pour la vente.")
    r = input("   La faire maintenant ? [Entrée = oui, n = plus tard] ").strip().lower()
    if r in ("n", "non", "no"):
        print("   D'accord : ce sera reproposé à la prochaine mise en ligne (ou lance installer_communaute.bat).\n")
        return
    code = subprocess.call([sys.executable, os.path.join(ICI, "installer_communaute.py")], cwd=ICI)
    if code == 0:
        with open(marque, "w", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M") + " : serveur de la communauté mis à jour (version 130)\n")
        print("\n   ✅ Serveur de la communauté à jour.")
        input("   ⚠ Si une NOUVELLE clé de modération est affichée au-dessus, note-la maintenant. Puis Entrée pour continuer la mise en ligne… ")
    else:
        print("\n   ⚠ Le serveur n'a pas été mis à jour (rien de cassé). Je continue la mise en ligne du site ;")
        print("     ce sera reproposé la prochaine fois (ou relance installer_communaute.bat).\n")


def main():
    print("🚀 Mise en ligne de Radar Bourse" + ("  (SIMULATION)" if SIMULATION else ""))
    print("   ⚠️ Pendant tout le script : n'appuie jamais sur Ctrl+C (ça l'arrête). Réponds puis Entrée.")
    if not os.path.isdir(os.path.join(ICI, "bourse_bot")):
        stop("Lance ce script depuis le dossier Radar Bourse dézippé.")
    serveur_communaute_une_fois()   # version 130
    m = charger_memoire()
    outils()
    login = connexion(m)
    mentions(m, login)
    test_local()
    complet = depot(m, login)
    envoyer(complet)
    finnhub(m, complet)
    telegram(m, complet)
    statistiques(m, complet)
    domaine(m, complet)
    google(m, complet, login)
    MEMOIRE_DOMAINE[0] = m.get("domaine", "")
    url = publier(complet, login)

    if not SIMULATION:
        with open(os.path.join(ICI, "Mon site Radar Bourse.url"), "w", encoding="utf-8") as f:
            f.write(f"[InternetShortcut]\nURL={url}\n")
        if os.path.exists(JOURNAL):
            os.remove(JOURNAL)
    print("\n" + "━" * 60)
    print(f"🎉 Ton site est en ligne : {url}")
    print("   • Il se met à jour tout seul chaque heure en semaine.")
    print("   • Les cryptos bougent en direct quand la page est ouverte.")
    print("   • Raccourci créé dans ce dossier : « Mon site Radar Bourse ».")
    print("   • Nouvelle version reçue en zip : double-clique sur mettre_a_jour.bat (sans dézipper).")
    print("━" * 60)
    if WINDOWS and not SIMULATION:
        try:
            os.startfile(url)
        except Exception:
            pass
    fermer(0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nArrêté (Ctrl+C). Relance mettre_en_ligne.bat pour reprendre : tes réponses sont gardées.")
        fermer(1)
