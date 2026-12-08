"""Version 139 : « Le radar du lundi », la lettre de la semaine (page + flux RSS d'un numéro par semaine).

Pourquoi : faire revenir les visiteurs chaque semaine est le levier le plus solide pour la fréquentation. La page résume la
semaine (grands marchés, plus fortes hausses et baisses, ce que voit l'IA, le bilan honnête de ses résultats, le défi et le
chapitre de l'Académie de la semaine). Le flux radar-du-lundi.xml publie UN numéro par semaine (identifiant = la semaine) :
un service « RSS vers e-mail » peut l'envoyer automatiquement chaque lundi aux abonnés. Le bouton « Recevoir par e-mail »
n'apparaît que si l'adresse d'inscription est réglée (variable GitHub RADAR_NEWSLETTER) ; sinon on propose les alertes.
Aucune adresse e-mail ne passe par le site : l'inscription se fait chez le service choisi.
"""
from __future__ import annotations

import html
import os
from datetime import datetime, timedelta

from . import config

CHAPITRES = [("La Bourse, c'est quoi ?", "formation/bourse-c-est-quoi.html"), ("Les bougies et les tendances", "formation/bougies-tendances.html"),
             ("Les ETF pour débuter", "formation/etf-debutant.html"), ("Les intérêts composés", "formation/interets-composes.html"),
             ("Les dividendes", "formation/dividendes.html"), ("PER et rendement", "formation/ratios-per-rendement.html"),
             ("Diversifier", "formation/diversification.html"), ("La psychologie de l'investisseur", "formation/psychologie-investisseur.html"),
             ("Les krachs et les cycles", "formation/krachs-et-cycles.html"), ("Investir régulièrement", "formation/investir-regulierement.html"),
             ("Pourquoi un cours bouge", "formation/pourquoi-un-cours-bouge.html"), ("Arnaques et pièges", "formation/arnaques-et-pieges.html")]
REPERES = [("^FCHI", "CAC 40"), ("SPY", "S&P 500"), ("BTC-USD", "Bitcoin"), ("GC=F", "Or")]


def lien_inscription() -> str:
    """Adresse de la page d'inscription chez un service connu (sécurité : jamais un lien arbitraire)."""
    import re
    u = os.environ.get("RADAR_NEWSLETTER", "").strip()
    ok = re.fullmatch(r"https://(www\.)?(buttondown\.(com|email)|follow\.it|[a-z0-9-]+\.substack\.com|eepurl\.com|mailchi\.mp|"
                      r"[a-z0-9-]+\.sibforms\.com|sendfox\.com|[a-z0-9-]+\.kit\.com)/[A-Za-z0-9_.\-/?=&%]{0,120}", u)
    return u if ok else ""


