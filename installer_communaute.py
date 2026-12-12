"""Installe la communauté Radar Bourse (comptes, commentaires modérés, discussions), en une fois. Gratuit.

Ce que fait ce script, sur TON ordinateur, avec les clés que TU tapes (elles ne sont jamais enregistrées sur le disque) :
  1. Cloudflare : crée la mémoire « radar-communaute », installe le serveur radar-communaute et y range ses clés secrètes.
  2. GitHub     : enregistre l'adresse du serveur dans la variable RADAR_COMMU_API (le site l'utilisera à sa prochaine mise à jour).
  3. Il te donne TA clé de modération (une seule fois) : elle sert sur la page moderation.html du site.

Avant de le lancer, il te faut (voir TUTO_COMMUNAUTE.md) :
  - un compte Cloudflare gratuit + un « API token » (modèle « Edit Cloudflare Workers ») ; ouvre une fois « Workers & Pages »
    dans le tableau de bord pour choisir ton sous-domaine ;
  - un jeton GitHub « fine-grained » limité au dépôt du site, avec le droit « Variables » (lecture et écriture).
Tu peux le relancer sans risque : rien n'est créé en double, les comptes et commentaires existants sont gardés.
Pour une MISE À JOUR du serveur (nouvelles fonctions), seul un jeton Cloudflare est nécessaire : le réglage GitHub est déjà fait.
"""
from __future__ import annotations

import json
import os
import secrets
import sys
import uuid

import installer_abonnement as ia

ICI = os.path.dirname(os.path.abspath(__file__))
NOM_WORKER = "radar-communaute"
RESUME = os.path.join(ICI, "communaute_installee.json")   # rien de secret dedans


