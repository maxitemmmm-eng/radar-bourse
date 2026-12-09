"""Version 143 : des illustrations pour les pages qui n'avaient aucune image (Académie, outils, défis, données…).

Dessins originaux en SVG, écrits à la main : aucun fichier à télécharger, aucune image d'un tiers, nets sur tous les écrans,
et aux couleurs du thème (clair ou sombre) grâce aux variables CSS du site (--accent, --up, --down, --surface, --line).
Elles sont décoratives (aria-hidden) : le texte de la page dit déjà tout. Une seule par page, en haut à droite du titre
sur ordinateur, au-dessus du texte sur téléphone, et rien ne bouge si l'utilisateur a demandé moins d'animations.

ajouter(dossier) parcourt les pages listées dans PAGES et insère l'illustration juste après le premier <h1>.
"""
import os
import re

# Palette : A = accent, U = hausse, D = baisse, S = surface, L = trait, W = avertissement
_A, _U, _D, _S, _L, _W = "var(--accent,#7398ff)", "var(--up,#35c27d)", "var(--down,#ff6b6b)", "var(--surface,#14213d)", "var(--line,#2a3a5e)", "#f5c542"


def _cadre(contenu: str) -> str:
    return (f"<svg viewBox='0 0 240 160' width='240' height='160' role='presentation' focusable='false'>"
            f"<defs><linearGradient id='rbi-f' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='{_A}' stop-opacity='.20'/>"
            f"<stop offset='1' stop-color='{_U}' stop-opacity='.10'/></linearGradient>"
            f"<clipPath id='rbi-c'><rect x='6' y='6' width='228' height='148' rx='26'/></clipPath></defs>"
            f"<rect x='6' y='6' width='228' height='148' rx='26' fill='url(#rbi-f)'/>"
            f"<g clip-path='url(#rbi-c)'><circle cx='200' cy='34' r='42' fill='{_A}' opacity='.08'/><circle cx='36' cy='138' r='30' fill='{_U}' opacity='.08'/></g>"
            f"{contenu}</svg>")


def _courbe(x0, y0, w, h, pts, coul, ep=4):
    n = len(pts) - 1
    d = " ".join(f"{'M' if i == 0 else 'L'}{x0 + w * i / n:.1f} {y0 + h - h * p:.1f}" for i, p in enumerate(pts))
    return f"<path d='{d}' fill='none' stroke='{coul}' stroke-width='{ep}' stroke-linecap='round' stroke-linejoin='round'/>"