def _semaine(d: datetime):
    lundi = (d - timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    an, no, _ = lundi.isocalendar()
    return lundi, f"{an}-S{no:02d}"


def _contenu(seo, payload, prefixe="") -> tuple[str, str]:
    """(html du numéro, titre). prefixe : chemin vers la racine du site (liens relatifs ou absolus pour l'e-mail)."""
    from .hebdo import avis_ia
    e, px = seo._e, seo._px
    T = [t for t in payload.get("titres", []) if t.get("prix")]
    par = {t["ticker"]: t for t in T}
    sem = lambda t: (t.get("perf") or {}).get("1 semaine")
    pct = lambda v: "–" if v is None else (("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v) * 100:.1f} %".replace(".", ","))
    cls = lambda v: "up" if (v or 0) > 0 else "down" if (v or 0) < 0 else ""
    lien = lambda t: f"<a href='{prefixe}titres/{seo.slug(t['ticker'])}.html'>{e(t['nom'])}</a>"
    lundi, cle = _semaine(datetime.now())
    morceaux = []
    rep = [(lib, par[tk]) for tk, lib in REPERES if tk in par]
    if rep:
        morceaux.append("<h2>La semaine en 4 repères</h2><div class='rl-k'>" + "".join(
            f"<div><span>{e(lib)}</span><b class='{cls(sem(t))}'>{pct(sem(t))}</b><small>sur la semaine</small></div>"
            for lib, t in rep) + "</div>")
    actifs = [t for t in T if isinstance(sem(t), (int, float)) and t.get("marche") != "crypto"]
    if len(actifs) >= 6:
        haut = sorted(actifs, key=lambda t: -sem(t))[:3]
        bas = sorted(actifs, key=lambda t: sem(t))[:3]
        morceaux.append("<h2>Ce qui a le plus bougé (actions et ETF)</h2><div class='rl-2'><div><b>Plus fortes hausses</b><ul>"
                        + "".join(f"<li>{lien(t)} <span class='up'>{pct(sem(t))}</span></li>" for t in haut) + "</ul></div><div><b>Plus fortes baisses</b><ul>"
                        + "".join(f"<li>{lien(t)} <span class='down'>{pct(sem(t))}</span></li>" for t in bas) + "</ul></div></div>")
    av = [(t, *avis_ia(t, payload.get("modele"))) for t in T]
    av = [x for x in av if x[1] is not None]
    if av:
        part = sum(1 for x in av if x[1] >= .5) / len(av)
        nets = [x for x in av if x[3] != "faible"]
        hausse = sorted([x for x in nets if x[1] >= .5], key=lambda x: -x[1])[:3]
        baisse = sorted([x for x in nets if x[1] < .5], key=lambda x: x[1])[:3]
        ch = lambda x: round((x[1] if x[2] > 0 else 1 - x[1]) * 100)
        intro = "Ses avis les plus nets :"
        if not hausse and not baisse:
            # version 140 : semaine sans aucun avis net : on le dit, et on montre ses penchants (avis faibles) plutôt que deux listes vides
            hausse = sorted([x for x in av if x[1] >= .5], key=lambda x: -x[1])[:3]
            baisse = sorted([x for x in av if x[1] < .5], key=lambda x: x[1])[:3]
            intro = ("Cette semaine, elle n'a <b>aucun avis net</b> : elle reste prudente sur tous les titres. "
                     "Ses penchants les plus marqués, à prendre avec beaucoup de recul :")
        morceaux.append(f"<h2>Ce que voit l'IA pour le mois qui vient</h2><p>Elle voit <b>{round(part * 100)} %</b> des {len(av)} titres suivis à la hausse. "
                        f"{intro}</p><div class='rl-2'><div><b>Plutôt en hausse</b><ul>"
                        + ("".join(f"<li>{lien(x[0])} <span class='up'>↑ {ch(x)}/100</span></li>" for x in hausse) or "<li class='muted'>aucun avis net</li>")
                        + "</ul></div><div><b>Plutôt en baisse</b><ul>"
                        + ("".join(f"<li>{lien(x[0])} <span class='down'>↓ {ch(x)}/100</span></li>" for x in baisse) or "<li class='muted'>aucun avis net</li>")
                        + "</ul></div></div><p class='muted' style='font-size:14px'>Sur le sens du prix, l'IA fait à peine mieux que le hasard : "
                        "ce sont des avis, pas des conseils.</p>")
    D = ((payload.get("suivi") or {}).get("detail") or {})
    FM = D.get("fourchette_par_marche") or {}
    S = (payload.get("suivi") or {})
    if FM or S.get("nb_verifiees"):
        lignes = "".join(f"<li>Fourchette « 8 fois sur 10 » des {('actions' if k == 'actions' else 'cryptos')} : tenue <b>{round(v['taux'] * 100)} %</b> du temps ({v['nb']} cas).</li>"
                         for k, v in FM.items())
        morceaux.append("<h2>Le bilan honnête</h2><ul>" + lignes
                        + f"<li><a href='{prefixe}resultats.html'>Tous les résultats vérifiés</a>, ratés compris.</li></ul>")
    no = int(cle.split("S")[1])
    chap = CHAPITRES[no % len(CHAPITRES)]
    morceaux.append("<h2>Ta semaine sur le site</h2><ul>"
                    f"<li>Le <a href='{prefixe}defi-du-jour.html'>Défi du jour</a> : un vrai graphique masqué, bats l'IA en 2 minutes.</li>"
                    f"<li>Le palmarès de l'année : <a href='{prefixe}{seo._lien_palmares()[1]}'>{e(seo._lien_palmares()[0])}</a>.</li>"
                    f"<li>Le chapitre de la semaine : <a href='{prefixe}{chap[1]}'>{e(chap[0])}</a> (Académie gratuite).</li>"
                    f"<li>Ton <a href='{prefixe}index.html#prono'>pronostic du jour</a>, pour garder ta série.</li></ul>")
    titre = f"Le radar du lundi · semaine du {seo.date_longue(lundi.strftime('%Y-%m-%d'))}"
    return "".join(morceaux), titre


CSS = (".rl-k{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.rl-k div{padding:12px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}"
       ".rl-k span{display:block;font-size:13px;color:var(--muted)}.rl-k b{display:block;font-size:24px;font-family:var(--m)}.rl-k small{color:var(--muted)}"
       ".rl-2{display:grid;grid-template-columns:1fr 1fr;gap:12px}.rl-2>div{padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}"
       ".rl-2 ul{margin:6px 0 0;padding-left:18px}.rl-ab{padding:18px;border-radius:16px;border:1px solid var(--accent);background:color-mix(in srgb,var(--accent) 9%,transparent);margin:18px 0}"
       "@media (max-width:640px){.rl-k{grid-template-columns:1fr 1fr}.rl-2{grid-template-columns:1fr}}")


def generer(seo, base, dossier, csp, payload) -> list:
    contenu, titre = _contenu(seo, payload)
    insc = lien_inscription()
    abo = ("<div class='rl-ab'><b>Reçois-le chaque lundi matin par e-mail</b><p style='margin:6px 0 10px'>Gratuit, une fois par semaine, "
           "désinscription en un clic. L'inscription se fait chez notre service d'envoi : ton adresse ne passe pas par ce site.</p>"
           + (f"<a class='btn' href='{seo._e(insc)}' target='_blank' rel='noopener noreferrer'>Recevoir le radar du lundi</a>" if insc else
              "<p class='muted' style='margin:0'>L'envoi par e-mail arrive bientôt. En attendant : <a href='mon-espace.html#rb-alertes'>active les alertes sur ton téléphone</a> "
              "ou suis le <a href='radar-du-lundi.xml'>flux RSS</a>.</p>") + "</div>")
    corps = ("<style>" + CSS + "</style>"
             f"<h1>{seo._e(titre)}</h1><p class='muted'>La lettre de la semaine de Radar Bourse : les marchés, ce que voit l'IA, ses vrais résultats, "
             "et de quoi apprendre. 3 minutes de lecture. Mise à jour chaque jour, envoyée chaque lundi.</p>"
             + abo + contenu
             + "<p class='muted' style='font-size:14px;margin-top:20px'>Projet éducatif, pas un conseil en investissement.</p>")
    with open(os.path.join(dossier, "le-radar-du-lundi.html"), "w", encoding="utf-8") as f:
        f.write(seo._page(base, f"Le radar du lundi : la lettre gratuite de la Bourse et de la crypto | {seo.NOM}",
                          "Chaque lundi : les marchés de la semaine, les avis de l'IA, ses résultats vérifiés et un chapitre pour apprendre. Gratuit.",
                          "le-radar-du-lundi.html", corps, csp=csp))
    urls = [("le-radar-du-lundi.html", "daily", "0.6")]
    if base:   # le flux RSS (liens absolus, pour l'e-mail) : un seul numéro, identifié par la semaine
        contenu_abs, _ = _contenu(seo, payload, prefixe=base)
        lundi, cle = _semaine(datetime.now())
        date_rss = lundi.strftime("%a, %d %b %Y 07:00:00 +0100")
        rss = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<rss version=\"2.0\" xmlns:atom=\"http://www.w3.org/2005/Atom\"><channel>"
               f"<title>Le radar du lundi · {html.escape(seo.NOM)}</title><link>{html.escape(base)}le-radar-du-lundi.html</link>"
               f"<atom:link href=\"{html.escape(base)}radar-du-lundi.xml\" rel=\"self\" type=\"application/rss+xml\"/>"
               "<description>La lettre de la semaine : marchés, avis de l'IA, résultats vérifiés, un chapitre pour apprendre.</description><language>fr-fr</language>"
               f"<item><title>{html.escape(titre)}</title><link>{html.escape(base)}le-radar-du-lundi.html?s={cle}</link>"
               f"<guid isPermaLink=\"false\">radar-du-lundi-{cle}</guid><pubDate>{date_rss}</pubDate>"
               f"<description><![CDATA[{contenu_abs.replace(']]>', ']]&gt;')}<p>Projet éducatif, pas un conseil en investissement.</p>]]></description></item>"
               "</channel></rss>")
        with open(os.path.join(dossier, "radar-du-lundi.xml"), "w", encoding="utf-8") as f:
            f.write(rss)
    return urls