def lecons_plus() -> dict:
    """Version 127 : le contenu réservé de Radar Bourse+ part dans le serveur (jamais dans les pages du site)."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("abonnement_contenu", os.path.join(ICI, "bourse_bot", "abonnement_contenu.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return {l["id"]: l["contenu"] for l in m.LECONS_PLUS}


def installer_cloudflare(jeton, site, nouvelle_cle, google_id="", kofi_token="", depot="", gh_actions=""):
    s, r = ia.cf(jeton, "GET", "accounts")
    comptes = ia.verifier(s, r, "Cloudflare (compte)").get("result") or []
    if not comptes:
        raise ia.Erreur("Cloudflare : aucun compte visible avec ce jeton (vérifie ses droits).")
    acc = comptes[0]["id"]
    s, r = ia.cf(jeton, "GET", f"accounts/{acc}/storage/kv/namespaces?per_page=100")
    ns = [n for n in ia.verifier(s, r, "Cloudflare (mémoire KV)").get("result", []) if n.get("title") == "radar-communaute"]
    if ns:
        kv = ns[0]["id"]
        ia.dire("  ✓ Mémoire de la communauté retrouvée (comptes et commentaires gardés)")
    else:
        s, r = ia.cf(jeton, "POST", f"accounts/{acc}/storage/kv/namespaces", {"title": "radar-communaute"})
        kv = ia.verifier(s, r, "Cloudflare (création de la mémoire)")["result"]["id"]
        ia.dire("  ✓ Mémoire de la communauté créée")
    with open(os.path.join(ICI, "serveur_communaute", "worker.js"), "rb") as f:
        code = f.read()
    code = code.replace(b"{} /*LECONS_PLUS*/", json.dumps(lecons_plus(), ensure_ascii=False).encode("utf-8"), 1)   # version 127
    meta = {"main_module": "worker.js", "compatibility_date": "2026-01-01", "keep_bindings": ["secret_text"],
            "bindings": [{"type": "kv_namespace", "name": "COMMU", "namespace_id": kv}, {"type": "plain_text", "name": "SITE", "text": site}]
            + ([{"type": "plain_text", "name": "GOOGLE_CLIENT_ID", "text": google_id}] if google_id else [])
            + ([{"type": "plain_text", "name": "GH_DEPOT", "text": depot}] if depot else [])}   # version 155
    bord = "----radarcommu" + uuid.uuid4().hex
    corps = (f"--{bord}\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n"
             f"--{bord}\r\nContent-Disposition: form-data; name=\"worker.js\"; filename=\"worker.js\"\r\nContent-Type: application/javascript+module\r\n\r\n").encode() \
        + code + f"\r\n--{bord}--\r\n".encode()
    s, r = ia.cf(jeton, "PUT", f"accounts/{acc}/workers/scripts/{NOM_WORKER}", corps, {"Content-Type": f"multipart/form-data; boundary={bord}"})
    ia.verifier(s, r, "Cloudflare (installation du serveur)")
    s, r = ia.cf(jeton, "GET", f"accounts/{acc}/workers/scripts/{NOM_WORKER}/secrets")
    deja = {x.get("name") for x in (ia.verifier(s, r, "Cloudflare (liste des secrets)").get("result") or [])}
    cle = None
    a_mettre = {}
    if "SEL" not in deja:
        a_mettre["SEL"] = secrets.token_urlsafe(24)
    if kofi_token:   # version 127 : jeton de vérification Ko-fi (prouve que le paiement vient bien de Ko-fi)
        a_mettre["KOFI_TOKEN"] = kofi_token
    if gh_actions:   # version 155 : jeton GitHub « Actions » pour lancer la mise à jour chaque heure (jamais écrit sur le disque)
        a_mettre["GH_ACTIONS"] = gh_actions
    if "ADMIN_KEY" not in deja or nouvelle_cle:
        cle = secrets.token_urlsafe(30)
        a_mettre["ADMIN_KEY"] = cle
    for nom, val in a_mettre.items():
        s, r = ia.cf(jeton, "PUT", f"accounts/{acc}/workers/scripts/{NOM_WORKER}/secrets", {"name": nom, "text": val, "type": "secret_text"})
        ia.verifier(s, r, f"Cloudflare (secret {nom})")
    # version 128 : tâche planifiée qui envoie les notifications (toutes les 30 minutes, gratuit)
    s, r = ia.cf(jeton, "PUT", f"accounts/{acc}/workers/scripts/{NOM_WORKER}/schedules", [{"cron": "*/30 * * * *"}])
    ia.verifier(s, r, "Cloudflare (envoi planifié des notifications)")
    s, r = ia.cf(jeton, "POST", f"accounts/{acc}/workers/scripts/{NOM_WORKER}/subdomain", {"enabled": True})
    ia.verifier(s, r, "Cloudflare (adresse publique du serveur)")
    s, r = ia.cf(jeton, "GET", f"accounts/{acc}/workers/subdomain")
    sous = (ia.verifier(s, r, "Cloudflare (sous-domaine)").get("result") or {}).get("subdomain")
    if not sous:
        raise ia.Erreur("Cloudflare : ouvre une fois « Workers & Pages » dans le tableau de bord pour choisir ton sous-domaine, puis relance.")
    url = f"https://{NOM_WORKER}.{sous}.workers.dev"
    ia.dire(f"  ✓ Serveur de la communauté installé : {url}")
    if gh_actions or "GH_ACTIONS" in deja:
        ia.dire("  ✓ Mises à jour automatiques lancées par Cloudflare : chaque heure, et le calcul du soir à 22h30 UTC")
    else:
        ia.dire("  ℹ Mises à jour lancées par Cloudflare : pas encore activées (jeton GitHub « Actions » non donné)")
    return url, cle


def installer_github(jeton, depot, url):
    s, r = ia.gh(jeton, "PATCH", f"repos/{depot}/actions/variables/RADAR_COMMU_API", {"name": "RADAR_COMMU_API", "value": url})
    if s == 404:
        s, r = ia.gh(jeton, "POST", f"repos/{depot}/actions/variables", {"name": "RADAR_COMMU_API", "value": url})
    ia.verifier(s, r, "GitHub (variable RADAR_COMMU_API)")
    ia.dire("  ✓ Adresse du serveur enregistrée sur GitHub (variable RADAR_COMMU_API)")


def variable_github(jeton, depot, nom, valeur):
    s, r = ia.gh(jeton, "PATCH", f"repos/{depot}/actions/variables/{nom}", {"name": nom, "value": valeur})
    if s == 404:
        s, r = ia.gh(jeton, "POST", f"repos/{depot}/actions/variables", {"name": nom, "value": valeur})
    ia.verifier(s, r, f"GitHub (variable {nom})")


def demander_vente(ancien):
    """Version 127 : Radar Bourse+ par Ko-fi (2 € par mois). Facultatif : seulement avec une micro-entreprise (SIRET),
    car la loi oblige à afficher l'identité du vendeur."""
    import re
    ia.dire("\nRadar Bourse+ par Ko-fi (facultatif, voir TUTO_ABONNEMENT_KOFI.md). Il faut une micro-entreprise : la loi oblige à afficher")
    ia.dire("ton nom, ton SIRET, une adresse (une domiciliation suffit) et un e-mail de contact sur la page des conditions de vente.")
    if not ia.demander("Activer ou mettre à jour la vente (o/N) ?", "n", obligatoire=False).lower().startswith("o"):
        return None
    v = ancien.get("vente") or {}
    nom = ia.demander("  Nom et prénom du vendeur (affichés dans les conditions de vente)", v.get("nom", ""))
    siret = ia.demander("  SIRET (14 chiffres)", v.get("siret", "")).replace(" ", "")
    if not re.fullmatch(r"\d{14}", siret):
        raise ia.Erreur("Le SIRET fait 14 chiffres.")
    adresse = ia.demander("  Adresse ou domiciliation (affichée)", v.get("adresse", ""))
    email = ia.demander("  E-mail de contact pour les clients (affiché)", v.get("email", ""))
    if "@" not in email:
        raise ia.Erreur("E-mail de contact invalide.")
    kofi = ia.demander("  Adresse de ta page Ko-fi", v.get("kofi", "https://ko-fi.com/supporteradarbourse")).rstrip("/")
    if not kofi.startswith("https://ko-fi.com/"):
        raise ia.Erreur("L'adresse Ko-fi commence par https://ko-fi.com/")
    ia.dire("  Ko-fi → Settings → API (ou More → API) : copie le « Verification Token » (rien ne s'affiche quand tu colles, c'est normal).")
    jeton = ia.demander("  Verification Token Ko-fi", secret=True)
    return {"nom": nom, "siret": siret, "adresse": adresse, "email": email, "kofi": kofi, "jeton": jeton}