ILLUS = {
    # chapeau de diplômé posé sur un livre, avec une courbe qui monte
    "academie": _cadre(
        f"<rect x='52' y='92' width='96' height='40' rx='8' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='M100 96v32' stroke='{_L}' stroke-width='3'/><path d='M62 106h28M62 116h22M110 106h28M110 116h22' stroke='{_A}' stroke-width='3' stroke-linecap='round' opacity='.7'/>"
        f"<path d='M100 40 152 60 100 80 48 60z' fill='{_A}'/><path d='M70 68v16c16 10 44 10 60 0V68' fill='{_A}' opacity='.75'/>"
        f"<path d='M148 62v22' stroke='{_W}' stroke-width='3' stroke-linecap='round'/><circle cx='148' cy='88' r='5' fill='{_W}'/>"
        + _courbe(160, 70, 58, 50, [.1, .3, .25, .55, .5, .9], _U) + f"<circle cx='218' cy='75' r='6' fill='{_U}'/>"),
    # fiches de révision empilées
    "revision": _cadre(
        f"<rect x='70' y='42' width='110' height='74' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3' transform='rotate(-8 125 79)'/>"
        f"<rect x='62' y='48' width='110' height='74' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3' transform='rotate(4 117 85)'/>"
        f"<rect x='56' y='54' width='120' height='78' rx='12' fill='{_S}' stroke='{_A}' stroke-width='3'/>"
        f"<text x='116' y='92' text-anchor='middle' font-size='26' font-weight='800' fill='{_A}' font-family='system-ui,sans-serif'>?</text>"
        f"<path d='M78 112h76' stroke='{_L}' stroke-width='4' stroke-linecap='round'/>"
        f"<circle cx='190' cy='118' r='16' fill='{_U}'/><path d='m183 118 5 5 10-10' stroke='#fff' stroke-width='3.5' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"),
    # liste à cocher (test, examen, entraînement, objectifs)
    "quiz": _cadre(
        f"<rect x='62' y='30' width='116' height='106' rx='14' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<rect x='98' y='22' width='44' height='16' rx='8' fill='{_A}'/>"
        + "".join(f"<rect x='78' y='{52 + i * 26}' width='16' height='16' rx='5' fill='{c}'/>"
                  f"<path d='M104 {60 + i * 26}h{w}' stroke='{_L}' stroke-width='5' stroke-linecap='round'/>"
                  for i, (c, w) in enumerate(((_U, 56), (_U, 44), (_A, 60))))
        + f"<path d='m81 60 4 4 7-7M81 86l4 4 7-7' stroke='#fff' stroke-width='2.6' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"
        f"<circle cx='186' cy='118' r='18' fill='{_W}'/><path d='m186 108 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z' fill='#fff'/>"),
    # calculatrice + graphique (outils)
    "outils": _cadre(
        f"<rect x='52' y='32' width='70' height='100' rx='14' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<rect x='62' y='42' width='50' height='22' rx='6' fill='{_A}' opacity='.85'/>"
        + "".join(f"<rect x='{62 + (k % 3) * 18}' y='{72 + (k // 3) * 18}' width='12' height='12' rx='4' fill='{_U if k == 8 else _L}'/>" for k in range(9))
        + f"<rect x='134' y='52' width='74' height='70' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        + "".join(f"<rect x='{144 + i * 14}' y='{112 - h}' width='9' height='{h}' rx='3' fill='{_A}' opacity='{.45 + i * .12}'/>" for i, h in enumerate((14, 24, 20, 36, 44)))),
    # base de données / tableau (données ouvertes, registre)
    "donnees": _cadre(
        f"<ellipse cx='92' cy='44' rx='38' ry='12' fill='{_A}'/>"
        f"<path d='M54 44v66c0 7 17 12 38 12s38-5 38-12V44' fill='{_S}' stroke='{_A}' stroke-width='3'/>"
        f"<path d='M54 66c0 7 17 12 38 12s38-5 38-12M54 88c0 7 17 12 38 12s38-5 38-12' fill='none' stroke='{_A}' stroke-width='3' opacity='.6'/>"
        f"<rect x='140' y='40' width='70' height='84' rx='10' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='M140 60h70M163 40v84M187 40v84' stroke='{_L}' stroke-width='2.5'/>"
        f"<path d='M148 74h8M171 74h9M194 74h9M148 90h8M171 90h9M194 90h9M148 106h8M171 106h9' stroke='{_U}' stroke-width='4' stroke-linecap='round'/>"),
    # bulles de discussion
    "discussion": _cadre(
        f"<path d='M50 44a14 14 0 0 1 14-14h70a14 14 0 0 1 14 14v34a14 14 0 0 1-14 14H82l-18 16v-16h0a14 14 0 0 1-14-14z' fill='{_A}'/>"
        f"<path d='M68 52h60M68 68h40' stroke='#fff' stroke-width='5' stroke-linecap='round' opacity='.9'/>"
        f"<path d='M110 82a12 12 0 0 1 12-12h66a12 12 0 0 1 12 12v30a12 12 0 0 1-12 12h-6v14l-16-14h-44a12 12 0 0 1-12-12z' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<circle cx='140' cy='97' r='5' fill='{_U}'/><circle cx='158' cy='97' r='5' fill='{_U}'/><circle cx='176' cy='97' r='5' fill='{_U}'/>"),
    # enveloppe (contact)
    "contact": _cadre(
        f"<rect x='54' y='46' width='132' height='86' rx='14' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='m58 52 62 46 62-46' fill='none' stroke='{_A}' stroke-width='4' stroke-linejoin='round'/>"
        f"<circle cx='184' cy='50' r='16' fill='{_U}'/><path d='M178 50h12M184 44v12' stroke='#fff' stroke-width='3' stroke-linecap='round'/>"),
    # cible + graphique caché (défi)
    "defi": _cadre(
        f"<rect x='44' y='36' width='112' height='92' rx='14' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        + _courbe(54, 50, 60, 64, [.3, .45, .35, .6, .5, .7], _A)
        + f"<rect x='116' y='44' width='34' height='76' rx='8' fill='{_A}' opacity='.18'/><text x='133' y='90' text-anchor='middle' font-size='24' font-weight='800' fill='{_A}' font-family='system-ui,sans-serif'>?</text>"
        f"<circle cx='186' cy='96' r='30' fill='{_S}' stroke='{_D}' stroke-width='4'/><circle cx='186' cy='96' r='18' fill='none' stroke='{_D}' stroke-width='4'/>"
        f"<circle cx='186' cy='96' r='6' fill='{_D}'/><path d='m186 96 26-26m0 0h-10m10 0v10' stroke='{_W}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/>"),
    # journal (point du jour, actualité, semaine)
    "journal": _cadre(
        f"<rect x='48' y='34' width='144' height='98' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='M62 52h64' stroke='{_A}' stroke-width='8' stroke-linecap='round'/>"
        f"<rect x='62' y='66' width='54' height='50' rx='8' fill='{_A}' opacity='.15'/>" + _courbe(66, 72, 46, 38, [.2, .4, .3, .75, .9], _U, 3.5)
        + "".join(f"<path d='M128 {70 + i * 12}h{46 - (i % 2) * 14}' stroke='{_L}' stroke-width='4' stroke-linecap='round'/>" for i in range(4))),
    # podium (classements)
    "podium": _cadre(
        f"<rect x='60' y='92' width='40' height='40' rx='6' fill='{_L}'/><rect x='100' y='70' width='40' height='62' rx='6' fill='{_A}'/>"
        f"<rect x='140' y='104' width='40' height='28' rx='6' fill='{_L}' opacity='.7'/>"
        f"<text x='120' y='106' text-anchor='middle' font-size='22' font-weight='800' fill='#fff' font-family='system-ui,sans-serif'>1</text>"
        f"<path d='M108 42h24v10a12 12 0 0 1-24 0z' fill='{_W}'/><path d='M120 64v-2' stroke='{_W}' stroke-width='4'/>"
        f"<path d='M108 46h-6a6 6 0 0 0 6 8M132 46h6a6 6 0 0 1-6 8' fill='none' stroke='{_W}' stroke-width='3'/>"),
    # calendrier (lettre du lundi, mois)
    "calendrier": _cadre(
        f"<rect x='60' y='38' width='120' height='94' rx='14' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='M60 64h120' stroke='{_L}' stroke-width='3'/><rect x='60' y='38' width='120' height='26' rx='14' fill='{_A}'/>"
        f"<path d='M88 30v16M152 30v16' stroke='{_L}' stroke-width='5' stroke-linecap='round'/>"
        + "".join(f"<rect x='{74 + (k % 5) * 20}' y='{74 + (k // 5) * 18}' width='12' height='10' rx='3' fill='{_U if k == 6 else _L}' opacity='{1 if k == 6 else .6}'/>" for k in range(15))),
    # profil / espace perso
    "espace": _cadre(
        f"<circle cx='96' cy='68' r='24' fill='{_A}'/><path d='M56 132a40 40 0 0 1 80 0' fill='{_A}' opacity='.8'/>"
        f"<rect x='146' y='48' width='62' height='80' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        f"<path d='m160 70 6 6 12-12' stroke='{_U}' stroke-width='4' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"
        f"<path d='M160 96h34M160 110h24' stroke='{_L}' stroke-width='5' stroke-linecap='round'/>"),
    # bouclier (règles, crédibilité)
    "bouclier": _cadre(
        f"<path d='M120 30 166 46v34c0 30-20 46-46 56-26-10-46-26-46-56V46z' fill='{_S}' stroke='{_A}' stroke-width='4' stroke-linejoin='round'/>"
        f"<path d='m100 82 14 14 28-28' stroke='{_U}' stroke-width='7' fill='none' stroke-linecap='round' stroke-linejoin='round'/>"),
    # loupe sur une courbe (analyse)
    "analyse": _cadre(
        f"<rect x='44' y='40' width='120' height='86' rx='12' fill='{_S}' stroke='{_L}' stroke-width='3'/>"
        + _courbe(54, 52, 100, 62, [.2, .5, .35, .65, .45, .8, .7], _A)
        + f"<circle cx='160' cy='92' r='26' fill='{_S}' fill-opacity='.6' stroke='{_W}' stroke-width='5'/><path d='m179 111 20 20' stroke='{_W}' stroke-width='8' stroke-linecap='round'/>"),
}

# chemin de la page → illustration (seulement des pages sans image aujourd'hui)
PAGES = {
    "formation/test-de-niveau.html": "quiz", "formation/examen.html": "quiz", "formation/entrainement.html": "quiz",
    "formation/objectifs.html": "quiz", "formation/revision.html": "revision", "academie-plus.html": "academie",
    "apprendre.html": "academie", "outils/convertisseur.html": "outils", "outils/plus-value.html": "outils",
    "outils/interets-composes.html": "outils", "outils/si-javais-investi.html": "outils", "outils/simulateur-stop-loss.html": "outils",
    "simulateur-boursier.html": "outils", "donnees-ouvertes.html": "donnees", "registre-previsions.html": "donnees",
    "chiffres-du-site.html": "donnees", "discussions.html": "discussion", "contact.html": "contact", "defi-du-jour.html": "defi",
    "point.html": "journal", "bourse-cette-semaine.html": "journal", "actu-bourse.html": "journal", "actu-bitcoin.html": "journal",
    "classements.html": "podium", "top-10-actions.html": "podium", "le-radar-du-lundi.html": "calendrier",
    "bourse-en-decembre.html": "calendrier", "bourse-en-janvier.html": "calendrier", "mon-espace.html": "espace",
    "regles-communaute.html": "bouclier", "avis-surs-verifies.html": "bouclier", "resultats.html": "bouclier",
    "analyse-approfondie.html": "analyse", "analyser-une-crypto.html": "analyse", "journal-ia.html": "analyse",
    "fiche-technique-ia.html": "analyse", "questions-bourse.html": "discussion", "connaissances.html": "academie",
    "en/verified-calls.html": "bouclier", "en/themes.html": "podium", "en/guides.html": "academie",
}

CSS = ("<style>.rb-illu{float:right;width:200px;max-width:38%;margin:-4px 0 12px 20px;line-height:0}"
       ".rb-illu svg{width:100%;height:auto;display:block}"
       "@media (max-width:640px){.rb-illu{float:none;width:160px;max-width:none;margin:0 auto 12px;display:block}}"
       "@media print{.rb-illu{display:none}}</style>")


def bloc(nom: str) -> str:
    s = ILLUS.get(nom)
    return f"<div class='rb-illu' aria-hidden='true'>{s}</div>" if s else ""


def ajouter(dossier: str) -> int:
    """Insère l'illustration après le premier </h1> de chaque page listée (une seule fois). Renvoie le nombre de pages."""
    n = 0
    for chemin, nom in PAGES.items():
        p = os.path.join(dossier, chemin)
        try:
            with open(p, encoding="utf-8") as f:
                h = f.read()
        except OSError:
            continue
        if "class='rb-illu'" in h:
            continue
        m = re.search(r"</h1>", h)
        if not m:
            continue
        h = h[:m.end()] + CSS + bloc(nom) + h[m.end():]
        with open(p, "w", encoding="utf-8") as f:
            f.write(h)
        n += 1
    return n