def main():
    ia.dire("=" * 72)
    ia.dire(" Installation de la communauté Radar Bourse (comptes, commentaires, discussions)")
    ia.dire("=" * 72)
    ia.dire("Tes clés ne sont jamais écrites sur le disque ni envoyées ailleurs qu'à Cloudflare et GitHub.")
    ia.dire("Ne les donne à personne (Claude compris).\n")
    ancien = json.load(open(RESUME, encoding="utf-8")) if os.path.exists(RESUME) else {}
    site = ia.demander("Adresse du site", ancien.get("site", ia.SITE_DEFAUT)).rstrip("/")
    depot = ia.demander("Dépôt GitHub du site (pseudo/nom)", ancien.get("depot") or ia.depot_git())
    nouvelle = False
    if ancien:
        nouvelle = ia.demander("Créer une NOUVELLE clé de modération (o/N) ? (si tu as perdu l'ancienne)", "n", obligatoire=False).lower().startswith("o")
    ia.dire("\nConnexion avec Google (facultatif, voir TUTO_COMMUNAUTE.md) : colle l'« ID client » qui finit par .apps.googleusercontent.com")
    google_id = ia.demander("  ID client Google (Entrée pour passer)", ancien.get("google_id", ""), obligatoire=False).strip()
    if google_id and not google_id.endswith(".apps.googleusercontent.com"):
        raise ia.Erreur("Ce n'est pas un ID client Google (il finit par .apps.googleusercontent.com).")
    vente = demander_vente(ancien)
    ia.dire("\nClés (rien ne s'affiche quand tu tapes, c'est normal) :")
    jeton_cf = ia.demander("  Jeton API Cloudflare", secret=True)
    deja_gh = bool(ancien.get("serveur"))
    jeton_gh = ia.demander("  Jeton GitHub (droit Variables)" + (" — déjà réglé : appuie juste sur Entrée" if deja_gh and not vente else ""),
                           secret=True, obligatoire=not deja_gh or bool(vente))
    # version 155 : GitHub saute la plupart de ses lancements planifiés ; Cloudflare les fera à l'heure
    ia.dire("\n  Mises à jour à l'heure (conseillé) : jeton GitHub « fine-grained » limité au dépôt du site,")
    ia.dire("  avec le SEUL droit « Actions : Read and write » (voir TUTO_MISES_A_JOUR_AUTO.md).")
    gh_actions = ia.demander("  Jeton GitHub (droit Actions)" + (" — déjà réglé : appuie juste sur Entrée" if ancien.get("maj_auto") else " (Entrée pour passer)"),
                             secret=True, obligatoire=False).strip()
    if gh_actions:
        s, r = ia.gh(gh_actions, "GET", f"repos/{depot}/actions/workflows/radar.yml")
        ia.verifier(s, r, "GitHub (jeton Actions : accès au dépôt)")
    ia.dire("\n1/2 Cloudflare")
    url, cle = installer_cloudflare(jeton_cf, site, nouvelle, google_id, (vente or {}).get("jeton", ""), depot, gh_actions)
    ia.dire("2/2 GitHub")
    if jeton_gh:
        installer_github(jeton_gh, depot, url)
    elif ancien.get("serveur") == url:
        ia.dire("  ✓ Déjà réglé sur GitHub (rien à changer)")
    else:
        raise ia.Erreur("L'adresse du serveur a changé : relance avec un jeton GitHub (droit Variables).")
    if vente:
        for nom_var, val in (("RADAR_VENTE", "1"), ("VENDEUR_NOM", vente["nom"]), ("VENDEUR_SIRET", vente["siret"]), ("VENDEUR_ADRESSE", vente["adresse"]),
                             ("VENDEUR_EMAIL", vente["email"]), ("RADAR_KOFI_URL", vente["kofi"])):
            variable_github(jeton_gh, depot, nom_var, val)
        ia.dire("  ✓ Vente Radar Bourse+ réglée sur GitHub (elle s'affichera à la prochaine mise à jour du site)")
        ia.dire(f"\n   ⚠ Dernière étape, sur Ko-fi : Settings → API → « Webhook URL » = {url}/kofi  (puis « Update »).")
        ia.dire("     Et crée l'abonnement mensuel « Radar Bourse+ » à 2 € (Memberships → Membership tiers).")
    ancien_vente = {k: v for k, v in (vente or ancien.get("vente") or {}).items() if k != "jeton"}   # le jeton Ko-fi n'est jamais écrit
    json.dump({"site": site, "depot": depot, "serveur": url, "google_id": google_id, "maj_auto": bool(gh_actions or ancien.get("maj_auto")),
               **({"vente": ancien_vente} if ancien_vente else {})},
              open(RESUME, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    ia.dire("\n✅ Terminé.")
    ia.dire(f"   Serveur : {url}")
    if cle:
        fichier = os.path.join(os.path.expanduser("~"), "radar_bourse_cle_moderation.txt")   # hors du dossier du site : jamais mise en ligne
        try:
            with open(fichier, "w", encoding="utf-8") as f:
                f.write(f"Clé de modération Radar Bourse (page {site}/moderation.html) :\n{cle}\n\nNe la donne à personne.\n")
        except OSError:
            fichier = None
        ia.dire("\n   🔑 TA CLÉ DE MODÉRATION (garde-la secrète, ne la donne à personne, Claude compris) :")
        ia.dire(f"      {cle}")
        if fichier:
            ia.dire(f"      Elle est aussi enregistrée dans : {fichier}")
        ia.dire(f"      Elle sert sur {site}/moderation.html (colle-la une fois, ton navigateur s'en souvient).")
    else:
        ia.dire("   Clé de modération : inchangée (celle que tu as déjà).")
    ia.dire("   Le site affichera comptes et commentaires à sa prochaine mise à jour (dans l'heure, ou lance mettre_en_ligne.bat).")


if __name__ == "__main__":
    try:
        main()
    except ia.Erreur as e:
        ia.dire(f"\n❌ {e}\nRien de grave : corrige ce point et relance le script (il reprend sans doublon).")
        sys.exit(1)
    except KeyboardInterrupt:
        ia.dire("\nArrêté.")
        sys.exit(1)
