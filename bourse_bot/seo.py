"""Référencement : tout ce qui aide Google et les réseaux sociaux à trouver et présenter le site.

- une page HTML statique par titre (lisible par Google sans JavaScript) ;
- un glossaire des indicateurs (pages très recherchées) ;
- sitemap.xml, robots.txt, image de partage, icônes et manifeste (installation sur téléphone) ;
- balises <meta> : description, Open Graph, Twitter, adresse canonique, données structurées.
"""
from __future__ import annotations

import html
import math
import json
import os
import re
from datetime import datetime

from . import config
from .hebdo import CSS as _CSS_HEBDO
from .transitions import CSS as _CSS_VT, JS as _JS_VT
_CSS_VERDICT = (".v-carte{border:1px solid var(--line);border-left:4px solid var(--up);border-radius:12px;padding:14px 18px;margin:14px 0;background:var(--surface)}"
                ".v-carte.v-down{border-left-color:var(--down)}.v-sur{margin:0;font-size:13px;color:var(--muted)}"
                ".v-phrase{font-size:20px;margin:4px 0 10px;line-height:1.35}.v-tri{display:flex;height:10px;border-radius:5px;overflow:hidden;gap:2px;background:var(--line)}"
                ".v-tri i{display:block}.v-tri .h{background:var(--up)}.v-tri .s{background:var(--muted);opacity:.5}.v-tri .b{background:var(--down)}"
                ".v-leg{display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;font-size:13px;margin:6px 0 0}"
                ".v-alerte{margin:10px 0 0;font-size:13.5px;padding:8px 10px;border-radius:8px;border:1px solid var(--warn)}"
                ".v-note{margin:8px 0 0;font-size:12.5px;color:var(--muted)}"
                # version 147 : la carte d'avis devient le « tableau de bord » de la fiche : jauge ronde + phrase
                ".v-carte{--vc:var(--up);background:linear-gradient(135deg,color-mix(in srgb,var(--vc) 9%,var(--surface)),var(--surface) 60%);border-left-width:1px;padding:18px 20px}"
                ".v-carte.v-down{--vc:var(--down)}.v-haut{display:flex;gap:18px;align-items:center}"
                ".v-jauge{flex:none;width:92px;height:92px;position:relative}.v-jauge svg{width:100%;height:100%;transform:rotate(-90deg)}"
                ".v-jauge circle{fill:none;stroke-width:9}.v-jauge .f{stroke:var(--line)}.v-jauge .p{stroke:var(--vc);stroke-linecap:round}"
                ".v-jauge b{position:absolute;inset:0;display:grid;place-content:center;text-align:center;font:700 26px/1 var(--f-display,Georgia,serif);color:var(--ink,inherit)}"
                ".v-jauge b small{display:block;font:500 11px/1.2 var(--f-body,system-ui);color:var(--muted);margin-top:3px}"
                ".v-haut .v-phrase{margin:4px 0 0}.v-conf{display:inline-block;margin-top:8px;font-size:12.5px;padding:3px 10px;border-radius:99px;border:1px solid color-mix(in srgb,var(--vc) 45%,transparent);color:var(--ink,inherit)}"
                ".f-actions{display:flex;flex-wrap:wrap;gap:8px;margin:-4px 0 18px}.f-actions{min-height:38px}.f-actions .btn{font-size:14px;padding:8px 14px;border-radius:99px}"
                + __import__("bourse_bot.ou_acheter", fromlist=["x"]).CSS +
                ".v-four{margin:16px 0 4px}.v-axe{position:relative;height:12px;border-radius:99px;margin:8px 0;background:linear-gradient(90deg,color-mix(in srgb,var(--down) 55%,var(--line)),var(--line) 45%,var(--line) 55%,color-mix(in srgb,var(--up) 55%,var(--line)))}"
                ".v-axe i{position:absolute;top:50%;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;background:var(--ink,#e4ebf5);border:4px solid var(--accent)}"
                ".v-bornes{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:0;font-variant-numeric:tabular-nums}.v-bornes b{font-size:18px}.v-bornes span{font-size:12.5px;color:var(--muted);text-align:center}"
                ".f-prix{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px;margin:6px 0 0}.f-prix b{font:700 clamp(38px,6vw,54px)/1.05 var(--f-display,Georgia,serif);font-variant-numeric:tabular-nums}.f-prix span{font-weight:600;font-size:16px}.f-date{margin-top:4px;font-size:13.5px}"
                "@media(max-width:480px){.v-jauge{width:76px;height:76px}.v-jauge b{font-size:22px}.v-phrase{font-size:18px}.v-carte{padding:16px}}")
from .graphique_pro import CSS as _CSS_GP
from .trois_parties import CSS as _CSS_TROIS, barre as _barre_trois, partie_de as _partie_de

NOM = "Radar Bourse"
SLOGAN = "Analyse et prévisions boursières à un mois, expliquées simplement"
TITRE_ACCUEIL = "Radar Bourse : prévisions bourse et crypto par IA, gratuites"   # le nom en premier : recherches « radar bourse »
DESCRIPTION = ("Prévisions bourse et crypto par IA, gratuites : agitation à un mois, risque de chute, simulateur boursier "
               "à 10 000 € virtuels. Résultats vérifiés publiquement.")
def description_accueil(payload: dict | None = None) -> str:
    """Version 61 : la description de l'accueil dans Google annonce un vrai chiffre mesuré (s'il est disponible et au-dessus de 60 %)."""
    rq = (((payload or {}).get("modele") or {}).get("risque") or {})
    av, sr = rq.get("avis_surs") or {}, rq.get("sens_recent") or {}
    if (av.get("taux") or 0) > 0.75:   # version 63 : le chiffre des avis sûrs
        from . import chiffres   # version 92 : chiffre réel, et on dit sur quoi porte la réussite (l'agitation, pas le sens)
        n = chiffres.nb_fr(chiffres._plancher(chiffres.get().get("nb_avis_ia"))) if chiffres.get() else None
        # version 154 : plus de pourcentage dans la description Google. Repris tel quel par les annuaires (SaaSHub en a fait
        # « 81 % success rate »), il laissait croire à 81 % de bons sens de prévision, alors qu'il portait sur l'agitation.
        d = (f"Avis de l'IA sur plus de {n} actions et cryptos, chaque prévision vérifiée en public, ratés compris, "
             "et Académie gratuite pour apprendre la Bourse.") if n else ""
        if d and len(d) <= 160:
            return d
    if (sr.get("taux") or 0) > 0.6:
        d = ("Prévisions bourse et crypto par IA, gratuites : agitation du mois suivant, risque de chute, simulateur. "
             "Toutes les prévisions vérifiées en public.")
        if len(d) <= 160:
            return d
    return DESCRIPTION


MOTS_CLES = ("radar bourse, bourse pour débutant, apprendre la bourse, formation bourse gratuite, comment investir en bourse, débuter en bourse, quiz bourse, prédiction bourse, prédiction bitcoin, prédiction crypto, prévision bourse IA, prévision action, prévision crypto, prévision bitcoin, simulateur boursier gratuit, "
             "portefeuille virtuel, risque de chute action, volatilité, CAC 40, S&P 500, convertisseur bitcoin euro, "
             "si j'avais investi, intérêts composés, calcul plus-value flat tax, apprendre la bourse, krach boursier, "
             "risque de krach, bulle IA bourse, actu bourse, actu bitcoin, actualité crypto, CAC 40 aujourd'hui, prévision Nvidia, "
             "prévision LVMH, prévision Tesla, ETF, cryptomonnaie, investir en bourse débutant, actions internationales, "
             "prévision Toyota, prévision TSMC, prévision Alibaba, action japonaise, action chinoise, avis sûrs IA, volatilité prévue, "
             "prévision action IA gratuite, IA bourse fiable, site prédiction bourse sans inscription, portefeuille virtuel bourse gratuit, "
             "simulateur de trading sans argent réel, jeu bourse en ligne gratuit, si j'avais investi simulateur, comparateur d'actions gratuit, "
             "calendrier résultats entreprises, risque de krach boursier aujourd'hui, "
             "bourse aujourd'hui, prévisions boursières, prévision boursière semaine prochaine, krach IA, bulle IA krach, "
             "l'action va-t-elle remonter, faut-il acheter cette action, cours action aujourd'hui, prévision crypto 2027, "
             "prévision XRP, prévision Dash, prévision Filecoin, prévision Bitcoin Cash, prévision Polkadot")
# version 82 : suffixe du ticker → code de la place tel que Google l'affiche (et que les gens le recopient)
PLACES_CODES = {"PA": "EPA", "HK": "HKG", "TW": "TPE", "T": "TYO", "DE": "ETR", "F": "FRA", "L": "LON", "AS": "AMS", "MI": "BIT",
                "SW": "SWX", "MC": "BME", "BR": "EBR", "LS": "ELI", "CO": "CPH", "ST": "STO", "HE": "HEL", "OL": "OSL",
                "NS": "NSE", "BO": "BOM", "KS": "KRX", "SS": "SHA", "SZ": "SHE", "AX": "ASX", "TO": "TSE", "SA": "BVMF"}
LIB_SIGNAL = {"ACHAT FORT": "haussier fort", "ACHAT": "haussier", "NEUTRE": "neutre",
              "VENTE": "baissier", "VENTE FORTE": "baissier fort"}

GLOSSAIRE = [
    ("Bougie (chandelier japonais)", "Représente une journée de cotation : le corps va du prix d'ouverture au prix de clôture (vert si le prix a monté, rouge s'il a baissé), les fines mèches montrent le plus haut et le plus bas du jour."),
    ("Moyenne mobile (SMA)", "Moyenne des cours de clôture sur les N dernières séances. La moyenne 200 jours sert de repère pour la tendance de fond : un cours au-dessus est généralement vu comme un signe de bonne santé."),
    ("Moyenne mobile exponentielle (EMA)", "Moyenne qui donne plus de poids aux séances récentes, donc réagit plus vite que la SMA."),
    ("Golden cross / death cross", "Croisement de la moyenne 50 jours au-dessus (golden cross) ou en dessous (death cross) de la moyenne 200 jours. Signal de changement de tendance de long terme, souvent tardif."),
    ("RSI", "Indicateur de 0 à 100 qui mesure la vitesse des hausses et des baisses récentes. Au-dessus de 70 : titre peut-être monté trop vite (surachat). Sous 30 : peut-être trop baissé (survente)."),
    ("Divergence", "Situation où le prix fait un nouveau sommet alors que le RSI n'en fait pas (divergence baissière), ou l'inverse (divergence haussière). Signale un essoufflement possible."),
    ("MACD", "Différence entre deux moyennes exponentielles (12 et 26 jours). Quand elle passe au-dessus de sa propre moyenne, l'élan devient haussier."),
    ("Bandes de Bollinger", "Enveloppe autour de la moyenne 20 jours, à deux écarts-types. Quand les bandes se resserrent fortement (« squeeze »), un mouvement important suit souvent."),
    ("ATR", "Average True Range : amplitude moyenne d'une séance. Sert à mesurer la volatilité et à placer un stop-loss à une distance raisonnable."),
    ("ADX", "Mesure la force d'une tendance, quel que soit son sens. Au-dessus de 25 : tendance nette."),
    ("Stochastique", "Position du cours entre le plus bas et le plus haut des 14 dernières séances (0 à 100). Au-dessus de 80 : haut de fourchette, sous 20 : bas de fourchette."),
    ("Ichimoku", "Méthode japonaise qui dessine un « nuage » de support et de résistance. Un cours au-dessus du nuage est considéré comme haussier."),
    ("Supertrend", "Ligne qui suit le cours à une distance fondée sur l'ATR et change de côté quand la tendance se retourne."),
    ("Volume", "Nombre de titres échangés. Une hausse avec de forts volumes est jugée plus solide qu'une hausse avec peu d'échanges."),
    ("OBV, MFI, Chaikin Money Flow", "Indicateurs qui combinent prix et volumes pour estimer si l'argent entre (pression acheteuse) ou sort (pression vendeuse)."),
    ("VWAP", "Prix moyen pondéré par les volumes : le prix moyen réellement payé par les investisseurs sur la période."),
    ("Support et résistance", "Niveaux de prix où le cours a souvent rebondi (support) ou buté (résistance). Une cassure de ces niveaux est souvent suivie d'un mouvement marqué."),
    ("Stop-loss", "Niveau de prix fixé à l'avance où l'on vend pour limiter une perte. Indispensable pour gérer le risque."),
    ("Règle des 1 à 2 %", "Ne jamais risquer plus de 1 à 2 % de son capital total sur une seule opération, pour survivre à une série de pertes."),
    ("PER", "Price Earning Ratio : prix de l'action divisé par le bénéfice par action. Indique combien le marché paie chaque euro de bénéfice."),
    ("VIX", "« Indice de la peur » : volatilité attendue de la Bourse américaine. Sous 15 : calme. Au-dessus de 30 : forte nervosité."),
    ("Fear & Greed crypto", "Indice de sentiment des investisseurs en cryptos, de 0 (peur extrême) à 100 (avidité extrême)."),
    ("Probabilité calibrée", "Probabilité recalée sur ce qui s'est réellement passé : « 60 % » signifie que, dans des situations comparables, la hausse s'est produite environ 6 fois sur 10."),
    ("Validation walk-forward", "Méthode de test où le modèle est entraîné sur le passé puis évalué sur une période qu'il n'a jamais vue, comme dans la réalité. Évite les résultats trop beaux pour être vrais."),
    ("Simulation de Monte-Carlo", "Rejoue des milliers de scénarios possibles à partir des variations passées du titre pour montrer l'éventail des résultats, plutôt qu'un seul chiffre."),
]

_COULEURS_SOMBRES = ("--bg:#0a111d;--surface:#111a29;--surface-2:#162133;--ink:#e4ebf5;--muted:#8c9bb0;--line:#22314a;"
                     "--accent:#7398ff;--on-accent:#0a111d;--accent-soft:#1a2747;--up:#35c27d;--up-soft:#11301f;--down:#ff6b62;--down-soft:#3a1716;color-scheme:dark")
# Version 51 : toutes les pages ont la même identité que l'appli (en-tête, logo, menu en pastilles, thème clair/sombre partagé)
CSS_PAGE = """:root{--bg:#eef1f5;--surface:#fff;--surface-2:#f6f8fb;--ink:#0f1b2d;--muted:#5a6a80;--line:#d9e0e8;--accent:#1d4fd8;--accent-soft:#e3eafc;
--up:#07743f;--up-soft:#dcf2e6;--down:#b42a25;--down-soft:#fbe3e1;
--f:"IBM Plex Sans","Plex Repli",system-ui,-apple-system,"Segoe UI",sans-serif;--d:"Newsreader","Newsreader Repli",Georgia,"Times New Roman",serif;--m:"IBM Plex Sans","Plex Repli",system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){""" + _COULEURS_SOMBRES + """}}
:root[data-theme="dark"]{""" + _COULEURS_SOMBRES + """}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 var(--f)}.m{font-variant-numeric:tabular-nums}
.g{padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.w{max-width:860px;margin:0 auto;padding-block:22px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.skip{position:absolute;left:12px;top:-60px;z-index:60;background:var(--ink);color:var(--surface);padding:8px 14px;border-radius:8px;font-weight:600;text-decoration:none}.skip:focus{top:12px}
.top{position:sticky;top:0;z-index:5;background:var(--surface);border-bottom:1px solid var(--line)}
.top .in{max-width:1240px;margin:0 auto;display:flex;align-items:center;gap:12px;padding-block:10px}
.brand{display:flex;align-items:center;gap:10px;margin-right:auto;text-decoration:none;color:var(--ink);min-width:0}
.brand svg{width:26px;height:26px;flex:none;view-transition-name:logo}.brand b{font-family:var(--d);font-size:22px;font-weight:700;white-space:nowrap}
.brand span{font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ouvrir{flex:none;text-decoration:none;font-size:13.5px;font-weight:600;color:var(--surface);background:var(--ink);padding:6px 12px;border-radius:8px;white-space:nowrap}
.theme-btn{flex:none;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:8px;width:34px;height:30px;display:grid;place-items:center;cursor:pointer}
.nav-ligne{max-width:1240px;margin:0 auto;display:flex;align-items:flex-start;gap:6px;position:relative}
.nav-ligne .nav-sec{flex:1;min-width:0;margin:0}
.plus{flex:none;position:relative;padding-bottom:10px}
.plus>summary{list-style:none;cursor:pointer;font-size:13.5px;font-weight:600;color:var(--ink);padding:6px 12px;border-radius:99px;border:1px solid var(--line);white-space:nowrap;background:var(--surface)}
.plus>summary::-webkit-details-marker{display:none}.plus[open]>summary{background:var(--ink);color:var(--surface)}
.plus-panneau{position:absolute;right:0;top:calc(100% - 4px);z-index:20;background:var(--surface);border:1px solid var(--line);border-radius:12px;
  box-shadow:0 14px 34px rgba(5,10,20,.18);padding:10px;width:min(560px,calc(100vw - 32px));display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:2px}
.plus-panneau a{display:block;padding:8px 10px;border-radius:8px;color:var(--ink);text-decoration:none;font-size:14px}
.plus-panneau a:hover,.plus-panneau a:focus-visible{background:var(--bg)}
.plus-panneau a[aria-current]{font-weight:700;background:var(--bg)}
/* version 69.1 : menu rangé par thème ; sur téléphone, un seul bouton « Menu » au lieu d'une barre qui défile */
.plus-panneau:has(.plus-groupe){width:min(900px,calc(100vw - 32px));grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px 14px;padding:14px;border-radius:14px}
.plus-groupe{display:flex;flex-direction:column;gap:1px}
.plus-une{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;padding-bottom:12px;margin-bottom:2px;border-bottom:1px solid var(--line)}
.plus-panneau a.plus-carte{display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;column-gap:10px;align-items:center;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--bg)}
.plus-panneau a.plus-carte:hover,.plus-panneau a.plus-carte:focus-visible{border-color:var(--accent)}
.plus-ic{grid-row:1/3;display:grid;place-items:center;width:36px;height:36px;border-radius:10px;background:color-mix(in srgb,var(--accent) 16%,transparent);color:var(--accent)}
.plus-carte b{font-size:14px}.plus-carte small{font-size:12.5px;color:var(--muted);line-height:1.3}
@media (max-width:900px){.plus-une{grid-template-columns:1fr 1fr}}
.plus-titre{font-size:12.5px;font-weight:700;color:var(--accent);padding:4px 10px;border-bottom:1px solid var(--line);margin-bottom:4px}
.plus-principal,.plus-principal-plat{display:none}
.plus-principal-plat{grid-column:1/-1;border-bottom:1px solid var(--line);padding-bottom:6px;margin-bottom:4px;grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
.plus-mobile,.plus-mobile-t{display:none}
.plus-seul{display:none}
.top .nav-sec{flex-wrap:wrap;overflow:visible;row-gap:6px}
/* version 177 : entre 761 et 1240 px, une pastille isolée passait à la ligne (« Tous les titres suivis » seule sous la barre) :
   la barre reste sur une ligne et défile, avec un fondu à droite ; le sous-titre du logo se cache quand la place manque */
@media (min-width:761px) and (max-width:1240px){
  .top .nav-sec{flex-wrap:nowrap;overflow-x:auto;scroll-snap-type:x proximity;-webkit-mask-image:linear-gradient(90deg,#000 92%,transparent);mask-image:linear-gradient(90deg,#000 92%,transparent)}
  .top .nav-sec a{scroll-snap-align:start}}
@media (max-width:1180px){.brand span{display:none}}
/* version 126 : un seul style de lien dans la barre (les liens colorés en bleu et en or faisaient « bricolé ») ; seule la page en cours ressort */
@media (prefers-reduced-motion:no-preference){.plus[open] .plus-panneau{animation:menu-ouvre .22s cubic-bezier(.2,.8,.2,1) both}
  @keyframes menu-ouvre{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}}
@media (max-width:760px){
  .nav-ligne .nav-sec{display:none}
  .nav-ligne{position:absolute;right:16px;top:9px;max-width:none}
  .top .in{padding-right:104px}
  .plus{padding:0}
  .plus>summary{display:flex;align-items:center;gap:8px;padding:6px 12px}
  .plus-large{display:none}.plus-mobile-t{display:inline}
  .plus-mobile{display:inline-grid;gap:3px}.plus-mobile i{display:block;width:16px;height:2px;border-radius:2px;background:currentColor}
  .plus-panneau{position:fixed;left:12px;right:12px;width:auto!important;top:58px;max-height:calc(100vh - 72px);overflow-y:auto}
  .plus-panneau{z-index:70;max-height:calc(100dvh - 70px);overscroll-behavior:contain;box-shadow:0 0 0 100vmax rgba(5,10,20,.55),0 18px 50px rgba(0,0,0,.4)}
  body:has(.plus[open]){overflow:hidden}
  .plus-principal{display:flex}.plus-principal-plat{display:grid}
  .plus-seul{display:block}
  .brand b{overflow:hidden;text-overflow:ellipsis}
}
@media (max-width:480px){.top .ouvrir{display:none}}
@media (max-width:420px){main .carte table{display:block;max-width:100%;overflow-x:auto}main input,main select{min-width:0;max-width:100%}}
.nav-sec{max-width:1240px;margin:0 auto;display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;padding-bottom:10px}
.nav-sec::-webkit-scrollbar{display:none}
.nav-sec a{flex:none;text-decoration:none;color:var(--muted);font-size:13.5px;font-weight:600;padding:6px 11px;border-radius:99px;border:1px solid transparent;white-space:nowrap}
.nav-sec a:hover{color:var(--ink);border-color:var(--line)}.nav-sec a[aria-current]{color:var(--surface);background:var(--ink)}
@media (max-width:560px){.brand span{display:none}.brand b{font-size:19px}.ouvrir{padding:6px 10px}}
@media (max-width:380px){.brand svg{display:none}}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
a{color:var(--accent);text-underline-offset:2px}h1,h2,h3{font-family:var(--d);line-height:1.15;text-wrap:balance}h1{font-size:clamp(28px,5vw,40px);margin:10px 0 8px}
h2{font-size:21px;margin:30px 0 10px}h3{font-size:17px;margin:20px 0 6px}.m{font-family:var(--m);font-variant-numeric:tabular-nums}.muted{color:var(--muted)}
.carte{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}
.grille{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.k b{display:block;font-family:var(--m);font-size:20px;font-weight:500}.k>span{font-size:13px;color:var(--muted)}
.up{color:var(--up)}.down{color:var(--down)}.btn{display:inline-block;background:var(--ink);color:var(--surface);padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:600}
button.btn{font:inherit;font-weight:600;border:1px solid transparent;cursor:pointer;line-height:1.3}.btn.ghost{background:var(--surface);color:var(--ink);border:1px solid var(--line)}.btn.ghost:hover{border-color:var(--muted)}.f-actions .btn.ghost{background:var(--ink);color:var(--surface);border-color:transparent}.btn[aria-pressed=true]{background:var(--accent);color:var(--on-accent,#0b1220);border-color:transparent}button.btn:disabled{opacity:.55;cursor:default}main :where(input[type=number],input[type=text],input[type=email],input[type=search],textarea,select):where(:not([class])){font:inherit;font-size:16px;padding:9px 11px;border-radius:9px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}main :where(input,textarea,select):where(:not([class])):focus-visible{border-color:var(--accent)}.rbc-v-bt{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}.rbc-v-bt .btn{padding:10px 18px;border-radius:99px}.rb-seuil label{display:flex;flex-direction:column;gap:4px;font-size:13.5px;color:var(--muted)}
table{width:100%;border-collapse:collapse}td,th{padding:8px 6px;border-bottom:1px solid var(--line)}td:last-child{text-align:right}td{font-variant-numeric:tabular-nums}tbody tr{transition:background .15s}tbody tr:hover{background:color-mix(in srgb,var(--accent) 6%,transparent)}
.liste{columns:2 300px;column-gap:28px;padding:0;margin:10px 0;list-style:none}
.liste li{break-inside:avoid;padding:7px 0;border-bottom:1px solid var(--line)}
.liste a{text-decoration:none;color:var(--ink);font-weight:500}.liste a:hover{color:var(--accent);text-decoration:underline}
main>p:first-of-type,main>.carte:first-of-type{margin-top:6px}
.avert{font-size:13.5px;color:var(--muted);border-top:1px solid var(--line);margin-top:40px;padding-top:14px}
footer .muted{font-size:13.5px}
.pied{margin-top:48px;border-top:1px solid var(--line);padding:18px 0 26px;display:grid;gap:10px}
.pied-liens{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px}.pied-liens a{color:var(--ink);text-decoration:none;opacity:.85}.pied-liens a:hover{opacity:1;text-decoration:underline}
.pied-legal{font-size:12.5px;color:var(--muted);margin:0;max-width:80ch;line-height:1.5}.pied-legal a{color:inherit}
.pied-credits{font-size:11.5px;color:var(--muted);margin:0}.pied-credits a{color:inherit;text-decoration:none}.pied-credits a:hover{text-decoration:underline}
dt{font-weight:700;margin-top:16px}dd{margin:4px 0 0}nav.fil{font-size:14px}
html.contraste{--muted:#2f3b4c;--line:#8795a8}html.contraste[data-theme="dark"]{--muted:#c3cede;--line:#4b5d78}
html.lisible body{letter-spacing:.02em;word-spacing:.08em;line-height:1.75}
.partager-page{display:block;font-size:14px;margin-top:34px}.sr{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;margin:-1px;padding:0;border:0}
html.texte-115 body{font-size:18px}html.texte-130 body{font-size:20px}
.courbe{margin:16px 0 6px}.courbe svg{width:100%;height:auto;display:block;overflow:visible}
.cs-grille{stroke:var(--line);stroke-width:1;stroke-dasharray:2 4}.cs-g1{stop-color:var(--accent);stop-opacity:.28}.cs-g2{stop-color:var(--accent);stop-opacity:0}
.cs-aire{fill:url(#csg)}.cs-ligne{fill:none;stroke:var(--accent);stroke-width:2.2;stroke-linejoin:round}
.cs-haut{fill:var(--up);fill-opacity:.2}.cs-bas{fill:var(--down);fill-opacity:.2}
.cs-med{fill:none;stroke:var(--ink);stroke-width:2;stroke-dasharray:6 5}
.cs-h50,.cs-b50{fill:none;stroke-width:1.2;stroke-dasharray:1 3}.cs-h50{stroke:var(--up)}.cs-b50{stroke:var(--down)}
.courbe{--sc:var(--muted)}.courbe.s-up{--sc:var(--up)}.courbe.s-down{--sc:var(--down)}
.cs-b80{fill:var(--sc);fill-opacity:.13}.cs-b50z{fill:var(--sc);fill-opacity:.28}.cs-medv{fill:none;stroke:var(--sc);stroke-width:3;stroke-linecap:round}
.cs-fin{fill:var(--sc);stroke:var(--surface);stroke-width:2}.cs-t-v{fill:var(--sc);font-weight:700}.cs-t-l{fill:var(--muted)}
.cs-verdict{font:700 15px var(--m);fill:var(--sc)}
.cs-leg .l-v::before{background:var(--sc)!important;height:3px}.cs-leg .l-z50::before{background:var(--sc)!important;opacity:.45;height:9px}.cs-leg .l-z80::before{background:var(--sc)!important;opacity:.2;height:9px}
@media (prefers-reduced-motion:no-preference){.cs-b80,.cs-b50z,.cs-medv,.cs-fin,.cs-verdict,.cs-t{animation:cs-app .6s ease-out 1.1s both}@keyframes cs-app{from{opacity:0}to{opacity:1}}}
.cs-auj{stroke:var(--muted);stroke-dasharray:3 4}.cs-point{fill:var(--accent);stroke:var(--surface);stroke-width:2}
.cs-t{font:600 12.5px var(--m);fill:var(--ink)}.cs-t-haut{fill:var(--up)}.cs-t-bas{fill:var(--down)}.cs-d{font:12px var(--m);fill:var(--muted)}
.cs-leg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12.5px;color:var(--muted);margin:6px 0 0}
.cs-leg span::before{content:"";display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px;background:var(--accent)}
.cs-leg .l-haut::before{background:var(--up)}.cs-leg .l-bas::before{background:var(--down)}.cs-leg .l-med::before{background:var(--ink)}.cs-leg .l-50::before{background:var(--muted);height:1px}
@media (max-width:560px){.cs-t{font-size:22px}.cs-d{font-size:20px}.cs-verdict{font-size:30px}}
.ag-aire{fill:url(#ag-deg)}.ag svg line,.ag svg polyline{vector-effect:non-scaling-stroke}
@media (max-width:560px){.ag .cs-t{font-size:30px}.ag .cs-d{font-size:27px}}
@media (prefers-reduced-motion:no-preference){@view-transition{navigation:auto}::view-transition-old(root),::view-transition-new(root){animation-duration:.22s}}
.marque-sur{display:inline-grid;place-items:center;width:17px;height:17px;margin-left:6px;vertical-align:-3px;border-radius:50%;color:var(--up);background:var(--up-soft)}
.marque-sur svg{width:13px;height:13px}.marque-sur.tres{color:var(--surface);background:var(--up)}
.avis-sur{border-left:3px solid var(--up);padding:8px 12px;background:var(--up-soft);border-radius:0 8px 8px 0}
.badge-sur{display:inline-block;margin-right:6px;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:700;background:var(--up);color:var(--surface)}
""" + _CSS_VERDICT + _CSS_HEBDO.replace("\n", "") + _CSS_TROIS.replace("\n", "") + _CSS_VT.replace("\n", "") + _CSS_GP.replace("\n", "") + """th{position:sticky;top:0;background:var(--surface);text-align:left;font-size:13px;color:var(--muted)}
@media print{.top,.nav-ligne,.plus,.theme-btn,.ouvrir,.partager-page,footer .muted{display:none!important}body{background:#fff;color:#000}.carte{border-color:#bbb}a{color:#000}}"""

LOGO = '<svg viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id=\'rbf\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'1\'><stop offset=\'0\' stop-color=\'#1c3576\'/><stop offset=\'1\' stop-color=\'#0a1330\'/></linearGradient><linearGradient id=\'rbl\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'0\'><stop offset=\'0\' stop-color=\'#86a8ff\'/><stop offset=\'1\' stop-color=\'#44e09c\'/></linearGradient><linearGradient id=\'rbs\' x1=\'0\' y1=\'0\' x2=\'1\' y2=\'0\'><stop offset=\'0\' stop-color=\'#44e09c\' stop-opacity=\'0\'/><stop offset=\'1\' stop-color=\'#44e09c\' stop-opacity=\'.85\'/></linearGradient></defs><rect width=\'64\' height=\'64\' rx=\'15\' fill=\'url(#rbf)\'/><circle cx=\'30.0\' cy=\'35.0\' r=\'22.00\' fill=\'none\' stroke=\'#86a8ff\' stroke-opacity=\'.28\' stroke-width=\'2.00\'/><circle cx=\'30.0\' cy=\'35.0\' r=\'12.50\' fill=\'none\' stroke=\'#86a8ff\' stroke-opacity=\'.18\' stroke-width=\'2.00\'/><path d=\'M19.67 15.58 A22.00 22.00 0 0 1 42.3 16.76\' fill=\'none\' stroke=\'url(#rbs)\' stroke-width=\'3.20\' stroke-linecap=\'round\'/><polyline points=\'9.0,47.0 18.0,39.5 26.0,42.5 34.5,31.0 40.5,33.5 44.72,18.65\' fill=\'none\' stroke=\'url(#rbl)\' stroke-width=\'5.00\' stroke-linecap=\'round\' stroke-linejoin=\'round\'/><circle cx=\'44.72\' cy=\'18.65\' r=\'8.00\' fill=\'#44e09c\' fill-opacity=\'.2\'/><circle cx=\'44.72\' cy=\'18.65\' r=\'4.50\' fill=\'#44e09c\'/></svg>'

def nom_css() -> str:
    """Version 69.2 : la feuille de style commune est un fichier partagé (avant : recopiée dans chacune des 13 000 pages,
    soit ~200 Mo). Le nom change avec son contenu, donc le navigateur ne garde jamais une ancienne version."""
    import hashlib
    return "style-" + hashlib.sha1(CSS_PAGE.encode("utf-8")).hexdigest()[:10] + ".css"


def lien_css(prefixe: str) -> str:
    from . import plus_js   # version 136 : barre collante, « récemment », ☆ Suivre et animations (chargé en différé, sur toutes les pages)
    return f'<link rel="stylesheet" href="{prefixe}{nom_css()}"><script src="{prefixe}{plus_js.nom()}" defer></script>'


def ecrire_css(dossier: str) -> str:
    nom = nom_css()
    from . import mini   # version 143 : fichiers minifiés
    with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
        f.write(mini.css(CSS_PAGE))
    from . import plus_js   # version 136
    code_plus = mini.js(plus_js.code())
    for n in (plus_js.nom(), "plus.js"):
        with open(os.path.join(dossier, n), "w", encoding="utf-8") as f:
            f.write(code_plus)
    # version 96 : on ne supprime plus les anciennes versions : des pages qui n'auraient pas été regénérées
    # (ex. les fiches simples si leur téléchargement échoue) resteraient sinon sans mise en forme
    return nom


# Lu avant l'affichage : même thème et mêmes réglages de lecture que sur l'appli (pas d'éclair blanc en mode sombre)
SCRIPT_THEME = ('<script>try{var d=document.documentElement,t=localStorage.getItem("radar-theme");if(t)d.dataset.theme=t;'
                'var a=JSON.parse(localStorage.getItem("radar-acces")||"{}")||{};if(a.taille==="115"||a.taille==="130")d.classList.add("texte-"+a.taille);'
                '["contraste","lisible"].forEach(function(k){if(a[k])d.classList.add(k)})}catch(e){}</script>'
                # version 63 : la page suivante se prépare dès qu'on pointe un lien (navigation quasi instantanée)
                '<script type="speculationrules">{"prefetch":[{"where":{"selector_matches":"a[href$=\'.html\']:not([target])"},"eagerness":"moderate"}]}</script>')
# Version 147 : polices servies par le site lui-même (avant : Google Fonts). Une requête vers un autre serveur en moins
# sur chaque page (plus rapide), et l'adresse IP des visiteurs n'est plus envoyée à Google. Fichiers sous licence OFL.
POLICES = ('<link rel="preload" href="/polices/ibm-plex-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>'
           '<link rel="stylesheet" href="/polices.css">')
FICHIERS_POLICES = [("Newsreader", w, f"newsreader-latin-{w}-normal.woff2") for w in (500, 600, 700)] + \
                   [("IBM Plex Sans", w, f"ibm-plex-sans-latin-{w}-normal.woff2") for w in (400, 500, 600)] + \
                   [("IBM Plex Mono", w, f"ibm-plex-mono-latin-{w}-normal.woff2") for w in (400, 500)]


def css_polices(prefixe: str = "polices/") -> str:
    return "".join(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;"
                   f"src:url({prefixe}{f}) format('woff2')}}" for fam, w, f in FICHIERS_POLICES) + REPLIS_POLICES


# version 161 : polices de secours aux mêmes dimensions (calculées avec fontTools sur les vrais fichiers) : pendant le
# chargement, le texte s'affiche déjà à la bonne taille, puis la vraie police le remplace sans faire « sauter » la page
# (indicateur CLS de Google). Arial / Liberation Sans pour IBM Plex Sans, Times / Liberation Serif pour Newsreader.
REPLIS_POLICES = ("@font-face{font-family:'Plex Repli';src:local('Arial'),local('Liberation Sans'),local('Helvetica');"
                  "size-adjust:101.5%;ascent-override:101%;descent-override:27.1%;line-gap-override:0%}"
                  "@font-face{font-family:'Newsreader Repli';src:local('Times New Roman'),local('Liberation Serif'),local('Times');"
                  "size-adjust:105.3%;ascent-override:69.8%;descent-override:25.2%;line-gap-override:0%}")


def ecrire_polices(dossier: str) -> None:
    import shutil
    src = os.path.join(os.path.dirname(__file__), "vendor", "polices_web")
    os.makedirs(os.path.join(dossier, "polices"), exist_ok=True)
    for _f, _w, nom in FICHIERS_POLICES:
        shutil.copyfile(os.path.join(src, nom), os.path.join(dossier, "polices", nom))
    for lic in ("LICENSE-newsreader.txt", "LICENSE-plex.txt"):
        shutil.copyfile(os.path.join(src, lic), os.path.join(dossier, "polices", lic))
    with open(os.path.join(dossier, "polices.css"), "w", encoding="utf-8") as f:
        f.write(css_polices())


SCRIPT_BOUTON = ('<script>(function(){var b=document.getElementById("theme");if(!b)return;b.onclick=function(){var d=document.documentElement,'
                 'a=d.dataset.theme||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"),n=a==="dark"?"light":"dark";'
                 'd.dataset.theme=n;try{localStorage.setItem("radar-theme",n)}catch(e){}};'
                 'var c=document.querySelector(".nav-sec [aria-current]");if(c&&c.scrollIntoView)c.scrollIntoView({block:"nearest",inline:"center"})})();</script>')


def entete(prefixe: str, chemin: str, accueil: str, sous_titre: str, liens: list, ouvrir: tuple | None = None,
           aria_nav: str = "Pages du site", aria_theme: str = "Thème clair / sombre", aller: str = "Aller au contenu") -> str:
    """En-tête commun : logo + nom, bouton vers l'appli, thème, puis le menu en pastilles (la page en cours est marquée)."""
    hrefs = [l[1] for l in liens]
    # page en cours, sinon sa rubrique (titres/x.html → « Tous les titres », en/guides/x.html → « Guides »…)
    rubrique = next((c for c in (chemin, chemin.rsplit("/", 1)[0] + ".html", chemin.split("/")[0] + "/index.html") if c in hrefs), None)
    # version 60 : menu court (les rubriques principales), le reste dans « Plus ▾ » ; la page en cours reste toujours visible
    def lien(t, h, r, classe=""):
        cur = (" aria-current=" + chr(34) + ("page" if h == chemin else "true") + chr(34)) if h == rubrique else ""
        return f'<a href="{prefixe}{h}"{cur}{(" " + r[0]) if r else ""}{classe}>{_e(t)}</a>'
    N_MENU = N_MENU_FR if liens and liens[0][1] == "index.html" and len(liens) > 20 else 8
    principaux, autres = (liens[:N_MENU], liens[N_MENU:]) if len(liens) > N_MENU + 2 else (liens, [])
    visibles = list(principaux) + [l for l in autres if l[1] == rubrique]
    pastilles = "".join(lien(t, h, r) for t, h, *r in visibles)
    plus_t = "More" if aria_nav == "Site pages" else "Plus"
    menu_t = "More" if aria_nav == "Site pages" else "Plus"
    par_h = {l[1]: l for l in autres}
    if N_MENU == N_MENU_FR and all(h in par_h for _, hs in GROUPES_FR for h in hs if h in par_h):
        _var = {"__PALMARES__": _lien_palmares()[1], "__MOIS__": _lien_bourse_mois()[1]}   # version 180 : pages qui changent de nom
        groupes = [(g, [_var.get(h, h) for h in hs]) for g, hs in GROUPES_FR]
        ranges = {h for _, hs in groupes for h in hs}
        reste = [l for l in autres if l[1] not in ranges]
        contenu = "".join(f'<div class="plus-groupe"><span class="plus-titre">{_e(g)}</span>'
                          + "".join(lien(*par_h[h][:2], par_h[h][2:]) for h in hs if h in par_h) + "</div>" for g, hs in groupes)
        # version 180 : « À la une » en haut du panneau : les 4 pages qu'on cherche le plus, en grand, avec une icône
        une = [(h, t, d, ic) for h, t, d, ic in A_LA_UNE if h in par_h or h in hrefs]
        if une:
            contenu = ('<div class="plus-une">' + "".join(
                f'<a class="plus-carte" href="{prefixe}{h}"><span class="plus-ic" aria-hidden="true">{ic}</span><b>{_e(t)}</b><small>{_e(d)}</small></a>'
                for h, t, d, ic in une) + "</div>") + contenu
        contenu += ("<div class='plus-groupe'>" + "".join(lien(t, h, r) for t, h, *r in reste) + "</div>") if reste else ""
        # sur téléphone, les pages du menu principal sont aussi dans le panneau
        contenu = ('<div class="plus-groupe plus-principal"><span class="plus-titre">Les pages principales</span>'
                   + "".join(lien(t, h, r) for t, h, *r in principaux) + "</div>") + contenu
    else:   # autres langues : liste simple, avec les pages principales en tête sur téléphone
        contenu = ('<div class="plus-principal-plat">' + "".join(lien(t, h, r) for t, h, *r in principaux) + "</div>"
                   + "".join(lien(t, h, r) for t, h, *r in autres))
    seul = not autres   # version 69.1 : même sans « Plus », un bouton « Menu » sur téléphone
    if seul:
        contenu = '<div class="plus-principal-plat">' + "".join(lien(t, h, r) for t, h, *r in principaux) + "</div>"
    plus = (f'<details class="plus{" plus-seul" if seul else ""}"><summary><span class="plus-large">{plus_t} ▾</span><span class="plus-mobile" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'<span class="plus-mobile-t">{menu_t}</span></summary><div class="plus-panneau">' + contenu + "</div></details>")
    bouton = f'<a class="ouvrir" href="{prefixe}{ouvrir[1]}">{_e(ouvrir[0])}</a>' if ouvrir else ""
    # version 71 : les 3 parties du site (Menu, Pronos, Apprendre)
    if aria_nav == "Pages du site":
        trois = _barre_trois(prefixe, _partie_de(chemin))
    else:
        trois = _barre_trois(prefixe, "pronos", ("Menu", "Forecasts", "Learn")).replace('index.html#menu"', 'app-en.html#menu"').replace('index.html"', 'app-en.html"')
    return (f'<a class="skip" href="#contenu">{_e(aller)}</a>'
            f'<header class="top g"><div class="in"><a class="brand" href="{prefixe}{accueil}">{LOGO}<b>{NOM}</b>'
            f'<span>{_e(sous_titre)}</span></a>{trois}{bouton}'
            + __import__("bourse_bot.communaute", fromlist=["x"]).bouton_compte(prefixe) +   # version 122 : le compte en haut à droite
            f'<button class="theme-btn" id="theme" type="button" aria-label="{_e(aria_theme)}" title="{_e(aria_theme)}">'
            '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" '
            'stroke-width="1.5"/><path d="M8 1.5a6.5 6.5 0 0 1 0 13z" fill="currentColor"/></svg></button></div>'
            f'<div class="nav-ligne"><nav class="nav-sec" aria-label="{_e(aria_nav)}">{pastilles}</nav>{plus}</div></header>'
            '<script>(()=>{const c=document.querySelector(".nav-sec a[aria-current]");if(c){const n=c.parentNode;if(n.scrollWidth>n.clientWidth)n.scrollLeft=Math.max(0,c.offsetLeft-n.offsetLeft-40);}'   # version 177
            'const d=document.querySelector("details.plus");if(!d)return;'
            'document.addEventListener("click",e=>{if(d.open&&!d.contains(e.target))d.open=false;});'
            'document.addEventListener("keydown",e=>{if(e.key==="Escape"&&d.open){d.open=false;d.querySelector("summary").focus();}});})();</script>')


PARTAGE_CSS = (".rb-partage{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:34px 0 8px;padding:14px 16px;border:1px solid var(--line);"
               "border-radius:16px;background:var(--surface)}.rb-partage .rb-pt{font-weight:700;font-size:15px;margin-right:4px}"
               ".rb-p{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border-radius:999px;border:1px solid var(--line);"
               "background:color-mix(in srgb,var(--ink) 4%,transparent);color:var(--ink);font:inherit;font-size:14px;font-weight:600;"
               "text-decoration:none;cursor:pointer;line-height:1.2;transition:border-color .15s,background .15s,transform .15s}"
               ".rb-p:hover,.rb-p:focus-visible{border-color:var(--c,var(--accent));background:color-mix(in srgb,var(--c,var(--accent)) 14%,transparent)}"
               ".rb-p:active{transform:scale(.97)}.rb-p i{width:9px;height:9px;border-radius:50%;background:var(--c,var(--accent));flex:none}"
               ".rb-p svg{flex:none}.rb-p.ok{border-color:var(--up);color:var(--up)}"
               "@media (prefers-reduced-motion:reduce){.rb-p{transition:none}}@media print{.rb-partage{display:none}}")
PARTAGE_JS = ("<script>(function(){var z=document.currentScript.previousElementSibling;if(!z)return;var n=z.querySelector('[data-canal=natif]');"
              "if(n&&!navigator.share)n.remove();z.addEventListener('click',async function(e){var b=e.target.closest('[data-canal]');if(!b)return;var c=b.dataset.canal;"
              "try{if(window.goatcounter&&goatcounter.count)goatcounter.count({path:'partage/'+c,title:document.title,event:true});}catch(_){}"
              "var u=z.dataset.url||location.href,t=z.dataset.texte||document.title;"
              "if(c==='natif'){e.preventDefault();try{await navigator.share({title:document.title,text:t,url:u});}catch(_){}}"
              "else if(c==='copie'){e.preventDefault();try{await navigator.clipboard.writeText(u);b.classList.add('ok');b.lastChild.textContent=z.dataset.ok||'\u2713';"
              "setTimeout(function(){b.classList.remove('ok');b.lastChild.textContent=z.dataset.copie||'Copier le lien'},2200)}catch(_){prompt('',u)}}});})();</script>")
_ICONE_PARTAGE = ("<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
                  "stroke-linejoin='round' aria-hidden='true'><circle cx='18' cy='5' r='3'/><circle cx='6' cy='12' r='3'/><circle cx='18' cy='19' r='3'/>"
                  "<path d='m8.6 13.5 6.8 4M15.4 6.5l-6.8 4'/></svg>")
_ICONE_LIEN = ("<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
               "stroke-linejoin='round' aria-hidden='true'><path d='M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1'/><path d='M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1'/></svg>")
_COULEURS_RESEAUX = {"WhatsApp": "#25d366", "X": "#8899a6", "Facebook": "#1877f2", "LinkedIn": "#0a66c2", "Reddit": "#ff4500", "Telegram": "#2aabee"}


def boutons_partage(url: str, texte: str, liens: list, titre: str = "Partager", aria: str = "Partager cette page",
                    en: bool = False, haut: bool = False) -> str:
    """Version 142 : des boutons de partage plus beaux (pastilles, couleur de chaque réseau au survol, partage du téléphone,
    « Copier le lien »). Toujours sans script tiers ni pisteur : de simples liens."""
    nat, cop = ("Share…", "Copy link") if en else ("Partager…", "Copier le lien")
    style = " style='margin:6px 0 18px'" if haut else ""
    return (f"<aside class='rb-partage' aria-label='{_e(aria)}' data-url='{_e(url)}' data-texte='{_e(texte)}' data-copie='{_e(cop)}' data-ok='{'Copied ✓' if en else 'Lien copié ✓'}'{style}><style>{PARTAGE_CSS}</style>"
            f"<span class='rb-pt'>{_e(titre)}</span>"
            f"<button type='button' class='rb-p' data-canal='natif'>{_ICONE_PARTAGE}<span>{nat}</span></button>"
            + "".join(f"<a class='rb-p' style='--c:{_COULEURS_RESEAUX.get(n, '#7398ff')}' data-canal='{_e(n.lower())}' href='{_e(h)}' "
                      f"target='_blank' rel='noopener noreferrer'><i aria-hidden='true'></i>{_e(n)}</a>" for n, h in liens)
            + f"<button type='button' class='rb-p' data-canal='copie'>{_ICONE_LIEN}<span>{cop}</span></button></aside>" + PARTAGE_JS)


def barre_partage(base: str, chemin: str, titre: str, libelle: str = "Partager cette page") -> str:
    """Version 52 : liens de partage simples (aucun script tiers, aucun pisteur). Seulement si l'adresse du site est connue.
    Version 142 : nouvelle présentation (boutons_partage)."""
    if not base or chemin == "404.html":
        return ""
    from urllib.parse import quote
    u, t = quote(base + chemin, safe=""), quote(titre.split(" | ")[0], safe="")
    liens = [("WhatsApp", f"https://wa.me/?text={t}%20{u}"), ("X", f"https://twitter.com/intent/tweet?text={t}&url={u}"),
             ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}"), ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"),
             ("Reddit", f"https://www.reddit.com/submit?url={u}&title={t}")]
    en = libelle.startswith("Share")
    return boutons_partage(base + chemin, titre.split(" | ")[0], liens, "Share" if en else "Partager", libelle, en=en)


def bloc_soutien(prefixe: str = "", texte: str = "") -> str:
    """Version 111 : un encart de soutien clair mais calme (pas de pop-up) : le site reste gratuit, le don ne débloque rien."""
    if not config.SOUTIEN:
        return ""
    return (f"<aside class='carte soutien' style='display:flex;gap:14px;align-items:center;flex-wrap:wrap;border-left:4px solid #e0a43a'>"
            f"<span style='font-size:30px' aria-hidden='true'>☕</span><div style='flex:1 1 240px'><b>Radar Bourse est gratuit et sans compte.</b><br>"
            f"<span class='muted'>{_e(texte or 'Si le site t’aide, tu peux offrir un café pour le faire vivre. C’est facultatif et ne débloque rien.')}</span></div>"
            f"<a class='btn' href='{_e(config.SOUTIEN)}' target='_blank' rel='noopener noreferrer' data-soutien='1'>Soutenir le projet</a>"
            f"<a class='btn' href='{prefixe}guide-debuter-en-bourse.html' style='background:#3ddc84;color:#0d1530;border-color:#3ddc84' data-goatcounter-click='guide-pdf/soutien'>📘 Guide PDF (3 €)</a></aside>"
            "<script>document.currentScript.previousElementSibling.querySelector('[data-soutien]').addEventListener('click',()=>{try{goatcounter.count({path:'soutien/clic',title:document.title,event:true})}catch(e){}});</script>")


def _analyse_ouverte() -> bool:
    try:
        from . import abonnement
        return abonnement.analyse_ouverte()
    except Exception:
        return False


def _vente() -> bool:
    try:
        from . import abonnement
        return abonnement.actif()
    except Exception:
        return False


def _lien_bourse_mois():
    from .pages_monde import MOIS_NOMS, MOIS_SLUGS
    k = datetime.now().month % 12
    return (f"La Bourse en {MOIS_NOMS[k]}", f"bourse-en-{MOIS_SLUGS[k]}.html")


def _lien_palmares():
    """Version 141 : le palmarès de l'année (celui de l'année écoulée jusqu'au 14 janvier)."""
    m = datetime.now()
    an = m.year if (m.month > 1 or m.day >= 15) else m.year - 1
    return (f"Bourse {an} : le palmarès", f"bourse-{an}-palmares.html")


def liens_fr() -> list:
    # version 69.1 : les 7 premiers forment le menu (les vraies pages d'abord, comme sur l'appli) ; les autres vont dans « Plus ▾ », rangés par thème
    return [("Accueil", "index.html"), ("Prédiction crypto", "prediction-crypto.html"), ("Prédiction bourse", "prediction-bourse.html"),
            ("Académie", "formation.html"), ("Toutes les actions", "toutes-les-actions.html"), ("Toutes les cryptos", "toutes-les-cryptos.html"), ("Par thème", "themes.html"),
            ("Résultats vérifiés", "avis-surs-verifies.html"),
            ("Tous les titres suivis", "titres.html"), ("Le radar du lundi (lettre)", "le-radar-du-lundi.html"), _lien_palmares(), ("Prévisions du mois", "index.html#previsions"), (f"Prévisions {datetime.now().year + (1 if datetime.now().month >= 11 else 0)}", "previsions.html"), ("Prévision bourse demain", "prevision-bourse-demain.html"),
            *([("Analyse approfondie à la demande", "analyse-approfondie.html"), ("Analyser une crypto (10 000+)", "analyser-une-crypto.html")] if _analyse_ouverte() else []), ("Top 10 des actions", "top-10-actions.html"), _lien_bourse_mois(), ("Les 10 grandes Bourses du monde", "grandes-bourses.html"), ("Cours de l'or", "prevision-or.html"),
            ("Actions que l'IA voit monter", "classements.html"), ("Sélection IA du mois", "portefeuille.html"),
            ("Prédiction bitcoin par IA", "titres/btc-usd.html"), ("Avis IA : LVMH", "titres/mc-pa.html"), ("Avis IA : Nvidia", "titres/nvda.html"),
            ("Avis IA : Tesla", "titres/tsla.html"), ("Avis IA : TotalEnergies", "titres/tte-pa.html"), ("Avis IA : Airbus", "titres/air-pa.html"),
            ("Le Défi du jour", "defi-du-jour.html"), ("Pronostic du jour", "index.html#prono"), ("Portefeuille virtuel gratuit", "index.html#portefeuille"),
            ("Simulateur de trading sans argent réel", "simulateur-boursier.html"), ("Si j'avais investi…", "outils/si-javais-investi.html"),
            ("Comparateur d'actions", "comparer.html"), ("Calendrier des résultats", "calendrier-resultats.html"),
            ("Outils gratuits", "outils.html"),
            ("Entraînement du jour", "formation/entrainement.html"), ("Test de niveau", "formation/test-de-niveau.html"),
            ("Acheter son premier ETF", "formation/etf-debutant.html"), ("PEA ou compte-titres", "formation/pea-cto-assurance-vie.html"),
            ("Simulateur de stop-loss", "outils/simulateur-stop-loss.html"), ("Simulateur d'intérêts composés", "outils/interets-composes.html"), ("Calcul flat tax 2026 (31,4 %)", "outils/plus-value.html"), ("Le guide PDF pour débuter", "guide-debuter-en-bourse.html"), ("Perte : combien pour revenir ?", "outils/perte-gain-necessaire.html"),
            ("La Bourse va-t-elle baisser ?", "questions-bourse.html#baisse"), ("Faut-il acheter du bitcoin maintenant ?", "questions-bourse.html#bitcoin"),
            ("Combien rapportent 100 € par mois ?", "questions-bourse.html#cent-euros"), ("La Bourse, c'est risqué ?", "questions-bourse.html#risque"),
            ("Reconnaître une arnaque au trading", "questions-bourse.html#arnaque"), ("Toutes les questions", "questions-bourse.html"),
            ("Résultats réels", "resultats.html"), ("Journal de l'IA", "journal-ia.html"), ("Ce que sait l'IA", "connaissances.html"),
            ("Fiche technique", "fiche-technique-ia.html"), ("Données ouvertes", "donnees-ouvertes.html"),
            ("Mon espace", "mon-espace.html"), ("Registre des prévisions", "registre-previsions.html"), ("Les chiffres du site", "chiffres-du-site.html"),
            ("Le point du jour", "point.html"), ("La semaine en Bourse", "bourse-cette-semaine.html"), ("Actu bourse", "actu-bourse.html"),
            ("Actu bitcoin", "actu-bitcoin.html"), ("Risque de krach aujourd'hui", "krach-boursier.html"), ("Carte des risques", "index.html#nuage"),
            ("Quiz : examen de l'Académie", "formation/examen.html"), ("Guides", "guides.html"), ("Mini-cours", "apprendre.html"), ("Lexique de la Bourse", "glossaire.html"), ("Les mini-robots", "robots.html"),
            *([("Discussions", "discussions.html")] if giscus_actif() else []),
            *([("Radar Bourse+", "radar-bourse-plus.html"), ("Conditions de vente", "cgv.html")] if _vente() else []),
            ("Parcours Analyste (cours avancés)", "academie-plus.html"),
            ("Fonctionnalités", "fonctionnalites.html"), ("Mettre l'avis de l'IA sur ton site", "integrer.html"), *_liens_communaute(), ("À propos", "a-propos.html"), ("Contact", "contact.html"),
            ("English", "en/index.html", 'hreflang="en" lang="en"')]


N_MENU_FR = 7
_SVG = lambda d: f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
A_LA_UNE = [("analyse-approfondie.html", "Analyser un titre", "4 000+ actions, ETF et cryptos", _SVG('<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>')),
            ("prevision-bourse-demain.html", "La Bourse demain", "L'avis de l'IA pour la séance", _SVG('<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>')),
            ("defi-du-jour.html", "Le Défi du jour", "Hausse ou baisse ? Joue en 10 s", _SVG('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>')),
            ("guide-debuter-en-bourse.html", "Le guide PDF", "10 pages pour bien débuter", _SVG('<path d="M4 4h11l5 5v11H4z"/><path d="M15 4v5h5"/><path d="M8 13h8M8 17h5"/>'))]
# version 69.1 : rangement du menu « Plus ▾ » par thème (pages françaises)
GROUPES_FR = [("Prédictions et IA", ["analyse-approfondie.html", "analyser-une-crypto.html", "prevision-bourse-demain.html", "top-10-actions.html", "grandes-bourses.html", "prevision-or.html", "titres.html", "index.html#previsions", "previsions.html", "classements.html", "portefeuille.html"]),
              ("Avis de l'IA", ["titres/btc-usd.html", "titres/mc-pa.html", "titres/nvda.html", "titres/tsla.html", "titres/tte-pa.html", "titres/air-pa.html"]),
              ("Académie", ["formation.html", "formation/entrainement.html", "formation/test-de-niveau.html", "formation/examen.html", "formation/etf-debutant.html",
                            "formation/pea-cto-assurance-vie.html", "outils/simulateur-stop-loss.html", "outils/interets-composes.html", "outils/plus-value.html", "guide-debuter-en-bourse.html", "guides.html", "apprendre.html", "glossaire.html", "robots.html"]),
              ("Outils et entraînement", ["defi-du-jour.html", "mon-espace.html", "index.html#prono", "index.html#portefeuille", "simulateur-boursier.html", "outils/si-javais-investi.html", "comparer.html",
                                          "outils/perte-gain-necessaire.html", "calendrier-resultats.html", "outils.html"]),
              ("Vos questions", ["questions-bourse.html#baisse", "questions-bourse.html#bitcoin", "questions-bourse.html#cent-euros", "questions-bourse.html#risque",
                                 "questions-bourse.html#arnaque", "questions-bourse.html"]),
              ("L'IA est-elle fiable ?", ["avis-surs-verifies.html", "resultats.html", "registre-previsions.html", "journal-ia.html", "connaissances.html", "fiche-technique-ia.html", "chiffres-du-site.html", "donnees-ouvertes.html"]),
              ("Marchés et actualités", ["point.html", "bourse-cette-semaine.html", "le-radar-du-lundi.html", "__PALMARES__", "__MOIS__", "actu-bourse.html", "actu-bitcoin.html", "krach-boursier.html", "index.html#nuage"]),
              ("Le site", ["compte.html", "radar-bourse-plus.html", "academie-plus.html", "fonctionnalites.html", "integrer.html", "discussions.html", "a-propos.html", "contact.html", "cgv.html", "en/index.html"])]


def url_site() -> str:
    """Adresse publique du site : déduite du dépôt GitHub, ou définie dans RADAR_URL."""
    if config.DOMAINE:
        return f"https://{config.DOMAINE}/"
    if os.environ.get("RADAR_URL"):
        return os.environ["RADAR_URL"].rstrip("/") + "/"
    depot = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in depot:
        proprio, nom = depot.split("/", 1)
        if nom.lower() == f"{proprio.lower()}.github.io":
            return f"https://{proprio.lower()}.github.io/"
        return f"https://{proprio.lower()}.github.io/{nom}/"
    return ""


def slug(ticker: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", ticker.lower()).strip("-") or "titre"


def aff_tk(tk: str) -> str:
    """TON11419-USD → TON-USD : on cache le numéro interne de Yahoo (4 chiffres ou plus, comme dans l'appli).
    Version 140 : avant, C98-USD (Coin98) s'affichait « C-USD », le symbole d'une autre crypto (Chainbase), et API3 « API »."""
    return re.sub(r"\d{4,}(-USD)$", r"\1", str(tk))


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _px(v, dev):
    if v is None:
        return "–"
    if abs(v) >= 1 or v == 0:
        txt = f"{v:,.2f}"
    else:   # petites cryptos (SHIB, PEPE…) : 4 chiffres significatifs, jamais d'écriture « 1.2e-05 »
        txt = f"{v:.{max(2, 3 - math.floor(math.log10(abs(v))))}f}"
    return txt.replace(",", "\u202f").replace(".", ",") + f" {dev}"


def _pct(v, d=1):
    if v is None:
        return "–"
    cls = "up" if v > 0 else "down" if v < 0 else ""
    return f'<span class="m {cls}">{"+" if v > 0 else ""}{v*100:.{d}f} %</span>'.replace(".", ",", 1)


def balises_tete(base: str, titre: str, description: str, chemin: str = "", image: str = "partage.png",
                 jsonld: dict | None = None, alternates: dict | None = None, langue: str = "fr", mots: str | None = None) -> str:
    """Balises <head> communes : description, Open Graph, Twitter, canonique, icônes, manifeste."""
    url = (base + chemin) if base else ""
    img = (base + image) if base else image
    # version 161 : les fiches anglaises (en/stocks/, ~560 mots, traduites du gabarit) faisaient la moitié des impressions Google
    # pour 0 clic en 28 jours, en position 60 à 90 : signal « contenu en série » pour tout le site. Elles restent en ligne
    # pour les visiteurs anglophones, mais en noindex, et les fiches françaises ne les annoncent plus comme leur version anglaise.
    _robots = ("noindex, follow" if chemin.startswith("en/stocks/")
               else "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1")
    if alternates:
        alternates = {lg: c for lg, c in alternates.items() if not str(c).startswith("en/stocks/")}
        if set(alternates) <= {"fr", "x-default"} and not chemin.startswith("en/"):
            alternates = {}
    lignes = [
        f'<meta name="description" content="{_e(description)}">',
        f'<meta name="keywords" content="{_e(mots or MOTS_CLES)}">',
        f'<meta name="robots" content="{_robots}">',
        f'<meta name="author" content="{NOM}">',
        f'<meta name="application-name" content="{NOM}">',
        f'<meta name="apple-mobile-web-app-title" content="{NOM}">',
        '<meta name="format-detection" content="telephone=no">',   # les prix ne deviennent pas des numéros de téléphone sur iPhone
        # même couleur que l'en-tête du site, en clair comme en sombre ; « color-scheme » évite l'éclair blanc à l'ouverture
        '<meta name="theme-color" content="#111a29">',   # version 61 : sombre par défaut
        '<meta name="color-scheme" content="dark light">',
        f'<meta property="og:site_name" content="{NOM}">',
        f'<meta property="og:locale" content="{_locale(langue)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{_e(titre)}">',
        f'<meta property="og:description" content="{_e(description)}">',
        f'<meta property="og:image" content="{_e(img)}">',
        '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{_e(titre)}">',
        f'<meta name="twitter:image:alt" content="{_e(titre)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{_e(titre)}">',
        f'<meta name="twitter:description" content="{_e(description)}">',
        f'<meta name="twitter:image" content="{_e(img)}">',
        f'<link rel="manifest" href="{"../" * chemin.count("/")}manifest.webmanifest">',
        f'<link rel="alternate" type="application/rss+xml" title="{NOM}" href="{"../" * chemin.count("/")}flux.xml">',
        f'<link rel="apple-touch-icon" href="{"../" * chemin.count("/")}icone-180.png">',
    ]
    if url:
        lignes += [f'<link rel="canonical" href="{_e(url)}">', f'<meta property="og:url" content="{_e(url)}">']
    if base and alternates:   # versions dans d'autres langues (Google affiche la bonne selon le visiteur)
        for lg, c in alternates.items():
            lignes.append(f'<link rel="alternate" hreflang="{lg}" href="{_e(base + c)}">')
        for lg in alternates:   # partages sur les réseaux : les autres langues disponibles
            if lg not in ("x-default", langue):
                lignes.append(f'<meta property="og:locale:alternate" content="{_locale(lg)}">')
    for verif in codes_google():   # version 68 : plusieurs codes possibles (ancienne adresse + radarbourse.fr)
        lignes.append(f'<meta name="google-site-verification" content="{verif}">')
    if ADSENSE_ID:   # version 146 : prouve à AdSense que le site est à nous (n'affiche aucune pub, ne pose aucun cookie)
        lignes.append(f'<meta name="google-adsense-account" content="{ADSENSE_ID}">')
    # version 148 : preuve que le site nous appartient pour Impact (affiliation Kraken, etc.). Code public, pas un secret.
    _impact = (os.environ.get("RADAR_IMPACT", "") or "edc54288-337d-4b3b-a97a-19a8019aea7c").strip()
    if _impact:
        lignes.append(f'<meta name="impact-site-verification" value="{_impact}">')
    # version 153 : preuve que le site nous appartient pour SaaSCity (code public, pas un secret)
    _saascity = (os.environ.get("RADAR_SAASCITY", "") or "1a33ad8f85c1e0d01b114fe7ffc721c3").strip()
    if _saascity:
        lignes.append(f'<meta name="saascity-verify" content="{_saascity}" />')
    if not jsonld and chemin and base and not chemin.startswith("widget/") and chemin != "404.html":
        # Version 55 : toute page indexée décrit au moins ce qu'elle est et où elle se trouve dans le site
        jsonld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": titre, "description": description, "url": url,
             "inLanguage": "en" if langue == "en" else "fr-FR", "isPartOf": {"@id": base + "#site"},
             "primaryImageOfPage": img, "publisher": _AUTEUR(base)},
            _jsonld_fil(base, [(NOM, ""), (titre.split(" : ")[0].split(" | ")[0][:60], chemin)])]}
    if jsonld:
        data = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")
        lignes.append(f'<script type="application/ld+json">{data}</script>')
    return "\n".join(lignes)


def _AUTEUR(base):
    """Version 99 : qui publie (données structurées). Même texte que la page À propos."""
    return {"@type": "Organization", "name": NOM, "url": (base or "") + "a-propos.html",
            "description": "Projet indépendant et gratuit, mené sous le pseudonyme maxitemmmm."}


_VOLATIL = re.compile(r"\d{4}-\d{2}-\d{2}(?:T[\d:.+Z-]*)?|\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}[h:]\d{2}(?::\d{2})?"
                      r"|\b\d{1,2}(?:er)? (?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre) \d{4}"
                      r"|\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}", re.I)


# version 67 : même résultat, 2 à 3 fois plus rapide (le moteur ne teste que les positions qui commencent par
# un chiffre ou une initiale de mois) — empreintes identiques, donc les dates du plan du site ne bougent pas
_VOLATIL_RAPIDE = re.compile(r"(?=[0-9JFMASONDjfmasond])(?:" + _VOLATIL.pattern + ")", re.I)


def _dates_modif(dossier: str, chemins: list, aujourdhui: str) -> dict:
    """Version 55 : vraie date de dernière modification de chaque page pour le sitemap. Avant, toutes les pages
    portaient la date du jour, même les guides qui ne changent jamais : Google finit alors par ignorer ces dates.
    On garde une empreinte du contenu (sans les dates et heures) ; la date ne change que si le contenu change."""
    import hashlib
    fichier = os.path.join(config.DOSSIER_HISTORIQUE, "dates_pages.json")
    try:
        with open(fichier, encoding="utf-8") as f:
            avant = json.load(f)
    except (OSError, ValueError):
        avant = {}
    apres, dates = {}, {}
    for c in chemins:
        chemin = os.path.join(dossier, c or "index.html")
        try:
            with open(chemin, encoding="utf-8", errors="replace") as f:
                texte = f.read()
        except OSError:
            dates[c] = aujourdhui
            continue
        texte = _VOLATIL_RAPIDE.sub("", re.sub(r"<script\b[^>]*>.*?</script>", "", texte, flags=re.S))
        empreinte = hashlib.sha1(texte.encode("utf-8", "replace")).hexdigest()[:16]
        ancien = avant.get(c)
        date = ancien[1] if isinstance(ancien, list) and len(ancien) == 2 and ancien[0] == empreinte else aujourdhui
        apres[c], dates[c] = [empreinte, date], date
    try:
        os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
        with open(fichier, "w", encoding="utf-8") as f:
            json.dump(apres, f, separators=(",", ":"), sort_keys=True)
    except OSError:
        pass
    return dates


_SANS_CHIFFRES = re.compile(r"[\d\s.,:;%€$£+\-−–—/()\[\]'’\"«»↑↓▲▼▴▾●•·×#*]+")


def _dates_fond(dossier: str, chemins: list, delai_jours: int = 7) -> dict:
    """Version 140 : Bing déconseille d'envoyer chaque jour des pages qui n'ont pas vraiment changé (« Avoid IndexNow
    Batch Mode »). Les cours bougent tous les jours, mais le texte d'une page (avis de l'IA, titres listés, conseils)
    beaucoup moins. On garde une empreinte du texte seul, sans chiffres ni balises, et l'heure de son dernier vrai
    changement (au plus une fois par semaine et par page ; une page nouvelle compte tout de suite).
    Le soir, le robot n'envoie à IndexNow que les pages changées dans les dernières 24 heures."""
    import hashlib
    fichier = os.path.join(config.DOSSIER_HISTORIQUE, "dates_fond.json")
    maintenant = datetime.utcnow()
    try:
        with open(fichier, encoding="utf-8") as f:
            avant = json.load(f)
        premier = False
    except (OSError, ValueError):
        avant, premier = {}, True
    apres = {}
    for c in chemins:
        try:
            with open(os.path.join(dossier, c or "index.html"), encoding="utf-8", errors="replace") as f:
                texte = f.read()
        except OSError:
            continue
        texte = re.sub(r"<(script|style|noscript|svg)\b[^>]*>.*?</\1>", " ", texte, flags=re.S | re.I)
        texte = re.sub(r"<[^>]+>", " ", texte)
        texte = _SANS_CHIFFRES.sub("", _VOLATIL_RAPIDE.sub("", html.unescape(texte)))
        emp = hashlib.sha1(texte.encode("utf-8", "replace")).hexdigest()[:16]
        ancien = avant.get(c)
        if not (isinstance(ancien, list) and len(ancien) == 2):
            # page nouvelle ; au tout premier calcul, rien n'est « nouveau » (le plan du site les a déjà donnés)
            apres[c] = [emp, "2000-01-01T00" if premier else maintenant.strftime("%Y-%m-%dT%H")]
            continue
        if ancien[0] == emp:
            apres[c] = ancien
            continue
        try:
            age = (maintenant - datetime.strptime(ancien[1], "%Y-%m-%dT%H")).total_seconds() / 86400
        except ValueError:
            age = delai_jours
        apres[c] = [emp, maintenant.strftime("%Y-%m-%dT%H")] if age >= delai_jours else ancien
    try:
        os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
        with open(fichier, "w", encoding="utf-8") as f:
            json.dump(apres, f, separators=(",", ":"), sort_keys=True)
    except OSError:
        pass
    return apres


def script_stats() -> str:
    """Compteur de visites GoatCounter (anonyme, sans cookie) si configuré."""
    code = config.GOATCOUNTER
    # version 100 : les navigateurs pilotés par un programme (navigator.webdriver) ne sont plus comptés : le pic de robots
    # du 18/11 (1 041 « visites » au hasard) faussait les chiffres. Les vrais visiteurs restent comptés comme avant.
    compteur = (f"<script>if(!navigator.webdriver){{var g=document.createElement('script');g.async=true;"
                f"g.dataset.goatcounter='https://{code}.goatcounter.com/count';g.src='https://gc.zgo.at/count.js';"
                f"document.head.appendChild(g);}}</script>") if code else ""
    return compteur + ACCUEIL_IA


# version 100 : ChatGPT est la 1re source de visites venues d'un autre site. Quelqu'un qui arrive d'un assistant IA
# a souvent lu une seule réponse : on lui montre en une carte ce qui rend le site différent (une fois par visite, refermable).
ACCUEIL_IA = r"""<script>(function(){try{
var r=document.referrer||'';if(!/(chatgpt\.com|chat\.openai\.com|perplexity\.ai|claude\.ai|copilot\.microsoft\.com|gemini\.google\.com|chat\.mistral\.ai)/.test(r))return;
if(sessionStorage.getItem('rb-ia'))return;sessionStorage.setItem('rb-ia','1');
var en=(document.documentElement.lang||'').indexOf('en')===0,fr=(document.documentElement.lang||'fr').indexOf('fr')===0;if(!en&&!fr)return;
var t=en?['Welcome! You came from an AI assistant.','Here, every forecast is sealed before the outcome and checked a month later, misses included. Free, no account needed.','Take the 1-minute tour','See the real results','/en/index.html','/resultats.html','Close']
:['Bienvenue ! Tu arrives depuis un assistant IA.','Ici, chaque prévision est scellée avant le résultat puis vérifiée un mois plus tard, ratés compris. Gratuit et sans compte.','Découvrir le site en 1 minute','Voir les résultats réels','/index.html#visite','/resultats.html','Fermer'];
function go(){var c=document.getElementById('consent');if(c&&!c.hidden)return;var d=document.createElement('aside');d.setAttribute('role','region');d.setAttribute('aria-label',t[0]);
d.style.cssText='position:fixed;left:12px;right:12px;bottom:calc(84px + env(safe-area-inset-bottom));z-index:60;max-width:440px;margin:0 auto;padding:14px 16px;border-radius:14px;background:var(--surface,var(--card,#13223a));color:var(--ink,#e8eef7);border:1px solid var(--line,#2a3b55);box-shadow:0 10px 30px rgba(0,0,0,.35);font-size:15px;line-height:1.45';
d.innerHTML='<b style="display:block;margin-bottom:4px">'+t[0]+'</b><span>'+t[1]+'</span><div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px"><a class="btn" href="'+t[4]+'">'+t[2]+'</a><a class="btn ghost" href="'+t[5]+'">'+t[3]+'</a></div>'
+'<button type="button" aria-label="'+t[6]+'" style="position:absolute;top:6px;right:8px;background:none;border:0;color:inherit;font-size:22px;line-height:1;cursor:pointer;padding:4px 8px">×</button>';
d.querySelector('button').onclick=function(){d.remove()};document.addEventListener('keydown',function(e){if(e.key==='Escape')d.remove()},{once:true});document.body.appendChild(d);}
if(document.body)setTimeout(go,900);else document.addEventListener('DOMContentLoaded',function(){setTimeout(go,900)});
}catch(e){}})();</script>"""


def giscus_actif() -> bool:
    G = getattr(config, "GISCUS", {}) or {}
    return bool(G.get("repo") and G.get("repo_id") and G.get("categorie_id"))


def bloc_discussion(terme: str, titre: str = "Discussion", intro: str = "") -> str:
    """Version 103 : un fil de discussion (Giscus). Lecture libre ; pour écrire, un compte GitHub gratuit.
    Charte affichée au-dessus : pas de liens, pas de pub, pas de « signal » à acheter ; modération par l'éditrice."""
    if not giscus_actif():
        return ""
    G = config.GISCUS
    return (f"<section class='carte discussion' aria-labelledby='h-disc'><h2 id='h-disc'>{_e(titre)}</h2>"
            + (f"<p>{intro}</p>" if intro else "")
            + "<details><summary style='cursor:pointer;color:var(--accent)'>Les règles du fil (à lire avant d'écrire)</summary><ul class='liste'>"
            "<li><b>Pas de liens</b> ni de publicité : ils sont supprimés.</li>"
            "<li>Pas de « signal » d'achat, de promesse de gain ou de demande d'argent : supprimé, et l'auteur peut être bloqué.</li>"
            "<li>Respect : on critique des idées, pas des personnes.</li>"
            "<li>Ce qui est écrit ici n'est jamais un conseil en investissement.</li></ul>"
            "<p class='muted'>Lire est libre. Pour écrire, il faut un compte GitHub gratuit (les messages sont stockés sur GitHub et modérés).</p></details>"
            f"<script src='https://giscus.app/client.js' data-repo='{_e(G['repo'])}' data-repo-id='{_e(G['repo_id'])}' data-category-id='{_e(G['categorie_id'])}' "
            f"data-mapping='specific' data-term='{_e(terme)}' data-strict='1' data-reactions-enabled='1' data-emit-metadata='0' data-input-position='top' "
            "data-theme='preferred_color_scheme' data-lang='fr' data-loading='lazy' crossorigin='anonymous' async></script></section>")


def _liens_communaute():
    try:
        from . import communaute as _cm
        return [("Discussions", "discussions.html"), ("Mon compte", "compte.html")] if _cm.actif() else []
    except Exception:
        return []


def csp_avec_stats(csp: str) -> str:
    try:   # version 119 : serveur de la communauté (comptes, commentaires), seulement s'il est installé
        from . import communaute as _cm
        csp = _cm.csp(csp)
    except Exception:
        pass
    try:   # version 104 : le serveur Radar Bourse+ (vérification de l'abonnement), seulement s'il est réglé
        from . import abonnement as _ab
        if csp and _ab.reglages()["api"] and _ab.reglages()["api"] not in csp:
            csp = csp.replace("connect-src 'self'", f"connect-src 'self' {_ab.reglages()['api']}", 1)
    except Exception:
        pass
    if csp and giscus_actif():
        csp = csp.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' 'unsafe-inline' https://giscus.app", 1)
        csp = csp.rstrip("; ") + "; frame-src https://giscus.app"
    try:   # version 157 : l'emplacement de pub AdSense, seulement s'il est allumé (éteint par défaut)
        from . import pub as _pub
        csp = _pub.csp(csp)
    except Exception:
        pass
    code = config.GOATCOUNTER
    if not code or not csp:
        return csp
    hote = f"https://{code}.goatcounter.com"
    return (csp.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' 'unsafe-inline' https://gc.zgo.at")
               .replace("img-src 'self' data:", f"img-src 'self' data: {hote}")
               .replace("connect-src 'self'", f"connect-src 'self' {hote}"))


def desc_courte(d: str, maxi: int = 160) -> str:
    if not d or len(d) <= maxi:
        return d
    return d[: d.rfind(" ", 0, maxi - 1)].rstrip(" ,;:") + "…"


def _locale(langue: str) -> str:
    if langue == "fr":
        return "fr_FR"
    if langue == "en":
        return "en_US"
    from .langues import LANGUES
    return LANGUES.get(langue, ("", "fr_FR"))[1]


# Version 68 : codes de vérification Google Search Console. La variable GitHub GOOGLE_SITE_VERIFICATION peut en
# contenir plusieurs, séparés par des virgules ; le code de radarbourse.fr est ajouté d'office.
CODES_GOOGLE = ["KBSmEZ31-VoVMX6hWGUyf0PDxBkk0ZlvvZ7ngzbVBqo"]
# Version 146 : identifiant d'éditeur AdSense (public : il figure dans toute page qui affiche des pubs Google).
# Seulement la vérification du site et ads.txt : aucune pub n'est affichée tant que le bouton « Regarder une pub » n'existe pas.
ADSENSE_ID = (os.environ.get("RADAR_ADSENSE", "") or "ca-pub-8507794444194782").strip()
FICHIERS_GOOGLE = ["google8f6129c3af3e0660.html"]   # même vérification, sous forme de fichier (plus robuste)


def codes_google() -> list:
    vus = []
    for c in re.split(r"[,;\s]+", os.environ.get("GOOGLE_SITE_VERIFICATION", "")) + CODES_GOOGLE:
        c = c.strip()
        if c and re.fullmatch(r"[A-Za-z0-9_\-]{10,100}", c) and c not in vus:
            vus.append(c)
    return vus


def titre_court(titre: str, maxi: int = 65) -> str:
    """Google coupe les titres vers 60 caractères : on retire « | Radar Bourse » (ou « avec Radar Bourse »)
    quand le titre est trop long, pour garder les mots utiles visibles."""
    if len(titre) <= maxi:
        return titre
    for fin in (f" | {NOM}", f" avec {NOM}"):
        if titre.endswith(fin):
            titre = titre[: -len(fin)]
            break
    if len(titre) > maxi + 5:   # version 51 : on retire les précisions entre parenthèses du nom, en gardant le code (SMH, BTC-USD…)
        court = re.sub(r" \((?![A-Z0-9.^=\-]+\))[^()]*\)", "", titre)
        if len(court) >= 25:
            titre = court
    return titre


IMAGES_PAGES: dict = {}   # version 53 : image de partage propre à chaque type de page (voir visuels.py)


def _image_de(chemin, image="partage.png"):
    if image != "partage.png":
        return image
    from .visuels import image_pour
    return image_pour(chemin, IMAGES_PAGES) or image


_BLOCS_CODE = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<[^>]+>)", re.S)


def typo_fr(h: str) -> str:
    """Version 63 : typographie française — espace insécable avant ? ! : ; % » et après «, seulement dans le texte visible
    (jamais dans les balises, les scripts ou les graphiques). Plus de « ? » ou de « % » seul en début de ligne."""
    morceaux = _BLOCS_CODE.split(h)
    for k in range(0, len(morceaux), 2):
        morceaux[k] = re.sub(r" ([?!:;%»])", "\u00a0\\1", morceaux[k]).replace("« ", "«\u00a0")
    return "".join(morceaux)


def _page(base, titre, description, chemin, corps, jsonld=None, csp="", alternates=None, image="partage.png", mots=None):
    image = _image_de(chemin, image)
    prefixe = "../" * chemin.count("/")
    csp = csp_avec_stats(csp)
    titre = titre_court(titre)
    description = desc_courte(description)
    corps = typo_fr(corps)
    return f"""<!doctype html>
<html lang="fr" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{f'<meta http-equiv="Content-Security-Policy" content="{csp}">' if csp else ''}
<title>{_e(titre)}</title>
{balises_tete(base, titre, description, chemin, image=image, jsonld=jsonld, alternates=alternates, mots=mots)}
{liens_icones(prefixe)}
{SCRIPT_THEME}
{POLICES}
{script_stats()}
{lien_css(prefixe)}
</head>
<body class="partie-{_partie_de(chemin)}">
{entete(prefixe, chemin, "index.html", "L'Académie : la Bourse pas à pas" if _partie_de(chemin) == "apprendre" else "Prévisions vérifiées, sans promesse", liens_fr(), ("Voir les pronos", "index.html") if _partie_de(chemin) == "apprendre" else ("Ouvrir l'appli", "index.html"))}
<div class="w">
<main id="contenu" tabindex="-1">
{corps}
</main>
{barre_partage(base, chemin, titre)}
<footer class="pied"><nav class="pied-liens" aria-label="Pied de page"><a href="{prefixe}questions-bourse.html">Vos questions</a><a href="{prefixe}fonctionnalites.html">Fonctionnalités</a><a href="{prefixe}journal-ia.html">Journal de l'IA</a><a href="{prefixe}simulateur-boursier.html">Simulateur</a><a href="{prefixe}outils.html">Outils gratuits</a><a href="{prefixe}mon-espace.html">Mon espace</a><a href="{prefixe}a-propos.html">À propos</a><a href="{prefixe}contact.html">Contact</a></nav>
<p class="pied-legal"><b>Rien n'est sûr en Bourse.</b> Projet éducatif et indépendant : les avis de l'IA peuvent se tromper et ne sont pas des conseils en investissement ; on peut perdre tout l'argent investi. <a href="{prefixe}index.html#conditions">Conditions</a></p>
<p class="pied-credits">© {__import__("bourse_bot.credits", fromlist=["x"]).annees()} {NOM} · <a href="{prefixe}credits.html">Crédits et sources</a> · <a href="{prefixe}donnees-ouvertes.html">Données ouvertes</a> · <a href="{prefixe}le-radar-du-lundi.html">La lettre du lundi</a> · <a href="{prefixe}integrer.html">Mettre Radar Bourse sur ton site</a> · <a href="{prefixe}guide-debuter-en-bourse.html">Le guide PDF</a>{f' · <a href="{_e(config.SOUTIEN)}" target="_blank" rel="noopener noreferrer">☕ Soutenir le projet</a>' if config.SOUTIEN else ""} · marques citées à des fins d'identification</p></footer>
</div>
{SCRIPT_BOUTON}
{_JS_VT}
</body></html>
"""


def _avis_passes(t: dict) -> str:
    try:   # version 66.1 : les avis passés de l'IA sur ce titre
        from .hebdo import avis_passes_html
        return avis_passes_html(t["ticker"], t.get("_verif"))
    except Exception:
        return ""


def mots_titre(t: dict, langue: str = "fr") -> str:
    """Version 67 : les mots-clés de chaque fiche, fabriqués automatiquement (chaque nouveau titre ou crypto a les siens)."""
    nom, tk = t.get("nom", ""), aff_tk(t.get("ticker", ""))
    court = re.sub(r"\s*\(.*?\)", "", nom).strip() or nom
    sym = tk.split("-")[0].split(".")[0]
    an = datetime.now().year
    crypto = t.get("marche") == "crypto" or t.get("ticker", "").endswith("-USD")
    etf = t.get("marche") == "etf"
    # version 82 : les codes de place que les gens tapent vraiment (« epa: fgr », « hkg 9988 », « tpe 2330 »), vus dans Search Console
    suffixe = t.get("ticker", "").rsplit(".", 1)[-1].upper() if "." in t.get("ticker", "") else ""
    place = PLACES_CODES.get(suffixe)
    codes = [f"{place}: {sym}", f"{place} {sym}"] if place and not crypto else []
    if langue == "en":
        mots = [f"{court} forecast", f"{court} price prediction", f"{sym} stock" if not crypto else f"{sym} price",
                f"{court} {an} forecast", f"{court} volatility", f"{sym} forecast"]
        if crypto:
            mots += [f"{court} crypto", f"{sym} USD", f"{court} price today", f"{court} prediction", f"will {court} go up"]
            for al in getattr(config, "ALIAS_CRYPTO", {}).get(t.get("ticker", ""), []):
                mots += [f"{al} price prediction", f"{al} price"]
        else:
            mots += [f"{court} share price", f"{court} stock forecast", f"{court} forecast and analysis", f"{court} stock price today",
                     f"is {court} a buy", f"will {court} stock go up"]
        mots += codes
    else:
        mots = [f"prévision {court}", f"cours {court}", f"{court} bourse", f"prévision {sym}", f"{court} {an}",
                f"{court} prévision {an}", f"{court} avis", f"volatilité {court}", f"avis IA {court}", f"{court} va-t-il monter"]
        if crypto:
            mots += [f"crypto {court}", f"prix {court}", f"{sym} prix", f"{court} euro", f"{sym} USD", f"prévision {court} crypto"]
            for al in getattr(config, "ALIAS_CRYPTO", {}).get(t.get("ticker", ""), []):   # version 93 : anciens noms et surnoms
                mots += [f"prévision {al}", f"cours {al}"]
        elif etf:
            mots += [f"ETF {court}", f"cours ETF {court}"]
        else:
            mots += [f"action {court}", f"cours action {court}", f"prévision action {court}", f"{sym} action", f"avis IA action {court}", f"volatilité action {court} prévision",
                     f"l'action {court} va-t-elle remonter", f"faut-il acheter l'action {court}", f"action {court} avis", f"cours {court} aujourd'hui"]
        if crypto:
            mots += [f"{court} va-t-il remonter", f"faut-il acheter du {court}", f"prévision {court} {an + 1}"]
        mots += codes
    vus, out = set(), []
    for m in mots:
        k = m.lower()
        if k not in vus and len(m.strip()) > 2:
            vus.add(k)
            out.append(m)
    return ", ".join(out)


def marque_sur(t: dict) -> str:
    """Version 64 : le petit logo « avis sûr » de l'IA à côté du nom d'un titre (pages statiques)."""
    r = t.get("risque_prevu") or {}
    if not r.get("sur") or not r.get("recent") or t.get("marche") == "tendances":
        return ""
    lib = f"{'Avis très sûr' if r.get('tres_sur') else 'Avis sûr'} de l'IA : {'plus agité' if r['recent'] > 1 else 'plus calme'} le mois prochain"
    return (f"<span class='marque-sur{' tres' if r.get('tres_sur') else ''}' title=\"{lib}\" role='img' aria-label=\"{lib}\">"
            "<svg viewBox='0 0 16 16' aria-hidden='true'><circle cx='8' cy='8' r='6.3' fill='none' stroke='currentColor' stroke-width='1.7'/>"
            "<circle cx='8' cy='8' r='2.7' fill='currentColor'/></svg></span>")


def courbe_svg(t: dict, libs: dict | None = None, jours: int = 126) -> str:
    """Version 63 : le graphique des pages statiques (sans JavaScript) — six mois de cours, puis l'éventail des
    prévisions du mois suivant : zone verte « si ça va bien », rouge « si ça va mal », pointillés « le plus probable »,
    et les lignes fines où le prix finit 1 fois sur 2. libs : textes (None = sans texte, pour les autres langues)."""
    s = t.get("serie") or {}
    c, dates = (s.get("c") or [])[-jours:], (s.get("t") or [])[-jours:]
    if len(c) < 30 or any(v is None for v in c[-3:]):
        return ""
    k = t.get("cone") or {}
    haut, bas, med = k.get("haut") or [], k.get("bas") or [], k.get("mediane") or []
    ok_cone = len(med) > 2 and len(haut) == len(med) == len(bas) and None not in med + haut + bas
    n_fut = len(med) - 1 if ok_cone else 0
    W, H, pl, pr, pt, pb = 800, 270, 6, 140, 16, 28
    total = len(c) - 1 + n_fut
    vals = [v for v in c if v is not None] + ((haut + bas) if ok_cone else [])
    lo, hi = min(vals), max(vals)
    if hi <= lo:
        return ""
    marge = (hi - lo) * .07
    lo, hi = lo - marge, hi + marge
    X = lambda i: pl + (W - pl - pr) * i / max(1, total)
    Y = lambda v: pt + (H - pt - pb) * (1 - (v - lo) / (hi - lo))
    pts = [(X(i), Y(v)) for i, v in enumerate(c) if v is not None]
    ligne = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    aire = ligne + f" L{pts[-1][0]:.0f},{H - pb} L{pts[0][0]:.0f},{H - pb} Z"
    i0 = len(c) - 1
    x0 = X(i0)
    dev = t.get("devise", "")
    morceaux = []
    for f in (.25, .5, .75):   # quadrillage discret
        y = pt + (H - pt - pb) * f
        morceaux.append(f"<line x1='{pl}' x2='{W - pr}' y1='{y:.1f}' y2='{y:.1f}' class='cs-grille'/>")
    morceaux.append(f"<path d='{aire}' class='cs-aire'/><path d='{ligne}' class='cs-ligne' pathLength='1'/>")
    sens = 0
    if ok_cone:   # version 67 : un éventail d'une seule couleur, celle du verdict (vert hausse, rouge baisse, gris)
        from .hebdo import avis_ia
        _p, sens, _c = avis_ia(t)
        fx = lambda j: X(i0 + j)
        r50 = 0.6745 / 1.2816
        h50 = [m * (v / m) ** r50 if v > 0 and m > 0 else m for v, m in zip(haut, med)]
        b50 = [m * (v / m) ** r50 if v > 0 and m > 0 else m for v, m in zip(bas, med)]
        poly = lambda a, b: ("M" + " L".join(f"{fx(j):.0f},{Y(v):.0f}" for j, v in enumerate(a)) + " L"
                             + " L".join(f"{fx(j):.0f},{Y(v):.0f}" for j, v in reversed(list(enumerate(b)))) + " Z")
        mid = " L".join(f"{fx(j):.0f},{Y(v):.0f}" for j, v in enumerate(med))
        morceaux.append(f"<path d='{poly(haut, bas)}' class='cs-b80'/><path d='{poly(h50, b50)}' class='cs-b50z'/>"
                        f"<path d='M{mid}' class='cs-medv'/>"
                        f"<circle cx='{fx(len(med) - 1):.0f}' cy='{Y(med[-1]):.0f}' r='5' class='cs-fin'/>")
        etiq = [[Y(haut[-1]) + 4, haut[-1], "cs-t-l"], [Y(med[-1]) + 4, med[-1], "cs-t-v"], [Y(bas[-1]) + 4, bas[-1], "cs-t-l"]]
        for a_, b_ in ((0, 1), (1, 2)):   # étiquettes jamais les unes sur les autres
            if etiq[b_][0] - etiq[a_][0] < 26:
                etiq[b_][0] = etiq[a_][0] + 26
        for y, v, cls in etiq:
            morceaux.append(f"<text x='{W - pr + 8}' y='{y:.1f}' class='cs-t {cls}'>{_e(_px(v, dev))}</text>")
        if libs and libs.get("hausse"):
            lib = libs["hausse"] if sens > 0 else libs["baisse"] if sens < 0 else ""
            morceaux.append(f"<text x='{fx(len(med) - 1):.0f}' y='{pt + 12}' class='cs-verdict' text-anchor='end'>{_e(lib)}</text>")
    morceaux.append(f"<line x1='{x0:.1f}' x2='{x0:.1f}' y1='{pt}' y2='{H - pb}' class='cs-auj'/>"
                    f"<circle cx='{pts[-1][0]:.1f}' cy='{pts[-1][1]:.1f}' r='4.5' class='cs-point'/>")
    fmt = lambda d: f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d and len(d) >= 10 else ""
    morceaux.append(f"<text x='{pl}' y='{H - 8}' class='cs-d'>{fmt(dates[0])}</text>"
                    f"<text x='{x0:.1f}' y='{H - 8}' class='cs-d' text-anchor='middle'>{fmt(dates[-1])}</text>")
    if libs and ok_cone and libs.get("prevision") and not libs.get("hausse"):
        morceaux.append(f"<text x='{x0 + 6:.1f}' y='{pt + 10}' class='cs-d'>{_e(libs['prevision'])}</text>")
    if not ok_cone:
        morceaux.append(f"<text x='{W - pr + 6}' y='{pts[-1][1] + 4:.1f}' class='cs-t'>{_e(_px(c[-1], dev))}</text>")
    titre = (libs or {}).get("aria", "") or f"{t.get('nom', '')}"
    legende = ""
    if libs and ok_cone and libs.get("cours") and libs.get("probable"):
        legende = (f"<p class='cs-leg'><span class='l-prix'>{_e(libs['cours'])}</span><span class='l-v'>{_e(libs['probable'])}</span>"
                   f"<span class='l-z50'>{_e(libs['moitie'])}</span><span class='l-z80'>{_e(libs.get('huit', ''))}</span></p>")
    return (f"<figure class='courbe s-{'up' if sens > 0 else 'down' if sens < 0 else 'nul'}'><svg viewBox='0 0 {W} {H}' role='img' aria-label='{_e(titre)}'>"
            "<defs><linearGradient id='csg' x1='0' y1='0' x2='0' y2='1'><stop offset='0' class='cs-g1'/><stop offset='1' class='cs-g2'/></linearGradient></defs>"
            + "".join(morceaux) + f"</svg>{legende}</figure>")


LIBS_COURBE_FR = {"prevision": "prévision →", "cours": "cours des 6 derniers mois", "bien": "si ça va bien",
                  "probable": "le plus probable dans 1 mois", "mal": "si ça va mal", "moitie": "zone foncée : le prix y finit 1 fois sur 2",
                  "huit": "zone claire : 8 fois sur 10", "hausse": "↑ plutôt à la hausse", "baisse": "↓ plutôt à la baisse", "nul": "↑ légèrement à la hausse",
                  "aria": "Graphique : cours des six derniers mois et éventail des prévisions pour le mois suivant"}
LIBS_COURBE_EN = {"prevision": "forecast →", "cours": "price over the last 6 months", "bien": "if things go well",
                  "probable": "most likely in 1 month", "mal": "if things go badly", "moitie": "dark band: the price ends there 1 time in 2",
                  "huit": "light band: 8 times in 10", "hausse": "↑ leaning up", "baisse": "↓ leaning down", "nul": "↔ impossible to say",
                  "aria": "Chart: price over the last six months and the fan of forecasts for the next month"}


def _graphique_titre(t, horizon):
    """Version 81 : graphique interactif (le graphique fixe reste en secours, sans JavaScript)."""
    fixe = courbe_svg(t, LIBS_COURBE_FR)
    try:
        from . import graphique_pro
        from .hebdo import avis_ia
        sens = avis_ia(t)[1] if t.get("cone") else 0
        return graphique_pro.bloc(t, fixe, horizon, t.get("_gp_stats"), sens) + "<script src='../graphique-pro.js' defer></script>"
    except Exception as e:
        print(f"Graphique interactif indisponible pour {t.get('ticker')} : {e}")
        return fixe


PROFILS: dict = {}   # version 94 : profil de chaque titre (visuels_pro.profils), calculé une fois


_GENERE_LE = ""   # version 143 : heure du calcul (posée par generer)


def _horodatage(t, date) -> str:
    """Version 143 : date exacte du dernier cours et heure du dernier calcul de l'IA, pour ne jamais faire passer un cours
    ancien pour un cours en direct (conseil des audits)."""
    dc = str(t.get("date_cours") or "")
    try:
        cours = datetime.strptime(dc[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        cours = date
    txt = f"Dernier cours connu : {_e(cours)} (cours différé, pas en direct)"
    try:
        g = datetime.strptime(_GENERE_LE[:16], "%Y-%m-%dT%H:%M")
        txt += f" · avis de l'IA recalculé le {g.strftime('%d/%m/%Y')}"
    except ValueError:
        pass
    return txt


def _page_titre(base, t, horizon, date, csp, modele, suivi=None, voisins=()):
    dev, prix, p = t["devise"], t["prix"], t.get("proba_hausse")
    # version 140 : la même probabilité partout sur la fiche (celle du bloc « L'avis de l'IA », hebdo.avis_ia).
    # Avant, « En résumé » pouvait dire « légèrement à la hausse » sous un avis « à la baisse : 54 chances sur 100 ».
    faible_marche = t.get("source_proba") == "marche" and t.get("proba_ia") is not None
    if faible_marche:
        p = t.get("proba_ia")
    cone, f = t.get("cone"), t.get("fourchette") or []
    med = cone["mediane"][-1] if cone else None
    sur10 = round(p * 10) if p is not None else None
    verdict = ("plutôt à la hausse" if p >= .58 else "légèrement à la hausse" if p >= .52 else
               "sans direction claire" if p > .48 else "légèrement à la baisse" if p > .42 else
               "plutôt à la baisse") if p is not None else "sans prévision de direction aujourd'hui"
    if p is not None and (t.get("avis_net") is False or faible_marche):   # version 67.5 : toujours un avis, avec sa confiance
        verdict = ("légèrement à la hausse" if p >= .5 else "légèrement à la baisse") + " (confiance faible : l'IA se trompe souvent dans ce genre de cas)"
    rq = t.get("risque_prevu") or {}
    agitation = (f"<p>Agitation prévue le mois prochain : en général, le prix bougera d'environ <b class='m'>±{round(rq['mouvement'] * 100)} %</b>"
                 + (", plus que d'habitude" if (rq.get("habitude") or 1) > 1.25 else ", moins que d'habitude" if (rq.get("habitude") or 1) < 0.8 else "")
                 + ", dans un sens ou dans l'autre. C'est le mouvement <i>habituel</i> : la fourchette « 8 fois sur 10 » ci-dessus est plus large, "
                 "car elle couvre aussi les mois plus agités.</p>") if rq.get("mouvement") else ""
    try:   # version 66 : le graphique de l'agitation (un an + la prévision du mois prochain), puis les avis passés (66.1)
        from .hebdo import agitation_svg, avis_passes_html
        agitation += agitation_svg(t) if agitation else ""
    except Exception:
        pass
    sr = dict((((modele or {}).get("risque") or {}).get("sens_recent") or {}))
    if (sr.get("par_marche") or {}).get(t.get("marche")) is not None:   # version 61 : taux du marché du titre
        sr["taux"] = sr["par_marche"][t.get("marche")]
    av = dict((((modele or {}).get("risque") or {}).get("avis_surs") or {}))
    tres = bool(rq.get("tres_sur") and ((av.get("tres") or {}).get("taux") or 0) > 0.8)
    if tres:   # version 63.4 : avis très sûr
        av = dict(av["tres"])
    if (av.get("par_marche") or {}).get(t.get("marche")) is not None:
        av["taux"] = av["par_marche"][t.get("marche")]
    if rq.get("recent") is not None and rq.get("sur") and (av.get("taux") or 0) > 0.7:   # version 63 : avis sûr
        ecart = round(abs(rq["recent"] - 1) * 100)
        agitation += (f"<p class='avis-sur'><span class='badge-sur'>{'Avis très sûr' if tres else 'Avis sûr'}</span> Le mois prochain, {_e(t['nom'])} devrait être nettement "
                      f"<b>{'plus agité' if rq['recent'] > 1 else 'plus calme'}</b> que ces dernières semaines (environ {ecart} % "
                      f"{'de plus' if rq['recent'] > 1 else 'de moins'}). Quand l'IA est aussi nette, elle a eu raison "
                      f"<b>{round(av['taux'] * 100)} fois sur 100</b> sur des années qu'elle n'avait jamais vues"
                      + (f" (au moins 77 % {av['annees_77']} années sur {av['annees']})" if av.get("annees_77") is not None and (av.get("annees") or 0) > 1 else
                         f" (pire année : {round(av['pire_annee'] * 100)} %)" if av.get("pire_annee") else "") + ".</p>")
    elif rq.get("recent") is not None and (sr.get("taux") or 0) > 0.6:   # version 59 : la question où l'IA dépasse 60 %
        agitation += (f"<p>Le mois prochain, {_e(t['nom'])} devrait être <b>{'plus agité' if rq['recent'] > 1 else 'plus calme'}</b> "
                      f"que ces dernières semaines. Sur des années jamais vues, l'IA a eu raison <b>{round(sr['taux'] * 100)} fois sur 100</b> "
                      f"sur cette question" + (f" (au-dessus de 60 % {sr['annees_60']} années sur {sr['annees']})" if (sr.get("annees") or 0) > 1 else "")
                      + ".</p>")
    if rq.get("semaine"):
        agitation += (f"<p>Sur la semaine qui vient (5 séances) : environ <b class='m'>±{rq['semaine'] * 100:.1f} %</b>.".replace(".", ",", 1)
                      + " Cette prévision à une semaine a été testée sur près de 290 000 cas réels : plus proche de la réalité que « comme la semaine dernière » 57 fois sur 100.</p>")
    pourquoi = "".join(f"<li><b>{_e(r['famille'])}</b> : pousse vers la {'hausse' if r['effet'] > 0 else 'baisse'}"
                       + (f" ({_e(r['etat'])})" if r.get("etat") else "") + "</li>" for r in (t.get("raisons_ia") or []))
    nom, tk = t["nom"], t["ticker"]
    marche = t.get("marche", "")
    hub = MARCHES.get(marche)
    # Performances (contenu propre à chaque titre)
    pf = t.get("perf") or {}
    # version 155 : une barre partant du milieu pour chaque période (hausse à droite en vert, baisse à gauche en rouge)
    _per = [(k, lib) for k, lib in (("1 semaine", "1 semaine"), ("1 mois", "1 mois"), ("3 mois", "3 mois"), ("6 mois", "6 mois"),
                                    ("1 an", "1 an")) if pf.get(k) is not None]
    _mx = max([abs(pf[k]) for k, _ in _per] + [1e-9])

    def _barre(v):
        w = min(50, abs(v) / _mx * 50)
        return (f"<td class='pf-b' aria-hidden='true'><i><b class='{'up' if v >= 0 else 'down'}' "
                f"style='{'left:50%' if v >= 0 else f'left:{50 - w:.1f}%'};width:{w:.1f}%'></b></i></td>")
    perfs = "".join(f"<tr><td>{lib}</td>{_barre(pf[k])}<td class='m'>{_pct(pf.get(k))}</td></tr>" for k, lib in _per)
    if pf.get("volatilité annuelle") is not None:
        perfs += f"<tr><td>Volatilité annuelle</td><td class='pf-b'></td><td class='m'>{_pct(pf['volatilité annuelle'], 0).replace('+', '')}</td></tr>"
    if perfs:
        perfs = ("<style>.pf-b{width:46%}.pf-b i{position:relative;display:block;height:10px;border-radius:5px;background:var(--surface-2,rgba(127,127,127,.12))}"
                 ".pf-b i::after{content:'';position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--muted);opacity:.6}"
                 ".pf-b b{position:absolute;top:0;bottom:0;border-radius:5px;opacity:.85}.pf-b b.up{background:var(--up)}.pf-b b.down{background:var(--down)}"
                 "@media (max-width:420px){.pf-b{width:34%}}</style>") + perfs
    # Profil de l'entreprise (actions seulement)
    fd = t.get("fondamentaux") or {}
    profil = _profil(fd) if fd.get("valeurs") else ""
    # Palmarès réel sur ce titre
    pt = (((suivi or {}).get("detail") or {}).get("par_titre") or {}).get(tk)
    palmares = (f"<p>Depuis le début du suivi, sur <b>{pt[0]}</b> prévisions vérifiées un mois plus tard pour {_e(nom)}, "
                f"les IA ont vu juste <b>{pt[1]} fois</b> ({round(pt[1] / pt[0] * 100)} %).</p>") if pt and pt[0] >= 5 else ""
    palmares += _historique_fiche(suivi, tk, nom)   # version 135
    est_crypto = tk.endswith("-USD")
    # version 58 : les mots que les gens tapent (« prévision action LVMH »), le mois en cours et un vrai chiffre :
    # ce sont eux qui font cliquer dans les résultats Google (avant : « Action LVMH (MC.PA) : cours, prévision et analyse IA »)
    maintenant = datetime.now()
    mois_an = f"{MOIS[maintenant.month - 1]} {maintenant.year}"
    mv_t = (t.get("risque_prevu") or {}).get("mouvement")
    chiffre = f" : fourchette ±{round(mv_t * 100)} % à 1 mois" if isinstance(mv_t, (int, float)) and mv_t > 0 else " : cours et analyse IA"
    # version 63.6 : d'après les vraies recherches de la Search Console (« prévision pg », « cours action sap », « prévision xom »,
    # « cours conocophillips ») : le nom, le symbole court et les deux mots « cours » et « prévision », puis le mois
    tkc = re.sub(r"-USD$|\.[A-Z]{1,3}$|^\^", "", aff_tk(tk))
    nom_c = re.sub(r"\s*\((?:ETF|indice)[^)]*\)", "", nom).strip() or nom
    base_t = nom_c if tkc.lower() == nom_c.lower().replace(" ", "") else f"{nom_c} ({tkc})"
    # version 118 : après le 20, la prévision porte surtout sur le mois suivant (« prévision décembre » cherché fin novembre) ;
    # et le titre donne le chiffre de l'IA (unique à chaque fiche, il donne une raison de cliquer). Moins de 62 caractères.
    if maintenant.day >= 20:
        _m = maintenant.month % 12
        mois_an = f"{MOIS[_m]} {maintenant.year + (1 if maintenant.month == 12 else 0)}"
    try:
        from .hebdo import avis_ia as _av
        _p, _s, _c = _av(t)
        avis_t = f"IA {'↑' if _s > 0 else '↓'} {round((_p if _s > 0 else 1 - _p) * 100)} %" if _p is not None else ""
        _vote_ia = ("h" if _s > 0 else "b", str(round((_p if _s > 0 else 1 - _p) * 100))) if _p is not None else ("", "")
    except Exception:
        avis_t = ""
        _vote_ia = ("", "")
    if est_crypto:   # version 68 : « prédiction bitcoin », « bitcoin va-t-il monter » : les mots tapés pour les cryptos
        choix = ([f"Prédiction {base_t} {mois_an} : {avis_t}"] if avis_t else []) + [f"Prédiction {base_t} {mois_an} : hausse ou baisse ?",
                                                                                      f"Prédiction {base_t} {mois_an}"]
        titre = next((x for x in choix if len(x) <= 62), choix[-1])
        titre = titre + f" | {NOM}" if len(titre) <= 46 else titre
    elif t.get("marche") in ("fr", "eu", "us", "monde") or (t.get("fondamentaux") or {}).get("valeurs"):
        # version 174 : les gens tapent « action valeo », « soitec bourse avis », « cours aedifica » : ces mots d'abord
        choix = [f"Action {base_t} : cours, avis IA et prévision {mois_an}", f"Action {base_t} : cours, avis et prévision {mois_an}"] + \
                ([f"Action {base_t} : prévision {mois_an} ({avis_t})", f"{base_t} : prévision {mois_an} ({avis_t})"] if avis_t else []) + \
                [f"Action {base_t} : cours et prévision {mois_an}", f"{base_t} : cours et prévision {mois_an}"]
        titre = next((x for x in choix if len(x) <= 62), choix[-1])
        titre = titre + f" | {NOM}" if len(titre) <= 46 else titre
    else:
        choix = [f"{base_t} : cours, avis IA et prévision {mois_an}"] + \
                ([f"{base_t} : prévision {mois_an} ({avis_t})"] if avis_t else []) + [f"{base_t} : cours et prévision {mois_an}"]   # version 174
        titre = next((x for x in choix if len(x) <= 62), choix[-1])
        titre = titre + f" | {NOM}" if len(titre) <= 46 else titre
    faq = _faq_titre(t, nom, date, verdict)
    # version 52 : « si j'avais investi 100 il y a un an » (vrais cours) + lien vers le simulateur
    investi_html = ""
    try:
        from .outils import valeur_un_an
        vi = valeur_un_an(t)
    except Exception:
        vi = None
    if vi:
        dev = t.get("devise", "")
        sym = {"EUR": "€", "USD": "$"}.get(dev, dev)
        cent = f"100 {sym}"
        lignes_vi = []
        for cle, quand in (("an", "il y a un an"), ("six_mois", "il y a six mois")):
            if cle in vi:
                d0, v = vi[cle]
                lignes_vi.append(f"<li><b>{cent}</b> investis dans {_e(nom)} {quand} (le {_e(date_longue(d0))}) vaudraient aujourd'hui "
                                 f"<b class='{'up' if v >= 100 else 'down'}'>{_px(v, dev)}</b> ({_pct(v / 100 - 1)}).</li>")
        if lignes_vi:
            investi_html = (f"<h2>Si tu avais investi dans {_e(nom)}</h2><ul>{''.join(lignes_vi)}</ul>"
                            f"<p class='muted'>Performance brute du cours, sans frais, dividendes, impôts{' ni effet du change euro/dollar' if dev in ('$', 'USD') else ''}. "
                            f"Le passé ne prévoit pas l'avenir. <a href='../outils/si-javais-investi.html?t={_e(tk)}'>Simuler une autre somme ou un investissement chaque mois</a></p>")
            if "an" in vi:
                d0, v = vi["an"]
                faq = list(faq) + [(f"Combien vaudraient {cent} investis dans {nom} il y a un an ?",
                                    f"{cent} investis dans {_e(nom)} le {_e(date_longue(d0))} vaudraient environ {_px(v, dev)} au {_e(date)}, "
                                    f"soit {_pct(v / 100 - 1)} (performance brute, sans frais ni impôts).")]
    duels_html = ("<h2>Comparer</h2><ul class='liste'>" + "".join(
        f"<li><a href='../{ch}'>{_e(nom)} ou {_e(o['nom'])}</a></li>"
        for o, ch in (t.get("_duels") or [])[:10]) + "</ul>") if t.get("_duels") else ""
    similaires = "".join(f"<li><a href='{slug(v['ticker'])}.html'>{_e(v['nom'])}</a></li>" for v in voisins)
    try:
        from .hebdo import themes_de
        _th = themes_de(t["ticker"])
    except Exception:
        _th = []
    themes_html = ("<p>Thème : " + ", ".join(f"<a href='../themes/{c}.html'>{_e(h)}</a>" for c, h in _th) + "</p>") if _th else ""
    mv = (t.get("risque_prevu") or {}).get("mouvement")
    ch_t = (t.get("risque_prevu") or {}).get("chute")
    suivant = MOIS[maintenant.month % 12]
    # version 63.6 : la description donne tout de suite les vrais chiffres du jour (ce qui fait cliquer)
    fr_ = t.get("fourchette") or []
    de_ = "Cours du " if est_crypto else ("Cours d'" if nom_c[:1].upper() in "AEIOUYÉÈH" else "Cours de ")
    desc = (f"{de_}{base_t} : {_px(t.get('prix'), t.get('devise', ''))} le {date}. "
            + (f"Fourchette probable à un mois : {_px(fr_[0], t.get('devise', ''))} à {_px(fr_[1], t.get('devise', ''))}" if len(fr_) == 2
               else f"Agitation prévue ±{round(mv * 100)} %" if mv else "Prévision à un mois")
            + (f", risque de chute {round(ch_t * 100)} %." if isinstance(ch_t, (int, float)) else ".")
            + " Gratuit, vérifié.")
    # version 101 : Search Console — beaucoup d'affichages, peu de clics (0,3 %). L'avis de l'IA est la vraie raison de
    # cliquer : on l'ajoute juste après le cours (même chiffre que sur la fiche), puis on raccourcit si besoin.
    _av = ""
    if isinstance(t.get("proba_hausse"), (int, float)):
        try:   # exactement la phrase du haut de la fiche (_verdict_titre)
            from .hebdo import avis_ia
            _pa, _sens, _c = avis_ia(t)
            _av = (f"Avis de l'IA : {'hausse' if _sens > 0 else 'baisse'}, "
                   f"{round((_pa if _sens > 0 else 1 - _pa) * 100)} chances sur 100. ")
        except Exception:
            _av = ""
    if _av:
        _i = desc.find(f" le {date}. ")
        if _i > 0:
            _j = _i + len(f" le {date}. ")
            desc = desc[:_j] + _av + desc[_j:]
    if len(desc) > 160:
        desc = desc.replace(" Gratuit, vérifié.", "")
    if len(desc) > 160:
        desc = re.sub(r", risque de chute \d+ %\.", ".", desc)
    if len(desc) > 160:
        desc = desc.replace("Fourchette probable à un mois : ", "Dans un mois : ")
    chemin = f"titres/{slug(tk)}.html"
    lien_app = f"../index.html#{re.sub(r'[^A-Za-z0-9._-]', '', tk)}"
    perf = t.get("perf", {})
    raisons = "".join(f"<li>{_e(r)}</li>" for r in (t.get("alertes", []) + t.get("raisons_pour", []) + t.get("raisons_contre", []))[:10])
    actus = "".join(f'<li><a href="{_e(a["url"])}" rel="noopener noreferrer nofollow" target="_blank">{_e(a["titre"])}</a> <span class="muted">({_e(a.get("source", ""))})</span></li>'
                    for a in (t.get("actus") or [])[:5] if str(a.get("url", "")).startswith("http"))
    niv = t.get("niveaux") or {}
    niveaux = "".join(f"<tr><td>{lib}</td><td class='m'>{_px(v, dev)}</td></tr>" for lib, v in (
        ("Résistance (plus haut sur un an)", niv.get("resistance")), ("Moyenne 50 jours", niv.get("sma50")),
        ("Moyenne 200 jours", niv.get("sma200")), ("Support (plus bas sur 20 séances)", niv.get("support")),
        ("Stop-loss indicatif", t.get("stop_loss"))) if v)
    fiab = ""
    if modele and modele.get("precision") is not None:
        fiab = (f"<p>Fiabilité mesurée du modèle sur des périodes jamais vues : "
                f"<b>{round(modele['precision']*100)} %</b> de bonnes directions (référence naïve "
                f"{round(modele['precision_base']*100)} %). Une prévision reste une probabilité.</p>")
    fil = (f"<p class='muted' style='font-size:14px'><a href='../titres.html'>Tous les titres</a>"
           + (f" › <a href='../marches/{hub[0]}.html'>{_e(hub[1])}</a>" if hub else "") + f" › {_e(nom)}</p>")
    _var = ((t.get("perf") or {}).get("1 jour"))
    corps = f"""{donnees_fiche(tk, nom, prix, dev, _var, p)}{fil}
<h1>{"Action " if titre.startswith("Action ") else ""}{_e(nom)} ({_e(aff_tk(tk))}) : cours, prévision et analyse</h1>
<p class="f-prix"><b>{_px(prix, dev)}</b>{f"<span class='{'up' if _var >= 0 else 'down'}'>{_pct(_var, 2)} sur la séance</span>" if isinstance(_var, (int, float)) else ""}</p>
<p class="muted f-date">{_horodatage(t, date)}{f" · entreprise d'origine : {_e(config.PAYS_MONDE[tk])}, cotée à New York en dollars" if tk in config.PAYS_MONDE else ""}</p>
{_verdict_titre(t, nom)}
<p class="f-actions">{__import__("bourse_bot.ou_acheter", fromlist=["x"]).bouton(t)}{f'<a class="btn ghost" href="../analyse-approfondie.html?t={_e(tk)}">🔬 Analyse approfondie</a>' if _analyse_ouverte() else ""}{f'<a class="btn ghost" href="#h-alerte">🔔 M’alerter si {_e(nom)} bouge fort</a>' if __import__("bourse_bot.communaute", fromlist=["x"]).actif() else ""}</p>
{_graphique_titre(t, horizon)}
{__import__("bourse_bot.ou_acheter", fromlist=["x"]).securite("fiche") if (t.get("marche") == "crypto" or str(tk).endswith("-USD")) else ""}
<div class="carte grille">
  <div class="k"><b>{_px(prix, dev)}</b><span>dernier cours</span></div>
  <div class="k"><b>{_pct(perf.get('1 mois'))}</b><span>sur 1 mois</span></div>
  <div class="k"><b>{round(t['score'])} / 100</b><span>score technique ({LIB_SIGNAL.get(t['signal'], '')})</span></div>
  <div class="k"><b>{'pas d’avis net' if sur10 is not None and (t.get("avis_net") is False or faible_marche) else f'{sur10} sur 10' if sur10 is not None else '–'}</b><span>chances d'être plus haut dans {horizon} séances</span></div>
</div>
{_partage_fiche(t, nom, base, f"titres/{slug(tk)}.html")}
{__import__("bourse_bot.visuels_pro", fromlist=["x"]).bloc_fiche(PROFILS.get(tk), t.get("saison"), nom)}
{__import__("bourse_bot.hebdo", fromlist=["x"]).reponse_courte_html(t, modele, True, _px)}
<h2>En résumé</h2>
<p>Pour le mois qui vient, le radar voit {_e(nom)} <b>{verdict}</b>.
{f"Scénario central : environ <b class='m'>{_px(med, dev)}</b>. " if med else ""}
{f"Dans 8 cas sur 10, le cours devrait rester entre <b class='m'>{_px(f[0], dev)}</b> et <b class='m'>{_px(f[1], dev)}</b>." if len(f) == 2 else ""}
{f"Cette promesse a été tenue {round(modele['fourchette']['couverture'] * 100)} fois sur 100 sur les années testées (<a href='../fiche-technique-ia.html'>fiche technique</a>)." if len(f) == 2 and ((modele or {}).get('fourchette') or {}).get('couverture') else ""}{_fourchette_reelle(suivi, tk) if len(f) == 2 else ""}
{"<b>Signal fort</b> : le modèle et la tendance technique vont dans le même sens." if t.get("signal_fort") else ""}
{f"Probabilité de faire mieux que {_e(t.get('indice_nom') or 'son marché')} sur la même période : <b>{round(t['proba_marche'] * 100)} %</b>." if t.get("proba_marche") is not None else ""}
{"Fourchette élargie par prudence : l'entreprise publie ses résultats avant l'échéance." if t.get("fourchette_elargie") else ""}</p>
{agitation}{_avis_passes(t)}
{f"<h2>Pourquoi cet avis ?</h2><p class='muted'>Ce qui a le plus pesé dans le calcul des deux IA.</p><ul>{pourquoi}</ul>" if pourquoi else ""}
<p><a class="btn" href="{lien_app}">Ouvrir dans l'appli : simulateur et analyse complète</a></p>
{f"<h2>Ce que montrent les indicateurs</h2><ul>{raisons}</ul>" if raisons else ""}
{f"<h2>Niveaux à surveiller</h2><div class='carte'><table>{niveaux}</table></div>" if niveaux else ""}
{f"<h2>Dernières actualités</h2><ul>{actus}</ul>" if actus else ""}
{f"<h2>Performances passées</h2><div class='carte'><table>{perfs}</table></div>" if perfs else ""}
{investi_html}
{__import__("bourse_bot.pub", fromlist=["x"]).bloc()}
{__import__("bourse_bot.ou_acheter", fromlist=["x"]).bloc(t, nom)}
{profil}
<h2>Fiabilité</h2>{palmares}{fiab or "<p>Prévision statistique : elle se trompe souvent.</p>"}
{f"<h2>Questions fréquentes sur {_e(nom)}</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{r}</p>" for q, r in faq) if faq else ""}
{themes_html}{f"<h2>Titres proches</h2><ul class='liste'>{similaires}</ul>" if similaires else ""}
{duels_html}
<h2>Afficher {_e(nom)} sur ton site</h2>
<p>Un petit encadré gratuit, mis à jour automatiquement (cours, agitation prévue, avis des IA). Copie ce code dans ta page :</p>
<pre class='code' style='white-space:pre-wrap;word-break:break-all;font-size:12.5px'>{_e(f'<iframe src="{base or "../"}widget/{slug(tk)}.html" width="320" height="150" style="border:0" title="{nom} · {NOM}" loading="lazy"></iframe>')}</pre>
"""
    jsonld = {"@context": "https://schema.org", "@type": "WebPage", "name": titre, "description": desc,
              "inLanguage": "fr-FR", "dateModified": datetime.now().isoformat(timespec="seconds"),
              "author": _AUTEUR(base), "publisher": _AUTEUR(base),
              "isPartOf": {"@type": "WebSite", "name": NOM, "url": base or None},
              "about": ({"@type": "Corporation", "name": nom, "tickerSymbol": aff_tk(tk)} if titre.startswith("Action ")
                        else {"@type": "Thing", "name": f"{nom} ({aff_tk(tk)})"})}
    graphe = [jsonld, _jsonld_fil(base, [("Tous les titres", "titres.html")] + ([(hub[1], f"marches/{hub[0]}.html")] if hub else [])
                                  + [(nom, chemin)])]
    if faq:
        graphe.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {
            "@type": "Answer", "text": re.sub(r"<[^>]+>", "", r)}} for q, r in faq]})
    jsonld = {"@context": "https://schema.org", "@graph": [{k: v for k, v in g.items() if k != "@context"} for g in graphe]}
    img = f"partage/{slug(tk)}.png" if t.get("_image_ok") else "partage.png"
    from . import langues as _lg
    corps += bloc_discussion(f"titre-{slug(tk)}", f"Discussion sur {nom}",
                             f"Pose une question ou partage ton analyse de {_e(nom)}. Fil modéré : pas de liens, pas de signaux d'achat.")
    # version 99 : mise à jour de Google (novembre 2026) — pour un sujet « argent », Google regarde qui écrit et si c'est
    # vérifiable. On le dit clairement sur chaque fiche, avec les preuves à un clic (texte vrai : voir a-propos.html).
    corps += ("<aside class='carte' aria-labelledby='h-qui'><h2 id='h-qui'>Qui a fait cette analyse ?</h2>"
              f"<p>Un calcul automatique de l'IA de {NOM}, un projet indépendant et gratuit, mené en solo sous le pseudonyme "
              "<a href='../a-propos.html'>maxitemmmm</a>. Les mêmes règles pour tous les titres, mises à jour chaque heure. "
              "Les prévisions sont scellées dans un registre public avant de connaître le résultat, puis contrôlées un mois plus tard, ratés compris.</p>"
              "<p><a href='../fiche-technique-ia.html'>Comment l'IA calcule</a> · <a href='../registre-previsions.html'>Le registre scellé</a> · "
              "<a href='../resultats.html'>Les résultats réels</a> · <a href='../a-propos.html'>À propos</a></p>"
              "<p class='muted'>Une information, pas un conseil en investissement : investir comporte un risque de perte en capital.</p></aside>")
    try:   # version 119 : commentaires des membres (si la communauté est installée)
        from . import communaute as _cm
        corps += _cm.bloc_alerte(tk, nom, t.get("prix"), str(t.get("devise") or ""))   # version 128 (+ alerte de prix v132) : « M'alerter si … bouge fort »
        corps += _cm.sondage(f"titres/{slug(tk)}", nom, *_vote_ia)   # version 124 : le sondage des membres, à côté de l'avis de l'IA
        corps += _cm.section(f"titres/{slug(tk)}", f"Commentaires sur {nom}") + _cm.balises("../")
    except Exception:
        pass
    corps += RECENTS   # version 136 : « Tu as regardé récemment »
    corps += bloc_soutien("../")
    try:   # version 95 : « Et maintenant ? » — donner envie d'une deuxième page
        from . import visite_guidee
        corps += visite_guidee.suite_fiche(t, voisins[0] if voisins else None)
    except Exception:
        pass
    corps += f"<p class='muted'>Cette page dans d'autres langues : {_lg.selecteur('../', 'fr', _lg.alternates_titre_tous(slug(tk)))}</p>"
    return chemin, _page(base, titre, desc, chemin, corps, jsonld, csp,
                         alternates=__import__("bourse_bot.langues", fromlist=["x"]).alternates_titre(slug(tk)), image=img,
                         mots=mots_titre(t))


# Comparaisons que les gens tapent vraiment sur Google (« or ou bitcoin », « LVMH ou Hermès »…)
DUELS = [("BTC-USD", "ETH-USD"), ("GLD", "BTC-USD"), ("CW8.PA", "SPY"), ("SPY", "QQQ"), ("^FCHI", "SPY"),
         ("ETH-USD", "SOL-USD"), ("BTC-USD", "SOL-USD"), ("XRP-USD", "ADA-USD"), ("DOGE-USD", "SHIB-USD"),
         ("SOL-USD", "AVAX-USD"), ("BNB-USD", "SOL-USD"), ("BTC-USD", "LTC-USD"),
         ("AAPL", "MSFT"), ("NVDA", "AMD"), ("GOOGL", "META"), ("AMZN", "GOOGL"), ("AMD", "INTC"),
         ("V", "JPM"), ("NFLX", "DIS"), ("TSLA", "NVDA"), ("NVDA", "AVGO"), ("NVDA", "SMH"),
         ("MC.PA", "RMS.PA"), ("MC.PA", "KER.PA"), ("OR.PA", "EL.PA"), ("BNP.PA", "GLE.PA"),
         ("AIR.PA", "SAF.PA"), ("TTE.PA", "XLE"), ("ASML.AS", "NVDA"), ("SAP.DE", "MSFT"), ("RACE.MI", "TSLA"),
         # version 33
         ("KO", "PEP"), ("V", "MA"), ("JPM", "BAC"), ("COIN", "MSTR"), ("MSTR", "BTC-USD"), ("WMT", "COST"),
         ("RNO.PA", "STLAP.PA"), ("HO.PA", "AM.PA"), ("BNP.PA", "ACA.PA"), ("ENGI.PA", "TTE.PA"), ("ORA.PA", "EN.PA"),
         ("STMPA.PA", "SOI.PA"), ("RHM.DE", "HO.PA"), ("BRK-B", "SPY"), ("MCD", "SBUX"), ("BA", "AIR.PA")]


MAX_DUELS = 450
CRYPTOS_DUELS = 14   # les plus grosses cryptos : toutes comparées entre elles


def _duels_dispos(titres):
    """Les duels choisis à la main, puis (version 39) des duels automatiques entre titres comparables :
    même marché et même secteur pour les actions, les plus grosses cryptos entre elles."""
    par = {t["ticker"]: t for t in titres}
    paires = [(a, b) for a, b in DUELS if a in par and b in par]
    vus = {frozenset(p) for p in paires}
    groupes = {}
    for t in titres:
        if t.get("marche") in ("fr", "eu", "us", "monde") and t.get("secteur"):
            groupes.setdefault((t["marche"], t["secteur"]), []).append(t["ticker"])
    from .config import CRYPTOS
    cryptos = [tk for tk in list(CRYPTOS)[:CRYPTOS_DUELS] if tk in par]
    candidats = [(x, y) for i, x in enumerate(cryptos) for y in cryptos[i + 1:]]
    for g in sorted(groupes.values(), key=len):
        candidats += [(x, y) for i, x in enumerate(g) for y in g[i + 1:]]
    for x, y in candidats:
        if len(paires) >= MAX_DUELS:
            break
        if frozenset((x, y)) not in vus:
            vus.add(frozenset((x, y)))
            paires.append((x, y))
    return [(par[a], par[b]) for a, b in paires]


def _chemin_duel(a, b):
    return f"comparer/{slug(a['ticker'])}-ou-{slug(b['ticker'])}.html"


def _page_duel(base, a, b, date, csp):
    """« X ou Y ? » : les deux titres côte à côte, avec les chiffres du jour. On compare, on ne conseille pas."""
    na, nb = a["nom"], b["nom"]
    chemin = _chemin_duel(a, b)
    def avis(t):
        p = t.get("proba_hausse")
        if p is None:
            return "–"
        return f"{round(p * 100)} chances sur 100 de hausse" + (" (confiance faible)" if t.get("avis_net") is False else "")
    def face(t):
        pm = t.get("proba_marche")
        if pm is None:
            return "–"
        return f"{round(pm * 100)} sur 100" + (" (confiance faible)" if t.get("marche_net") is False else "") + f" (vs {_e(t.get('indice_nom') or 'son marché')})"
    agit = lambda t: f"±{round((t.get('risque_prevu') or {})['mouvement'] * 100)} %" if (t.get("risque_prevu") or {}).get("mouvement") else "–"
    chu = lambda t: f"{round((t.get('risque_prevu') or {})['chute'] * 100)} sur 100" if (t.get("risque_prevu") or {}).get("chute") is not None else "–"
    perf = lambda t, k: _pct((t.get("perf") or {}).get(k)) if (t.get("perf") or {}).get(k) is not None else "–"
    vol = lambda t: _taux((t.get("perf") or {}).get("volatilité annuelle"))
    lignes = [("Cours", _px(a.get("prix"), a.get("devise", "")), _px(b.get("prix"), b.get("devise", ""))),
              ("Sur un mois", perf(a, "1 mois"), perf(b, "1 mois")),
              ("Sur 6 mois", perf(a, "6 mois"), perf(b, "6 mois")),
              ("Volatilité annuelle", vol(a), vol(b)),
              ("Agitation prévue le mois prochain", agit(a), agit(b)),
              ("Risque de chute de plus de 10 % prévu", chu(a), chu(b)),
              ("Avis des IA sur le sens du prix", avis(a), avis(b)),
              ("Chances de faire mieux que son marché", face(a), face(b)),
              ("Niveau de risque", _e(a.get("risque") or "–"), _e(b.get("risque") or "–"))]
    fva, fvb = (a.get("fondamentaux") or {}).get("valeurs") or {}, (b.get("fondamentaux") or {}).get("valeurs") or {}
    nb2 = lambda v: f"{v:.1f}".replace(".", ",") if isinstance(v, (int, float)) else "–"
    if fva.get("trailingPE") or fvb.get("trailingPE"):
        lignes.append(("PER (12 derniers mois)", nb2(fva.get("trailingPE")), nb2(fvb.get("trailingPE"))))
    if fva.get("dividendYield") is not None or fvb.get("dividendYield") is not None:
        lignes.append(("Rendement du dividende", nb2(fva.get("dividendYield")) + (" %" if fva.get("dividendYield") is not None else ""),
                       nb2(fvb.get("dividendYield")) + (" %" if fvb.get("dividendYield") is not None else "")))
    tableau = ("<div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td></td>"
               f"<td><b><a href='../titres/{slug(a['ticker'])}.html'>{_e(na)}</a></b></td><td><b><a href='../titres/{slug(b['ticker'])}.html'>{_e(nb)}</a></b></td></tr>"
               + "".join(f"<tr><td>{l}</td><td class='m'>{x}</td><td class='m'>{y}</td></tr>" for l, x, y in lignes) + "</table></div>")
    phrases = []
    va, vb = (a.get("perf") or {}).get("volatilité annuelle"), (b.get("perf") or {}).get("volatilité annuelle")
    if va and vb:
        plus = na if va > vb else nb
        phrases.append(f"<b>{_e(plus)}</b> bouge le plus : sa volatilité annuelle est {max(va, vb) / min(va, vb):.1f} fois celle de l'autre.".replace(".", ",", 1)
                       if max(va, vb) / min(va, vb) >= 1.15 else "Les deux bougent à peu près autant.")
    sa, sb = (a.get("perf") or {}).get("6 mois"), (b.get("perf") or {}).get("6 mois")
    if sa is not None and sb is not None:
        phrases.append(f"Sur six mois, <b>{_e(na if sa > sb else nb)}</b> a fait mieux ({_pct(max(sa, sb))} contre {_pct(min(sa, sb))}). "
                       "Le passé ne dit rien de sûr sur la suite.")
    ma, mb = (a.get("risque_prevu") or {}).get("mouvement"), (b.get("risque_prevu") or {}).get("mouvement")
    if ma and mb:
        phrases.append(f"Pour le mois qui vient, les IA prévoient plus d'agitation pour <b>{_e(na if ma > mb else nb)}</b>. "
                       "C'est ce qu'elles prévoient le mieux.")
    faq = [(f"{na} ou {nb} : lequel acheter ?",
            "Le radar ne dit pas quoi acheter : il compare les chiffres du jour et ses prévisions, qui se trompent souvent. "
            "Le bon choix dépend de ton objectif, de ta durée et du risque que tu acceptes."),
           (f"Lequel va bouger le plus le mois prochain, {na} ou {nb} ?",
            (f"Les IA prévoient environ ±{round(max(ma, mb) * 100)} % pour {_e(na if ma > mb else nb)} contre ±{round(min(ma, mb) * 100)} % "
             f"pour {_e(nb if ma > mb else na)}. Prévoir l'agitation est ce que les IA font le mieux, mais ça reste une estimation."
             if ma and mb else "Les prévisions d'agitation ne sont pas disponibles aujourd'hui.")),
           (f"Lequel est le plus risqué entre {na} et {nb} ?",
            (f"Aujourd'hui, {_e(na if va > vb else nb)} est le plus volatil des deux ({_taux(max(va, vb))} par an contre {_taux(min(va, vb))})."
             if va and vb else "Les données de volatilité ne sont pas disponibles aujourd'hui."))]
    corps = (f"<p class='muted'><a href='../comparer.html'>Toutes les comparaisons</a></p>"
             f"<h1>{_e(na)} ou {_e(nb)} : la comparaison du {_e(date)}</h1>"
             "<p class='muted'>Les deux titres côte à côte : cours, risque et ce que prévoient les IA du radar. "
             "Mis à jour automatiquement. Une comparaison, pas un conseil.</p>"
             + tableau + ("<h2>En bref</h2><ul>" + "".join(f"<li>{p}</li>" for p in phrases) + "</ul>" if phrases else "")
             + "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{r}</p>" for q, r in faq)
             + f"<p><a class='btn' href='../titres/{slug(a['ticker'])}.html'>Fiche {_e(na)}</a> "
             f"<a class='btn' href='../titres/{slug(b['ticker'])}.html'>Fiche {_e(nb)}</a></p>"
             "<p class='muted'>Projet éducatif. Tu peux perdre tout l'argent investi.</p>")
    titre = f"{na} ou {nb} : comparaison et prévisions | {NOM}"
    desc = f"{na} ou {nb} ? Cours, volatilité, agitation prévue et avis des IA côte à côte, mis à jour chaque jour."
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": f"{na} ou {nb}", "inLanguage": "fr-FR"},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", r)}} for q, r in faq]},
        _jsonld_fil(base, [(NOM, ""), ("Comparer", "comparer.html"), (f"{na} ou {nb}", chemin)])]}
    # version 113 : 450 pages « X ou Y » fabriquées sur le même modèle (22 impressions et 1 clic en 12 jours) : en ligne pour les
    # visiteurs, mais plus proposées à Google, pour ne pas faire passer le site pour du contenu fabriqué en masse.
    return chemin, re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">',
                          _page(base, titre, desc, chemin, corps, jsonld, csp), 1)


def _exemple_du_jour(mot, payload):
    """Un exemple tiré des chiffres du jour, quand c'est possible (rend chaque page vivante et unique)."""
    titres = [t for t in payload.get("titres", []) if t.get("prix")]
    ctx = {c.get("nom", ""): c for c in payload.get("contexte") or []}
    if mot == "PER":
        avec = sorted([t for t in titres if (t.get("per") or 0) > 0], key=lambda t: t["per"])
        if len(avec) >= 6:
            f = lambda t: f"<a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> ({t['per']:.1f})".replace(".", ",").replace(",html", ".html").replace(",,/", "../")
            return ("Parmi les actions suivies, les PER les plus bas aujourd'hui : " + ", ".join(f(t) for t in avec[:3])
                    + ". Les plus élevés : " + ", ".join(f(t) for t in avec[-3:][::-1]) + ".")
    if mot == "VIX":
        c = next((v for n, v in ctx.items() if "VIX" in n), None)
        if c and c.get("valeur") is not None:
            return f"Le VIX vaut aujourd'hui <b>{c['valeur']:.1f}</b>.".replace(".", ",", 1)
    if mot == "Fear & Greed crypto":
        c = next((v for n, v in ctx.items() if "Greed" in n or "crypto" in n.lower()), None)
        if c and c.get("valeur") is not None:
            return f"L'indice vaut aujourd'hui <b>{c['valeur']:.0f}</b> sur 100."
    if mot == "Stop-loss":
        t = next((t for t in titres if t["ticker"] == "MC.PA" and t.get("stop_loss")), None)
        if t:
            return (f"Exemple du jour : pour <a href='../titres/mc-pa.html'>LVMH</a> à {_px(t['prix'], t['devise'])}, le radar calcule un stop-loss "
                    f"indicatif vers {_px(t['stop_loss'], t['devise'])}, soit {_pct(t['stop_loss'] / t['prix'] - 1)}.")
    if mot == "Moyenne mobile (SMA)":
        av = [t for t in titres if t.get("au_dessus_200") is not None]
        if len(av) >= 20:
            return (f"Aujourd'hui, <b>{round(sum(t['au_dessus_200'] for t in av) / len(av) * 100)} %</b> des {len(av)} titres suivis "
                    "sont au-dessus de leur moyenne 200 jours.")
    return ""


def _page_lexique(base, titre, description, chemin, corps, jsonld, csp):
    """Version 80 : pages du Lexique dans la coque de l'Académie."""
    import sys
    from . import academie
    mots = "lexique bourse, glossaire bourse débutant, définition bourse, vocabulaire de la bourse, mots de la bourse expliqués, lexique crypto, définition ETF, définition PEA"
    return academie.page(sys.modules[__name__], base, titre, description, chemin, corps + academie.CSS_LEXIQUE, jsonld, csp=csp, mots=mots)


def _corps_lexique():
    """Tous les mots : ceux du glossaire (page dédiée) et ceux de l'Académie (lien vers le chapitre où ils sont expliqués)."""
    import re as _re
    from .formation import LEXIQUE, CHAPITRES
    termes = [(m, d, f"glossaire/{slug(m)}.html", "analyse", "Page complète") for m, d in GLOSSAIRE]
    deja = [m.lower() for m, _ in GLOSSAIRE]
    for m, d in LEXIQUE.items():
        if any(m.lower() == x or x.startswith(m.lower() + " ") for x in deja):
            continue
        motif = _re.compile(r"(?<![\w-])" + _re.escape(m) + r"(?![\w-])", 0 if m.isupper() else _re.I)
        ch = next((c for c in CHAPITRES if not c.get("cas") and any(motif.search(_re.sub("<[^>]+>", " ", h)) for _t, h in c["sections"])), None)
        termes.append((m[:1].upper() + m[1:], d, f"formation/{ch['id']}.html" if ch else "formation.html", "bases",
                       f"Expliqué dans : {ch['titre']}" if ch else "Voir l'Académie"))
    import unicodedata
    cle = lambda t: unicodedata.normalize("NFD", t[0]).encode("ascii", "ignore").decode().lower()
    termes.sort(key=cle)
    lettres = sorted({cle(t)[0].upper() for t in termes})
    blocs = ""
    for L in lettres:
        lignes = "".join(f"<li class='lx-t' data-cat='{c}' data-txt=\"{_e((m + ' ' + d).lower())}\"><a href='{h}'><b>{_e(m)}</b><span>{_e(d)}</span>"
                         f"<small>{_e(lien)}</small></a></li>" for m, d, h, c, lien in termes if cle((m,))[0].upper() == L)
        blocs += f"<section class='lx-lettre' id='lettre-{L}' aria-labelledby='h-{L}'><h2 id='h-{L}'>{L}</h2><ul>{lignes}</ul></section>"
    n_b = sum(1 for t in termes if t[3] == "bases")
    corps = (f"<header class='c-tete'><h1>Lexique de la Bourse</h1><p>{len(termes)} mots expliqués simplement : les bases vues dans les chapitres, "
             "et les termes d'analyse et d'IA utilisés sur le site. Chaque mot renvoie vers sa page complète ou le chapitre qui l'explique.</p></header>"
             "<div class='lx-outils'><label class='sr' for='lx-q'>Chercher un mot</label><input id='lx-q' type='search' placeholder='Chercher un mot : ETF, dividende, RSI…' autocomplete='off'>"
             f"<div class='lx-filtres' role='group' aria-label='Filtrer'><button type='button' data-f='tous' aria-pressed='true'>Tous ({len(termes)})</button>"
             f"<button type='button' data-f='bases' aria-pressed='false'>Les bases ({n_b})</button>"
             f"<button type='button' data-f='analyse' aria-pressed='false'>Analyse et IA ({len(termes) - n_b})</button></div>"
             "<nav class='lx-az' aria-label='Lettres'>" + "".join(f"<a href='#lettre-{L}'>{L}</a>" for L in lettres) + "</nav></div>"
             f"<p class='muted lx-vide' id='lx-vide' hidden>Aucun mot trouvé. Essaie un autre mot, ou pose la question dans <a href='questions-bourse.html'>Vos questions</a>.</p>{blocs}"
             "<script>(function(){const q=document.getElementById('lx-q'),bs=[...document.querySelectorAll('.lx-filtres button')],ts=[...document.querySelectorAll('.lx-t')];let f='tous';"
             "const norm=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();"
             "function maj(){const v=norm(q.value.trim());let n=0;ts.forEach(t=>{const ok=(f==='tous'||t.dataset.cat===f)&&(!v||norm(t.dataset.txt).includes(v));t.hidden=!ok;if(ok)n++;});"
             "document.querySelectorAll('.lx-lettre').forEach(s=>s.hidden=!s.querySelector('.lx-t:not([hidden])'));document.getElementById('lx-vide').hidden=n>0;}"
             "q.addEventListener('input',maj);bs.forEach(b=>b.addEventListener('click',()=>{f=b.dataset.f;bs.forEach(x=>x.setAttribute('aria-pressed',x===b?'true':'false'));maj();}));})();</script>")
    return corps, termes


def _pages_glossaire(base, payload, dossier, csp, date):
    from .glossaire_plus import PLUS
    os.makedirs(os.path.join(dossier, "glossaire"), exist_ok=True)
    faits = []
    for i, (mot, definition) in enumerate(GLOSSAIRE):
        usage, piege = PLUS.get(mot, ("", ""))
        exemple = _exemple_du_jour(mot, payload)
        voisins = [GLOSSAIRE[(i + d) % len(GLOSSAIRE)][0] for d in (-2, -1, 1, 2, 3)]
        corps = (f"<p class='muted'><a href='../glossaire.html'>Glossaire</a></p><h1>{_e(mot)} : définition simple</h1>"
                 f"<p><b>{_e(definition)}</b></p>"
                 + (f"<h2>À quoi ça sert ?</h2><p>{_e(usage)}</p>" if usage else "")
                 + (f"<h2>Le piège à éviter</h2><p>{_e(piege)}</p>" if piege else "")
                 + (f"<h2>Exemple avec les chiffres du jour</h2><p>{exemple}</p><p class='muted'>Chiffres du {_e(date)}, mis à jour automatiquement.</p>" if exemple else "")
                 + "<h2>Pour aller plus loin</h2><ul class='liste'><li><a href='../lecons/indicateurs.html'>Les indicateurs techniques, expliqués</a></li>"
                 "<li><a href='../lecons/risque.html'>Gérer son risque</a></li><li><a href='../resultats.html'>Ce que valent vraiment les prévisions du radar</a></li></ul>"
                 "<h2>Autres mots</h2><ul class='liste'>" + "".join(f"<li><a href='{slug(v)}.html'>{_e(v)}</a></li>" for v in voisins) + "</ul>")
        q = f"Qu'est-ce que {mot.split(' (')[0]} en Bourse ?"
        jsonld = {"@context": "https://schema.org", "@graph": [
            {"@type": "DefinedTerm", "name": mot, "description": definition, "inDefinedTermSet": f"{base}glossaire.html" if base else "glossaire.html"},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": definition + (" " + usage if usage else "")}}]}]}
        chemin = f"glossaire/{slug(mot)}.html"
        court = mot.split(" (")[0]
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(_page_lexique(base, f"{court} : définition simple et exemple | {NOM}", (definition[:150] + "…") if len(definition) > 155 else definition,
                                  chemin, "<div class='lx-mot'>" + corps.replace("<a href='../glossaire.html'>Glossaire</a>", "<a href='../glossaire.html'>Lexique</a>") + "</div>", jsonld, csp))
        faits.append(chemin)
    return faits


def _page_calendrier(base, payload, dossier, csp, date):
    """« Calendrier des résultats » : les prochaines publications des entreprises suivies, jour par jour."""
    auj = datetime.now().date()
    evts = []
    for t in payload.get("titres", []):
        rl = t.get("resultats_le") or (t.get("fondamentaux") or {}).get("resultats_le")
        try:
            d = datetime.strptime(rl, "%Y-%m-%d").date() if rl else None
        except ValueError:
            d = None
        if d and 0 <= (d - auj).days <= 90:
            evts.append((d, t))
    evts.sort(key=lambda x: (x[0], x[1]["nom"]))
    corps = ("<h1>Calendrier des résultats des entreprises</h1>"
             f"<p class='muted'>Mis à jour automatiquement · {_e(date)}</p>"
             "<p>Les jours de publication des résultats sont souvent ceux où une action bouge le plus, dans un sens comme dans l'autre. "
             "Voici les prochaines dates annoncées pour les entreprises suivies par le radar (dates fournies par les entreprises via Yahoo Finance, "
             "parfois approximatives : à vérifier sur le site de l'entreprise).</p>")
    if not evts:
        corps += "<p class='muted'>Aucune date de résultats connue pour les trois prochains mois.</p>"
    jour = None
    for d, t in evts:
        if d != jour:
            if jour is not None:
                corps += "</ul>"
            corps += f"<h2>{_e(date_longue(d.strftime('%Y-%m-%d')))}</h2><ul class='liste'>"
            jour = d
        rp = t.get("risque_prevu") or {}
        mv = f" · agitation prévue ±{round(rp['mouvement'] * 100)} %" if rp.get("mouvement") else ""
        corps += f"<li><a href='titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> <span class='muted'>({_e(aff_tk(t['ticker']))}){mv}</span></li>"
    if jour is not None:
        corps += "</ul>"
    corps += "<p class='muted'>Ce calendrier n'est pas un conseil. Voir aussi le <a href='guides/resultats-trimestriels.html'>guide sur les résultats trimestriels</a>.</p>"
    with open(os.path.join(dossier, "calendrier-resultats.html"), "w", encoding="utf-8") as f:
        jl = _jsonld_liste(base, "Calendrier des résultats des entreprises", "calendrier-resultats.html",
                           [(f"{t['nom']} : résultats le {d.strftime('%d/%m/%Y')}", f"titres/{slug(t['ticker'])}.html") for d, t in evts[:100]])
        f.write(_page(base, f"Calendrier des résultats des entreprises ({datetime.now().year}) | {NOM}",
                      "Les prochaines dates de publication des résultats de LVMH, TotalEnergies, Apple, Nvidia et des autres entreprises suivies, jour par jour.",
                      "calendrier-resultats.html", corps, jl, csp=csp))
    return True


def _page_suivi_chute(base, payload, dossier, csp):
    """Suivi public du risque de forte chute : les 10 titres les plus à risque contre les 10 les moins à risque."""
    S = payload.get("suivi_chute") or {}
    mois = S.get("mois") or []
    R = S.get("resume")
    corps = ("<h1>Le risque de chute, vérifié en public</h1>"
             "<p>Prévoir si un prix va monter ou baisser est presque impossible. Prévoir quels titres risquent le plus une "
             "<b>forte chute</b> (plus de 10 % en 20 séances), les IA du radar le font bien sur les années testées. Pour le prouver "
             "en conditions réelles, au début de chaque mois le radar enregistre publiquement les <b>10 titres les plus à risque</b> "
             "et les <b>10 les moins à risque</b>, avec le prix du jour. Rien n'est modifié ensuite : on compte simplement combien ont "
             "vraiment chuté dans chaque groupe, mois ratés compris.</p>")
    if R:
        th = R["chutes_haut"] / max(R["nb_haut"], 1)
        tb = R["chutes_bas"] / max(R["nb_bas"], 1)
        corps += ("<div class='carte grille'>"
                  f"<div class='k'><b>{R['chutes_haut']} / {R['nb_haut']}</b><span>titres « à risque » qui ont chuté de plus de 10 % ({round(th * 100)} %)</span></div>"
                  f"<div class='k'><b>{R['chutes_bas']} / {R['nb_bas']}</b><span>titres « peu risqués » qui ont chuté de plus de 10 % ({round(tb * 100)} %)</span></div>"
                  f"<div class='k'><b>{R['mois_reussis']} / {R['nb_mois']}</b><span>mois où le groupe à risque a eu plus de chutes</span></div></div>"
                  "<p class='muted'>Sur quelques mois, le hasard pèse beaucoup : il faut plusieurs mois pour juger.</p>")
    elif not mois:
        corps += "<p class='muted'>La première liste sera enregistrée au prochain calcul complet du soir.</p>"
    for m in mois:
        nm = _mois(m["mois"])
        de = "d'" if nm[:1].lower() in "aeiouyéè" else "de "
        def table(lignes):
            return ("<div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>Titre</b></td><td><b>Risque prévu</b></td><td><b>Évolution</b></td><td></td></tr>"
                    + "".join(f"<tr><td><a href='titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a></td><td class='m'>{round(t['risque'] * 100)} %</td>"
                              f"<td class='m'>{_pct(t['perf'])}</td><td>{'<span class=down>Chute de plus de 10 %</span>' if t['chute'] else ''}</td></tr>" for t in lignes)
                    + "</table></div>")
        corps += (f"<h2>Liste {de}{_e(nm)}{'' if m['termine'] else ' (en cours)'}</h2>"
                  f"<p>Enregistrée le {_e(date_longue(m['date']))}. Chutes de plus de 10 % {'' if m['termine'] else 'à ce jour '}: "
                  f"<b>{m['chutes_haut']}</b> parmi les plus à risque, <b>{m['chutes_bas']}</b> parmi les moins à risque.</p>"
                  "<h3>Les 10 plus à risque</h3>" + table(m["risque_haut"]) + "<h3>Les 10 moins à risque</h3>" + table(m["risque_bas"]))
    corps += ("<p class='muted'>Une prévision de risque n'est pas un conseil de vente : un titre « à risque » peut aussi monter fortement. "
              "Voir aussi les <a href='classements.html'>classements du jour</a> et les <a href='resultats.html'>résultats réels</a>.</p>")
    with open(os.path.join(dossier, "suivi-chute.html"), "w", encoding="utf-8") as f:
        jl = {"@context": "https://schema.org", "@graph": [
            {"@type": "Dataset", "name": "Suivi public du risque de forte chute prévu par l'IA de Radar Bourse",
             "description": "Chaque mois, les 10 titres que l'IA juge les plus exposés à une chute de plus de 10 % et les 10 les moins exposés, "
                            "enregistrés avec le prix du jour, puis le nombre de chutes réellement observées.",
             "inLanguage": "fr-FR", "creator": {"@type": "Organization", "name": NOM}, "isAccessibleForFree": True,
             "temporalCoverage": (mois[-1]["date"] + "/..") if mois else None, "url": (base + "suivi-chute.html") if base else None},
            _jsonld_fil(base, [(NOM, ""), ("Suivi du risque de chute", "suivi-chute.html")])]}
        f.write(_page(base, f"Risque de chute en bourse : la prévision de l'IA vérifiée | {NOM}",
                      "Chaque mois, les 10 actions et cryptos les plus et les moins exposées à une forte chute selon l'IA, suivies en public : combien ont vraiment chuté.",
                      "suivi-chute.html", corps, jl, csp=csp))
    return True


def _page_portefeuille(base, payload, dossier, csp):
    P = payload.get("portefeuille_public") or {}
    mois = P.get("mois") or []
    if not mois:   # jamais de lien cassé : la page existe même avant la première sélection
        corps = ("<h1>La sélection IA du mois</h1><p>Chaque mois, le radar choisit publiquement 10 actions auxquelles ses IA donnent "
                 "le plus de chances de faire mieux que leur indice, puis publie le résultat, réussite ou échec.</p>"
                 "<p class='muted'>La première sélection sera enregistrée au prochain calcul complet du soir.</p>")
        with open(os.path.join(dossier, "portefeuille.html"), "w", encoding="utf-8") as f:
            f.write(_page(base, f"Sélection IA du mois : 10 actions suivies en public | {NOM}",
                          "Chaque mois, 10 actions choisies par les IA du radar, suivies publiquement face à leur indice, ratés compris.",
                          "portefeuille.html", corps, csp=csp))
        return True
    noms_ind = config.NOM_BENCHMARK
    R = P.get("resume")
    corps = ("<h1>Le portefeuille public « mieux que le marché »</h1>"
             "<p>Chaque mois, le radar choisit les 10 actions auxquelles ses IA donnent le plus de chances de faire "
             "<b>mieux que leur indice</b> (CAC 40, Euro Stoxx 50 ou S&amp;P 500). C'est, après l'agitation, ce que les IA prévoient "
             "le mieux sur les années testées. Depuis la version 40, les titres au plus fort risque de chute prévu sont écartés. Le choix est enregistré le jour même avec les prix du jour et n'est plus jamais modifié : "
             "ce suivi montre ce que l'IA vaut vraiment, mois après mois, réussites et ratés compris.</p>")
    if R:
        corps += ("<div class='carte grille'>"
                  f"<div class='k'><b>{_pct(R['ecart_moyen'])}</b><span>d'écart moyen avec les indices par mois ({R['nb_mois']} mois terminés)</span></div>"
                  f"<div class='k'><b>{R['mois_gagnants']} / {R['nb_mois']}</b><span>mois où la sélection a fait mieux que ses indices</span></div>"
                  f"<div class='k'><b>{R['titres_mieux']} / {R['titres']}</b><span>titres qui ont fait mieux que leur indice</span></div></div>")
    else:
        corps += "<p class='muted'>Le premier mois de suivi n'est pas encore terminé : le bilan complet arrivera à la fin du mois.</p>"
    for m in mois:
        lignes = "".join(
            f"<tr><td><a href='titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a></td><td class='m'>{_pct(t['perf'])}</td>"
            f"<td class='m'>{_pct(t['perf_indice'])} <span class='muted'>({_e(noms_ind.get(t['indice'], t['indice']))})</span></td>"
            f"<td>{'<span class=up>Mieux</span>' if t['mieux'] else '<span class=down>Moins bien</span>'}</td></tr>" for t in m["titres"])
        nm = _mois(m["mois"])
        de = "d'" if nm[:1].lower() in "aeiouyéè" else "de "
        debut = m["date"] == datetime.now().strftime("%Y-%m-%d")
        corps += (f"<h2>Sélection {de}{_e(nm)}{'' if m['termine'] else ' (en cours)'}</h2>"
                  + (f"<p>Choisie aujourd'hui, le {_e(date_longue(m['date']))}, avec les prix du jour : le suivi commence demain.</p>" if debut else
                     f"<p>Choisie le {_e(date_longue(m['date']))}. Résultat {'final' if m['termine'] else 'à ce jour'} : "
                     f"<b>{_pct(m['perf'])}</b> en moyenne, contre {_pct(m['perf_indices'])} pour leurs indices, soit un écart de "
                     f"<b>{_pct(m['ecart'])}</b>. {m['nb_mieux']} titre{'s' if m['nb_mieux'] > 1 else ''} sur {m['nb']} "
                     f"{'font' if m['nb_mieux'] > 1 else 'fait'} mieux que {'leur' if m['nb_mieux'] > 1 else 'son'} indice.</p>")
                  + "<div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>Titre</b></td><td><b>Depuis le choix</b></td>"
                  "<td><b>Son indice</b></td><td><b>Résultat</b></td></tr>" + lignes + "</table></div>")
    corps += ("<p class='muted'>Suivi éducatif, sans frais ni impôts, à poids égal. Ce n'est pas un conseil : un mois peut être "
              "très mauvais, et les résultats passés ne garantissent rien.</p>")
    with open(os.path.join(dossier, "portefeuille.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Portefeuille IA « mieux que le marché » : le suivi public | {NOM}",
                      "Chaque mois, 10 actions choisies par IA pour battre leur indice, suivies publiquement contre le CAC 40 et le S&P 500, ratés compris.",
                      "portefeuille.html", corps, csp=csp))
    return True


def _var_jour(t):
    v = (t.get("perf") or {}).get("1 jour")
    return v if isinstance(v, (int, float)) and abs(v) < .6 else None   # au-delà : presque toujours une erreur de données


def _mouvement(cle, titre, intro, marches, signe):
    return (cle, titre, intro,
            lambda t: t.get("marche") in marches and _var_jour(t) is not None and signe * _var_jour(t) > 0,
            lambda t: -signe * _var_jour(t),
            lambda t: f"{_var_jour(t) * 100:+.2f} %".replace(".", ","))


_TOUS_M = ("fr", "eu", "us", "monde")

CLASSEMENTS = [
    _mouvement("plus-fortes-hausses", "Plus fortes hausses de la Bourse aujourd'hui",
               "Les actions suivies qui ont le plus monté à la dernière séance connue, en France, en Europe, aux États-Unis et ailleurs.", _TOUS_M, 1),
    _mouvement("plus-fortes-baisses", "Plus fortes baisses de la Bourse aujourd'hui",
               "Les actions suivies qui ont le plus baissé à la dernière séance connue, en France, en Europe, aux États-Unis et ailleurs.", _TOUS_M, -1),
    _mouvement("actions-francaises-plus-fortes-hausses", "Plus fortes hausses à la Bourse de Paris aujourd'hui",
               "Les actions françaises suivies qui ont le plus monté à la dernière séance connue.", ("fr",), 1),
    _mouvement("actions-francaises-plus-fortes-baisses", "Plus fortes baisses à la Bourse de Paris aujourd'hui",
               "Les actions françaises suivies qui ont le plus baissé à la dernière séance connue.", ("fr",), -1),
    ("actions-dividende", "Actions à fort dividende : le classement du jour",
     "Les actions suivies qui versent le plus de dividende par rapport à leur prix, avec leur agitation prévue.",
     lambda t: t.get("marche") in ("fr", "eu", "us", "monde") and (t.get("div") or 0) > 0, lambda t: -(t.get("div") or 0),
     lambda t: f"{t['div']:.2f} % de dividende".replace(".", ",")),
    ("actions-calmes", "Actions les moins agitées prévues ce mois-ci",
     "Les actions dont les IA prévoient qu'elles bougeront le moins le mois prochain : moins de surprises, dans un sens comme dans l'autre.",
     lambda t: t.get("marche") in ("fr", "eu", "us", "monde") and (t.get("risque_prevu") or {}).get("mouvement"),
     lambda t: t["risque_prevu"]["mouvement"], lambda t: f"±{round(t['risque_prevu']['mouvement'] * 100)} % prévus en un mois"),
    ("cryptos-agitees", "Cryptos les plus volatiles prévues ce mois-ci",
     "Les cryptomonnaies dont les IA prévoient les plus grands mouvements le mois prochain, à la hausse comme à la baisse.",
     lambda t: str(t.get("ticker", "")).endswith("-USD") and (t.get("risque_prevu") or {}).get("mouvement"),
     lambda t: -t["risque_prevu"]["mouvement"], lambda t: f"±{round(t['risque_prevu']['mouvement'] * 100)} % prévus en un mois"),
    ("mieux-que-leur-marche", "Actions qui pourraient faire mieux que leur indice",
     "Les actions auxquelles les IA donnent le plus de chances de faire mieux que le CAC 40, le S&P 500 ou l'Euro Stoxx 50 le mois prochain.",
     lambda t: t.get("marche") in ("fr", "eu", "us", "monde") and t.get("proba_marche") is not None and t.get("marche_net") is not False,
     lambda t: -t["proba_marche"], lambda t: f"{round(t['proba_marche'] * 100)} chances sur 100 de faire mieux que {t.get('indice_nom') or 'son marché'}"),
    ("risque-de-chute", "Actions et cryptos les plus exposées à une forte chute ce mois-ci",
     "Les titres auxquels les IA donnent le plus de risque de perdre plus de 10 % le mois prochain (prévision testée sur des années jamais vues).",
     lambda t: (t.get("risque_prevu") or {}).get("chute") is not None, lambda t: -t["risque_prevu"]["chute"],
     lambda t: f"{round(t['risque_prevu']['chute'] * 100)} chances sur 100 de perdre plus de 10 %"),
    ("per-bas", "Actions au PER le plus bas parmi les grandes valeurs",
     "Les grandes actions suivies dont le prix est le plus bas par rapport à leurs bénéfices (PER). Un PER bas n'est pas forcément une bonne affaire.",
     lambda t: t.get("marche") in ("fr", "eu", "us", "monde") and (t.get("per") or 0) > 0, lambda t: t["per"],
     lambda t: f"PER {t['per']:.1f}".replace(".", ",")),
]


def _complement_classement(cle):
    """Version 182 : un texte utile et des questions fréquentes sous les classements les plus cherchés."""
    if cle.endswith("dividende"):
        return [("Que veut dire « rendement » ?", "C'est le dividende versé sur un an divisé par le cours. Une action à 50 € qui verse 2 € rapporte 4 % par an, avant impôts."),
                ("Un rendement élevé est-il une bonne affaire ?", "Pas forcément. Le rendement monte aussi quand le cours s'effondre, et une entreprise en difficulté peut réduire ou supprimer son dividende."),
                ("Le prochain dividende est-il garanti ?", "Non. Les chiffres affichés viennent des derniers dividendes connus. Chaque entreprise annonce puis fait voter le montant suivant, en général au printemps."),
                ("Quand faut-il détenir l'action ?", "Il faut l'avoir avant la date de détachement. Ce jour-là, le cours baisse en général d'environ le montant du dividende.")]
    if "plus-fortes" in cle:
        return [("À quelle heure ces chiffres sont-ils mis à jour ?", "Le site se met à jour automatiquement plusieurs fois par jour. Les cours sont différés : ce n'est pas du direct."),
                ("Une forte hausse va-t-elle continuer ?", "On ne peut pas le déduire de la hausse seule. Ouvre la fiche du titre pour voir l'avis de l'IA sur le mois qui vient, avec ses chances et sa confiance."),
                ("Pourquoi une action bouge-t-elle autant en un jour ?", "Souvent à cause de résultats, d'une annonce, d'une rumeur ou d'un mouvement de tout son secteur.")]
    return []


def _md(txt):
    """Texte des guides : échappé, puis **gras** autorisé."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _e(txt))


def _jsonld_liste(base, nom, chemin, elements, parent=None):
    """Données structurées d'une page « liste » (classement, secteur, guides) : ItemList + fil d'Ariane."""
    etapes = [(NOM, "")] + ([parent] if parent else []) + [(nom, chemin)]
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "ItemList", "name": nom, "numberOfItems": len(elements), "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "url": (base + c) if base else c} for i, (n, c) in enumerate(elements)]},
        _jsonld_fil(base, etapes)]}


def _pages_guides(base, payload, dossier, csp, date):
    """Version 38 : 100 guides qui répondent honnêtement aux recherches les plus tapées sur la Bourse et la crypto
    (« débuter en bourse », « argent facile », « prévision bitcoin »…), avec les chiffres du jour quand c'est utile."""
    from .guides import GUIDES, CATEGORIES
    os.makedirs(os.path.join(dossier, "guides"), exist_ok=True)
    par_tk = {t.get("ticker"): t for t in payload.get("titres", []) if t.get("prix")}
    faits = []
    for g in GUIDES:
        voisins = [v for v in GUIDES if v["c"] == g["c"] and v["i"] != g["i"]]
        idx = [v["i"] for v in GUIDES if v["c"] == g["c"]].index(g["i"])
        voisins = (voisins[idx:] + voisins[:idx])[:5]
        corps = (f"<p class='muted'><a href='../guides.html'>Guides</a> · {_e(CATEGORIES[g['c']])}</p>"
                 f"<h1>{_e(g['h'])}</h1><div class='carte'><p><b>En bref :</b> {_md(g['r'])}</p></div>")
        for h2, txt in g.get("p", []):
            corps += f"<h2>{_e(h2)}</h2>" + "".join(f"<p>{_md(x)}</p>" for x in txt.split("\n\n"))
        lignes = []
        for tk in g.get("k", []):
            t = par_tk.get(tk)
            if not t:
                continue
            rp = t.get("risque_prevu") or {}
            mv, ch = rp.get("mouvement"), rp.get("chute")
            lignes.append(f"<tr><td><a href='../titres/{slug(tk)}.html'>{_e(t.get('nom') or tk)}</a></td><td class='m'>{_px(t['prix'], t.get('devise', ''))}</td>"
                          f"<td class='m'>{'±' + str(round(mv * 100)) + ' %' if mv else '—'}</td>"
                          f"<td class='m'>{str(round(ch * 100)) + ' %' if ch is not None else '—'}</td></tr>")
        if lignes:
            corps += ("<h2>Les chiffres du jour</h2><div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>Titre</b></td><td><b>Cours</b></td>"
                      "<td><b>Agitation prévue sur un mois</b></td><td><b>Risque de chute de plus de 10 %</b></td></tr>" + "".join(lignes) + "</table></div>"
                      f"<p class='muted'>Cours au {_e(date)}, mis à jour automatiquement. L'agitation et le risque de chute sont ce que les IA du radar prévoient le mieux "
                      "(voir les <a href='../resultats.html'>résultats réels</a>) ; ce ne sont pas des conseils d'achat.</p>")
        if g.get("q"):
            corps += "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{_md(a)}</p>" for q, a in g["q"])
        try:   # version 139 : « Teste-toi » + « Passe à la pratique » sous les guides des débutants
            from .guides_quiz import bloc as _quiz
            corps += _quiz(g["i"], _e)
        except Exception as e:
            print(f"Quiz du guide {g['i']} : {e}")
        liens = [(n, c) for n, c in g.get("l", []) if not c.startswith("classements/") or os.path.exists(os.path.join(dossier, c))]
        from .hebdo import THEMES as _TH
        liens = [(h + " : les cours du jour", f"themes/{c}.html") for c, h, _c, _i, _t, gd in _TH if gd == g["i"]] + liens
        liens += [("Ce que valent vraiment les prévisions du radar", "resultats.html"),
                  ("Les avis de l'IA vérifiés en public", "avis-surs-verifies.html")]
        corps += ("<h2>Pour aller plus loin</h2><ul class='liste'>" + "".join(f"<li><a href='../{_e(c)}'>{_e(n)}</a></li>" for n, c in liens)
                  + "".join(f"<li><a href='{v['i']}.html'>{_e(v['h'])}</a></li>" for v in voisins) + "</ul>")
        chemin = f"guides/{g['i']}.html"
        url = (base + chemin) if base else chemin
        faq = [(g["h"], g["r"])] + list(g.get("q", []))
        jsonld = {"@context": "https://schema.org", "@graph": [
            {"@type": "Article", "headline": g["h"][:110], "description": g["d"], "inLanguage": "fr-FR", "url": url,
             "dateModified": datetime.now().strftime("%Y-%m-%d"), "author": {"@type": "Organization", "name": NOM},
             "publisher": {"@type": "Organization", "name": NOM}},
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a.replace("**", "")}} for q, a in faq]},
            _jsonld_fil(base, [(NOM, ""), ("Guides", "guides.html"), (g["t"], chemin)])]}
        titre = g["t"] + (f" | {NOM}" if len(g["t"]) <= 50 else "")
        from .guides_en import IDS_EN
        alt = {"fr": chemin, "en": f"en/guides/{g['i']}.html", "x-default": chemin} if g["i"] in IDS_EN else None
        if alt:
            avant, _, apres = corps.rpartition("</ul>")
            corps = avant + f"<li><a href='../en/guides/{g['i']}.html' hreflang='en' lang='en'>English version</a></li></ul>" + apres
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(_page(base, titre, g["d"], chemin, corps, jsonld, csp, alternates=alt))
        faits.append(chemin)
    corps = ("<h1>Guides de la Bourse et de la crypto</h1><p>Les questions que tout le monde se pose, avec des réponses honnêtes : "
             "pas de promesse d'argent facile, des chiffres vérifiables et les vrais risques.</p>")
    for c, lib in CATEGORIES.items():
        items = [g for g in GUIDES if g["c"] == c]
        if items:
            corps += f"<h2>{_e(lib)}</h2><ul class='liste'>" + "".join(f"<li><a href='guides/{g['i']}.html'>{_e(g['h'])}</a></li>" for g in items) + "</ul>"
    with open(os.path.join(dossier, "guides.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Guides bourse et crypto pour débutants | {NOM}",
                      "Débuter en bourse, investir petit budget, crypto, ETF, arnaques, argent facile : 100 guides simples et honnêtes.",
                      "guides.html", corps, _jsonld_liste(base, "Guides bourse et crypto", "guides.html", [(g["h"], f"guides/{g['i']}.html") for g in GUIDES]), csp=csp))
    faits.append("guides.html")
    return faits


# Version 39 : les mêmes classements, marché par marché (« actions françaises à fort dividende »…)
_LIB_M = {"fr": ("francaises", "françaises", "CAC 40"), "eu": ("europeennes", "européennes", "Euro Stoxx 50"),
          "us": ("americaines", "américaines", "S&P 500"), "monde": ("internationales", "internationales", "marché mondial")}   # version 169 : « le actions mondiales » corrigé


def _variantes():
    out = []
    for m, (sm, lm, ind) in _LIB_M.items():
        f = lambda t, m=m: t.get("marche") == m
        out += [
            (f"actions-{sm}-dividende", f"Actions {lm} à fort dividende : le classement du jour",
             f"Les actions {lm} suivies qui versent le plus de dividende par rapport à leur prix.",
             lambda t, f=f: f(t) and (t.get("div") or 0) > 0, lambda t: -(t.get("div") or 0),
             lambda t: f"{t['div']:.2f} % de dividende".replace(".", ",")),
            (f"actions-{sm}-calmes", f"Actions {lm} les moins agitées prévues ce mois-ci",
             f"Les actions {lm} dont les IA prévoient qu'elles bougeront le moins le mois prochain.",
             lambda t, f=f: f(t) and (t.get("risque_prevu") or {}).get("mouvement"), lambda t: t["risque_prevu"]["mouvement"],
             lambda t: f"±{round(t['risque_prevu']['mouvement'] * 100)} % prévus en un mois"),
            (f"actions-{sm}-agitees", f"Actions {lm} les plus agitées prévues ce mois-ci",
             f"Les actions {lm} dont les IA prévoient les plus grands mouvements le mois prochain, à la hausse comme à la baisse.",
             lambda t, f=f: f(t) and (t.get("risque_prevu") or {}).get("mouvement"), lambda t: -t["risque_prevu"]["mouvement"],
             lambda t: f"±{round(t['risque_prevu']['mouvement'] * 100)} % prévus en un mois"),
            (f"actions-{sm}-risque-de-chute", f"Actions {lm} les plus exposées à une forte chute ce mois-ci",
             f"Les actions {lm} auxquelles les IA donnent le plus de risque de perdre plus de 10 % le mois prochain.",
             lambda t, f=f: f(t) and (t.get("risque_prevu") or {}).get("chute") is not None, lambda t: -t["risque_prevu"]["chute"],
             lambda t: f"{round(t['risque_prevu']['chute'] * 100)} chances sur 100 de perdre plus de 10 %"),
            (f"actions-{sm}-mieux-que-le-marche", f"Actions {lm} qui pourraient faire mieux que le {ind}",
             f"Les actions {lm} auxquelles les IA donnent le plus de chances de faire mieux que le {ind} le mois prochain.",
             lambda t, f=f: f(t) and t.get("proba_marche") is not None and t.get("marche_net") is not False, lambda t: -t["proba_marche"],
             lambda t: f"{round(t['proba_marche'] * 100)} chances sur 100 de faire mieux que {t.get('indice_nom') or 'son marché'}"),
            (f"actions-{sm}-per-bas", f"Actions {lm} au PER le plus bas",
             f"Les actions {lm} suivies dont le prix est le plus bas par rapport à leurs bénéfices. Un PER bas n'est pas forcément une bonne affaire.",
             lambda t, f=f: f(t) and (t.get("per") or 0) > 0, lambda t: t["per"], lambda t: f"PER {t['per']:.1f}".replace(".", ",")),
        ]
    est_c = lambda t: str(t.get("ticker", "")).endswith("-USD")
    out += [
        ("cryptos-calmes", "Cryptos les moins agitées prévues ce mois-ci",
         "Les cryptomonnaies dont les IA prévoient les plus petits mouvements le mois prochain (elles restent bien plus agitées que les actions).",
         lambda t: est_c(t) and (t.get("risque_prevu") or {}).get("mouvement"), lambda t: t["risque_prevu"]["mouvement"],
         lambda t: f"±{round(t['risque_prevu']['mouvement'] * 100)} % prévus en un mois"),
        ("cryptos-risque-de-chute", "Cryptos les plus exposées à une forte chute ce mois-ci",
         "Les cryptomonnaies auxquelles les IA donnent le plus de risque de perdre plus de 10 % le mois prochain.",
         lambda t: est_c(t) and (t.get("risque_prevu") or {}).get("chute") is not None, lambda t: -t["risque_prevu"]["chute"],
         lambda t: f"{round(t['risque_prevu']['chute'] * 100)} chances sur 100 de perdre plus de 10 %"),
    ]
    return out


CLASSEMENTS += _variantes()

SECTEURS_FR = {"Technology": "technologie", "Financial Services": "finance et banques", "Healthcare": "santé",
               "Consumer Cyclical": "consommation (luxe, auto, loisirs)", "Consumer Defensive": "consommation de base",
               "Industrials": "industrie", "Energy": "énergie", "Utilities": "services publics (électricité, eau)",
               "Communication Services": "communication et médias", "Basic Materials": "matériaux et chimie",
               "Real Estate": "immobilier"}


def _pages_secteurs(base, titres, dossier, csp, date):
    """Une page par secteur : « actions du secteur santé », avec l'agitation et le risque de chute du jour."""
    groupes = {}
    for t in titres:
        if t.get("marche") in ("fr", "eu", "us", "monde") and t.get("secteur"):
            groupes.setdefault(t["secteur"], []).append(t)
    faits = []
    for sec, items in sorted(groupes.items()):
        if len(items) < 4 or "mo (donn" in sec or "fictiv" in sec.lower():   # version 127 : jamais de page pour le secteur de démonstration
            continue
        lib = SECTEURS_FR.get(sec, sec)
        items.sort(key=lambda t: ((t.get("risque_prevu") or {}).get("chute") or 1))
        lignes = "".join(
            f"<tr><td><a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a>{marque_sur(t)} <span class='muted'>{_e(aff_tk(t['ticker']))}</span></td>"
            f"<td class='m'>{_px(t['prix'], t['devise'])}</td>"
            f"<td class='m'>{('±' + str(round(t['risque_prevu']['mouvement'] * 100)) + ' %') if (t.get('risque_prevu') or {}).get('mouvement') else '—'}</td>"
            f"<td class='m'>{(str(round(t['risque_prevu']['chute'] * 100)) + ' %') if (t.get('risque_prevu') or {}).get('chute') is not None else '—'}</td></tr>"
            for t in items)
        h1 = f"Actions du secteur {lib} : prévisions et risque du jour"
        intro = (f"Les {len(items)} actions du secteur {lib} suivies par le radar (France, Europe, États-Unis), "
                 "triées du plus faible au plus fort risque de chute prévu pour le mois prochain.")
        corps = (f"<p class='muted'><a href='../classements.html'>Tous les classements</a></p><h1>{_e(h1)}</h1>"
                 f"<p class='muted'>Mis à jour automatiquement · cours au {_e(date)}</p><p>{_e(intro)}</p>"
                 "<div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>Action</b></td><td><b>Cours</b></td>"
                 "<td><b>Agitation prévue</b></td><td><b>Risque de chute de plus de 10 %</b></td></tr>" + lignes + "</table></div>"
                 "<p class='muted'>L'agitation et le risque de chute sont ce que les IA prévoient le mieux sur les années testées "
                 "(<a href='../resultats.html'>résultats réels</a>). Ce n'est pas un conseil d'achat.</p>")
        chemin = f"classements/secteur-{slug(sec)}.html"
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            jl = _jsonld_liste(base, h1, chemin, [(t["nom"], f"titres/{slug(t['ticker'])}.html") for t in items], ("Classements", "classements.html"))
            f.write(_page(base, f"Actions secteur {lib} : prévisions {datetime.now().year}"[:60] + f" | {NOM}", intro[:155], chemin, corps, jl, csp=csp))
        faits.append((h1, chemin))
    return faits


def _pages_classements(base, payload, dossier, csp, date):
    """Pages « classement » mises à jour chaque jour : elles répondent à des recherches très tapées."""
    titres = [t for t in payload.get("titres", []) if t.get("prix")]
    for t in titres:   # dividende / PER : dans la page légère (div, per) ou dans le détail (fondamentaux)
        fv = (t.get("fondamentaux") or {}).get("valeurs") or {}
        t.setdefault("div", fv.get("dividendYield"))
        t.setdefault("per", fv.get("trailingPE"))
        if t.get("div") is None and fv.get("dividendYield") is not None:
            t["div"] = fv["dividendYield"]
        if t.get("per") is None and fv.get("trailingPE") is not None:
            t["per"] = fv["trailingPE"]
    os.makedirs(os.path.join(dossier, "classements"), exist_ok=True)
    faits, liens = [], []
    for cle, titre_h1, intro, filtre, tri, valeur in CLASSEMENTS:
        sel = sorted([t for t in titres if filtre(t)], key=tri)[:20]
        if len(sel) < 5:
            continue
        lignes = "".join(f"<tr><td class='m'>{i}</td><td><a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> "
                         f"<span class='muted'>{_e(aff_tk(t['ticker']))}</span></td><td class='m'>{_e(valeur(t))}</td>"
                         f"<td class='m'>{_px(t['prix'], t['devise'])}</td></tr>" for i, t in enumerate(sel, 1))
        corps = (f"<p class='muted'><a href='../classements.html'>Tous les classements</a></p><h1>{_e(titre_h1)}</h1>"
                 f"<p class='muted'>Mis à jour automatiquement · cours au {_e(date)}</p><p>{_e(intro)}</p>"
                 + ("<p><a href='../suivi-chute.html'>Cette prévision est-elle fiable ? Le suivi public mois par mois</a></p>" if "chute" in cle else "")
                 + ""
                 "<div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>#</b></td><td><b>Titre</b></td><td><b>Valeur</b></td><td><b>Cours</b></td></tr>"
                 + lignes + "</table></div>"
                 "<p class='muted'>Un classement trie des chiffres : il ne dit pas quoi acheter. Les prévisions des IA se trompent souvent, "
                 "leur vrai taux de réussite est sur la page <a href='../resultats.html'>Résultats réels</a>. Projet éducatif, pas un conseil.</p>")
        chemin = f"classements/{cle}.html"
        an = datetime.now().year
        if cle.endswith("dividende"):   # à partir de novembre, on cherche déjà l'année suivante
            an += datetime.now().month >= 11
            titre_h1 = titre_h1.replace("le classement du jour", f"le classement {an}")
            corps = corps.replace("le classement du jour</h1>", f"le classement {an}</h1>")
        faq = _complement_classement(cle)
        if faq:
            corps += "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{_e(r)}</p>" for q, r in faq)
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            jl = _jsonld_liste(base, titre_h1, chemin, [(t["nom"], f"titres/{slug(t['ticker'])}.html") for t in sel], ("Classements", "classements.html"))
            if faq:
                jl["@graph"].append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]})
            _t = f"{titre_h1} | {NOM}" if str(an) in titre_h1 else titre_h1 if "aujourd'hui" in titre_h1 else f"{titre_h1} ({an}) | {NOM}"   # version 65 : pas de titre coupé par Google
            if len(_t) > 65:
                _t = f"{titre_h1} ({an})" if str(an) not in titre_h1 and len(titre_h1) + 7 <= 65 else titre_h1
            f.write(_page(base, _t, intro[:155], chemin, corps, jl, csp=csp))
        faits.append(chemin)
        liens.append((titre_h1, chemin))
    try:
        for h1, chemin in _pages_secteurs(base, titres, dossier, csp, date):
            faits.append(chemin)
            liens.append((h1, chemin))
    except Exception as e:
        print(f"Pages secteurs non générées : {e}")
    if liens:
        liens.insert(0, ("Le risque de chute vérifié en public, mois par mois", "suivi-chute.html"))
        liens.insert(1, ("Calendrier des résultats des entreprises", "calendrier-resultats.html"))
        corps = ("<h1>Les classements du jour</h1><p class='muted'>Actions et cryptos triées selon un critère, mis à jour automatiquement.</p><ul class='liste'>"
                 + "".join(f"<li><a href='{c}'>{_e(t)}</a></li>" for t, c in liens) + "</ul>")
        with open(os.path.join(dossier, "classements.html"), "w", encoding="utf-8") as f:
            f.write(_page(base, f"Classements du jour : dividende, risque, PER | {NOM}",
                          "Actions à fort dividende, actions les plus calmes, cryptos les plus volatiles, PER les plus bas : les classements du jour.",
                          "classements.html", corps, _jsonld_liste(base, "Classements du jour", "classements.html", [(t, c) for t, c in liens]), csp=csp))
        faits.append("classements.html")
    return faits


def _widgets(base, payload, dossier, date):
    """Un petit encadré par titre, que n'importe quel site peut intégrer (code fourni sur chaque fiche).
    Il affiche le cours, l'agitation prévue et l'avis des IA, avec un lien vers la fiche : chaque intégration
    est un lien vers le site, ce qui compte beaucoup pour Google. Les encadrés eux-mêmes ne sont pas indexés."""
    os.makedirs(os.path.join(dossier, "widget"), exist_ok=True)
    for t in payload.get("titres", []):
        if not t.get("prix"):
            continue
        rq, p = t.get("risque_prevu") or {}, t.get("proba_hausse")
        m1 = (t.get("perf") or {}).get("1 mois")
        avis = "–" if p is None else f"{round(p * 100)} chances sur 100 de hausse" + (" (confiance faible)" if t.get("avis_net") is False else "")
        fiche = f"{base}titres/{slug(t['ticker'])}.html" if base else f"../titres/{slug(t['ticker'])}.html"
        page = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow"><link rel="canonical" href="{_e(fiche)}">
<title>{_e(t['nom'])} · {NOM}</title>
<style>
:root{{--bg:#ffffff;--ink:#0f1b2d;--muted:#5a6a80;--line:#d9e0e8;--up:#137a3f;--down:#b42318}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111a29;--ink:#e4ebf5;--muted:#8c9bb0;--line:#22314a;--up:#35c27d;--down:#ff6b6b}}}}
body{{margin:0;font:14px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}}
a{{color:inherit;text-decoration:none}} .w{{display:block;border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.n{{font-weight:700;font-size:16px}} .p{{font-size:20px;font-weight:700;margin:2px 0}} .u{{color:var(--up)}} .d{{color:var(--down)}}
.l{{color:var(--muted);font-size:12.5px}} .s{{margin-top:6px;font-size:12px;color:var(--muted)}}
</style></head><body>
<main><a class="w" href="{_e(fiche)}" target="_blank" rel="noopener">
<h1 class="n" style="margin:0">{_e(t['nom'])} <span class="l">{_e(aff_tk(t['ticker']))}</span></h1>
<div class="p">{_px(t['prix'], t['devise'])}{f' <span class="{"u" if m1 >= 0 else "d"}" style="font-size:14px">{_pct(m1)} sur 1 mois</span>' if m1 is not None else ''}</div>
<div class="l">{f"Agitation prévue : ±{round(rq['mouvement'] * 100)} % en un mois · " if rq.get('mouvement') else ''}IA : {_e(avis)}</div>
<div class="s">{NOM} · cours au {_e(date)} · pas un conseil</div>
</a></main></body></html>
"""
        with open(os.path.join(dossier, "widget", f"{slug(t['ticker'])}.html"), "w", encoding="utf-8") as f:
            f.write(page)


def _page_integrer(base, payload, dossier, csp):
    """Version 118 : « Mettre l'avis de l'IA sur ton site » : les encadrés à intégrer, présentés en un seul endroit, avec aperçu
    et code à copier. Chaque blog ou site qui en intègre un fait un lien vers Radar Bourse (ce qui aide Google)."""
    par = {t["ticker"]: t for t in payload.get("titres", []) if t.get("prix")}
    vedettes = [tk for tk in ("BTC-USD", "ETH-USD", "^FCHI", "SPY", "GC=F", "MC.PA", "AAPL", "NVDA", "TTE.PA", "AIR.PA", "SOL-USD", "TSLA") if tk in par][:9]
    if not vedettes:
        return []
    u = base or "https://radarbourse.fr/"
    code = lambda tk: f'<iframe src="{u}widget/{slug(tk)}.html" width="320" height="150" style="border:0" title="{par[tk]["nom"]} · {NOM}" loading="lazy"></iframe>'
    cartes = "".join(
        f"<div class='carte' style='padding:12px'><iframe src='widget/{slug(tk)}.html' width='100%' height='150' style='border:0;max-width:320px' "
        f"title='Aperçu : {_e(par[tk]['nom'])}' loading='lazy'></iframe>"
        f"<pre class='code' style='white-space:pre-wrap;word-break:break-all;font-size:12px;margin:8px 0'>{_e(code(tk))}</pre>"
        f"<button type='button' class='btn ghost' data-copie='{_e(code(tk))}'>Copier le code</button></div>" for tk in vedettes)
    options = "".join(f"<option value='{_e(slug(tk))}'>{_e(t['nom'])}</option>" for tk, t in sorted(par.items(), key=lambda x: x[1]["nom"].lower()))
    corps = (f"<h1>Mettre l'avis de l'IA sur ton site ou ton blog</h1>"
             "<p>Tu as un blog, un site, un forum ou un Notion public sur la Bourse ou la crypto ? Tu peux y afficher gratuitement un petit "
             "encadré Radar Bourse : le cours, l'agitation prévue et l'avis de l'IA, mis à jour automatiquement chaque heure. Copie le code "
             "et colle-le dans ta page (bloc HTML). Aucun compte, aucun cookie, aucune pub.</p>"
             "<div class='carte'><label for='w-choix'><b>Choisis n'importe quel titre suivi</b></label><br>"
             f"<select id='w-choix' style='margin:8px 0;padding:9px;border-radius:9px;max-width:100%'>{options}</select>"
             "<div id='w-apercu'></div><pre class='code' id='w-code' style='white-space:pre-wrap;word-break:break-all;font-size:12px'></pre>"
             "<button type='button' class='btn' id='w-copier'>Copier le code</button></div>"
             f"<h2>Les plus demandés</h2><div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px'>{cartes}</div>"
             "<p class='muted'>L'encadré renvoie vers la fiche complète du titre. Il ne donne pas de conseil d'investissement : c'est une "
             "information statistique, comme sur le site. Une question ? <a href='contact.html'>Contact</a>.</p>"
             "<script>(function(){const U=" + json.dumps(u) + ",N=" + json.dumps(NOM) + ";const s=document.getElementById('w-choix'),c=document.getElementById('w-code'),a=document.getElementById('w-apercu');"
             "const maj=()=>{const o=s.options[s.selectedIndex];const code='<iframe src=\"'+U+'widget/'+s.value+'.html\" width=\"320\" height=\"150\" style=\"border:0\" title=\"'+o.text+' · '+N+'\" loading=\"lazy\"></iframe>';"
             "c.textContent=code;a.innerHTML='<iframe src=\"widget/'+s.value+'.html\" width=\"100%\" height=\"150\" style=\"border:0;max-width:320px\" title=\"Aperçu\"></iframe>'};"
             "s.addEventListener('change',maj);const b=[...s.options].findIndex(o=>o.value==='btc-usd');if(b>=0)s.selectedIndex=b;maj();"
             "const copier=async(t,bt)=>{try{await navigator.clipboard.writeText(t);bt.textContent='Code copié ✓'}catch(e){bt.textContent='Sélectionne le code et copie-le'}"
             "try{goatcounter.count({path:'widget/copie',event:true})}catch(e){}};"
             "document.getElementById('w-copier').onclick=e=>copier(c.textContent,e.target);"
             "document.querySelectorAll('[data-copie]').forEach(b=>b.onclick=()=>copier(b.dataset.copie,b))})();</script>")
    chemin = "integrer.html"
    with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Widget bourse et crypto gratuit pour ton site : l'avis de l'IA | {NOM}",
                      "Ajoute gratuitement sur ton blog ou ton site un encadré avec le cours, l'agitation prévue et l'avis de l'IA "
                      "(Bitcoin, CAC 40, LVMH, Apple…), mis à jour chaque heure. Sans compte ni cookie.", chemin, corps, csp=csp,
                      mots="widget bourse gratuit, widget crypto gratuit, widget bitcoin site, intégrer cours bourse site, widget cours action, "
                           "encadré bourse blog, iframe cours bitcoin, widget prévision bourse"))
    return [(chemin, "weekly", "0.5")]


def _page_previsions(base, payload, dossier, csp, date):
    an = datetime.now().year
    annees = f"{an}" if datetime.now().month < 9 else (f"{an} et {an + 1}" if datetime.now().month < 11 else f"{an + 1}")   # version 135
    groupes = {"fr": "Actions françaises", "eu": "Actions européennes", "us": "Actions américaines",
               "monde": "Actions internationales", "crypto": "Cryptomonnaies", "etf": "ETF et indices"}
    corps = (f"<h1>Prévisions Bourse et crypto {annees} : ce qu'on peut vraiment prévoir</h1>"
             "<p>Beaucoup de sites affichent un prix précis pour le Bitcoin ou Nvidia en fin d'année, voire en 2030. "
             "Ces chiffres prolongent une tendance passée : aucun n'a prouvé qu'il faisait mieux que le hasard. "
             f"{NOM} fait autrement : ses deux IA prévoient seulement <b>le mois qui vient</b>, et chaque prévision est "
             "<a href='resultats.html'>vérifiée publiquement</a>, ratés compris.</p>"
             "<p>Ce que les IA prévoient le mieux, c'est <b>l'agitation</b> : de combien un prix risque de bouger. "
             "Deviner s'il va monter est beaucoup plus dur : elles donnent quand même un avis, et affichent « confiance faible » quand elles hésitent. "
             "La dernière colonne n'est pas une prévision : c'est l'écart que le prix parcourt souvent en un an (environ 2 chances sur 3), "
             "calculé à partir de sa volatilité. Elle mesure le risque.</p>")
    for cle, lib in groupes.items():
        sel = [t for t in payload.get("titres", []) if t.get("marche") == cle and t.get("prix")]
        if not sel:
            continue
        sel.sort(key=lambda t: t["nom"].lower())
        lignes = []
        for t in sel:
            rq, p = t.get("risque_prevu") or {}, t.get("proba_hausse")
            vol = (t.get("perf") or {}).get("volatilité annuelle")
            avis = "–" if p is None else f"{round(p * 100)} sur 100" + (" (confiance faible)" if t.get("avis_net") is False else "")
            an_txt = (f"{_px(t['prix'] * math.exp(-vol), t['devise'])} à {_px(t['prix'] * math.exp(vol), t['devise'])}" if vol else "–")
            lignes.append(f"<tr><td><a href='titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a>{marque_sur(t)}</td><td class='m'>{_px(t['prix'], t['devise'])}</td>"
                          f"<td class='m'>{'±' + str(round(rq['mouvement'] * 100)) + ' %' if rq.get('mouvement') else '–'}</td>"
                          f"<td class='m'>{avis}</td><td class='m'>{an_txt}</td></tr>")
        corps += (f"<h2>{lib}</h2><div class='carte' style='overflow-x:auto' tabindex='0'><table><tr><td><b>Titre</b></td><td><b>Cours</b></td>"
                  "<td><b>Agitation prévue (1 mois)</b></td><td><b>Chances de hausse (1 mois)</b></td><td><b>Écart habituel sur un an</b></td></tr>"
                  + "".join(lignes) + "</table></div>")
    # version 162 : Bing envoie des recherches « conseil valeurs bourse 2027 » sur cette page : une réponse honnête et chiffrée
    # (les avis les plus nets du moment, présentés comme des valeurs à surveiller, avec leur limite), sans conseil d'achat.
    an_vise = an + 1 if datetime.now().month >= 11 else an
    nets = sorted([t for t in payload.get("titres", []) if t.get("marche") != "tendances" and t.get("proba_hausse") is not None
                   and t.get("avis_net") is not False and t.get("prix")], key=lambda t: -abs(t["proba_hausse"] - .5))[:6]
    if nets:
        corps += (f"<h2>Quelles valeurs suivre en Bourse en {an_vise} ?</h2>"
                  "<p>Aucun site ne peut dire honnêtement quelles actions monteront sur toute une année. Ce que le radar peut montrer, "
                  "ce sont les titres sur lesquels ses IA ont aujourd'hui l'avis le plus marqué <b>pour le mois qui vient</b>. "
                  "À surveiller, pas à acheter les yeux fermés : leur taux de réussite réel est publié sur la page <a href='resultats.html'>Résultats</a>.</p><ul>"
                  + "".join(f"<li><a href='titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> : "
                            f"{round(t['proba_hausse'] * 100)} chances sur 100 de hausse à un mois "
                            f"({'avis à la hausse' if t['proba_hausse'] >= .5 else 'avis à la baisse'})</li>" for t in nets)
                  + "</ul>")
    corps += (f"<p class='muted'>Chiffres du {_e(date)}, mis à jour automatiquement. Projet éducatif, pas un conseil en investissement : "
              "tu peux perdre tout l'argent investi.</p>")
    faq = [(f"Quelles valeurs boursières suivre en {an_vise} ?",
            "Personne ne peut prévoir de façon fiable les gagnants d'une année entière. "
            f"{NOM} montre chaque jour les titres sur lesquels ses IA ont l'avis le plus marqué pour le mois qui vient, "
            "avec leur taux de réussite réel : une liste à surveiller, pas un conseil d'achat."),
           (f"Peut-on prévoir le cours du Bitcoin en {an + 1} ?",
            "Pas de façon fiable. Les prix « prévus » pour l'année prochaine ou 2030 qu'on trouve en ligne ne sont pas vérifiés. "
            f"{NOM} ne prévoit qu'à un mois et publie son taux de réussite réel."),
           ("Quelle est la meilleure action pour les mois qui viennent ?",
            "Personne ne le sait à l'avance. Le radar montre les chances calculées par ses IA et leur fiabilité mesurée, "
            "mais elles se trompent souvent : c'est un outil pour comprendre, pas une liste d'achats.")]
    jsonld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]}
    corps += "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{_e(r)}</p>" for q, r in faq)
    titre = f"Prévisions bourse et crypto {annees}, vérifiées | {NOM}"
    desc = (f"Prévisions {annees} pour {len([t for t in payload.get('titres', []) if t.get('marche') != 'tendances'])} actions et cryptos : agitation et chances de hausse à un mois par IA, "
            "vérifiées publiquement, et écart habituel sur un an.")
    with open(os.path.join(dossier, "previsions.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, titre, desc, "previsions.html", corps, jsonld, csp))


MARCHES = {
    "fr": ("actions-francaises", "Actions françaises", "Prévisions à un mois des grandes actions françaises (CAC 40)",
           "Les grandes entreprises cotées à Paris : LVMH, TotalEnergies, Airbus, L'Oréal… Leur indice de référence est le CAC 40."),
    "eu": ("actions-europeennes", "Actions européennes", "Prévisions à un mois des grandes actions européennes",
           "Les géants européens hors France : SAP, ASML, Siemens, Ferrari… Leur indice de référence est l'Euro Stoxx 50."),
    "us": ("actions-americaines", "Actions américaines", "Prévisions à un mois des actions américaines (Apple, Nvidia…)",
           "Les grandes entreprises de Wall Street : Apple, Microsoft, Nvidia, Amazon… Leur indice de référence est le S&P 500."),
    "monde": ("actions-internationales", "Actions internationales", "Prévisions à un mois des grandes actions du monde (Toyota, TSMC, Alibaba…)",
              "Les géants du reste du monde cotés à New York en dollars : TSMC, Toyota, Sony, Novo Nordisk, Alibaba, Shopify… Leur repère est l'ETF Vanguard des actions mondiales hors USA (VEU)."),
    "crypto": ("cryptomonnaies", "Cryptomonnaies", "Prévisions à un mois des cryptomonnaies (Bitcoin, Ethereum…)",
               "Bitcoin, Ethereum, Solana et les autres grandes cryptos, cotées 7 jours sur 7. Elles bougent beaucoup plus que les actions."),
    "etf": ("etf-et-indices", "ETF et indices", "Prévisions à un mois des ETF et grands indices boursiers",
            "Les fonds indiciels (ETF) et les grands indices : une façon de suivre tout un marché ou un thème d'un coup."),
}


def _jsonld_fil(base, etapes):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": (base + c) if base else None} for i, (n, c) in enumerate(etapes)]}


MINCES = ("guides", os.path.join("en", "guides"), "glossaire", "lecons")   # version 125 : voir la fin de generer()


PAYS_FR = {"United States": "États-Unis", "France": "France", "Germany": "Allemagne", "Netherlands": "Pays-Bas", "Switzerland": "Suisse",
           "United Kingdom": "Royaume-Uni", "Italy": "Italie", "Spain": "Espagne", "Belgium": "Belgique", "Sweden": "Suède",
           "Denmark": "Danemark", "Norway": "Norvège", "Finland": "Finlande", "Ireland": "Irlande", "Luxembourg": "Luxembourg",
           "Japan": "Japon", "China": "Chine", "Hong Kong": "Hong Kong", "Taiwan": "Taïwan", "South Korea": "Corée du Sud",
           "India": "Inde", "Canada": "Canada", "Australia": "Australie", "Brazil": "Brésil", "Austria": "Autriche", "Portugal": "Portugal",
           "Israel": "Israël", "Singapore": "Singapour", "Mexico": "Mexique", "Argentina": "Argentine", "Uruguay": "Uruguay",
           "Bermuda": "Bermudes", "Cayman Islands": "Îles Caïmans", "Jersey": "Jersey", "Greece": "Grèce", "Poland": "Pologne"}


def _profil(fd):
    """Carte d'identité de l'entreprise, en phrases et en chiffres."""
    v, dev = fd.get("valeurs") or {}, fd.get("devise", "")

    def montant(x):
        for seuil, unite in ((1e12, "000 Md"), (1e9, "Md"), (1e6, "M")):
            if abs(x) >= seuil:
                n = x / (1e9 if unite == "000 Md" else seuil)
                return f"{n:,.0f}".replace(",", " ") + f" Md {dev}" if unite == "000 Md" else f"{n:,.1f}".replace(",", " ").replace(".", ",") + f" {unite} {dev}"
        return f"{x:,.0f}".replace(",", " ") + f" {dev}"
    lignes = []
    for k, lib, f in (("marketCap", "Capitalisation boursière", montant), ("trailingPE", "PER (12 derniers mois)", lambda x: f"{x:.1f}".replace(".", ",")),
                      ("forwardPE", "PER attendu", lambda x: f"{x:.1f}".replace(".", ",")),
                      ("revenueGrowth", "Croissance du chiffre d'affaires", lambda x: _pct(x)),
                      ("profitMargins", "Marge nette", lambda x: f"{x * 100:.1f} %".replace(".", ",")),
                      ("returnOnEquity", "Rentabilité des capitaux (ROE)", lambda x: f"{x * 100:.1f} %".replace(".", ",")),
                      ("debtToEquity", "Dette / capitaux propres", lambda x: f"{x:.0f} %"),
                      ("dividendYield", "Rendement du dividende", lambda x: f"{x:.2f} %".replace(".", ",")),
                      ("freeCashflow", "Trésorerie disponible (free cash-flow)", montant),
                      ("fondsPropres", "Fonds propres (capitaux propres)", montant),
                      ("priceToBook", "Cours / fonds propres (price-to-book)", lambda x: f"{x:.2f}".replace(".", ",")),
                      ("totalCash", "Trésorerie au bilan", montant), ("totalDebt", "Dette totale", montant)):
        x = v.get(k)
        if k == "dividendYield" and isinstance(x, (int, float)) and x > 25:
            continue   # version 109 : rendement incohérent (ancien format Yahoo) : on n'affiche rien plutôt qu'un faux chiffre
        if isinstance(x, (int, float)) and x == x:
            lignes.append(f"<tr><td>{lib}</td><td class='m'>{f(x)}</td></tr>")
    if not lignes:
        return ""
    secteur = fd.get("secteur")
    secteur = SECTEURS_FR.get(secteur, secteur) if secteur else secteur   # version 58 : en français (« Consumer Cyclical » → consommation…)
    intro = f"<p>Secteur : <b>{_e(secteur)}</b>.</p>" if secteur else ""
    pr = fd.get("profil") or {}   # version 125 : siège, effectif et site officiel (Yahoo Finance)
    morceaux = []
    if pr.get("ville") or pr.get("pays"):
        pays = PAYS_FR.get(pr.get("pays", ""), pr.get("pays", ""))
        morceaux.append("siège à <b>" + _e(", ".join(x for x in (pr.get("ville"), pays) if x)) + "</b>")
    if pr.get("salaries"):
        morceaux.append(f"environ <b>{pr['salaries']:,}</b> salariés".replace(",", " "))
    site = re.sub(r"^https?://(www\.)?", "", pr.get("site", "")).strip("/")
    if site and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}(/[\w./-]*)?", site, re.I):
        morceaux.append(f"site officiel : {_e(site)}")
    if morceaux:
        intro = (f"<p>Secteur : <b>{_e(secteur)}</b> ; " if secteur else "<p>") + " ; ".join(morceaux) + ".</p>"
    return (f"<h2>L'entreprise en chiffres</h2>{intro}<div class='carte'><table>{''.join(lignes)}</table></div>"
            "<p class='muted' style='font-size:14px'>Données publiques des derniers comptes. Le PER indique combien le marché paie "
            "chaque euro de bénéfice ; une dette au-dessus de 200 % des capitaux propres est élevée. Les <b>fonds propres</b> sont ce qui "
            "appartient vraiment aux actionnaires (ce qui resterait si l'entreprise vendait tout et remboursait ses dettes) : un "
            "price-to-book sous 1 veut dire que la Bourse valorise l'entreprise moins cher que ses fonds propres "
            "(<a href='../lecons/fonds-propres.html'>comprendre les fonds propres</a>).</p>")


def _partage_fiche(t, nom, base, chemin):
    """Version 102 (marketing) : un visiteur sur deux arrive sur une fiche ; il n'y avait aucun moyen simple de la partager.
    Le message partagé reprend l'avis affiché en haut de la fiche (même calcul), avec le lien. Chaque partage est compté
    dans GoatCounter (événement « partage/… ») et les visites qu'il amène apparaissent dans « Campaigns » (utm_campaign)."""
    if not base:
        base = ""
    try:
        from .hebdo import avis_ia
        pa, sens, _c = avis_ia(t)
        avis = f"L'IA voit {nom} à la {'hausse' if sens > 0 else 'baisse'} : {round((pa if sens > 0 else 1 - pa) * 100)} chances sur 100 pour le mois qui vient."
    except Exception:
        avis = f"Prévision de {nom} pour le mois qui vient."
    url = f"{base}{chemin}?utm_campaign=partage-fiche"
    texte = f"{avis} Prévisions vérifiées en public, gratuit :"
    from urllib.parse import quote
    wa = "https://wa.me/?text=" + quote(f"{texte} {url}")
    x = "https://x.com/intent/post?text=" + quote(texte) + "&url=" + quote(url)
    return boutons_partage(url, texte, [("WhatsApp", wa), ("X", x)], "Partager cet avis", "Partager cet avis", haut=True)


# Version 135 : « moins de pages, mais meilleures ». Après la mise à jour de Google de novembre 2026 (impressions divisées par
# ~40 à partir du 14/11), on ne propose plus à Google que le noyau de fiches qui intéressent vraiment les gens : actions
# françaises, européennes, américaines et du monde, ETF, et les 30 plus grosses cryptos. Les ~200 fiches de petites cryptos,
# presque identiques entre elles, restent en ligne pour les visiteurs mais en « noindex » (signal « contenu en série »).
NOYAU_CRYPTOS = 30


def dans_noyau(t) -> bool:
    tk, marche = str(t.get("ticker", "")), t.get("marche")
    if marche == "crypto" or tk.endswith("-USD"):
        return tk in list(config.CRYPTOS)[:NOYAU_CRYPTOS]
    return True


def sans_index(page: str) -> str:
    return re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', page, 1)


def donnees_fiche(tk, nom, prix, dev, var=None, ia=None) -> str:
    """Version 136 : ce que la barre collante et « récemment » lisent (nom, cours, variation du jour, avis de l'IA)."""
    att = lambda v: _e("" if v is None else str(v))
    return (f"<div id='rb-fiche' hidden data-tk='{att(tk)}' data-nom=\"{att(nom)}\" data-px='{att(_px(prix, dev) if prix else '')}' "
            f"data-v='{att(None if var is None else round(float(var), 5))}' data-ia='{att(None if ia is None else round(float(ia), 3))}'></div>")


RECENTS = "<div class='rb-recents' id='rb-recents' hidden></div>"


def _historique_fiche(suivi, tk, nom) -> str:
    """Version 135 : les dernières prévisions de l'IA sur CE titre, et ce qui s'est vraiment passé ensuite. Un contenu que
    personne d'autre n'a (Google récompense les pages qui apportent quelque chose de propre, pas les pages en série)."""
    D = (suivi or {}).get("detail") or {}
    H = (D.get("historique_par_titre") or {}).get(tk) or []
    if len(H) < 2:
        return ""
    # version 155 : lisible sur téléphone (4 colonnes courtes au lieu de 5 longues) + une frise juste / raté
    MC = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
    an_courant = str(H[0][0])[:4] if H and H[0][0] else ""

    def court(d):
        try:
            a_, m_, j_ = str(d)[:10].split("-")
            return f"{int(j_)} {MC[int(m_) - 1]}" + ("" if a_ == an_courant else f" {a_}")
        except Exception:
            return str(d)
    lignes, frise, n_j = [], [], 0
    for date, proba, reel, juste, dans in H:
        if proba is None:
            avis = "<span class='hf-avis'>–</span>"
        elif proba > .5:
            avis = f"<span class='hf-avis up'>↑ {round(proba * 100)}&nbsp;%</span>"
        else:
            avis = f"<span class='hf-avis down'>↓ {round((1 - proba) * 100)}&nbsp;%</span>"
        n_j += 1 if juste else 0
        res = (f"<span class='hf-res {'ok' if juste else 'ko'}'>{'✓ juste' if juste else '✗ raté'}</span>"
               + ("" if dans is None else f"<small>{'dans la fourchette' if dans else 'hors fourchette'}</small>"))
        lignes.append(f"<tr><td>{_e(court(date))}</td><td>{avis}</td><td class='m'>{_pct(reel)}</td><td>{res}</td></tr>")
        frise.append(f"<i class='{'ok' if juste else 'ko'}' title='{_e(court(date))} : {'juste' if juste else 'raté'}'></i>")
    fo = (D.get("fourchette_par_titre") or {}).get(tk)
    fo_txt = (f" Sur {fo[0]} prévisions vérifiées, le prix final est resté dans la fourchette annoncée {fo[1]} fois."
              if fo and fo[0] >= 5 else "")
    css = ("<style>.hf{overflow-x:auto}.hf table{width:100%;border-collapse:collapse}.hf th{text-align:left;font-size:12.5px;font-weight:600;color:var(--muted,#94a3b8);padding:6px 8px;border-bottom:1px solid var(--line,#253048)}"
           ".hf td{padding:9px 8px;border-bottom:1px solid var(--line,#253048);vertical-align:middle;white-space:nowrap}.hf tr:last-child td{border-bottom:0}.hf th:last-child{text-align:right}"
           ".hf-avis{display:inline-block;padding:2px 8px;border-radius:99px;font-weight:600;font-size:13px;background:var(--surface-2,#1a2236)}"
           ".hf-avis.up{color:var(--up,#22c55e)}.hf-avis.down{color:var(--down,#ef4444)}"
           ".hf-res{display:inline-block;font-weight:700;font-size:13px}.hf-res.ok{color:var(--up,#22c55e)}.hf-res.ko{color:var(--down,#ef4444)}"
           ".hf td small{display:block;font-size:11.5px;color:var(--muted,#94a3b8);font-weight:400}"
           ".hf-frise{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin:4px 0 10px}.hf-frise i{width:14px;height:14px;border-radius:4px;background:var(--down,#ef4444);opacity:.85}"
           ".hf-frise i.ok{background:var(--up,#22c55e)}.hf-frise span{margin-left:8px;font-size:13px;color:var(--muted,#94a3b8)}"
           "@media (max-width:420px){.hf td,.hf th{padding:8px 5px}.hf-avis{padding:2px 6px;font-size:12.5px}}</style>")
    n = len(H)
    return (css + "<h3>Les dernières prévisions sur " + _e(nom) + ", vérifiées</h3>"
            f"<div class='hf-frise' role='img' aria-label='{n_j} prévisions justes sur {n}, de la plus récente à la plus ancienne'>"
            + "".join(frise) + f"<span><b>{n_j}</b> juste{'s' if n_j > 1 else ''} sur les {n} dernières</span></div>"
            "<div class='carte hf' tabindex='0' role='region' aria-label='Prévisions passées vérifiées'>"
            "<table><thead><tr><th scope='col'>Prévision du</th><th scope='col'>Avis de l'IA</th><th scope='col'>Réel (1 mois)</th>"
            "<th scope='col'>Résultat</th></tr></thead><tbody>" + "".join(lignes) + "</tbody></table></div>"
            f"<p class='muted'>Une prévision par semaine environ, la plus récente en haut. « Réel » : variation du cours 20 séances plus tard. Rien n'est effacé, même les ratés.{fo_txt}</p>")


def _fourchette_reelle(suivi, ticker=None):
    """Version 103 : les tests sur le passé disent ~80 %, mais en conditions réelles le prix est moins souvent resté dans la
    fourchette. On affiche le vrai chiffre à côté, dès qu'il y a assez de prévisions vérifiées (honnêteté avant tout).
    Version 134 : le chiffre du marché du titre (cryptos ou actions), plus juste que la moyenne des deux."""
    D = ((suivi or {}).get("detail") or {})
    F = D.get("fourchette") or {}
    if ticker:
        Fm = (D.get("fourchette_par_marche") or {}).get("cryptos" if str(ticker).endswith("-USD") else "actions")
        if Fm and (Fm.get("nb") or 0) >= 100:
            F = Fm
    nb, tx = F.get("nb") or 0, F.get("taux")
    if nb < 100 or tx is None:
        return ""
    nbt = f"{nb:,}".replace(",", "\u202f")
    quoi = ("" if F is D.get("fourchette") else (" de cryptos" if str(ticker).endswith("-USD") else " d'actions"))
    return (f" <b>En conditions réelles</b>, sur {nbt} prévisions{quoi} déjà vérifiées, le prix est resté dans la fourchette "
            f"<b>{round(tx * 100)} fois sur 100</b>{' : la fourchette est donc moins fiable qu’annoncé, garde de la marge' if tx < .72 else ''} "
            "(<a href='../resultats.html'>résultats réels</a>).")


GROUPES_TITRES = {"fr": "Actions françaises", "eu": "Actions européennes", "us": "Actions américaines",
                  "monde": "Actions internationales", "crypto": "Cryptomonnaies", "etf": "ETF et indices", "tendances": "En tendance"}


def _spark_svg(sp, n=28) -> str:
    """Mini-courbe légère pour les listes (28 points, coordonnées entières : la page reste rapide)."""
    sp = [float(v) for v in (sp or []) if isinstance(v, (int, float))]
    if len(sp) < 5:
        return "<span class='tt-sp'></span>"
    pas = max(1, len(sp) // n)
    pts_v = sp[::pas] + ([sp[-1]] if (len(sp) - 1) % pas else [])
    lo, hi = min(pts_v), max(pts_v)
    hi = hi if hi > lo else lo + 1
    pts = " ".join(f"{round(i * 100 / (len(pts_v) - 1))},{round(2 + (1 - (v - lo) / (hi - lo)) * 26)}" for i, v in enumerate(pts_v))
    c = "up" if pts_v[-1] >= pts_v[0] else "down"
    return (f"<svg class='tt-sp {c}' viewBox='0 0 100 30' preserveAspectRatio='none' aria-hidden='true'>"
            f"<polyline points='{pts}' fill='none' stroke='currentColor' stroke-width='1.8' vector-effect='non-scaling-stroke'/></svg>")


CSS_TITRES = """
.tt-kpi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0 18px}
.tt-kpi div{padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}
.tt-kpi b{display:block;font-size:24px;font-family:var(--m);font-variant-numeric:tabular-nums}.tt-kpi span{font-size:13px;color:var(--muted)}
.tt-outils{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:10px 0;background:var(--bg)}
.tt-outils input,.tt-outils select{font:inherit;font-size:15px;padding:9px 12px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}
.tt-outils input{flex:1 1 220px;min-width:0}
.tt-puces{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 6px}
.tt-puces button{font:inherit;font-size:14px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
.tt-puces button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent,#fff);font-weight:600}
.tt-g h2{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}.tt-g h2 small{font-size:14px;font-weight:400;color:var(--muted);font-family:var(--f,inherit)}
.tt-l{list-style:none;margin:0 0 8px;padding:0;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--surface)}
.tt-l li+li{border-top:1px solid var(--line)}
.tt-l li{content-visibility:auto;contain-intrinsic-size:auto 62px}
.tt-l a{display:grid;grid-template-columns:minmax(0,1.6fr) 96px minmax(0,.9fr) 74px 74px;gap:12px;align-items:center;padding:10px 14px;color:var(--ink);text-decoration:none}
.tt-l a:hover,.tt-l a:focus-visible{background:color-mix(in srgb,var(--accent) 8%,transparent)}
.tt-n{min-width:0}.tt-n b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.tt-n small{color:var(--muted);font-size:12.5px}
.tt-sp{width:96px;height:28px;display:block}.tt-sp.up{color:var(--up)}.tt-sp.down{color:var(--down)}
.tt-p,.tt-v{text-align:right;font-family:var(--m);font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14.5px}
.tt-ia{justify-self:end;font-weight:700;font-size:13px;padding:3px 9px;border-radius:999px;white-space:nowrap}
.tt-ia.up{background:color-mix(in srgb,var(--up) 16%,transparent);color:var(--up)}.tt-ia.down{background:color-mix(in srgb,var(--down) 16%,transparent);color:var(--down)}
.tt-ia.faible{background:none;border:1px solid currentColor}
.tt-tete{display:grid;grid-template-columns:minmax(0,1.6fr) 96px minmax(0,.9fr) 74px 74px;gap:12px;padding:0 14px 6px;font-size:12.5px;color:var(--muted)}
.tt-tete span:nth-child(n+3){text-align:right}
@media (max-width:640px){.tt-kpi{grid-template-columns:repeat(2,minmax(0,1fr))}
 .tt-l a,.tt-tete{grid-template-columns:minmax(0,1fr) 70px 64px;padding-top:9px;padding-bottom:9px}.tt-sp,.tt-tete span:nth-child(2),.tt-tete span:nth-child(3){display:none}
 .tt-p,.tt-ag{display:none}}
.tt-pm{display:none}@media (max-width:640px){.tt-pm{display:inline}}
"""

JS_TITRES = r"""
(function(){
  const f=document.getElementById('tt-f'),tri=document.getElementById('tt-tri'),puces=[...document.querySelectorAll('.tt-puces button')],nb=document.getElementById('tt-n');
  let marche='';
  function maj(){const q=(f.value||'').trim().toLowerCase();let n=0;
    document.querySelectorAll('.tt-g').forEach(g=>{let vis=0;const ok=!marche||g.dataset.m===marche;
      g.querySelectorAll('li').forEach(li=>{const v=ok&&(!q||li.dataset.q.includes(q));li.hidden=!v;if(v)vis++;});
      g.hidden=!vis;n+=vis;});
    nb.textContent=n;}
  function trier(){const k=tri.value;document.querySelectorAll('.tt-l').forEach(ul=>{const L=[...ul.children];
    L.sort((a,b)=>{if(k==='nom')return a.dataset.q.localeCompare(b.dataset.q,'fr');const A=+a.dataset[k],B=+b.dataset[k];
      return (isNaN(B)?-1e9:B)-(isNaN(A)?-1e9:A);});L.forEach(li=>ul.appendChild(li));});}
  f.addEventListener('input',maj);tri.addEventListener('change',()=>{trier();maj();});
  puces.forEach(b=>b.addEventListener('click',()=>{marche=b.dataset.m;puces.forEach(x=>x.setAttribute('aria-pressed',x===b?'true':'false'));maj();}));
})();
"""


def _chip_ia(t):
    from .hebdo import avis_ia
    p, sens, conf = avis_ia(t)
    if p is None:
        return "<span class='tt-ia'>–</span>", None
    ch = round((p if sens > 0 else 1 - p) * 100)
    return (f"<span class='tt-ia {'up' if sens > 0 else 'down'}{' faible' if conf == 'faible' else ''}' "
            f"title=\"Avis de l'IA à un mois : {'hausse' if sens > 0 else 'baisse'}, {ch} chances sur 100 (confiance {conf})\">"
            f"{'↑' if sens > 0 else '↓'} {ch}</span>"), p


def liste_titres(titres, prefixe="") -> str:
    """Version 138 : la même liste visuelle partout (nom, mini-graphique, cours, variation sur un mois, avis de l'IA)."""
    lis = []
    for t in titres:
        ia, p = _chip_ia(t)
        m1 = (t.get("perf") or {}).get("1 mois")
        ag = (t.get("risque_prevu") or {}).get("mouvement")
        prix = _px(t.get("prix"), t.get("devise", "")) if t.get("prix") else "–"
        lis.append(f"<li data-q=\"{_e((t['nom'] + ' ' + aff_tk(t['ticker'])).lower())}\"><a href='{prefixe}titres/{slug(t['ticker'])}.html'>"
                   f"<span class='tt-n'><b>{_e(t['nom'])} {marque_sur(t)}</b><small>{_e(aff_tk(t['ticker']))}<span class='tt-pm'> · {prix}</span>"
                   f"<span class='tt-ag'>{' · agitation ±' + str(round(ag * 100)) + ' %' if isinstance(ag, (int, float)) else ''}</span></small></span>"
                   f"{_spark_svg(t.get('spark'))}<span class='tt-p'>{prix}</span>"
                   + ("<span class='tt-v'>–</span>" if m1 is None else f"<span class='tt-v {'up' if m1 > 0 else 'down' if m1 < 0 else ''}'>{_pct(m1)}</span>")
                   + f"{ia}</a></li>")
    return ("<style>" + CSS_TITRES + "</style><div class='tt-tete' aria-hidden='true'><span>Titre</span><span>3 mois</span><span>Cours</span>"
            "<span>1 mois</span><span>Avis IA</span></div><ul class='tt-l'>" + "".join(lis) + "</ul>")


def resume_titres(titres) -> dict:
    from .hebdo import avis_ia
    ps = [avis_ia(t)[0] for t in titres]
    ps = [p for p in ps if p is not None]
    ms = [m for m in ((t.get("perf") or {}).get("1 mois") for t in titres) if isinstance(m, (int, float))]
    return {"n": len(titres), "hausse_ia": (sum(1 for p in ps if p >= .5) / len(ps)) if ps else None,
            "med": sorted(ms)[len(ms) // 2] if ms else None, "monte": (sum(1 for m in ms if m > 0) / len(ms)) if ms else None}


def kpi_titres(R, libelle="titres") -> str:
    pc = lambda v: "–" if v is None else f"{round(v * 100)} %"
    med = R.get("med")
    medt = "–" if med is None else (("+" if med > 0 else "−" if med < 0 else "") + f"{abs(med) * 100:.1f} %".replace(".", ","))
    return ("<div class='tt-kpi'>"
            f"<div><b>{R['n']}</b><span>{libelle} suivis par l'IA</span></div>"
            f"<div><b class='{'up' if (R.get('hausse_ia') or 0) >= .5 else 'down'}'>{pc(R.get('hausse_ia'))}</b><span>vus en hausse par l'IA pour le mois qui vient</span></div>"
            f"<div><b class='{'up' if (R.get('monte') or 0) >= .5 else 'down'}'>{pc(R.get('monte'))}</b><span>ont monté sur le dernier mois</span></div>"
            f"<div><b class='{'up' if (med or 0) >= 0 else 'down'}'>{medt}</b><span>variation médiane sur un mois</span></div></div>")


def _page_titres_tableau(payload, liens, date) -> str:
    from .hebdo import avis_ia, barres
    par_tk = {t["ticker"]: t for t in payload.get("titres", [])}
    groupes, vus = {}, set()
    for n, tk, c, cle in liens:
        if cle == "tendances" and tk in vus:
            continue
        vus.add(tk)
        groupes.setdefault(cle, []).append((n, tk, c))
    lignes_g, resume, tous_p, tous_m = [], [], [], []
    for cle, lib in GROUPES_TITRES.items():
        items = groupes.get(cle) or []
        if not items:
            continue
        lis, ps, ms = [], [], []
        for n, tk, c in items:
            t = par_tk.get(tk, {})
            p, sens, conf = avis_ia(t) if t else (None, 0, "faible")
            m1 = (t.get("perf") or {}).get("1 mois")
            ag = ((t.get("risque_prevu") or {}).get("mouvement"))
            if p is not None:
                ps.append(p)
            if isinstance(m1, (int, float)):
                ms.append(m1)
            ch = None if p is None else round((p if sens > 0 else 1 - p) * 100)
            ia = ("<span class='tt-ia'>–</span>" if ch is None else
                  f"<span class='tt-ia {'up' if sens > 0 else 'down'}{' faible' if conf == 'faible' else ''}' "
                  f"title=\"Avis de l'IA à un mois : {'hausse' if sens > 0 else 'baisse'}, {ch} chances sur 100 (confiance {conf})\">"
                  f"{'↑' if sens > 0 else '↓'} {ch}</span>")
            v = ("<span class='tt-v'>–</span>" if m1 is None else
                 f"<span class='tt-v {'up' if m1 > 0 else 'down' if m1 < 0 else ''}'>{_pct(m1)}</span>")
            lis.append(f"<li data-q=\"{_e((n + ' ' + aff_tk(tk)).lower())}\" data-ia='{'' if p is None else round(p, 3)}' "
                       f"data-v='{'' if m1 is None else round(m1, 4)}' data-ag='{'' if ag is None else round(ag, 3)}'>"
                       f"<a href='{_e(c)}'><span class='tt-n'><b>{_e(n)}</b><small>{_e(aff_tk(tk))}"
                       f"<span class='tt-pm'> · {_px(t.get('prix'), t.get('devise', '')) if t.get('prix') else ''}</span>"
                       f"<span class='tt-ag'>{' · agitation ±' + str(round(ag * 100)) + ' %' if isinstance(ag, (int, float)) else ''}</span></small></span>"
                       f"{_spark_svg(t.get('spark'))}<span class='tt-p'>{_px(t.get('prix'), t.get('devise', '')) if t.get('prix') else '–'}</span>"
                       f"{v}{ia}</a></li>")
        tous_p += ps
        tous_m += ms
        part = (sum(1 for x in ps if x >= .5) / len(ps)) if ps else None
        med = sorted(ms)[len(ms) // 2] if ms else None
        if part is not None and cle != "tendances":
            resume.append((f"{lib} <span class='muted'>({len(items)})</span>", part - .5))
        hub = MARCHES.get(cle)
        lignes_g.append(
            f"<section class='tt-g' data-m='{cle}'><h2 id='g-{cle}'>{_e(lib)} <small>{len(items)} titres"
            + (f" · l'IA en voit {round(part * 100)} % en hausse" if part is not None else "")
            + (f" · moyenne du mois {_pct(med)}" if med is not None else "") + "</small></h2>"
            + (f"<p style='margin:0 0 8px'><a href='marches/{hub[0]}.html'>Le tableau des prévisions : {_e(hub[1].lower())}</a></p>" if hub else "")
            + "<div class='tt-tete' aria-hidden='true'><span>Titre</span><span>3 mois</span><span>Cours</span><span>1 mois</span><span>Avis IA</span></div>"
            + "<ul class='tt-l'>" + "".join(lis) + "</ul></section>")
    n_tot = len(vus)
    part_tot = (sum(1 for x in tous_p if x >= .5) / len(tous_p)) if tous_p else None
    med_tot = sorted(tous_m)[len(tous_m) // 2] if tous_m else None
    hausse_m = (sum(1 for x in tous_m if x > 0) / len(tous_m)) if tous_m else None
    kpi = ("<div class='tt-kpi'>"
           f"<div><b data-compte>{n_tot}</b><span>titres analysés par l'IA chaque heure</span></div>"
           f"<div><b class='{'up' if (part_tot or 0) >= .5 else 'down'}'>{'–' if part_tot is None else str(round(part_tot * 100)) + ' %'}</b><span>vus en hausse par l'IA pour le mois qui vient</span></div>"
           f"<div><b class='{'up' if (hausse_m or 0) >= .5 else 'down'}'>{'–' if hausse_m is None else str(round(hausse_m * 100)) + ' %'}</b><span>ont monté sur le dernier mois</span></div>"
           f"<div><b class='{'up' if (med_tot or 0) >= 0 else 'down'}'>{'–' if med_tot is None else (('+' if med_tot > 0 else '−' if med_tot < 0 else '') + f'{abs(med_tot) * 100:.1f} %'.replace('.', ','))}</b><span>variation médiane sur un mois</span></div></div>")
    vue = barres(resume, fmt=lambda v: f"{round((.5 + v) * 100)} % ↑", titre="Ce que l'IA voit, marché par marché",
                 note="Part des titres que l'IA voit monter le mois prochain. Le trait du milieu, c'est la moitié : à droite, l'IA voit "
                      "plutôt la hausse ; à gauche, plutôt la baisse. Ce sont des avis, pas des certitudes : "
                      "<a href='resultats.html'>ses résultats réels</a>.", centre=True, echelle=.5) if resume else ""
    puces = ("<div class='tt-puces' role='group' aria-label='Filtrer par marché'><button type='button' data-m='' aria-pressed='true'>Tous</button>"
             + "".join(f"<button type='button' data-m='{k}' aria-pressed='false'>{_e(GROUPES_TITRES[k].replace('Actions ', '').capitalize())}</button>"
                       for k in GROUPES_TITRES if k in groupes and k != "tendances") + "</div>")
    outils = ("<div class='tt-outils'><label class='sr' for='tt-f'>Chercher un titre</label>"
              "<input id='tt-f' type='search' placeholder='Chercher : Apple, LVMH, Bitcoin…' autocomplete='off'>"
              "<label class='sr' for='tt-tri'>Trier</label><select id='tt-tri'><option value='nom'>Trier par nom</option>"
              "<option value='ia'>Avis de l'IA (plus haussier d'abord)</option><option value='v'>Variation sur un mois</option>"
              "<option value='ag'>Agitation prévue</option></select>"
              "<span class='muted' style='font-size:14px'><span id='tt-n'>" + str(n_tot) + "</span> affichés</span></div>")
    return ("<style>" + CSS_TITRES + "</style>"
            "<h1>Tous les titres suivis par l'IA</h1>"
            f"<p class='muted'>Avis à un mois, cours et variation, mis à jour chaque heure · {_e(date)}. Les flèches donnent les chances "
            "sur 100 ; une flèche avec un simple contour = confiance faible.</p>"
            + kpi + vue + puces + outils + "".join(lignes_g)
            + "<p style='margin-top:18px'><a class='btn' href='toutes-les-actions.html'>Plus de 2 000 autres actions (fiches simples)</a> "
            "<a class='btn ghost' href='toutes-les-cryptos.html'>Toutes les cryptos</a></p>"
            "<p class='muted' style='font-size:14px'>Projet éducatif, pas un conseil en investissement. L'IA se trompe souvent sur le sens du prix : "
            "<a href='fiche-technique-ia.html'>sa fiche technique</a>.</p>"
            "<script>" + JS_TITRES + "</script>")


def _echantillon_html(D) -> str:
    """Version 137 : la taille réelle de l'échantillon, en clair. Des milliers de prévisions faites les mêmes jours ne valent
    pas des milliers d'essais indépendants : une même baisse générale les touche toutes. On le dit avec une jauge."""
    D = D or {}
    nj, p0, p1 = D.get("nb_jours"), D.get("premiere"), D.get("derniere")
    if not nj or not p0 or not p1:
        return ""
    try:
        from datetime import date as _d
        mois = max(0.0, (_d.fromisoformat(str(p1)[:10]) - _d.fromisoformat(str(p0)[:10])).days / 30.4)
    except Exception:
        return ""
    niveau, larg = (("faible", 25) if mois < 6 else ("moyenne", 55) if mois < 18 else ("bonne", 85))
    return ("<div class='carte'><p style='margin:0 0 6px'><b>Ce bilan est-il solide ?</b> Fiabilité : <b>" + niveau + "</b></p>"
            f"<div role='img' aria-label='Fiabilité du bilan : {niveau}' style='height:8px;border-radius:4px;background:var(--line);overflow:hidden;max-width:360px'>"
            f"<i style='display:block;height:100%;width:{larg}%;background:var(--accent)'></i></div>"
            f"<p class='muted' style='margin:8px 0 0'>Il couvre <b>{str(round(mois, 1)).replace('.', ',').removesuffix(',0')} mois</b> de marché ({_e(date_longue(str(p0)[:10]))} → {_e(date_longue(str(p1)[:10]))}, "
            f"{nj} jours de prévisions). Les prévisions faites le même jour ne sont pas indépendantes : une même baisse générale les touche "
            "toutes. Il faut au moins 6 mois, et idéalement plusieurs années, pour juger l'IA en conditions réelles.</p></div>")


def _fourchette_marches_html(D) -> str:
    """Version 134 : la fourchette réelle, actions et cryptos séparées, et de quel côté elle rate."""
    FM = (D or {}).get("fourchette_par_marche") or {}
    if not FM:
        return ""
    morceaux = []
    for nom, lib in (("actions", "actions, ETF et indices"), ("cryptos", "cryptos")):
        x = FM.get(nom)
        if not x:
            continue
        cote = ""
        if x.get("sous") is not None and x["taux"] < .8:
            cote = (f" ; quand elle rate, le prix finit <b>en dessous</b> {round(x['sous'] * 100)} fois sur 100 et au-dessus "
                    f"{round((x.get('dessus') or 0) * 100)} fois sur 100")
        nbt = f"{x['nb']:,}".replace(",", "\u202f")
        morceaux.append(f"<li><b>{lib}</b> : tenue {_taux(x['taux'])} du temps ({nbt} cas){cote}.</li>")
    if not morceaux:
        return ""
    return ("<div class='carte'><p style='margin:0 0 6px'><b>La fourchette, marché par marché</b> (promis : 80 %)</p><ul style='margin:0'>"
            + "".join(morceaux) + "</ul><p class='muted' style='margin:6px 0 0'>Une baisse générale fait sortir beaucoup de titres "
            "de leur fourchette en même temps : c'est ce que corrige la nouvelle méthode testée chaque soir "
            "(<a href='fiche-technique-ia.html'>fiche technique</a>).</p></div>")


LIB_CONF_FAQ = {"faible": "confiance faible", "moyenne": "confiance moyenne", "forte": "confiance forte"}


def _verdict_titre(t, nom):
    """Version 91 : l'avis de l'IA en une phrase, tout en haut de la fiche (ce que cherche le visiteur venu de Google)."""
    if t.get("proba_hausse") is None:
        return ""
    try:
        from .hebdo import avis_ia
        pa, sens, conf = avis_ia(t)
    except Exception:
        return ""
    ch = round((pa if sens > 0 else 1 - pa) * 100)
    cls = "up" if sens > 0 else "down"
    h = (t.get("horizons") or {}).get("30") or {}
    # version 126 : les deux chiffres ne se contredisent plus en silence (« 54 chances » puis « 47 % hausse ») : la barre est présentée comme un 2e calcul
    tri = (f"<p class='v-sur' style='margin-top:10px'>Vu autrement, en comptant aussi le cas « presque stable » :</p><div class='v-tri' role='img' aria-label='Hausse {h['hausse']} %, stable {h['stable']} %, baisse {h['baisse']} %'>"
           f"<i class='h' style='width:{h['hausse']}%'></i><i class='s' style='width:{h['stable']}%'></i><i class='b' style='width:{h['baisse']}%'></i></div>"
           f"<p class='v-leg'><span class='up'>{h['hausse']} % hausse</span><span>{h['stable']} % stable (±{round(h['seuil'] * 100)} %)</span>"
           f"<span class='down'>{h['baisse']} % baisse</span></p>") if h.get("hausse") is not None else ""
    # version 175 : si ce 2e calcul penche dans l'autre sens (« baisse 56 chances » puis « 51 % hausse »), on ne montre plus
    # deux chiffres contradictoires : on dit simplement que l'avis est fragile
    if tri and h.get("baisse") is not None and h["hausse"] != h["baisse"] and (1 if h["hausse"] > h["baisse"] else -1) != sens:
        tri = ("<p class='v-sur' style='margin-top:10px'>⚖ Un 2e calcul de l'IA, qui compte aussi le cas « presque stable », penche "
               "dans l'autre sens : l'avis est fragile, regarde surtout de combien le cours peut bouger.</p>")
    S = t.get("situation") or {}
    alerte = (f"<p class='v-alerte'>⚠ Situation où l'IA est moins fiable : {_e(' ; '.join(S.get('raisons') or []))}.</p>") if S.get("risquee") else ""
    four = ""
    fo, px_, dev_ = t.get("fourchette") or [], t.get("prix"), t.get("devise", "")
    if len(fo) == 2 and px_ and fo[1] > fo[0]:
        pos = max(3, min(97, (px_ - fo[0]) / (fo[1] - fo[0]) * 100))
        four = ("<div class='v-four'><p class='v-sur'>Dans un mois, 8 fois sur 10, le cours devrait être entre :</p>"
                f"<div class='v-axe' aria-hidden='true'><i style='left:{pos:.1f}%'></i></div>"
                f"<p class='v-bornes'><b>{_px(fo[0], dev_)}</b><span>● aujourd'hui {_px(px_, dev_)}</span><b>{_px(fo[1], dev_)}</b></p></div>")
    circ = 2 * 3.14159 * 40
    jauge = (f"<div class='v-jauge' aria-hidden='true'><svg viewBox='0 0 100 100'><circle class='f' cx='50' cy='50' r='40'/>"
             f"<circle class='p' cx='50' cy='50' r='40' stroke-dasharray='{circ * ch / 100:.1f} {circ:.1f}'/></svg>"
             f"<b>{ch}<small>sur 100</small></b></div>")
    return (f"<section class='v-carte v-{cls}' aria-label=\"L'avis de l'IA en une phrase\"><div class='v-haut'>{jauge}<div><p class='v-sur'>L'avis de l'IA pour le mois qui vient</p>"
            f"<p class='v-phrase'>L'IA voit {_e(nom)} <b class='{cls}'>{'à la hausse ↑' if sens > 0 else 'à la baisse ↓'}</b> : "
            f"{ch} chances sur 100.</p><span class='v-conf'>{LIB_CONF_FAQ.get(conf, 'confiance faible').capitalize()}</span></div></div>{four}{tri}{alerte}"
            "<p class='v-note'>Une probabilité testée sur des années jamais vues, pas une certitude ni un conseil.</p></section>")



def _faq_titre(t, nom, date, verdict):
    """Questions que les gens tapent vraiment sur Google, avec des réponses honnêtes tirées des chiffres du jour."""
    dev, p, pf = t["devise"], t.get("proba_hausse"), t.get("perf") or {}
    rq = t.get("risque_prevu") or {}
    _tk = t.get("ticker", "")
    _pl = PLACES_CODES.get(_tk.rsplit(".", 1)[-1].upper()) if "." in _tk else None
    _code = f" ({_pl}: {_e(aff_tk(_tk).split('.')[0])})" if _pl else ""
    faq = [(f"Quel est le cours de {nom} aujourd'hui ?",
            f"Au {_e(date)}, {_e(nom)}{_code} cote <b>{_px(t['prix'], dev)}</b>"
            + (f", soit {_pct(pf['1 mois'])} sur un mois" if pf.get("1 mois") is not None else "") + ". Cours mis à jour automatiquement plusieurs fois par jour.")]
    if p is not None:   # version 68 : toujours un avis (hausse ou baisse) et sa confiance, jamais « impossible à dire »
        from .hebdo import avis_ia
        pa, sens, conf = avis_ia(t)
        ch = round((pa if sens > 0 else 1 - pa) * 100)
        sens_txt = "à la hausse" if sens > 0 else "à la baisse"
        maintenant = datetime.now()
        mois_an = f"{MOIS[maintenant.month - 1]} {maintenant.year}"
        rep = (f"Aujourd'hui, l'IA de {NOM} voit {_e(nom)} <b>{sens_txt}</b> sur un mois ({ch} chances sur 100, {LIB_CONF_FAQ[conf]}). "
               "C'est une probabilité, pas une certitude.")
        faq.append((f"{nom} va-t-il monter le mois prochain ?", rep))
        # version 82 : formulations vues dans Search Console (« l'action renault va-t-elle remonter », « faut il acheter action bayer »)
        if t.get("marche") not in ("crypto", "etf") and not t.get("ticker", "").endswith("-USD"):
            pf1 = pf.get("1 mois")
            faq.append((f"L'action {nom} va-t-elle remonter ?",
                        (f"Sur un mois, {_e(nom)} a fait {_pct(pf1)}. " if pf1 is not None else "")
                        + f"Pour le mois qui vient, l'IA la voit <b>{sens_txt}</b> ({ch} chances sur 100, {LIB_CONF_FAQ[conf]}). "
                        "Une baisse passée ne dit pas à elle seule qu'un rebond va venir : c'est une probabilité, pas une certitude."))
            faq.append((f"Faut-il acheter l'action {nom} ?",
                        f"{NOM} ne donne pas de conseil personnalisé : la réponse dépend de ta situation, de ton horizon et de ce que tu peux perdre. "
                        f"Ce que le site peut dire : l'avis de l'IA à un mois ({sens_txt}, {LIB_CONF_FAQ[conf]}), l'agitation prévue et ses résultats passés sur ce titre, "
                        "affichés plus haut. Ne mets jamais tout ton argent sur une seule action."))
        faq.append((f"Quelle est la prédiction {nom} pour {mois_an} ?",
                    f"Prédiction de l'IA pour {_e(nom)} en {mois_an} : <b>{sens_txt}</b> ({ch} chances sur 100, {LIB_CONF_FAQ[conf]})"
                    + (f", avec une agitation prévue d'environ ±{round(rq['mouvement'] * 100)} % sur un mois" if rq.get("mouvement") else "")
                    + ". La prévision est recalculée automatiquement plusieurs fois par jour."))
    if t.get("proba_marche") is not None:
        pm, ind = t["proba_marche"], t.get("indice_nom") or "son marché"
        faq.append((f"{nom} va-t-il faire mieux que {ind} ?",
                    (f"Les IA penchent {'pour' if pm >= .5 else 'contre'} : {round(pm * 100)} chances sur 100 que {_e(nom)} fasse mieux que {_e(ind)} d'ici un mois (confiance faible). "
                     if t.get("marche_net") is False else
                     f"Les IA donnent <b>{round(pm * 100)} chances sur 100</b> que {_e(nom)} fasse mieux que {_e(ind)} d'ici un mois. ")
                    ))
    # « prévision X 2026 » : une des recherches les plus tapées. Réponse honnête : à un an, personne ne sait ;
    # on donne la prévision à un mois (testée) et l'écart HABITUEL sur un an, tiré de la volatilité (statistique, pas une prévision).
    an = datetime.now().year
    _mo = datetime.now().month
    annees = f"{an}" if _mo < 9 else (f"{an} et {an + 1}" if _mo < 11 else f"{an + 1}")   # version 135 : « prévision X 2027 » dès novembre
    vol = pf.get("volatilité annuelle")
    if vol:
        px0 = t.get("prix")
        bas, haut = (px0 * math.exp(-vol), px0 * math.exp(vol)) if px0 else (None, None)
        faq.append((f"Quelle est la prévision pour {nom} en {annees} ?",
                    f"À un an, personne ne peut prévoir sérieusement ce cours : {NOM} ne prévoit qu'à un mois. "
                    + (f"Pour se faire une idée de l'incertitude : avec sa volatilité actuelle ({_taux(vol)} par an), le prix de {_e(nom)} "
                       f"finit souvent une année entre <b>{_px(bas, dev)}</b> et <b>{_px(haut, dev)}</b> (environ 2 chances sur 3), "
                       "et il peut sortir de cet écart. C'est une mesure du risque, pas une prévision." if bas else "")))
    fv = (t.get("fondamentaux") or {}).get("valeurs") or {}
    dy, per = fv.get("dividendYield"), fv.get("trailingPE")
    if dy is not None:
        faq.append((f"Quel est le dividende de {nom} ?",
                    (f"Le rendement du dividende de {_e(nom)} est d'environ <b>{dy:.2f} %</b> par an au cours actuel".replace(".", ",", 1)
                     + " (source : Yahoo Finance). Un dividende peut baisser ou être supprimé ; il n'est jamais garanti."
                     if dy > 0.05 else f"{_e(nom)} ne verse pas de dividende significatif actuellement (source : Yahoo Finance).")))
    if per is not None and per > 0:
        faq.append((f"Quel est le PER de {nom} ?",
                    f"Le PER de {_e(nom)} sur les 12 derniers mois est d'environ <b>{per:.1f}</b>".replace(".", ",", 1)
                    + " : le marché paie environ " + f"{per:.0f}" + " fois le bénéfice annuel par action. "
                    "Un PER élevé veut dire que le marché attend beaucoup de croissance ; il ne dit pas à lui seul si l'action est chère."))
    if not any(q.startswith("Faut-il acheter") for q, _ in faq):   # version 125 : une seule fois (moins de texte répété d'une fiche à l'autre)
        faq.append((f"Faut-il acheter {nom} ?",
                f"{NOM} ne donne aucun conseil d'achat ou de vente : c'est un projet éducatif. La page montre les chiffres "
                "(chances de hausse, agitation prévue, fourchette de prix) pour aider à comprendre, pas pour décider à ta place. "
                "N'investis que de l'argent que tu peux te permettre de perdre."))
    if rq.get("mouvement"):
        faq.append((f"{nom} est-il risqué ?",
                    f"Pour le mois prochain, l'agitation prévue est d'environ <b>±{round(rq['mouvement'] * 100)} %</b> : "
                    "en général, le prix finira le mois dans cet écart, à la hausse comme à la baisse"
                    + (", ce qui est plus que d'habitude pour ce titre" if (rq.get("habitude") or 1) > 1.25 else
                       ", ce qui est moins que d'habitude pour ce titre" if (rq.get("habitude") or 1) < 0.8 else "") + "."))
    rl = t.get("resultats_le") or (t.get("fondamentaux") or {}).get("resultats_le")
    if rl:
        try:
            rl_txt = datetime.strptime(rl, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError:
            rl_txt = rl
        faq.append((f"Quand {nom} publie-t-il ses résultats ?",
                    f"La prochaine publication de résultats est prévue le <b>{_e(rl_txt)}</b>. Le cours peut beaucoup bouger ce jour-là."))
    return faq


def _page_marche(base, cle, titres, date, csp):
    chemin_page, lib, titre_h1, intro = MARCHES[cle]
    chemin = f"marches/{chemin_page}.html"
    avec = [t for t in titres if t.get("proba_hausse") is not None]
    nets = [t for t in avec if t.get("avis_net") is not False]
    moy = sum(t["proba_hausse"] for t in avec) / len(avec) if avec else None
    lignes = "".join(
        f"<tr><td><a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a>{marque_sur(t)}</td><td class='m'>{_px(t['prix'], t['devise'])}</td>"
        f"<td class='m'>{_pct((t.get('perf') or {}).get('1 mois'))}</td>"
        f"<td class='m'>{'pas d’avis net' if t.get('avis_net') is False else (str(round(t['proba_hausse'] * 100)) + ' %') if t.get('proba_hausse') is not None else '–'}</td>"
        f"<td class='m'>{('±' + str(round(t['risque_prevu']['mouvement'] * 100)) + ' %') if (t.get('risque_prevu') or {}).get('mouvement') else '–'}</td></tr>"
        for t in sorted(titres, key=lambda t: -(t.get("proba_hausse") or 0)))
    tete = (f"<h1>{_e(titre_h1)}</h1><p class='muted'>Mise à jour automatique · cours au {_e(date)}</p><p>{_e(intro)}</p>"
            + (f"<p>Aujourd'hui, les deux IA donnent en moyenne <b>{round(moy * 100)} chances sur 100</b> de hausse à un mois "
               f"pour ces {len(avec)} titres, avec un avis net sur {len(nets)} d'entre eux.</p>" if moy is not None else ""))
    tries = sorted(titres, key=lambda t: -(t.get("proba_hausse") or 0))
    corps = (f"<p class='muted' style='font-size:14px'><a href='../titres.html'>Tous les titres</a> › {_e(lib)}</p>" + tete
             + "<style>" + CSS_TITRES + "</style>" + kpi_titres(resume_titres(titres))   # version 138
             + "<p class='muted' style='font-size:14px;margin:0 0 6px'>Classés du plus haussier au plus baissier selon l'IA. "
             "Flèche avec un simple contour = confiance faible ; petit logo vert = avis sûr sur l'agitation.</p>"
             + liste_titres(tries, "../") +
             "<p class='muted' style='font-size:14px'>« Chances de hausse » : probabilité d'être plus haut dans 20 séances. "
             "« Confiance faible » : les IA hésitent, et dans ces cas-là elles se trompent souvent. "
             "« Agitation prévue » : de combien le prix bouge en général sur un mois, dans un sens ou dans l'autre.</p>"
             + (__import__("bourse_bot.ou_acheter", fromlist=["x"]).securite("marche") + "<style>" + __import__("bourse_bot.ou_acheter", fromlist=["x"]).CSS + "</style>" if cle == "crypto" else "")   # version 166
             + f"<h2>Les autres marchés</h2><ul class='liste'>" + "".join(
                 f"<li><a href='{m[0]}.html'>{_e(m[1])}</a></li>" for k, m in MARCHES.items() if k != cle) + "</ul>")
    desc = f"{titre_h1} : chances de hausse, agitation prévue et analyse de chaque titre, mises à jour chaque jour. Projet éducatif."
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": titre_h1, "description": desc, "inLanguage": "fr-FR",
         "dateModified": datetime.now().isoformat(timespec="seconds")},
        _jsonld_fil(base, [("Tous les titres", "titres.html"), (lib, chemin)])]}
    return chemin, _page(base, f"{titre_h1} | {NOM}", desc, chemin, corps, jsonld, csp)


def _page_robots(base, payload, csp, date):
    """Page publique des mini-robots : leurs règles, leur vrai palmarès et leurs signaux du jour."""
    robots = payload.get("robots") or []
    noms = {t["ticker"]: t["nom"] for t in payload.get("titres", [])}
    lien = lambda tk: f"<a href='titres/{slug(tk)}.html'>{_e(noms.get(tk, aff_tk(tk)))}</a>"
    blocs = []
    for r in robots:
        A, V, b = r.get("achat") or {}, r.get("vente") or {}, r.get("base_hausse")
        bilan = ""
        if A.get("nb", 0) >= 30 and b is not None:
            ecart = A["taux"] - b
            nb = f"{A['nb']:,}".replace(",", "\u202f")
            bilan = (f"<p>Sur tout l'historique, quand il a dit « acheter » ({nb} fois), le prix était plus haut "
                     f"{payload.get('horizon', 20)} séances plus tard <b>{round(A['taux'] * 100)} fois sur 100</b>, contre "
                     f"{round(b * 100)} en achetant au hasard : "
                     + ("un peu mieux que le hasard." if ecart > .01 else "moins bien que le hasard." if ecart < -.01 else "pas mieux que le hasard.")
                     + "</p>")
        if V.get("nb", 0) >= 30 and b is not None:
            bilan += f"<p>Quand il a dit « vendre », le prix a bien baissé {round(V['taux'] * 100)} fois sur 100 (au hasard : {round((1 - b) * 100)}).</p>"
        ach, ven = r["du_jour"]["achat"], r["du_jour"]["vente"]
        jour = (f"<p><b>Aujourd'hui, il achèterait :</b> {', '.join(lien(t) for t in ach[:15])}{' …' if len(ach) > 15 else ''}</p>" if ach else "")
        jour += (f"<p><b>Aujourd'hui, il vendrait :</b> {', '.join(lien(t) for t in ven[:15])}{' …' if len(ven) > 15 else ''}</p>" if ven else "")
        blocs.append(f"<div class='carte'><h2 style='margin-top:0'>{_e(r['nom'])}</h2><p>{_e(r['idee'])}</p>{bilan}"
                     f"{jour or '<p>Aujourd’hui, il ne donne aucun signal.</p>'}</div>")
    corps = (f"<h1>Les mini-robots de Bourse et de crypto</h1><p class='muted'>Mise à jour automatique · cours au {_e(date)}</p>"
             "<p>Neuf stratégies classiques, chacune avec une règle simple et fixe : suivi de tendance, RSI, momentum, cassures, MACD, "
             "Bollinger, cycle du halving… Pour chacune, voici ce qu'elle a vraiment donné sur tout l'historique, comparé à "
             "« acheter au hasard », et ce qu'elle dirait aujourd'hui. Ce sont des outils pour comprendre, pas des conseils.</p>"
             + "".join(blocs))
    desc = "Neuf stratégies classiques de Bourse et de crypto (tendance, RSI, MACD, Bollinger, halving…) : leur vrai palmarès et leurs signaux du jour."
    jsonld = {"@context": "https://schema.org", "@type": "WebPage", "name": "Les mini-robots de Bourse et de crypto",
              "description": desc, "inLanguage": "fr-FR", "dateModified": datetime.now().isoformat(timespec="seconds")}
    return _page(base, f"Stratégies de Bourse testées : les mini-robots | {NOM}", desc, "robots.html", corps, jsonld, csp)


def _image_partage(payload: dict, chemin: str) -> None:
    """Image 1200×630 affichée quand le lien est partagé (WhatsApp, Discord, X…).
    Version 53 : même style que les images des autres pages, avec le nombre de titres du jour."""
    try:
        from .visuels import dessiner
        n = len([t for t in payload.get("titres", []) if t.get("marche") != "tendances"])   # version 92 : même compte que partout
        if dessiner(chemin, "Prévisions bourse et crypto par IA", f"{n} actions, ETF et cryptos · simulateur boursier · outils gratuits", "radar"):
            return
    except Exception:
        pass
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), "#0f1b2d")
    dr = ImageDraw.Draw(img)

    def police(taille, gras=False):
        for nom in (("DejaVuSans-Bold.ttf" if gras else "DejaVuSans.ttf"), ("arialbd.ttf" if gras else "arial.ttf")):
            for dossier in ("/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/", ""):
                try:
                    return ImageFont.truetype(dossier + nom, taille)
                except Exception:
                    continue
        return ImageFont.load_default()
    # radar décoratif
    for r, a in ((260, "#16264a"), (190, "#1a2d57"), (120, "#1f3566")):
        dr.ellipse((W - 330 - r, H / 2 - r, W - 330 + r, H / 2 + r), outline=a, width=3)
    dr.line((W - 330, H / 2, W - 120, H / 2 - 150), fill="#35c27d", width=8)
    dr.ellipse((W - 342, H / 2 - 12, W - 318, H / 2 + 12), fill="#35c27d")
    dr.text((70, 80), NOM, font=police(78, True), fill="#ffffff")
    dr.text((72, 185), "Prévisions à un mois, expliquées simplement", font=police(34), fill="#a9b8d0")
    titres = payload.get("titres", [])
    forts = [t for t in titres if t.get("signal_fort")]
    y = 280
    lignes = [f"{len(titres)} titres analysés · actions FR, US et cryptos",
              (f"{len(forts)} signal fort aujourd'hui" if len(forts) == 1 else
               f"{len(forts)} signaux forts aujourd'hui" if forts else "Signaux forts mesurés sur l'historique"),
              "Graphiques, simulateur, actualités · gratuit"]
    for l in lignes:
        dr.ellipse((72, y + 14, 88, y + 30), fill="#7398ff")
        dr.text((104, y), l, font=police(32), fill="#e4ebf5")
        y += 62
    dr.text((72, H - 70), "Projet éducatif · pas un conseil en investissement", font=police(24), fill="#8c9bb0")
    img.save(chemin, optimize=True)


def _police(taille, gras=False, poids=None):
    from .visuels import _police as _pv   # version 137 : IBM Plex Sans (la police du site)
    return _pv(taille, gras, poids)


def _image_titre(t: dict, chemin: str, date: str) -> bool:
    """Image 1200×630 propre à chaque titre (aperçu quand on partage sa page sur WhatsApp, Discord, X…).
    Version 137 : refaite pour faire plus pro — police du site, fond en dégradé avec halo de la couleur de l'avis,
    graphique dessiné en haute définition (aire en dégradé, quadrillage, point du dernier cours), jauge des chances."""
    try:
        from PIL import Image, ImageDraw
        from . import visuels as _v
    except Exception:
        return False
    try:
        W, H = 1200, 630
        TEXTE, DOUX, PALE, HAUT, BAS, BLEU = "#ffffff", "#b4c2d8", "#8c9bb0", (53, 194, 125), (255, 107, 107), (115, 152, 255)
        sens, chances, conf = 0, None, None
        try:
            from .hebdo import avis_ia
            pa, sens, conf = avis_ia(t)
            if pa is not None:
                chances = round((pa if sens > 0 else 1 - pa) * 100)
        except Exception:
            pa = t.get("proba_hausse")
        coul = HAUT if sens > 0 else BAS if sens < 0 else BLEU
        img = _v.fond(W, H, tuple(int(c * .55) for c in coul))
        dr = ImageDraw.Draw(img, "RGBA")
        hexa = lambda c: "#%02x%02x%02x" % c
        # en-tête : logo, marque, date
        decal = 54 if _v.coller_logo(img, 64, 48, 42) else 0
        dr.text((64 + decal, 52), NOM, font=_police(28, poids="SemiBold"), fill=DOUX)
        dtxt = f"Cours au {date}"
        fd = _police(22, poids="Medium")
        wd = dr.textlength(dtxt, font=fd)
        dr.rounded_rectangle((W - 64 - wd - 32, 50, W - 64, 88), radius=19, fill=(255, 255, 255, 14), outline=(255, 255, 255, 40), width=1)
        dr.text((W - 64 - wd - 16, 56), dtxt, font=fd, fill=DOUX)
        # colonne gauche : nom, symbole, prix, variation
        nom = str(t.get("nom") or t["ticker"])
        for taille in (62, 54, 46, 40):
            fn = _police(taille, poids="Bold")
            if dr.textlength(nom, font=fn) <= 500:
                break
        while dr.textlength(nom, font=fn) > 500 and len(nom) > 4:
            nom = nom[:-2].rstrip() + "…"
        dr.text((64, 118), nom, font=fn, fill=TEXTE)
        tk = aff_tk(t["ticker"])
        ft = _police(22, poids="SemiBold")
        wt = dr.textlength(tk, font=ft)
        y_tk = 118 + int(fn.size * 1.22)
        dr.rounded_rectangle((64, y_tk, 64 + wt + 28, y_tk + 36), radius=8, fill=(115, 152, 255, 40))
        dr.text((78, y_tk + 4), tk, font=ft, fill="#c9d6ff")
        prix = _px(t.get("prix"), t.get("devise", "")).replace("\u202f", " ").replace("\xa0", " ")
        for taille in (76, 66, 58):
            fp = _police(taille, poids="Bold")
            if dr.textlength(prix, font=fp) <= 500:
                break
        dr.text((62, y_tk + 52), prix, font=fp, fill=TEXTE)
        m1 = (t.get("perf") or {}).get("1 mois")
        if m1 is not None:
            c1 = HAUT if m1 >= 0 else BAS
            txt = f"{'↑' if m1 >= 0 else '↓'} {'+' if m1 >= 0 else '−'}{abs(m1) * 100:.1f} % sur un mois".replace(".", ",")
            fm = _police(26, poids="SemiBold")
            wm = dr.textlength(txt, font=fm)
            ym = y_tk + 52 + int(fp.size * 1.18)
            dr.rounded_rectangle((64, ym, 64 + wm + 30, ym + 42), radius=21, fill=c1 + (46,))
            dr.text((79, ym + 6), txt, font=fm, fill=hexa(c1))
        # graphique (dessiné 3 fois plus grand puis réduit : lignes lisses)
        sp = [float(v) for v in (t.get("spark") or []) if v is not None]
        px0, py0, px1, py1 = 600, 112, 1136, 398
        dr.rounded_rectangle((px0, py0, px1, py1), radius=18, fill=(255, 255, 255, 10), outline=(255, 255, 255, 34), width=1)
        if len(sp) >= 5:
            K = 3
            gw, gh = (px1 - px0 - 150) * K, (py1 - py0 - 70) * K   # à droite : la place des prix plus haut / plus bas
            g = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
            gd = ImageDraw.Draw(g)
            lo, hi = min(sp), max(sp)
            et = (hi - lo) or abs(hi) * .01 or 1
            lo, hi = lo - et * .08, hi + et * .08
            m = 16 * K   # marge : le point du dernier cours n'est jamais coupé
            pts = [(m + (gw - 2 * m) * i / (len(sp) - 1), m + (gh - 2 * m) * (1 - (v - lo) / (hi - lo))) for i, v in enumerate(sp)]
            cl = HAUT if sp[-1] >= sp[0] else BAS
            for q in (.25, .5, .75):
                gd.line((0, gh * q, gw, gh * q), fill=(255, 255, 255, 22), width=K)
            masque = Image.new("L", (gw, gh), 0)
            ImageDraw.Draw(masque).polygon(pts + [(gw, gh), (0, gh)], fill=255)
            degrade = Image.new("RGBA", (gw, gh))
            dd = ImageDraw.Draw(degrade)
            for y in range(gh):
                dd.line((0, y, gw, y), fill=cl + (int(95 * (1 - y / gh) ** 1.4),))
            g.paste(degrade, (0, 0), masque)
            gd = ImageDraw.Draw(g)
            gd.line(pts, fill=cl + (255,), width=5 * K, joint="curve")
            x, y = pts[-1]
            gd.ellipse((x - 26, y - 26, x + 26, y + 26), fill=cl + (70,))
            gd.ellipse((x - 13, y - 13, x + 13, y + 13), fill=cl + (255,))
            g = g.resize((gw // K, gh // K), Image.LANCZOS)
            img.paste(g, (px0 + 20, py0 + 22), g)
            dr = ImageDraw.Draw(img, "RGBA")
            fl = _police(19, poids="Medium")
            dr.text((px0 + 22, py1 - 38), "3 derniers mois", font=fl, fill=PALE)
            for lib, v, yy in (("plus haut", max(sp), py0 + 24), ("plus bas", min(sp), py1 - 92), ("dernier", sp[-1], None)):
                tv = _px(v, t.get("devise", "")).replace("\u202f", " ").replace("\xa0", " ")
                if yy is None:
                    continue
                dr.text((px1 - 22 - dr.textlength(tv, font=fl), yy), tv, font=_police(19, poids="SemiBold"), fill=DOUX)
                dr.text((px1 - 22 - dr.textlength(lib, font=fl), yy + 24), lib, font=fl, fill=PALE)
        # bandeau de l'avis de l'IA, avec la jauge des chances de hausse
        by0, by1 = 428, 552
        dr.rounded_rectangle((64, by0, W - 64, by1), radius=20, fill=(255, 255, 255, 12), outline=coul + (110,), width=2)
        dr.text((92, by0 + 16), "L'AVIS DE L'IA POUR LE MOIS QUI VIENT", font=_police(18, poids="SemiBold"), fill=PALE)
        if chances is not None:
            av = f"{'Hausse ↑' if sens > 0 else 'Baisse ↓'}  {chances} chances sur 100"
            dr.text((92, by0 + 44), av, font=_police(40, poids="Bold"), fill=hexa(coul))
            rq = t.get("risque_prevu") or {}
            bas_txt = " · ".join(x for x in ((f"Confiance {conf}" if conf else ""),
                                              (f"agitation prévue ±{round(rq['mouvement'] * 100)} % sur un mois" if rq.get("mouvement") else "")) if x)
            if bas_txt:
                dr.text((92, by0 + 94), bas_txt[:1].upper() + bas_txt[1:], font=_police(20, poids="Medium"), fill=DOUX)
            # jauge 0-100 (chances de hausse), repère à 50
            jx0, jx1, jy = 760, W - 96, by0 + 50
            for x in range(jx0, jx1):
                k = (x - jx0) / (jx1 - jx0)
                c = tuple(int(BAS[i] + (HAUT[i] - BAS[i]) * k) for i in range(3))
                dr.line((x, jy, x, jy + 12), fill=c + (120,))
            dr.line(((jx0 + jx1) / 2, jy - 8, (jx0 + jx1) / 2, jy + 20), fill=(255, 255, 255, 120), width=2)
            if pa is not None:
                mx = jx0 + (jx1 - jx0) * float(pa)
                dr.ellipse((mx - 13, jy - 7, mx + 13, jy + 19), fill=TEXTE, outline=hexa(coul), width=4)
            fj = _police(17, poids="Medium")
            dr.text((jx0, jy + 26), "baisse", font=fj, fill=PALE)
            dr.text(((jx0 + jx1) / 2 - dr.textlength("50/50", font=fj) / 2, jy + 26), "50/50", font=fj, fill=PALE)
            dr.text((jx1 - dr.textlength("hausse", font=fj), jy + 26), "hausse", font=fj, fill=PALE)
        # pied
        dr.text((64, H - 52), "Projet éducatif · pas un conseil en investissement", font=_police(19), fill=PALE)
        a = _v.adresse()
        if a:
            fs = _police(22, poids="Bold")
            wa = dr.textlength(a, font=fs)
            dr.rounded_rectangle((W - 64 - wa - 34, H - 60, W - 64, H - 22), radius=19, fill=hexa(HAUT))
            dr.text((W - 64 - wa - 17, H - 56), a, font=fs, fill="#0b1426")
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        img.convert("RGB").save(chemin, optimize=True)
        return True
    except Exception as e:
        print(f"Image de partage {t.get('ticker')} : {e}")
        return False


ICONE_SVG = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><defs><linearGradient id='rbf' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#1c3576'/><stop offset='1' stop-color='#0a1330'/></linearGradient><linearGradient id='rbl' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#86a8ff'/><stop offset='1' stop-color='#44e09c'/></linearGradient><linearGradient id='rbs' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='#44e09c' stop-opacity='0'/><stop offset='1' stop-color='#44e09c' stop-opacity='.85'/></linearGradient></defs><rect width='64' height='64' rx='15' fill='url(#rbf)'/><circle cx='30.0' cy='35.0' r='22.00' fill='none' stroke='#86a8ff' stroke-opacity='.28' stroke-width='2.00'/><circle cx='30.0' cy='35.0' r='12.50' fill='none' stroke='#86a8ff' stroke-opacity='.18' stroke-width='2.00'/><path d='M19.67 15.58 A22.00 22.00 0 0 1 42.3 16.76' fill='none' stroke='url(#rbs)' stroke-width='3.20' stroke-linecap='round'/><polyline points='9.0,47.0 18.0,39.5 26.0,42.5 34.5,31.0 40.5,33.5 44.72,18.65' fill='none' stroke='url(#rbl)' stroke-width='5.00' stroke-linecap='round' stroke-linejoin='round'/><circle cx='44.72' cy='18.65' r='8.00' fill='#44e09c' fill-opacity='.2'/><circle cx='44.72' cy='18.65' r='4.50' fill='#44e09c'/></svg>"   # version 63 : nouveau logo (le radar repère le marché)


def _icones(dossier: str) -> None:
    """Icône du site (onglet, résultats Google, écran d'accueil du téléphone) : vrais fichiers, lisibles par Google
    (une icône intégrée en « data: » n'est pas reprise dans les résultats de recherche)."""
    with open(os.path.join(dossier, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(ICONE_SVG)
    # version 63 : icônes dessinées à l'avance (rendu exact du logo), copiées telles quelles
    import shutil
    pret = os.path.join(os.path.dirname(__file__), "vendor", "icones")
    fichiers = ["favicon.ico", "icone-48.png", "icone-96.png", "icone-180.png", "icone-192.png", "icone-512.png", "maskable-512.png"]
    if all(os.path.exists(os.path.join(pret, f)) for f in fichiers):
        for f in fichiers:
            shutil.copyfile(os.path.join(pret, f), os.path.join(dossier, f))
        return
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return
    T = 1024                       # dessin en grand puis réduction : bords lisses
    k = T / 64
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    fond = Image.new("RGBA", (T, T))
    fd = ImageDraw.Draw(fond)
    for y in range(T):             # dégradé diagonal simplifié (vertical)
        t = y / T
        fd.line((0, y, T, y), fill=(int(0x16 + (0x0b - 0x16) * t), int(0x29 + (0x14 - 0x29) * t), int(0x4a + (0x24 - 0x4a) * t), 255))
    masque = Image.new("L", (T, T), 0)
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, T - 1, T - 1), radius=int(14 * k), fill=255)
    img.paste(fond, (0, 0), masque)
    dr = ImageDraw.Draw(img, "RGBA")
    c = 32 * k
    for r, w, a in ((21, 2.5, 230), (12, 2, 140)):
        dr.ellipse((c - r * k, c - r * k, c + r * k, c + r * k), outline=(0x73, 0x98, 0xff, a), width=int(w * k))
    dr.pieslice((c - 21 * k, c - 21 * k, c + 21 * k, c + 21 * k), start=-69, end=-31, fill=(0x35, 0xc2, 0x7d, 90))
    dr.line((c, c, 50 * k, 21 * k), fill=(0x35, 0xc2, 0x7d, 255), width=int(4 * k))
    dr.ellipse((50 * k - 2 * k, 21 * k - 2 * k, 50 * k + 2 * k, 21 * k + 2 * k), fill=(0x35, 0xc2, 0x7d, 255))
    dr.ellipse((c - 4 * k, c - 4 * k, c + 4 * k, c + 4 * k), fill=(0x35, 0xc2, 0x7d, 255))
    dr.ellipse((22 * k - 2.6 * k, 41 * k - 2.6 * k, 22 * k + 2.6 * k, 41 * k + 2.6 * k), fill=(0xff, 0xd1, 0x66, 255))
    for taille in (48, 96, 180, 192, 512):
        petit = img.resize((taille, taille), Image.LANCZOS)
        if taille in (180, 192, 512):   # écran d'accueil du téléphone : fond plein, sans transparence
            plein = Image.new("RGB", (taille, taille), "#0b1424")
            plein.paste(petit, (0, 0), petit)
            petit = plein
        petit.save(os.path.join(dossier, f"icone-{taille}.png"), optimize=True)
    img.resize((48, 48), Image.LANCZOS).save(os.path.join(dossier, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])


def liens_icones(prefixe: str = "") -> str:
    # version 93 : Google montre encore un globe gris à la place du logo. On met d'abord une image PNG carrée de 192 px
    # (multiple de 48, ce que Google recommande), puis les autres formats pour les navigateurs.
    return (f'<link rel="icon" type="image/png" sizes="192x192" href="{prefixe}icone-192.png">\n'
            f'<link rel="icon" type="image/png" sizes="96x96" href="{prefixe}icone-96.png">\n'
            f'<link rel="icon" href="{prefixe}favicon.ico" sizes="48x48">\n'
            f'<link rel="icon" href="{prefixe}favicon.svg" type="image/svg+xml">')


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]


def date_longue(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def _avis_du_jour(payload):
    try:
        from .hebdo import avis_du_jour
        return avis_du_jour(payload)
    except Exception:
        return []


def resume_du_jour(payload: dict) -> dict:
    """Ce qu'il faut retenir de la journée (archivé chaque soir dans historique/points/)."""
    titres = [t for t in payload.get("titres", []) if t.get("marche") != "tendances"]
    avec_var = [t for t in titres if (t.get("perf") or {}).get("1 jour") is not None]
    avec_var.sort(key=lambda t: t["perf"]["1 jour"], reverse=True)
    garde = lambda t: {"ticker": t["ticker"], "nom": t["nom"], "var": t["perf"]["1 jour"],
                       "prix": t["prix"], "devise": t["devise"], "proba": t.get("proba_hausse")}
    au200 = [t for t in titres if t.get("au_dessus_200") is not None]
    return {
        "date": payload.get("date_donnees"),
        "indices": [{"nom": i["nom"], "prix": i["prix"], "var": i["var_jour"], "devise": i["devise"]}
                    for i in payload.get("indices", [])],
        "hausses": [garde(t) for t in avec_var[:5]],
        "baisses": [garde(t) for t in avec_var[-5:][::-1]],
        "forts": [garde(t) for t in titres if t.get("signal_fort")][:8],
        "largeur": (sum(t["au_dessus_200"] for t in au200) / len(au200)) if au200 else None,
        "contexte": [{"nom": c["nom"], "valeur": c["valeur"], "unite": c["unite"]} for c in payload.get("contexte", [])],
        "actus": list({a["titre"]: {"titre": a["titre"], "url": a["url"], "source": a.get("source", "")}
                       for a in payload.get("actus_marche", [])}.values())[:5],
        # version 65 : les avis sûrs du soir, vérifiés en public 20 séances plus tard (avis-surs-verifies.html)
        "surs": _avis_du_jour(payload),
        # version 70 : le ton des actus et l'avis de l'IA de chaque titre, archivés chaque soir. Dans quelques mois, on pourra
        # mesurer honnêtement (sur des jours que l'IA n'a pas vus) si le ton des actus aide à prévoir, avant de l'ajouter au calcul.
        "actus_ton": [[t["ticker"], round(t["tonalite"], 3), len(t.get("actus") or []), (round(t["proba_hausse"], 3) if t.get("proba_hausse") is not None else None)]
                      for t in titres if isinstance(t.get("tonalite"), (int, float)) and t["tonalite"] == t["tonalite"]],
    }


def archiver_point(payload: dict) -> None:
    """Le soir, enregistre le point du jour dans l'historique (gardé d'une mise à jour à l'autre)."""
    r = resume_du_jour(payload)
    if not r["date"]:
        return
    dossier = os.path.join(config.DOSSIER_HISTORIQUE, "points")
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, f"{r['date']}.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, separators=(",", ":"), default=lambda v: None)


def _semaine_id(d: datetime) -> str:
    a, s, _ = d.isocalendar()
    return f"{a}-S{s:02d}"


def archiver_semaine(payload: dict) -> None:
    """Le soir, met à jour le résumé de la semaine en cours (le dernier soir de la semaine fait foi)."""
    titres = [t for t in payload.get("titres", []) if t.get("marche") != "tendances" and (t.get("perf") or {}).get("1 semaine") is not None]
    if len(titres) < 10:
        return
    now = datetime.now()
    indices = []
    for i in payload.get("indices") or []:
        sp = [v for v in (i.get("spark") or []) if v]
        if len(sp) >= 6:
            indices.append({"nom": i.get("nom"), "var": sp[-1] / sp[-6] - 1, "prix": i.get("prix"), "devise": i.get("devise", "")})
    garde = lambda t: {"ticker": t["ticker"], "nom": t["nom"], "var": t["perf"]["1 semaine"], "prix": t["prix"], "devise": t["devise"]}
    tri = sorted(titres, key=lambda t: t["perf"]["1 semaine"], reverse=True)
    agites = sorted([t for t in titres if (t.get("risque_prevu") or {}).get("mouvement")], key=lambda t: -t["risque_prevu"]["mouvement"])
    r = {"semaine": _semaine_id(now), "date": now.strftime("%Y-%m-%d"),
         "indices": indices, "hausses": [garde(t) for t in tri[:5]], "baisses": [garde(t) for t in tri[-5:][::-1]],
         "agites": [{"ticker": t["ticker"], "nom": t["nom"], "mouvement": t["risque_prevu"]["mouvement"]} for t in agites[:5]],
         "part_hausse": sum(t["perf"]["1 semaine"] > 0 for t in titres) / len(titres), "nb": len(titres),
         "tres_surs": [{"ticker": t["ticker"], "nom": t["nom"], "sens": 1 if t["risque_prevu"]["recent"] > 1 else -1}
                       for t in sorted((t for t in titres if (t.get("risque_prevu") or {}).get("tres_sur") and t["risque_prevu"].get("recent")),
                                       key=lambda t: -abs(math.log(t["risque_prevu"]["recent"])))][:12]}
    dossier = os.path.join(config.DOSSIER_HISTORIQUE, "semaines")
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, f"{r['semaine']}.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, separators=(",", ":"), default=lambda v: None)


def _pages_semaines(base, dossier, csp, titres=None, verif=None):
    """La semaine en Bourse (version 65 : résumé rédigé, graphiques, avis très sûrs, verdicts de la semaine,
    et une adresse fixe « bourse-cette-semaine.html » qui montre toujours la dernière semaine)."""
    from .hebdo import barres
    src = os.path.join(config.DOSSIER_HISTORIQUE, "semaines")
    os.makedirs(src, exist_ok=True)
    semaines = {}
    for nom in sorted(os.listdir(src))[-104:]:
        try:
            with open(os.path.join(src, nom), encoding="utf-8") as f:
                r = json.load(f)
            semaines[r["semaine"]] = r
        except Exception:
            continue
    if not semaines:   # version 67 : l'adresse fixe existe toujours (elle est dans le menu de chaque page)
        with open(os.path.join(dossier, "bourse-cette-semaine.html"), "w", encoding="utf-8") as f:
            f.write(_page(base, f"La Bourse cette semaine : résumé et prévisions | {NOM}",
                          "Le résumé de la semaine en Bourse : indices, plus fortes hausses et baisses, avis de l'IA.",
                          "bourse-cette-semaine.html",
                          "<h1>La Bourse cette semaine</h1><p>Le premier résumé de la semaine sera publié automatiquement ce soir, "
                          "après la clôture des marchés.</p><p><a class='btn' href='point.html'>Le point du jour</a></p>", csp=csp))
        return ["bourse-cette-semaine.html"]
    os.makedirs(os.path.join(dossier, "semaine"), exist_ok=True)
    ids = sorted(semaines)
    faits = []
    verdicts = (verif or {}).get("faits") or []

    def lundi_dimanche(sid):
        a, s_ = sid.split("-S")
        lu = datetime.fromisocalendar(int(a), int(s_), 1)
        di = datetime.fromisocalendar(int(a), int(s_), 7)
        return f"du {lu.day}{'er' if lu.day == 1 else ''} {MOIS[lu.month - 1]} au {di.day}{'er' if di.day == 1 else ''} {MOIS[di.month - 1]} {di.year}"

    def phrase_indices(ind):
        if not ind:
            return ""
        mot = lambda v: "gagné" if v > 0 else "perdu"
        bouts = [f"le {i['nom']} a {mot(i['var'])} {abs(i['var']) * 100:.1f} %".replace(".", ",") for i in ind[:4] if i.get("var") is not None]
        if not bouts:
            return ""
        txt = ", ".join(bouts[:-1]) + (" et " if len(bouts) > 1 else "") + bouts[-1]
        return txt[:1].upper() + txt[1:] + "."

    def corps_semaine(sid, r, prefixe, n):
        h1 = f"La Bourse cette semaine : semaine {int(sid.split('-S')[1])}, {lundi_dimanche(sid)}"
        ph = r.get("part_hausse") or 0
        lien = lambda t: f"<a href='{prefixe}titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a>"
        h = (r.get("hausses") or [None])[0]
        b = (r.get("baisses") or [None])[0]
        texte = (f"<p>{_e(phrase_indices(r.get('indices')))} Sur les {r.get('nb', 0)} titres suivis, <b>{round(ph * 100)} %</b> "
                 f"ont fini la semaine en hausse : une semaine {'plutôt favorable' if ph >= .6 else 'plutôt difficile' if ph < .4 else 'mitigée'}."
                 + (f" La plus forte hausse est pour {lien(h)} ({_pct(h['var'])})" if h else "")
                 + (f", la plus forte baisse pour {lien(b)} ({_pct(b['var'])})." if b else ".") + "</p>")
        corps = (f"<p class='muted'><a href='{prefixe}semaines.html'>Toutes les semaines</a></p><h1>{_e(h1)}</h1>"
                 f"<p class='muted'>Résumé établi le {_e(date_longue(r['date']))}, automatiquement.</p>{texte}")
        if r.get("indices"):
            corps += barres([(_e(i["nom"]), i.get("var")) for i in r["indices"]], titre="Les grands indices sur la semaine")
        mouv = [(lien(t), t["var"]) for t in (r.get("hausses") or [])] + [(lien(t), t["var"]) for t in reversed(r.get("baisses") or [])]
        corps += barres(mouv, titre="Plus fortes hausses et baisses de la semaine",
                        note="Parmi les actions, ETF et cryptos suivis par le radar.")
        if r.get("tres_surs"):
            corps += ("<h2>Les avis très sûrs de l'IA en fin de semaine</h2><p>Les titres pour lesquels l'IA voit, avec une "
                      "grande marge, un mois prochain différent des dernières semaines. Ils seront "
                      f"<a href='{prefixe}avis-surs-verifies.html'>vérifiés en public</a> dans 20 séances.</p><ul>"
                      + "".join(f"<li>{lien(t)} : {'plus agité' if t['sens'] > 0 else 'plus calme'} que ces dernières semaines</li>"
                                for t in r["tres_surs"]) + "</ul>")
        if r.get("agites"):
            corps += barres([(lien(t), t["mouvement"]) for t in r["agites"]],
                            fmt=lambda v: f"±{round(v * 100)} %", titre="Les plus agités prévus pour le mois qui vient",
                            note="L'ampleur de mouvement typique prévue par l'IA, dans un sens ou dans l'autre.", neutre=True)
        # verdicts arrivés à leur terme pendant cette semaine
        a_, s_ = sid.split("-S")
        lu = datetime.fromisocalendar(int(a_), int(s_), 1).strftime("%Y-%m-%d")
        di = datetime.fromisocalendar(int(a_), int(s_), 7).strftime("%Y-%m-%d")
        vs = [v for v in verdicts if lu <= v["fin"] <= di]
        if vs:
            k = sum(v["juste"] for v in vs)
            corps += (f"<h2>Les avis de l'IA vérifiés cette semaine</h2><p><b>{k} avis justes sur {len(vs)}</b> "
                      f"({round(k / len(vs) * 100)} %), pour des avis donnés il y a environ un mois. "
                      f"<a href='{prefixe}avis-surs-verifies.html'>Le détail, avis par avis</a>.</p>")
        prec, suiv = (ids[n - 1] if n else None), (ids[n + 1] if n + 1 < len(ids) else None)
        corps += ("<p style='display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap'>"
                  + (f"<a href='{prefixe}semaine/{prec}.html'>← Semaine précédente</a>" if prec else "<span></span>")
                  + (f"<a href='{prefixe}semaine/{suiv}.html'>Semaine suivante →</a>" if suiv else f"<a href='{prefixe}point.html'>Le point du jour →</a>") + "</p>"
                  f"<p>Pour aller plus loin : <a href='{prefixe}themes.html'>les actions par thème</a>, "
                  f"<a href='{prefixe}classements.html'>les classements du jour</a>.</p>"
                  "<p class='muted'>Résumé automatique, projet éducatif : pas un conseil en investissement.</p>")
        return h1, corps

    for n, sid in enumerate(ids):
        r = semaines[sid]
        h1, corps = corps_semaine(sid, r, "../", n)
        chemin = f"semaine/{sid}.html"
        desc = desc_courte(f"{h1}. {phrase_indices(r.get('indices'))} Hausses, baisses et avis de l'IA.")
        jsonld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": h1[:110], "datePublished": r["date"],
                  "dateModified": r["date"], "inLanguage": "fr-FR", "isAccessibleForFree": True,
                  "author": {"@type": "Organization", "name": NOM}, "publisher": {"@type": "Organization", "name": NOM}}
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(_page(base, f"Bourse semaine {int(sid.split('-S')[1])} ({sid.split('-S')[0]}) : le résumé | {NOM}", desc, chemin, corps, jsonld, csp))
        faits.append(chemin)
    # l'adresse fixe : toujours la dernière semaine (c'est elle qui peut monter sur « bourse cette semaine »)
    sid = ids[-1]
    r = semaines[sid]
    h1, corps = corps_semaine(sid, r, "", len(ids) - 1)
    corps = corps.replace(f"<a href='semaine/{sid}.html'>", "<a href='semaines.html'>")
    with open(os.path.join(dossier, "bourse-cette-semaine.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"La Bourse cette semaine : résumé et prévisions | {NOM}",
                      desc_courte(f"Ce qu'il faut retenir de la semaine en Bourse ({lundi_dimanche(sid)}) : "
                                  f"{phrase_indices(r.get('indices'))}"), "bourse-cette-semaine.html", corps,
                      {"@context": "https://schema.org", "@type": "NewsArticle", "headline": h1[:110], "datePublished": r["date"],
                       "dateModified": r["date"], "inLanguage": "fr-FR", "author": {"@type": "Organization", "name": NOM}}, csp))
    faits.append("bourse-cette-semaine.html")
    corps = ("<h1>La semaine en Bourse</h1><p class='muted'>Chaque semaine, le résumé des marchés suivis par le radar.</p>"
             "<p><a class='btn' href='bourse-cette-semaine.html'>La semaine en cours</a></p><ul class='liste'>"
             + "".join(f"<li><a href='semaine/{s_}.html'>Semaine {int(s_.split('-S')[1])} : {lundi_dimanche(s_)}</a></li>" for s_ in reversed(ids)) + "</ul>")
    with open(os.path.join(dossier, "semaines.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"La semaine en Bourse : résumés hebdomadaires | {NOM}",
                      "Chaque semaine : indices, plus fortes hausses et baisses, et les titres les plus agités prévus par l'IA.",
                      "semaines.html", corps, csp=csp))
    return faits + ["semaines.html"]


def _image_point(r: dict, chemin: str) -> bool:
    """Grande image paysage (1200×630) du point du jour : Google Discover met en avant les pages qui en ont une."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return False
    try:
        W, H = 1200, 630
        img = Image.new("RGB", (W, H), "#0f1b2d")
        dr = ImageDraw.Draw(img)
        dr.text((60, 50), NOM, font=_police(30, True), fill="#a9b8d0")
        dr.text((60, 100), f"Bourse du {date_longue(r['date'])}", font=_police(60, True), fill="#ffffff")
        y = 210
        for i in (r.get("indices") or [])[:4]:
            v = i.get("var")
            if v is None:
                continue
            dr.text((60, y), str(i.get("nom", "")), font=_police(36), fill="#e4ebf5")
            dr.text((700, y), f"{'+' if v >= 0 else '−'}{abs(v) * 100:.2f} %".replace(".", ","), font=_police(36, True),
                    fill="#35c27d" if v >= 0 else "#ff6b6b")
            y += 64
        h = (r.get("hausses") or [None])[0]
        if h:
            dr.text((60, y + 20), f"Plus forte hausse : {h['nom'][:24]} {'+' if h['var'] >= 0 else '−'}{abs(h['var']) * 100:.1f} %".replace(".", ","),
                    font=_police(30), fill="#e4ebf5")
        dr.text((60, H - 56), "Projet éducatif · pas un conseil en investissement", font=_police(22), fill="#8c9bb0")
        from . import visuels as _v
        _v.signer(dr, W, H, _police, H - 80)
        img.save(chemin)
        return True
    except Exception:
        return False


def _svg_calibration(L, titre) -> str:
    """Version 164 : le diagramme de calibration. Chaque point = une tranche annoncée (en bas) et la part qui a vraiment
    monté (à gauche) ; sur la diagonale, l'IA dit vrai. Taille du point = nombre de cas. Seules les tranches d'au moins 20 cas."""
    pts = []
    for c in L:
        nums = [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", str(c.get("tranche", "")).replace(",", "."))]
        if c.get("nb", 0) < 20 or c.get("taux_hausse") is None or not nums:
            continue
        pts.append((sum(nums[:2]) / len(nums[:2]) / 100, c["taux_hausse"], c["nb"]))
    if len(pts) < 2:
        return ""
    W = H = 300
    m = 40
    import math
    vals = [v for a, b, _ in pts for v in (a, b)]
    lo = max(0.0, math.floor((min(vals) - .05) * 10) / 10)
    hi = min(1.0, math.ceil((max(vals) + .05) * 10) / 10)
    X = lambda v: m + (W - m - 22) * (v - lo) / (hi - lo)
    Y = lambda v: H - m - (H - m - 14) * (v - lo) / (hi - lo)
    nmax = max(p[2] for p in pts)
    pas = [round(lo + k * .1, 1) for k in range(int(round((hi - lo) * 10)) + 1)]
    g = "".join(f"<line x1='{X(v):.0f}' x2='{X(v):.0f}' y1='{Y(lo):.0f}' y2='{Y(hi):.0f}' class='cal-g'/>"
                f"<line y1='{Y(v):.0f}' y2='{Y(v):.0f}' x1='{X(lo):.0f}' x2='{X(hi):.0f}' class='cal-g'/>"
                f"<text x='{X(v):.0f}' y='{H - m + 16}' text-anchor='middle' class='cal-t'>{round(v * 100)} %</text>"
                f"<text x='{m - 6}' y='{Y(v) + 4:.0f}' text-anchor='end' class='cal-t'>{round(v * 100)} %</text>" for v in pas)
    rond = "".join(f"<circle cx='{X(a):.1f}' cy='{Y(b):.1f}' r='{4 + 9 * (n / nmax) ** .5:.1f}' class='cal-p'><title>Annoncé ≈ {round(a * 100)} % : "
                   f"monté {round(b * 100)} % des fois ({n} cas)</title></circle>" for a, b, n in pts)
    return (f"<figure class='cal'><svg viewBox='0 0 {W} {H}' role='img' aria-label='Calibration ({_e(titre)}) : probabilité annoncée contre fréquence réelle de hausse'>"
            f"{g}<line x1='{X(lo):.0f}' y1='{Y(lo):.0f}' x2='{X(hi):.0f}' y2='{Y(hi):.0f}' class='cal-d'/>{rond}"
            f"<text x='{X((lo + hi) / 2):.0f}' y='{H - 4}' text-anchor='middle' class='cal-t'>chances de hausse annoncées</text>"
            f"<text transform='translate(11,{Y((lo + hi) / 2):.0f}) rotate(-90)' text-anchor='middle' class='cal-t'>a vraiment monté</text></svg>"
            "<figcaption class='muted'>Sur la diagonale, l'IA dit vrai. Au-dessus, elle était trop prudente ; en dessous, trop optimiste. "
            "Plus le point est gros, plus il y a de cas.</figcaption></figure>"
            "<style>.cal{max-width:340px;margin:8px 0 14px}.cal svg{width:100%;height:auto}.cal-g{stroke:var(--line);stroke-width:1}"
            ".cal-d{stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 5}.cal-p{fill:var(--accent);fill-opacity:.55;stroke:var(--accent);stroke-width:1.5}"
            ".cal-t{fill:var(--muted);font-size:11px}.cal figcaption{font-size:13.5px}</style>")


def _nom_indice(i) -> str:
    """Version 163 : les anciens points stockaient « S&P 500 » avec le prix de l'ETF SPY (≈ 690 $) : on le précise."""
    nom = str(i.get("nom") or "")
    if nom in ("S&P 500", "Nasdaq 100") and (i.get("prix") or 0) < 3000:
        return nom + " (ETF)"
    return nom


def _pct_txt(v) -> str:
    """Variation en texte brut pour une description (« +4,2 % »)."""
    return (f"{v * 100:+.1f} %").replace(".", ",").replace("-", "−")


def _page_point(base, r, csp, precedent, suivant, image="partage.png"):
    dl = date_longue(r["date"])
    largeur = r.get("largeur")
    humeur = ("plutôt optimiste" if largeur is not None and largeur >= .6 else
              "plutôt prudent" if largeur is not None and largeur < .4 else "mitigé")
    li = lambda t: (f"<li><a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> "
                    f"{_pct(t['var'])} <span class='muted'>({_px(t['prix'], t['devise'])})</span></li>")
    _jsem = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")[datetime.strptime(r["date"], "%Y-%m-%d").weekday()]
    corps = (f"<p class='muted'>Le point du radar</p><h1>Bourse du {_jsem} {dl} : ce qu'il faut retenir</h1>"
             f"<p>Climat du marché : <b>{humeur}</b>"
             + (f" ({round(largeur * 100)} % des titres suivis sont au-dessus de leur moyenne 200 jours)." if largeur is not None else ".")
             + "</p>")
    if r.get("indices"):
        corps += ("<h2>Les grands indices</h2><div class='carte grille'>"
                  + "".join(f"<div class='k'><b>{_px(i['prix'], i['devise'])}</b><span>{_e(_nom_indice(i))} {_pct(i['var'])}</span></div>" for i in r["indices"])
                  + "</div>")
    if r.get("hausses"):
        corps += "<h2>Actions vedettes du jour : plus fortes hausses</h2><ul>" + "".join(li(t) for t in r["hausses"]) + "</ul>"
    if r.get("baisses"):
        corps += "<h2>Plus fortes baisses</h2><ul>" + "".join(li(t) for t in r["baisses"]) + "</ul>"
    corps += "<h2>Signaux forts de l'IA ce jour-là</h2>"
    corps += ("<ul>" + "".join(f"<li><a href='../titres/{slug(t['ticker'])}.html'>{_e(t['nom'])}</a> : "
                               f"{round((t.get('proba') or 0) * 10)} chances sur 10 de hausse à un mois</li>" for t in r["forts"]) + "</ul>"
              if r.get("forts") else "<p>Aucun signal fort : les conditions n'étaient pas réunies.</p>")
    if r.get("contexte"):
        corps += "<h2>Contexte</h2><ul>" + "".join(
            f"<li>{_e(c['nom'])} : <span class='m'>{c['valeur']:.2f}</span> {_e(c['unite'])}</li>".replace(".", ",", 1) for c in r["contexte"]) + "</ul>"
    if r.get("actus"):
        corps += "<h2>Dans l'actualité</h2><ul>" + "".join(
            f"<li><a href='{_e(a['url'])}' rel='noopener noreferrer nofollow' target='_blank'>{_e(a['titre'])}</a> <span class='muted'>({_e(a['source'])})</span></li>"
            for a in r["actus"] if str(a.get("url", "")).startswith("http")) + "</ul>"
    corps += ("<p style='display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap'>"
              + (f"<a href='{precedent}.html'>← {date_longue(precedent)}</a>" if precedent else "<span></span>")
              + (f"<a href='{suivant}.html'>{date_longue(suivant)} →</a>" if suivant else "<a href='../index.html'>Prévisions du jour →</a>")
              + "</p>")
    # version 162 : sur Bing, beaucoup de recherches portent le jour et la date (« prédiction du marché boursier lundi
    # 14 décembre 2026 », « actions vedettes 2026-12-11 ») : le titre reprend le jour de la semaine, les indices réellement
    # présents dans le point, et la description cite les vraies plus fortes hausse et baisse du jour.
    _jours = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
    jsem = _jours[datetime.strptime(r["date"], "%Y-%m-%d").weekday()]
    noms_ind = [str(i.get("nom") or "").replace(" (ETF)", "") for i in (r.get("indices") or []) if i.get("nom")]
    ind_txt = ", ".join(noms_ind[:3]) if noms_ind else "CAC 40, S&P 500, Bitcoin"
    titre = f"Bourse du {jsem} {dl} : {ind_txt} et actions du jour | {NOM}"
    if len(titre) - len(f" | {NOM}") > 65:   # version 168 : Google coupe vers 60-65 caractères ; sans le jour de la semaine (gardé dans le grand titre), avec les 2 indices les plus cherchés
        titre = f"Bourse du {dl} : {', '.join([n for n in noms_ind if 'Stoxx' not in n][:2]) or 'CAC 40, S&P 500'} et actions du jour"
    _h0 = (r.get("hausses") or [None])[0]
    _b0 = (r.get("baisses") or [None])[0]
    _vedettes = ""
    if _h0 and _h0.get("var") is not None:
        _vedettes += f" Plus forte hausse : {_h0['nom']} ({_pct_txt(_h0['var'])})."
    if _b0 and _b0.get("var") is not None:
        _vedettes += f" Plus forte baisse : {_b0['nom']} ({_pct_txt(_b0['var'])})."
    desc = (f"Bourse du {jsem} {dl} : ce qu'il faut retenir des marchés, climat {humeur}.{_vedettes}"
            " Indices, actions vedettes, signaux de l'IA et actualités.")
    chemin = f"point/{r['date']}.html"
    jsonld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": f"Bourse du {jsem} {dl} : ce qu'il faut retenir", "dateModified": r["date"],
              "datePublished": r["date"], "inLanguage": "fr-FR", "isAccessibleForFree": True,
              "author": {"@type": "Organization", "name": NOM}}
    if image != "partage.png":
        jsonld["image"] = (base + image) if base else image
    return chemin, _page(base, titre, desc, chemin, corps, jsonld, csp, image=image)


def _maillage(dossier: str, chemins: list) -> None:
    """Version 127 : les classements et les pages « La Bourse en <mois> » recevaient presque aucun lien interne
    (Google les découvre mal et les juge peu importantes). On ajoute un bloc de liens vers les pages sœurs."""
    import html as _h
    def lire(c):
        try:
            with open(os.path.join(dossier, c), encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            return ""
    def titre(pg):
        m = re.search(r"<h1[^>]*>(.*?)</h1>", pg, re.S)
        return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    def bloc(liens, titre_bloc, prefixe):
        items = "".join(f"<li><a href='{prefixe}{c}'>{_h.escape(t, quote=False)}</a></li>" for c, t in liens)
        return (f"<nav class='carte maillage' aria-label='{_h.escape(titre_bloc)}'><h2 style='margin-top:0'>{_h.escape(titre_bloc)}</h2>"
                f"<ul class='liste'>{items}</ul></nav>")
    def poser(c, html_bloc):
        pg = lire(c)
        if not pg or "class='carte maillage'" in pg or "</main>" not in pg:
            return
        pg = pg.replace("</main>", html_bloc + "</main>", 1)
        with open(os.path.join(dossier, c), "w", encoding="utf-8") as fh:
            fh.write(pg)
    # 1. classements : mêmes marchés, autres critères, et même critère, autres marchés
    cl = [c for c in chemins if c.startswith("classements/") and c.endswith(".html")]
    titres_cl = {c: titre(lire(c)) for c in cl}
    for c in cl:
        nom = c[len("classements/"):-5]
        marche = nom.split("-")[0] + "-" + nom.split("-")[1] if nom.count("-") >= 1 else nom
        crit = nom[len(marche):]
        proches = [x for x in cl if x != c and (x[len("classements/"):].startswith(marche) or (crit and x.endswith(crit + ".html")))]
        autres = [x for x in cl if x != c and x not in proches]
        choix = (proches + autres)[:10]
        if choix:
            poser(c, bloc([(x[len("classements/"):], titres_cl[x] or x) for x in choix], "Autres classements", ""))
    # 2. pages « La Bourse en <mois> » : reliées entre elles et depuis les pages de prévisions
    mois = sorted(c for c in chemins if re.fullmatch(r"bourse-en-[a-zéû]+\.html", c))
    if mois:
        liens = [(c, titre(lire(c)) or c) for c in mois]
        for c in mois:
            poser(c, bloc([l for l in liens if l[0] != c], "La Bourse, mois par mois", ""))
        for c in ("prediction-bourse.html", "previsions.html", "questions-bourse.html", "bourse-cette-semaine.html"):
            if c in chemins:
                poser(c, bloc(liens, "La Bourse, mois par mois", ""))


def _notifs(payload: dict, dossier: str) -> None:
    """Version 128 : notifs.json, lu toutes les 30 minutes par le serveur de la communauté qui envoie les notifications.
    Deux sortes de messages : le point de la semaine (à tous les abonnés qui l'acceptent) et, le soir après la clôture,
    « tes actions suivies ont bougé » (chaque abonné ne reçoit que ses favoris ayant bougé de plus de 4 %, 8 % pour une crypto)."""
    from datetime import datetime, timezone, timedelta
    try:
        from zoneinfo import ZoneInfo
        maintenant = datetime.now(ZoneInfo("Europe/Paris"))
    except Exception:
        maintenant = datetime.now(timezone(timedelta(hours=1)))
    items = []
    try:
        sem = sorted(f for f in os.listdir(os.path.join(dossier, "semaine")) if re.fullmatch(r"\d{4}-S\d{2}\.html", f))
        if sem:
            items.append({"id": "semaine-" + sem[-1][:-5], "titre": "Le point de la semaine est prêt",
                          "texte": "Ce qui a bougé, ce que l'IA avait prévu et ce qu'elle voit pour la suite.", "url": "semaine/" + sem[-1]})
    except OSError:
        pass
    date = str(payload.get("date_donnees") or "")
    if maintenant.hour >= 22 and maintenant.weekday() < 5 and date == maintenant.strftime("%Y-%m-%d"):
        mouv = {}
        for t in payload.get("titres", []):
            v = ((t.get("perf") or {}).get("1 jour"))
            if not isinstance(v, (int, float)) or not t.get("prix") or t.get("marche") == "tendances":
                continue
            seuil = 0.08 if t.get("marche") == "crypto" else 0.04
            if abs(v) >= seuil and abs(v) < 0.6:   # au-delà de 60 % en un jour : plus probablement une erreur de données
                mouv[t["ticker"]] = {"n": str(t.get("nom") or t["ticker"])[:40], "v": round(v, 4), "u": f"titres/{slug(t['ticker'])}.html"}
        if mouv:
            items.append({"id": "mv-" + date, "titre": "Tes actions suivies ont bougé", "mouv": mouv})
    # version 132 : les cours du moment, pour les alertes de prix réglées par les visiteurs
    prix = {}
    for t in payload.get("titres", []):
        p = t.get("prix")
        if isinstance(p, (int, float)) and p > 0 and t.get("marche") != "tendances":
            d = str(t.get("devise") or "").strip()
            prix[t["ticker"]] = {"p": round(float(p), 6 if p < 1 else 2), "n": str(t.get("nom") or t["ticker"])[:40],
                                 "d": (" " + d) if d else "", "u": f"titres/{slug(t['ticker'])}.html"}
    with open(os.path.join(dossier, "notifs.json"), "w", encoding="utf-8") as f:
        json.dump({"maj": maintenant.isoformat(timespec="minutes"), "items": items, "prix": prix}, f, ensure_ascii=False, separators=(",", ":"))


# version 127 : titres et descriptions coupés par Google au-delà d'environ 60-65 et 160 caractères ;
# on raccourcit proprement les pages proposées à Google (suffixe « | Radar Bourse » retiré en premier).
_RACCOURCIS = ((" : cours et prévision ", " : prévision "), (" forecast: one-month outlook and analysis", " forecast and outlook"),
               (" | Académie Radar Bourse", " | Radar Bourse"), (" | Cours de Bourse avancé gratuit", ""), (" | Radar Bourse", ""),
               (" gratuit (avec versements mensuels)", " avec versements mensuels"), ("ce mois-ci", "ce mois"))


def _court(t: str, maxi: int) -> str:
    for a, b in _RACCOURCIS:
        if len(t) <= maxi:
            break
        t = t.replace(a, b)
    return t


def _titres_nets(dossier: str, chemins: list) -> None:
    import html as _h
    for c in chemins:
        chem = os.path.join(dossier, c if c and not c.endswith("/") else (c + "index.html"))
        try:
            with open(chem, encoding="utf-8") as fh:
                pg = fh.read()
        except OSError:
            continue
        pg2 = pg
        m = re.search(r"<title>(.*?)</title>", pg2, re.S)
        if m:
            t = _h.unescape(m.group(1))
            if len(t) > 65:
                n = _court(t, 65)
                if n != t and len(n) >= 20:
                    pg2 = pg2.replace(m.group(0), "<title>" + _h.escape(n, quote=False) + "</title>", 1)
        m = re.search(r'<meta name="description" content="([^"]*)">', pg2)
        if m:
            d = _h.unescape(m.group(1))
            if len(d) > 165:
                coupe = d[:158].rsplit(" ", 1)[0].rstrip(" ,;:.–-") + "…"
                pg2 = pg2.replace(m.group(0), f'<meta name="description" content="{_h.escape(coupe)}">', 1)
        if pg2 != pg:
            with open(chem, "w", encoding="utf-8") as fh:
                fh.write(pg2)


def generer(payload: dict, dossier: str, csp: str) -> None:
    global _GENERE_LE
    _GENERE_LE = str(payload.get("genere_le") or "")
    """Écrit toutes les pages et fichiers de référencement dans le dossier du site."""
    try:   # version 53 : images de partage par type de page
        from . import visuels
        IMAGES_PAGES.update(visuels.generer(dossier))
    except Exception as e:
        print(f"Images de partage non générées : {e}")
    base = url_site()
    date = payload.get("date_donnees", "")
    try:
        date = datetime.strptime(date, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        pass
    horizon = payload.get("horizon", 20)
    os.makedirs(os.path.join(dossier, "titres"), exist_ok=True)
    urls = [("", "hourly", "1.0"), ("app-en.html", "hourly", "0.9"), ("titres.html", "daily", "0.8"), ("glossaire.html", "monthly", "0.6")]

    try:   # version 67 : plus de 2 000 actions en fiches simples (faits seulement, hors IA)
        from . import etendu as _et, anglais as _ang3
        urls += _et.generer(__import__(__name__, fromlist=["x"]), _ang3, base, dossier, csp, date)
    except Exception as e:
        print(f"Fiches simples non générées : {e}")
    try:   # version 136 : plus de 1 000 cryptos (fiches simples) et la page « Toutes les cryptos »
        from . import cryptos_plus as _cp, anglais as _ang4
        urls += _cp.generer(__import__(__name__, fromlist=["x"]), _ang4, base, dossier, csp, payload)
    except Exception as e:
        print(f"Cryptos en plus non générées : {e}")
    # version 66.1 : les avis vérifiés sont calculés d'abord (chaque fiche montre ses avis passés)
    verif = None
    try:
        from . import hebdo
        verif = hebdo.verifier(payload.get("titres", []))
    except Exception as e:
        print(f"Vérification des avis impossible : {e}")
    # Une page par titre
    duels = _duels_dispos(payload.get("titres", []))
    liens = []
    try:   # version 81 : le graphique interactif des fiches (un seul fichier JavaScript partagé)
        from . import graphique_pro
        graphique_pro.ecrire_js(dossier)
        _gp_stats = graphique_pro.stats_globales(payload, horizon)
    except Exception as e:
        print(f"Graphique interactif : {e}")
        _gp_stats = None
    try:   # version 94 : profils (5 ou 6 critères de 0 à 100) pour les fiches
        from . import visuels_pro
        PROFILS.clear(); PROFILS.update(visuels_pro.profils(payload.get("titres", [])))
    except Exception as e:
        print(f"Profils des titres : {e}")
    for i_titre, t in enumerate(payload.get("titres", [])):
        voisins = [x for x in payload.get("titres", []) if x.get("marche") == t.get("marche") and x["ticker"] != t["ticker"]]
        # version 65 : d'abord les titres du même secteur (tous marchés d'actions), puis ceux du même marché
        meme = [x for x in payload.get("titres", []) if t.get("secteur") and x.get("secteur") == t.get("secteur")
                and x["ticker"] != t["ticker"] and x.get("marche") in ("fr", "eu", "us", "monde")]
        meme = sorted(meme, key=lambda x: (x.get("marche") != t.get("marche"), -(x.get("score") or 0)))[:6]
        voisins = meme + [x for x in sorted(voisins, key=lambda x: -(x.get("score") or 0)) if x not in meme][:max(0, 8 - len(meme))]
        t = dict(t, _duels=[((y if x["ticker"] == t["ticker"] else x), _chemin_duel(x, y)) for x, y in duels if t["ticker"] in (x["ticker"], y["ticker"])])
        _img_ok = (_image_titre(t, os.path.join(dossier, "partage", f"{slug(t['ticker'])}.png"), date)
                   if not (os.environ.get("RADAR_TEST_PC") == "1" and i_titre >= 15) else False)   # version 152 : test PC plus court
        t = dict(t, _image_ok=_img_ok, _verif=verif, _gp_stats=_gp_stats)
        chemin, page = _page_titre(base, t, horizon, date, csp, payload.get("modele"), payload.get("suivi"), voisins)
        if not dans_noyau(t):   # version 135
            page = sans_index(page)
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(page)
        urls.append((chemin, "hourly", "0.7"))
        liens.append((t["nom"], t["ticker"], chemin, t.get("marche", "")))

    # Une page par marché (actions françaises, cryptos…)
    os.makedirs(os.path.join(dossier, "marches"), exist_ok=True)
    for cle in MARCHES:
        sel = [t for t in payload.get("titres", []) if t.get("marche") == cle]
        if sel:
            chemin, page = _page_marche(base, cle, sel, date, csp)
            with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                f.write(page)
            urls.append((chemin, "daily", "0.8"))

    # « X ou Y ? »
    if duels:
        os.makedirs(os.path.join(dossier, "comparer"), exist_ok=True)
        for a_, b_ in duels:
            chemin, page = _page_duel(base, a_, b_, date, csp)
            with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                f.write(page)
        corps = ("<h1>Comparer deux titres</h1><p class='muted'>Les comparaisons les plus demandées, avec les chiffres du jour : "
                 "cours, risque, agitation prévue et avis des IA.</p><ul class='liste'>"
                 + "".join(f"<li><a href='{_chemin_duel(a_, b_)}'>{_e(a_['nom'])} ou {_e(b_['nom'])}</a></li>" for a_, b_ in duels) + "</ul>")
        with open(os.path.join(dossier, "comparer.html"), "w", encoding="utf-8") as f:
            f.write(_page(base, f"Comparer deux titres : actions, ETF et cryptos côte à côte | {NOM}",
                          "Or ou bitcoin, LVMH ou Hermès, Nvidia ou AMD… Les comparaisons les plus demandées, avec les chiffres et prévisions du jour.",
                          "comparer.html", corps, csp=csp))
        urls.append(("comparer.html", "daily", "0.7"))

    # Portefeuille public « mieux que le marché »
    try:
        if _page_fiche_ia(base, payload, dossier, csp):
            urls.append(("fiche-technique-ia.html", "daily", "0.8"))
    except Exception as e:
        print(f"Fiche technique de l'IA non générée : {e}")
    try:
        if _page_calendrier(base, payload, dossier, csp, date):
            urls.append(("calendrier-resultats.html", "daily", "0.7"))
    except Exception as e:
        print(f"Calendrier des résultats non généré : {e}")
    try:
        if _page_suivi_chute(base, payload, dossier, csp):
            urls.append(("suivi-chute.html", "daily", "0.8"))
    except Exception as e:
        print(f"Page suivi du risque de chute non générée : {e}")
    try:
        if _page_portefeuille(base, payload, dossier, csp):
            urls.append(("portefeuille.html", "daily", "0.8"))
    except Exception as e:
        print(f"Page portefeuille non générée : {e}")

    # Classements du jour (« action dividende élevé », « action peu risquée »…) — version 33
    try:
        for chemin in _pages_classements(base, payload, dossier, csp, date):
            urls.append((chemin, "daily", "0.7"))
    except Exception as e:
        print(f"Classements non générés : {e}")
    # Encadrés à intégrer sur d'autres sites (chaque intégration = un lien vers le site)
    try:
        _widgets(base, payload, dossier, date)
        urls += _page_integrer(base, payload, dossier, csp)
    except Exception as e:
        print(f"Encadrés non générés : {e}")

    # « Prévisions bourse et crypto 2026 » : la page qui répond honnêtement à cette recherche
    try:
        _page_previsions(base, payload, dossier, csp, date)
        urls.append(("previsions.html", "daily", "0.8"))
    except Exception as e:
        print(f"Page prévisions non générée : {e}")

    # Les mini-robots
    if payload.get("robots"):
        with open(os.path.join(dossier, "robots.html"), "w", encoding="utf-8") as f:
            f.write(_page_robots(base, payload, csp, date))
        urls.append(("robots.html", "daily", "0.7"))

    # Index des titres — version 138 : un vrai tableau de bord (vue d'ensemble, filtres, tri, mini-graphiques, avis de l'IA)
    try:
        corps = _page_titres_tableau(payload, liens, date)
    except Exception as e:   # filet : l'ancienne liste simple plutôt qu'une page manquante
        print(f"Tableau des titres : {e}")
        corps = "<h1>Tous les titres analysés</h1><ul class='liste'>" + "".join(
            f"<li><a href='{_e(c)}'>{_e(n)}</a> <span class='muted'>({_e(aff_tk(tk))})</span></li>" for n, tk, c, _ in liens) + "</ul>"
    with open(os.path.join(dossier, "titres.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Tous les titres suivis par l'IA : actions, ETF et cryptos | {NOM}",
                      "Les actions, ETF et cryptos analysés chaque heure par l'IA de Radar Bourse : avis à un mois, variation, mini-graphique, "
                      "agitation. Filtre par marché et trie en un clic.",
                      "titres.html", corps, csp=csp))

    try:   # version 139 : « Le radar du lundi » (lettre de la semaine, page + flux RSS)
        from . import radar_lundi
        urls += radar_lundi.generer(__import__(__name__, fromlist=["x"]), base, dossier, csp, payload)
    except Exception as e:
        print(f"Radar du lundi non généré : {e}")

    # Guides (version 38) : 100 réponses honnêtes aux recherches les plus tapées
    try:
        for chemin in _pages_guides(base, payload, dossier, csp, date):
            urls.append((chemin, "weekly", "0.7"))
    except Exception as e:
        print(f"Guides non générés : {e}")

    # Glossaire : une page par mot (version 33) + la page qui les rassemble
    try:
        for chemin in _pages_glossaire(base, payload, dossier, csp, date):
            urls.append((chemin, "weekly", "0.6"))
    except Exception as e:
        print(f"Pages du glossaire non générées : {e}")
    # version 80 : le Lexique fait partie de l'Académie (même coque, même présentation), avec recherche, filtres et index alphabétique
    corps, termes = _corps_lexique()
    jsonld = {"@context": "https://schema.org", "@type": "DefinedTermSet", "name": f"Lexique de la Bourse {NOM}",
              "inLanguage": "fr-FR", "hasDefinedTerm": [{"@type": "DefinedTerm", "name": m, "description": d} for m, d, *_ in termes]}
    with open(os.path.join(dossier, "glossaire.html"), "w", encoding="utf-8") as f:
        f.write(_page_lexique(base, f"Lexique de la Bourse : {len(termes)} mots expliqués simplement | {NOM}",
                              "Lexique de la Bourse pour débutants : action, ETF, PEA, dividende, volatilité, RSI, MACD, PER, flat tax… chaque mot expliqué simplement.",
                              "glossaire.html", corps, jsonld, csp))

    # Mini-cours « Apprendre la Bourse »
    from .lecons import LECONS
    os.makedirs(os.path.join(dossier, "lecons"), exist_ok=True)
    for i, (ident, titre_l, desc_l, minutes, contenu, retenir, question, reponse) in enumerate(LECONS):
        precedente = LECONS[i - 1] if i > 0 else None
        suivante = LECONS[i + 1] if i + 1 < len(LECONS) else None
        corps = (f"<p class='muted'>Leçon {i + 1} sur {len(LECONS)} · {minutes} min de lecture</p>"
                 f"<h1>{_e(titre_l)}</h1>{contenu}"
                 f"<div class='carte'><b>À retenir</b><p style='margin:6px 0 0'>{_e(retenir)}</p></div>"
                 f"<div class='carte'><b>Teste-toi</b><p style='margin:6px 0'>{_e(question)}</p>"
                 f"<details><summary style='cursor:pointer;color:var(--accent)'>Voir la réponse</summary><p>{_e(reponse)}</p></details></div>"
                 "<p style='display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap'>"
                 + (f"<a href='{precedente[0]}.html'>← {_e(precedente[1])}</a>" if precedente else "<span></span>")
                 + (f"<a href='{suivante[0]}.html'>{_e(suivante[1])} →</a>" if suivante else "<a href='../index.html'>Retour au radar →</a>")
                 + "</p>")
        jsonld = {"@context": "https://schema.org", "@type": "LearningResource", "name": titre_l,
                  "description": desc_l, "inLanguage": "fr-FR", "educationalLevel": "débutant",
                  "timeRequired": f"PT{minutes}M", "isAccessibleForFree": True}
        chemin = f"lecons/{ident}.html"
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(_page(base, f"{titre_l} | Apprendre la Bourse avec {NOM}", desc_l, chemin, corps, jsonld, csp))
        urls.append((chemin, "monthly", "0.7"))
    corps = ("<h1>Apprendre la Bourse</h1><div class='carte'><b>Le cours complet, c'est l'Académie.</b> Ces mini-cours sont des "
             "fiches rapides ; pour apprendre de zéro avec un parcours, des exercices et un certificat, va sur "
             "<a href='formation.html'>l'Académie Radar Bourse</a>.</div>"
             f"<p class='muted'>{len(LECONS)} mini-cours gratuits pour comprendre les marchés, "
             f"lire les graphiques et éviter les pièges. Environ {sum(l[3] for l in LECONS)} minutes au total.</p><ol>"
             + "".join(f"<li style='margin:10px 0'><a href='lecons/{l[0]}.html'><b>{_e(l[1])}</b></a><br>"
                       f"<span class='muted'>{_e(l[2])} · {l[3]} min</span></li>" for l in LECONS) + "</ol>"
             "<p>Ensuite, entraîne-toi sans risque avec le <a href='index.html#portefeuille'>portefeuille virtuel</a> "
             "et consulte le <a href='glossaire.html'>glossaire</a>.</p>")
    with open(os.path.join(dossier, "apprendre.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Apprendre la Bourse : {len(LECONS)} mini-cours gratuits | {NOM}",
                      "Cours gratuits et simples pour débuter en Bourse : actions, cryptos, graphiques en bougies, RSI, gestion du risque et pièges à éviter.",
                      "apprendre.html", corps, csp=csp))
    urls.append(("apprendre.html", "monthly", "0.8"))

    # Le point du jour : pages archivées (une par jour) + page du jour en cours
    points = {}
    dossier_pts = os.path.join(config.DOSSIER_HISTORIQUE, "points")
    if os.path.isdir(dossier_pts):
        for nom in sorted(os.listdir(dossier_pts))[-400:]:
            try:
                with open(os.path.join(dossier_pts, nom), encoding="utf-8") as f:
                    r = json.load(f)
                points[r["date"]] = r
            except Exception:
                continue
    if not payload.get("demo"):
        aujourdhui = resume_du_jour(payload)
        if aujourdhui["date"]:
            points[aujourdhui["date"]] = aujourdhui
    os.makedirs(os.path.join(dossier, "point"), exist_ok=True)
    dates = sorted(points)
    for i, dte in enumerate(dates):
        img = "partage.png"
        if i >= len(dates) - 7 and _image_point(points[dte], os.path.join(dossier, "point", f"{dte}.png")):
            img = f"point/{dte}.png"   # les 7 derniers jours : une grande image propre (Google Discover)
        chemin, page = _page_point(base, points[dte], csp, dates[i - 1] if i else None,
                                   dates[i + 1] if i + 1 < len(dates) else None, image=img)
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(page)
        urls.append((chemin, "daily" if i == len(dates) - 1 else "yearly", "0.6"))
    corps = ("<h1>Le point du jour</h1><p class='muted'>Chaque soir, ce qu'il faut retenir des marchés, "
             "rédigé automatiquement par le radar.</p>"
             "<div class='carte'><b>À partager</b><p style='margin:6px 0 10px'>Une image du jour, prête pour Instagram, "
             "TikTok, X ou WhatsApp (format portrait).</p><a class='btn' href='image-du-jour.png' download>Télécharger l'image du jour</a></div>")
    _sem = os.path.join(config.DOSSIER_HISTORIQUE, "semaines")
    if os.path.isdir(_sem) and os.listdir(_sem):
        corps += "<p><a class='btn' href='bourse-cette-semaine.html'>La semaine en Bourse</a></p>"
    # version 163 : liste rangée par mois, avec le jour de la semaine et le climat du jour (comme les recherches « bourse lundi 14 décembre »)
    if dates:
        _js = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
        _mois = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
        par_mois = {}
        for dte in reversed(dates):
            par_mois.setdefault(dte[:7], []).append(dte)
        for am, lst in par_mois.items():
            corps += f"<h2>{_mois[int(am[5:7]) - 1].capitalize()} {am[:4]}</h2><ul class='pt-liste'>"
            for dte in lst:
                r = points[dte]
                lg = r.get("largeur")
                clim = "" if lg is None else (" · climat plutôt optimiste" if lg >= .6 else " · climat plutôt prudent" if lg < .4 else " · climat mitigé")
                h0 = (r.get("hausses") or [None])[0]
                ved = f" · vedette : {_e(h0['nom'])} ({_pct_txt(h0['var'])})" if h0 and h0.get("var") is not None else ""
                corps += (f"<li><a href='point/{dte}.html'>Bourse du {_js[datetime.strptime(dte, '%Y-%m-%d').weekday()]} {date_longue(dte)}</a>"
                          f"<span class='muted'>{clim}{ved}</span></li>")
            corps += "</ul>"
        corps += "<style>.pt-liste li{margin:6px 0}.pt-liste .muted{font-size:14px}</style>"
    else:
        corps += "<p>Le premier point du jour sera publié ce soir.</p>"
    # version 164 : image et vidéo verticales du dernier point, prêtes à poster (TikTok, Shorts, Reels, Pinterest)
    if dates:
        try:
            from . import video_soir
            faits = video_soir.generer(dossier, points[dates[-1]], video=os.environ.get("RADAR_VIDEO_SOIR") == "1")
            if faits:
                corps += ("<h2>Pour les réseaux</h2><p>L'image et la vidéo verticales du dernier point, libres de partage "
                          "avec un lien vers radarbourse.fr : <a href='partage/point-du-soir.png' download>image (PNG)</a>"
                          + (" · <a href='partage/point-du-soir.mp4' download>vidéo 15 s (MP4)</a>" if any(f.endswith(".mp4") for f in faits)
                             or os.path.isfile(os.path.join(dossier, "partage", "point-du-soir.mp4")) else "") + "</p>")
        except Exception as e:
            print(f"Vidéo du soir non générée : {e}")
    # l'adresse « /point/ » (tapée ou partagée sans nom de page) renvoie vers cette liste au lieu d'une page introuvable
    with open(os.path.join(dossier, "point", "index.html"), "w", encoding="utf-8") as f:
        f.write("<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'><title>Le point du jour | " + NOM + "</title>"
                f"<meta name='robots' content='noindex, follow'><link rel='canonical' href='{base}point.html'>"
                "<meta http-equiv='refresh' content='0; url=../point.html'></head>"
                "<body><p><a href='../point.html'>Voir tous les points du jour</a></p></body></html>")
    with open(os.path.join(dossier, "point.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Le point du jour : la Bourse chaque soir | {NOM}",
                      "Résumé quotidien des marchés : indices, plus fortes hausses et baisses, signaux forts, actualités.",
                      "point.html", corps, csp=csp))
    urls.append(("point.html", "daily", "0.8"))

    try:   # version 66 : droits d'auteur et crédits
        from . import credits as _cr, anglais as _ang2
        urls += [(c, "monthly", "0.4") for c in _cr.generer(__import__(__name__, fromlist=["x"]), _ang2, base, dossier, csp)]
    except Exception as e:
        print(f"Crédits non générés : {e}")
    # version 65 : les avis sûrs vérifiés en public, et les pages par thème
    try:
        from . import hebdo
        verif = hebdo.page_verifies(__import__(__name__, fromlist=["x"]), base, payload, dossier, csp, verif)
        urls.append(("avis-surs-verifies.html", "daily", "0.8"))
        urls += [(c, "daily", "0.6") for c in hebdo.donnees_ouvertes(__import__(__name__, fromlist=["x"]), base, dossier, csp, verif)]
    except Exception as e:
        print(f"Avis vérifiés non générés : {e}")
    try:
        from . import hebdo
        for chemin in hebdo.pages_themes(__import__(__name__, fromlist=["x"]), base, payload, dossier, csp, date):
            urls.append((chemin, "daily", "0.7"))
    except Exception as e:
        print(f"Thèmes non générés : {e}")

    try:   # version 70 : l'Académie, centre de formation gratuit pour débutants
        try:   # version 78 : « Vos questions sur la Bourse » (FAQ honnête)
            from . import questions
            for chemin in questions.generer(__import__(__name__, fromlist=["x"]), base, dossier, csp):
                urls.append((chemin, "weekly", "0.8"))
        except Exception as e:
            print(f"Page questions non générée : {e}")
        from . import formation
        for chemin in formation.generer(__import__(__name__, fromlist=["x"]), base, dossier, csp):
            if chemin != "formation/profil.html":   # page personnelle, sans intérêt pour Google
                urls.append((chemin, "weekly", "0.9" if chemin == "formation.html" else "0.7"))
        try:   # version 120 : parcours par objectif et cas pratiques réels (chiffres du jour)
            from . import academie_social
            urls += academie_social.generer(__import__(__name__, fromlist=["x"]), base, payload, dossier, csp)
        except Exception as e:
            print(f"Objectifs / cas réels non générés : {e}")
    except Exception as e:
        if e.__class__.__name__ == "AcademieInvalide":   # version 77 : erreur dans le contenu du cours → on arrête tout, rien n'est publié
            raise
        print(f"Académie non générée : {e}")

    try:   # version 68 : pages « prédiction crypto / prédiction bourse » (recherches « prédiction bitcoin », « bitcoin va-t-il monter »)
        from . import prediction
        for chemin in prediction.generer(__import__(__name__, fromlist=["x"]), base, payload, dossier, csp, date):
            urls.append((chemin, "daily", "0.9"))
        from . import anglais as _en
        for chemin in prediction.generer_en(__import__(__name__, fromlist=["x"]), _en, base, payload, dossier, csp, date):
            urls.append((chemin, "daily", "0.8"))
    except Exception as e:
        print(f"Pages prédiction non générées : {e}")

    # La semaine en Bourse
    try:
        for chemin in _pages_semaines(base, dossier, csp, payload.get("titres", []), verif):
            urls.append((chemin, "daily" if chemin == "bourse-cette-semaine.html" else "weekly", "0.7" if chemin == "bourse-cette-semaine.html" else "0.6"))
    except Exception as e:
        print(f"Semaines non générées : {e}")

    try:   # version 53 : fonctionnalités, simulateur boursier, à propos, contact
        from . import pages_plus
        urls += pages_plus.generer(payload, dossier, csp, base)
    except Exception as e:
        print(f"Pages fonctionnalités / à propos / contact non générées : {e}")
    try:   # version 92 : registre public des prévisions (empreintes enchaînées) et page « les chiffres du site »
        import sys as _sys
        from . import registre, chiffres
        urls += registre.page(_sys.modules[__name__], base, payload, dossier, csp)
        urls += chiffres.page(_sys.modules[__name__], base, payload, dossier, csp)
        from . import mon_espace   # version 93 : « Mon espace », l'équivalent d'un compte, sans inscription
        urls += mon_espace.page(_sys.modules[__name__], base, dossier, csp)
    except Exception as e:
        print(f"Registre / chiffres du site non générés : {e}")
    try:   # version 104 : Radar Bourse+ (abonnement : pages, CGV, parcours Analyste)
        from . import abonnement
        urls += abonnement.generer(dossier, csp, base)
        if _analyse_ouverte():   # version 106/107 : la page n'existe que si le serveur d'analyse est installé
            from . import analyse_page
            _c, _p = analyse_page.page(base, payload, csp)
            with open(os.path.join(dossier, _c), "w", encoding="utf-8") as f:
                f.write(_p)
            urls.append((_c, "weekly", "0.8"))
    except Exception as e:
        print(f"Pages Radar Bourse+ non générées : {e}")
    try:   # version 103 : top 10, grandes Bourses du monde, or
        from . import pages_monde
        urls += pages_monde.generer(payload, dossier, csp, base)
        from . import communaute   # version 119 : compte, discussions, règles, modération (si installée)
        urls += communaute.generer(base, dossier, csp)
        from . import guide_pdf   # version 171 : page du guide PDF vendu sur Ko-fi
        urls += guide_pdf.generer(base, dossier, csp)
        from . import page_demain   # version 174 : « prévision bourse demain », la réponse honnête
        urls += page_demain.generer(base, dossier, csp)
    except Exception as e:
        print(f"Pages top 10 / Bourses / or non générées : {e}")
    try:   # version 57 : krach boursier, actu bourse, actu bitcoin (+ mémoire quotidienne du marché)
        from . import pages_marche
        urls += pages_marche.generer(payload, dossier, csp, base)
    except Exception as e:
        print(f"Pages krach / actu non générées : {e}")
    try:   # version 52 : outils gratuits (simulateur sur les vrais cours, convertisseur, intérêts composés, plus-value)
        from . import outils
        urls += outils.generer(payload, dossier, csp, base)
    except Exception as e:
        print(f"Outils non générés : {e}")
    try:
        _page_404(base, dossier, csp, payload)
    except Exception as e:
        print(f"Page 404 non générée : {e}")
    # Résultats réels, image du jour à partager, version anglaise
    try:
        _page_connaissances(base, payload, dossier, csp)
        urls.append(("connaissances.html", "weekly", "0.7"))
    except Exception as e:
        print(f"Page connaissances non générée : {e}")
    try:
        _page_resultats(base, payload, dossier, csp)
        urls.append(("resultats.html", "daily", "0.8"))
    except Exception as e:
        print(f"Page résultats non générée : {e}")
    try:
        for chemin, fq in _pages_bilan_mois(base, payload, dossier, csp):
            urls.append((chemin, fq, "0.7"))
    except Exception as e:
        print(f"Bilans du mois non générés : {e}")
    try:
        if _image_du_jour(payload, os.path.join(dossier, "image-du-jour.png"), base):
            if dates:
                import shutil
                shutil.copyfile(os.path.join(dossier, "image-du-jour.png"), os.path.join(dossier, "point", f"{dates[-1]}.png"))
    except Exception as e:
        print(f"Image du jour non générée : {e}")
    try:   # version 65 : thèmes et avis vérifiés en anglais
        from . import hebdo, anglais as _ang, langues as _lgs
        urls += [(c, "daily", "0.6") for c in hebdo.pages_en(__import__(__name__, fromlist=["x"]), _ang, _lgs, base, payload, dossier, csp, date, verif)]
    except Exception as e:
        print(f"Pages anglaises v65 non générées : {e}")
    try:
        from . import anglais
        urls += anglais.generer(payload, dossier, csp, base)
        from . import guides_en
        urls += guides_en.generer(payload, dossier, csp, base)
    except Exception as e:
        print(f"Version anglaise non générée : {e}")
    try:   # version 141 : le palmarès de l'année et « Bourse <année> : que peut-on attendre ? » (FR + EN)
        from . import annee, anglais as _ang141
        urls += annee.generer(__import__(__name__, fromlist=["x"]), _ang141, base, dossier, csp, payload)
    except Exception as e:
        print(f"Pages de l'année non générées : {e}")
    try:   # version 47 : les autres grandes langues du monde
        from . import langues
        urls += langues.generer(payload, dossier, csp, base)
    except Exception as e:
        print(f"Versions dans les autres langues non générées : {e}")

    # IndexNow : fichier-clé qui autorise le site à signaler ses nouvelles pages à Bing et Yandex
    cle = cle_indexnow()
    if cle:
        with open(os.path.join(dossier, f"{cle}.txt"), "w", encoding="utf-8") as f:
            f.write(cle)

    # version 125 : pages trop courtes pour Google (guides de ~200 mots, lexique, mini-leçons ; 0 impression en 28 jours) :
    # elles restent en ligne pour les visiteurs, mais en « noindex » tant qu'elles ne sont pas enrichies. L'Académie (chapitres
    # de 1 000 mots et plus) couvre les mêmes sujets en profondeur et reste, elle, proposée à Google.
    for sous in MINCES:
        d = os.path.join(dossier, sous)
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.endswith(".html"):
                chem = os.path.join(d, f)
                with open(chem, encoding="utf-8") as fh:
                    pg = fh.read()
                pg2 = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', pg, 1)
                if pg2 != pg:
                    with open(chem, "w", encoding="utf-8") as fh:
                        fh.write(pg2)
    # version 160 : pages utilitaires (compte, espace perso, CGV, crédits, règles, contact) : utiles aux visiteurs mais sans
    # intérêt dans Google ; en noindex pour que Google concentre son exploration sur les fiches, l'Académie et les prévisions.
    for f in ("mon-espace.html", "compte.html", "cgv.html", "credits.html", "regles-communaute.html", "contact.html"):
        chem = os.path.join(dossier, f)
        if os.path.isfile(chem):
            with open(chem, encoding="utf-8") as fh:
                pg = fh.read()
            pg2 = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', pg, 1)
            if pg2 != pg:
                with open(chem, "w", encoding="utf-8") as fh:
                    fh.write(pg2)
    # le plan du site ne propose jamais une page en noindex (signal contradictoire pour Google)
    def _indexable(c):
        try:
            with open(os.path.join(dossier, c), encoding="utf-8") as fh:
                tete = fh.read(6000)
        except OSError:
            return True
        m = re.search(r'<meta name="robots" content="([^"]*)"', tete)
        return not (m and "noindex" in m.group(1))
    urls = [u for u in urls if _indexable(u[0])]
    try:   # version 143 : une illustration pour les pages qui n'avaient aucune image
        from . import illustrations
        illustrations.ajouter(dossier)
    except Exception as e:
        print(f"Illustrations non ajoutées : {e}")
    _maillage(dossier, [u[0] for u in urls])   # version 127 : liens entre pages proches
    try:
        _notifs(payload, dossier)   # version 128
    except Exception as e:
        print(f"notifs.json non écrit : {e}")
    _titres_nets(dossier, [u[0] for u in urls])   # version 127

    # sitemap.xml et robots.txt (adresse absolue requise : uniquement si l'adresse du site est connue)
    maintenant = datetime.now().strftime("%Y-%m-%d")
    if base:
        # version 65 : un index + des petits fichiers de 2 000 adresses (au lieu d'un seul gros fichier de 1,6 Mo
        # que la Search Console n'arrivait pas à lire) ; changefreq et priority retirés (ignorés par Google)
        dates = _dates_modif(dossier, [c for c, _, _ in urls], maintenant)
        vus, uniques = set(), []
        for c, _fq, _pr in urls:
            if c not in vus:
                vus.add(c)
                uniques.append(c)
        try:   # version 140 : liste des pages vraiment changées, pour IndexNow (Bing)
            _dates_fond(dossier, uniques)
        except Exception as e:
            print(f"Pages changées pour IndexNow non calculées : {e}")
        for vieux in os.listdir(dossier):
            if vieux.startswith("sitemap-") and vieux.endswith(".xml"):
                os.remove(os.path.join(dossier, vieux))
        parts = [uniques[i:i + 2000] for i in range(0, len(uniques), 2000)]
        for n, morceau in enumerate(parts, 1):
            xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
            xml += [f"<url><loc>{html.escape(base + c)}</loc><lastmod>{dates.get(c, maintenant)}</lastmod></url>" for c in morceau]
            xml.append("</urlset>")
            with open(os.path.join(dossier, f"sitemap-{n}.xml"), "w", encoding="utf-8") as f:
                f.write("\n".join(xml))
        idx = ['<?xml version="1.0" encoding="UTF-8"?>', '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        idx += [f"<sitemap><loc>{html.escape(base)}sitemap-{n}.xml</loc><lastmod>{maintenant}</lastmod></sitemap>" for n in range(1, len(parts) + 1)]
        idx.append("</sitemapindex>")
        with open(os.path.join(dossier, "sitemap.xml"), "w", encoding="utf-8") as f:
            f.write("\n".join(idx))
    # Flux RSS : le point du jour et les bilans du mois, repris par les lecteurs de flux et les agrégateurs
    try:
        _flux_rss(base, dossier, points, [c for c, *_ in urls if c.startswith("bilan/")],
                  [c for c, *_ in urls if c.startswith("semaine/")])
    except Exception as e:
        print(f"Flux RSS non généré : {e}")
    ecrire_css(dossier)   # version 69.2 : feuille de style commune
    try:
        ecrire_polices(dossier)   # version 147
    except Exception as e:
        print(f"Polices non copiées : {e}")
    for nom in FICHIERS_GOOGLE:   # version 68 : fichier de vérification Google (à garder pour rester vérifié)
        if re.fullmatch(r"google[0-9a-f]{8,32}\.html", nom):
            with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
                f.write(f"google-site-verification: {nom}")
    if re.fullmatch(r"ca-pub-\d{10,20}", ADSENSE_ID or ""):   # version 146 : ads.txt (réclamé par AdSense)
        with open(os.path.join(dossier, "ads.txt"), "w", encoding="utf-8") as f:
            f.write(f"google.com, {ADSENSE_ID[3:]}, DIRECT, f08c47fec0942fa0\n")
    with open(os.path.join(dossier, "robots.txt"), "w", encoding="utf-8") as f:
        # version 128 : les ~470 vignettes à intégrer (widget/, toutes en noindex) n'ont rien à faire dans Google :
        # on lui épargne de les explorer pour qu'il passe ce temps sur les vraies fiches.
        # version 161 : idem pour les 450 pages « X ou Y » (comparer/, en noindex depuis la v113, 0 clic)
        # version 179 : (1) les 2 050 fiches simples ajoutées en v178 (noindex, jamais vues par Google) ne sont pas explorées :
        # Google garde son temps pour les vraies pages (559 pages « découvertes, non indexées » le 23/12) ;
        # (2) comparer/ redevient explorable le temps que Google constate le noindex et sorte ces pages de son index
        # (sinon, bloquées par robots.txt, elles y restent sans qu'il puisse voir le noindex).
        try:
            from . import etendu as _et
            _bloc = "".join(f"Disallow: /titres/{slug(t)}.html\n" for t in sorted(_et.nouveaux()))
        except Exception:
            _bloc = ""
        f.write("User-agent: *\nAllow: /\nDisallow: /widget/\n" + _bloc + (f"Sitemap: {base}sitemap.xml\n" if base else ""))
    _sitemap_nettoyage(dossier, base)

    # version 100 : ChatGPT est devenu la 1re source de visites venues d'ailleurs (GoatCounter, novembre 2026).
    # llms.txt = un sommaire en texte simple pour les assistants IA (format proposé sur llmstxt.org). Que du vrai.
    # version 156 : le nombre de titres vient des vrais chiffres du jour (il était resté figé à « environ 460 »)
    try:
        from . import chiffres
        _n_llms = chiffres.nb_fr(chiffres._plancher(chiffres.get().get("nb_avis_ia"))) if chiffres.get() else None
    except Exception:
        _n_llms = None
    _n_llms = f"plus de {_n_llms} actions, ETF et cryptos" if _n_llms else "des centaines d'actions, ETF et cryptos"
    with open(os.path.join(dossier, "llms.txt"), "w", encoding="utf-8") as f:
        u = base or ""
        f.write(f"""# {NOM}

> Site français gratuit, sans compte obligatoire (une seule publicité partenaire, Ledger, sur les pages crypto) : l'avis d'une IA sur {_n_llms}
> (probabilité de hausse à un mois, fourchette de prix probable, agitation prévue), mis à jour chaque heure.
> Projet indépendant mené sous le pseudonyme maxitemmmm. Ce n'est pas un conseil en investissement.

Points importants pour bien citer le site :
- Deviner le sens (hausse ou baisse) à un mois reste difficile : l'IA fait un peu mieux que le hasard, pas beaucoup plus.
- Prévoir l'ampleur des mouvements (fourchette, agitation) fonctionne nettement mieux.
- Les prévisions sont scellées dans un registre public avant le résultat, puis vérifiées un mois plus tard, ratés compris.

## Prévisions
- [Prédiction bourse du mois]({u}prediction-bourse.html): actions vues en hausse ou en baisse
- [Prédiction crypto du mois]({u}prediction-crypto.html): bitcoin, ether et autres cryptos
- [Tous les titres suivis]({u}titres.html): une fiche par action, ETF ou crypto
- [Top 10 des actions]({u}top-10-actions.html): ce que l'IA voit monter, plus fortes hausses et baisses du mois
- [Les 10 grandes Bourses du monde]({u}grandes-bourses.html): tendance et avis de l'IA pour chaque grande place
- [Cours de l'or et prévision]({u}prevision-or.html)
- [Le Défi du jour]({u}defi-du-jour.html): analyser un vrai graphique masqué et comparer son score à l'IA
{f"- [Analyse approfondie à la demande]({u}analyse-approfondie.html): gratuite (3 sans compte, puis compte gratuit), sur plus de 4 000 actions et ETF, l'or et plus de 10 000 cryptos (liste des 1 000 plus grandes : {u}analyser-une-crypto.html) : jusqu'à 3 ans de cours, fourchettes testées sur le passé du titre, 3 000 simulations, prochains résultats, vraies prévisions vérifiées, comparaison avec des titres proches" + chr(10) + f"- [Les grandes Bourses du monde]({u}grandes-bourses.html): New York, Nasdaq, Shanghai, Tokyo, Inde, Hong Kong, Paris, Londres, Toronto, Francfort : tendance et avis de l'IA" + chr(10) if _analyse_ouverte() else ""}
## Preuves et méthode
- [Résultats réels de l'IA]({u}resultats.html)
- [Registre scellé des prévisions]({u}registre-previsions.html)
- [Fiche technique de l'IA]({u}fiche-technique-ia.html)
- [À propos]({u}a-propos.html)

## Apprendre et simuler
- [Académie : formation gratuite à la Bourse]({u}formation.html): apprendre de zéro en 47 chapitres courts, avec exercices corrigés, simulateurs et examen final avec certificat
- [Lire un DIC (document d'informations clés)]({u}formation/lire-un-dic.html): risque de 1 à 7, frais d'entrée et frais courants d'un fonds
- [Fiscalité de la Bourse en 2026]({u}formation/fiscalite-2026.html): PEA, assurance-vie, flat tax, moins-values : les règles 2026
- [Secteurs cycliques et défensifs]({u}formation/secteurs-cycliques-defensifs.html)
- [Calcul : quel gain pour compenser une perte]({u}outils/perte-gain-necessaire.html): perdre 50 % demande +100 % pour revenir
- [Prévision Bourse demain : ce qu'on peut savoir]({u}prevision-bourse-demain.html)
- [Le point Bourse du jour]({u}point.html): CAC 40, Euro Stoxx 50, S&P 500 et actions du jour, chaque jour de cotation
- [Bourse 2026 : plus fortes hausses et baisses]({u}bourse-2026-palmares.html): les actions et cryptos qui ont le plus monté et baissé
- [Parcours Analyste : cours avancés gratuits]({u}academie-plus.html): lire un bilan, DCF, pièges statistiques
- [Simulateur boursier (argent fictif)]({u}simulateur-boursier.html)
- [Si j'avais investi…]({u}outils/si-javais-investi.html)
- [Simulateur de stop-loss]({u}outils/simulateur-stop-loss.html)
- [Vos questions sur la Bourse]({u}questions-bourse.html)

## English
- [English version]({u}en/index.html)
""")

    # Hors connexion (version 33) : le réseau d'abord (cours toujours frais), la copie gardée seulement sans réseau
    with open(os.path.join(dossier, "sw.js"), "w", encoding="utf-8") as f:
        f.write(SERVICE_WORKER.replace("__VERSION__", datetime.now().strftime("%Y%m%d%H")))

    # Manifeste (« Ajouter à l'écran d'accueil »), icônes, image de partage
    manifeste = {"name": NOM, "short_name": NOM, "description": SLOGAN, "lang": "fr", "start_url": "./",
                 "display": "standalone", "background_color": "#0f1b2d", "theme_color": "#0f1b2d",
                 "icons": [{"src": "icone-192.png", "sizes": "192x192", "type": "image/png"},
                           {"src": "icone-512.png", "sizes": "512x512", "type": "image/png"},
                           {"src": "maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    with open(os.path.join(dossier, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifeste, f, ensure_ascii=False)
    _icones(dossier)
    _image_partage(payload, os.path.join(dossier, "partage.png"))


def _flux_rss(base, dossier, points, bilans, semaines=()):
    from email.utils import format_datetime
    items = []
    for c in sorted(semaines)[-8:]:   # version 65 : la semaine en Bourse
        sid = c.split("/")[-1].replace(".html", "")
        try:
            a, n = sid.split("-S")
            dt = datetime.fromisocalendar(int(a), int(n), 5).replace(hour=23, minute=30)
        except Exception:
            continue
        items.append((dt, f"La Bourse cette semaine (semaine {int(n)}) : le résumé", base + c,
                      "Indices, plus fortes hausses et baisses, avis très sûrs de l'IA et avis vérifiés de la semaine."))
    for d in sorted(points)[-30:][::-1]:
        dt = datetime.strptime(d, "%Y-%m-%d").replace(hour=23)
        lien = f"{base}point/{d}.html"
        resume = f"Indices, plus fortes hausses et baisses, signaux et actualités du {date_longue(d)}."
        items.append((dt, f"Bourse du {date_longue(d)} : ce qu'il faut retenir", lien, resume))
    for c in bilans[-12:]:
        m = c.split("/")[-1].replace(".html", "")
        try:
            dt = datetime.strptime(m + "-28", "%Y-%m-%d")
        except ValueError:
            continue
        items.append((dt, f"Bilan {_mois(m)} : les prévisions du radar vérifiées", base + c,
                      "Le score honnête du mois, les plus beaux coups et les pires ratés."))
    items.sort(key=lambda x: x[0], reverse=True)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
           f"<title>{html.escape(NOM)} : le point de la Bourse et les bilans</title>", f"<link>{html.escape(base)}</link>",
           f'<atom:link href="{html.escape(base)}flux.xml" rel="self" type="application/rss+xml"/>',
           "<description>Chaque soir, ce qu'il faut retenir des marchés ; chaque mois, les prévisions vérifiées.</description>",
           "<language>fr-fr</language>"]
    for dt, titre, lien, resume in items:
        xml.append(f"<item><title>{html.escape(titre)}</title><link>{html.escape(lien)}</link><guid>{html.escape(lien)}</guid>"
                   f"<pubDate>{format_datetime(dt.astimezone())}</pubDate><description>{html.escape(resume)}</description></item>")
    xml.append("</channel></rss>")
    with open(os.path.join(dossier, "flux.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(xml))


SERVICE_WORKER = """// Radar Bourse : fonctionnement hors connexion.
// Règle : on demande toujours d'abord au réseau (prix du jour) ; la copie gardée ne sert que s'il n'y a pas de réseau.
const CACHE = "radar-__VERSION__";
const DE_BASE = ["./", "index.html", "app.js", "app.css", "app-donnees.js", "lightweight-charts.js", "manifest.webmanifest", "icone-192.png"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(DE_BASE.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("radar-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET" || new URL(r.url).origin !== self.location.origin) return;   // jamais les sites extérieurs
  e.respondWith(fetch(r).then(rep => {
    if (rep && rep.ok && rep.type === "basic") { const copie = rep.clone(); caches.open(CACHE).then(c => c.put(r, copie)); }
    return rep;
  }).catch(() => caches.match(r).then(m => m || caches.match(r, {ignoreSearch: true}))   // version 140 : app.js?v=… gardé sous un autre ?v
    .then(m => m || (r.mode === "navigate" ? caches.match("index.html") : undefined))
    .then(m => m || new Response("Hors connexion : cette page n'a pas encore été gardée sur cet appareil.",
                                 {status: 503, headers: {"Content-Type": "text/plain; charset=utf-8"}}))));
});
// Version 128 : notifications (activées seulement par le visiteur, depuis « Mon espace » ou une fiche)
self.addEventListener("push", e => {
  let m = {};
  try { m = e.data ? e.data.json() : {}; } catch (x) { m = {titre: "Radar Bourse", texte: e.data ? e.data.text() : ""}; }
  const url = new URL(String(m.url || ""), self.registration.scope);
  if (url.origin !== self.location.origin) url.href = self.registration.scope;
  e.waitUntil(self.registration.showNotification(String(m.titre || "Radar Bourse").slice(0, 120), {
    body: String(m.texte || "").slice(0, 240), icon: "icone-192.png", badge: "icone-192.png", lang: "fr",
    tag: String(m.titre || "rb").slice(0, 40), data: {url: url.href}}));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const url = (e.notification.data || {}).url || self.registration.scope;
  e.waitUntil(self.clients.matchAll({type: "window", includeUncontrolled: true}).then(cs => {
    const ouvert = cs.find(c => c.url === url);
    return ouvert ? ouvert.focus() : self.clients.openWindow(url);
  }));
});
"""


def cle_indexnow() -> str:
    import hashlib
    depot = os.environ.get("GITHUB_REPOSITORY", "")
    return hashlib.sha256(f"radar-{depot}".encode()).hexdigest()[:32] if depot else ""


FAQ = [
    ("Radar Bourse est-il gratuit ?", "Oui, entièrement : pas d'inscription obligatoire, pas d'abonnement. Seule publicité : une bannière partenaire Ledger (portefeuilles crypto), signalée comme telle sur les pages crypto."),
    ("Les prévisions sont-elles fiables ?", "Ce sont des probabilités, pas des certitudes. La précision mesurée du modèle sur des périodes qu'il n'a jamais vues est affichée sur le site, ainsi que le suivi réel de chaque prévision publiée. Elle reste modeste : à peine meilleure que le hasard pour deviner le sens du prix. Les IA sont nettement plus fiables pour prévoir l'agitation (de combien un prix risque de bouger) que pour deviner s'il va monter."),
    ("D'où viennent les données ?", "Cours de Yahoo Finance (avec Binance et Stooq en secours), cours en direct de Binance et Finnhub, actualités de Finnhub et Yahoo, sentiment crypto d'alternative.me. Chaque titre passe un contrôle qualité à chaque mise à jour."),
    ("Comment la probabilité de hausse est-elle calculée ?", "Deux intelligences artificielles de conception différente analysent une quarantaine d'indicateurs techniques et de contexte sur dix ans d'historique. Leurs avis sont combinés, recalés sur ce qui s'est réellement passé, et testés chaque soir sur des années qu'elles n'ont jamais vues."),
    ("Est-ce un conseil en investissement ?", "Non. Ce sont des calculs automatiques, identiques pour tout le monde, publiés dans un but éducatif. Tu restes seul responsable de tes décisions et tu peux perdre tout l'argent investi."),
    ("Pourquoi deux intelligences artificielles ?", "Elles sont construites différemment et ne se trompent pas sur les mêmes cas. Quand elles sont d'accord, leurs prévisions ont été un peu plus souvent justes ; quand elles ne le sont pas, elles n'ont pas fait mieux que le hasard. Le site affiche donc toujours si elles sont d'accord, et ne donne jamais de signal fort en cas de désaccord."),
    ("Que veulent dire les marges d'erreur ?", "Un taux de réussite mesuré sur quelques années n'est jamais exact. La marge indique entre quelles valeurs se trouve probablement le vrai chiffre. Si elle contient 50 %, on ne peut pas affirmer que le radar fait mieux que pile ou face, et le site le dit."),
    ("Que veut dire « mieux que son marché » ?", "C'est la probabilité qu'un titre monte plus (ou baisse moins) que son indice de référence sur le mois qui vient : le CAC 40 pour les actions françaises, l'Euro Stoxx 50 pour les européennes, le S&P 500 pour les américaines et le Bitcoin pour les cryptos. Sa fiabilité est mesurée et affichée séparément."),
    ("Les vrais résultats sont-ils publiés ?", "Oui. Chaque prévision est enregistrée le jour même puis vérifiée un mois plus tard, sans retouche possible. La page « Résultats réels » affiche le taux de réussite mois par mois, même quand il n'est pas bon."),
    ("Comment garder mon portefeuille virtuel sur un autre appareil ?", "Dans la rubrique portefeuille, clique « Sauvegarder dans un fichier », puis « Restaurer un fichier » sur l'autre appareil. Le fichier reste chez toi : rien n'est envoyé sur Internet."),
    ("Mes données personnelles sont-elles collectées ?", "Non. Pas de compte, pas de cookie publicitaire. Favoris et portefeuille virtuel restent dans ton navigateur."),
]


def jsonld_faq() -> dict:
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in FAQ]}


def html_faq() -> str:
    return "".join(f"<details class='faq'><summary>{_e(q)}</summary><p>{_e(r)}</p></details>" for q, r in FAQ)


def _accueil_resume(payload: dict) -> str:
    """Version 56 : un résumé lisible de tout le site, écrit dans la page (Google lit le texte visible et suit les liens ;
    tant qu'il ne connaît que l'accueil, c'est par là qu'il découvre les recherches auxquelles le site répond)."""
    titres = payload.get("titres", [])
    n = len([t for t in titres if t.get("marche") != "tendances"])   # version 63 : même compte que le reste du site
    connus = [t for t in titres if t.get("ticker") in ("MC.PA", "AAPL", "NVDA", "TSLA", "AIR.PA", "TTE.PA", "MSFT", "BTC-USD", "ETH-USD", "SOL-USD")]
    exemples = ", ".join(f'<a href="titres/{slug(t["ticker"])}.html">prévision {_e(t["nom"])}</a>' for t in connus)
    blocs = [
        ("Prévisions bourse et crypto par IA", f"Chaque heure, {n} actions françaises, européennes, américaines et du monde entier, ETF et cryptomonnaies sont analysés : "
         f"de combien le prix peut bouger dans un mois, le risque de forte chute, et les chances de faire mieux que son marché. Par exemple : {exemples}. "
         '<a href="titres.html">Voir tous les titres</a>.'),
        ("Simulateur boursier gratuit", 'Un portefeuille virtuel de 10 000 € pour acheter et vendre sur les vrais cours, sans risque et sans compte. '
         '<a href="simulateur-boursier.html">Le simulateur boursier</a>.'),
        ("Outils gratuits", '<a href="outils/si-javais-investi.html">« Si j\'avais investi… »</a> sur les vrais cours, '
         '<a href="outils/convertisseur.html">convertisseur bitcoin euro et crypto</a>, '
         '<a href="outils/interets-composes.html">calculateur d\'intérêts composés</a> et '
         '<a href="outils/plus-value.html">calcul de plus-value et flat tax</a>.'),
        ("Actualité et risque de krach", 'L\'<a href="actu-bourse.html">actu bourse</a> et l\'<a href="actu-bitcoin.html">actu bitcoin</a> '
         'mises à jour chaque heure, et le <a href="krach-boursier.html">radar du risque de krach boursier</a> : peur des marchés, '
         'risque de forte chute calculé par l\'IA et articles qui parlent de krach ou de bulle.'),
        ("Jouer et apprendre", 'Le <a href="#prono">pronostic du jour</a>, l\'Arène pour remonter le temps face à l\'IA, '
         '<a href="guides.html">des guides pour débuter en Bourse</a> et <a href="apprendre.html">des mini-cours</a>.'),
        ("Une IA honnête, qui progresse", 'Toutes les prévisions sont vérifiées un mois plus tard et publiées dans les '
         '<a href="resultats.html">résultats réels</a>, ratés compris. Chaque nuit, l\'IA essaie de s\'améliorer : '
         '<a href="journal-ia.html">son journal</a>.'),
    ]
    return ('<section class="seo-resume" aria-labelledby="h-resume"><h2 id="h-resume">Radar Bourse en bref</h2>'
            + "".join(f"<h3>{_e(t)}</h3><p>{c}</p>" for t, c in blocs) + "</section>")


def liens_accueil(payload: dict) -> str:
    """Liens texte vers chaque page de titre, ajoutés en bas de l'accueil (Google suit les liens)."""
    items = "".join(f'<a href="titres/{slug(t["ticker"])}.html">{_e(t["nom"])}</a>' for t in payload.get("titres", []))
    n = len(payload.get("titres", []))   # version 95 : la liste reste lisible par Google mais repliée (plus discret à l'écran)
    return _accueil_resume(payload) + (f'<details class="seo-pli"><summary>Toutes les analyses détaillées ({n} titres) et les pages du site</summary><nav class="seo-liens" aria-label="Pages des titres">{items} '
            f'· <a href="titres.html">tous les titres</a> · <a href="outils.html">outils gratuits</a> · <a href="outils/si-javais-investi.html">si j\'avais investi…</a> · <a href="outils/convertisseur.html">convertisseur crypto</a> · <a href="apprendre.html">apprendre la Bourse</a> · <a href="glossaire.html">glossaire</a>'
            + ' · <a href="bourse-cette-semaine.html">la Bourse cette semaine</a> · <a href="avis-surs-verifies.html">avis de l\'IA vérifiés</a>'
            + "".join(f' · <a href="themes/{c}.html">{_e(h[:1].lower() + h[1:])}</a>' for c, h in __import__("bourse_bot.hebdo", fromlist=["x"]).themes_noms())
            + "".join(f' · <a href="marches/{m[0]}.html">{_e(m[1].lower())}</a>' for k, m in MARCHES.items()
                      if any(t.get("marche") == k for t in payload.get("titres", []))) + '</nav></details>')


def jsonld_accueil() -> dict:
    """Ce que Google utilise pour reconnaître le NOM du site (recherches « radar bourse », « bourse radar »…)."""
    base = url_site()
    depot = os.environ.get("GITHUB_REPOSITORY", "")
    org = {"@type": "Organization", "@id": (base or "") + "#org", "name": NOM, "url": base or None,
           "logo": {"@type": "ImageObject", "url": (base + "icone-512.png") if base else None, "width": 512, "height": 512},
           # version 66 : le dépôt public du projet, et les pages de droits d'auteur / données ouvertes
           # version 161 : les comptes officiels du projet (aide Google à relier le nom « Radar Bourse » à une vraie marque)
           "sameAs": ([f"https://github.com/{depot}"] if depot else []) + ["https://www.tiktok.com/@radar.bourse"]
                     + ([__import__("bourse_bot.config", fromlist=["x"]).SOUTIEN] if __import__("bourse_bot.config", fromlist=["x"]).SOUTIEN else [])}
    site = {"@type": "WebSite", "@id": (base or "") + "#site", "name": NOM,
            "alternateName": ["Radar-Bourse", "RadarBourse", "Bourse Radar", "Radar Bourse IA"],
            "url": base or None, "description": DESCRIPTION, "inLanguage": "fr-FR", "publisher": {"@id": (base or "") + "#org"},
            "copyrightHolder": {"@id": (base or "") + "#org"}, "copyrightYear": 2026,
            "license": (base + "credits.html") if base else None}
    rubriques = [("Prévisions par titre", "titres.html"), ("Simulateur boursier", "simulateur-boursier.html"),
                 ("Outils gratuits", "outils.html"), ("Si j'avais investi", "outils/si-javais-investi.html"),
                 ("Convertisseur crypto", "outils/convertisseur.html"), ("Résultats réels", "resultats.html"),
                 ("Guides", "guides.html"), ("Journal de l'IA", "journal-ia.html"),
                 ("Avis de l'IA vérifiés en public", "avis-surs-verifies.html"), ("La Bourse cette semaine", "bourse-cette-semaine.html"),
                 ("Actions par thème", "themes.html"), ("Données ouvertes", "donnees-ouvertes.html")]
    nav = {"@type": "ItemList", "@id": (base or "") + "#rubriques", "name": "Rubriques de Radar Bourse",
           "itemListElement": [{"@type": "SiteNavigationElement", "position": i + 1, "name": n, "url": (base + c) if base else c}
                               for i, (n, c) in enumerate(rubriques)]}
    appli = {"@type": "WebApplication", "@id": (base or "") + "#appli", "name": NOM, "url": base or None,
             "applicationCategory": "FinanceApplication", "operatingSystem": "Tous (navigateur web)", "isAccessibleForFree": True,
             "inLanguage": "fr-FR", "description": DESCRIPTION, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
    return {"@context": "https://schema.org", "@graph": [site, org, appli, nav]}


# ----------------------------------------------------------------------------
# Page « Résultats réels » : chaque prédiction publiée, vérifiée après coup
# ----------------------------------------------------------------------------
def _info_historique() -> tuple[int, str | None]:
    """Nombre de prédictions enregistrées et date de la première (pour annoncer les premiers résultats)."""
    try:
        import pandas as pd
        from . import historique
        h = historique.nettoyer(pd.read_csv(os.path.join(config.DOSSIER_HISTORIQUE, "predictions.csv"), usecols=["date"]))
        return len(h), (str(h["date"].min()) if len(h) else None)
    except Exception:
        return 0, None


def _mois(aaaa_mm: str) -> str:
    try:
        a, m = aaaa_mm.split("-")
        return f"{MOIS[int(m) - 1]} {a}"
    except (ValueError, IndexError):
        return aaaa_mm


def _marge(ic):
    return f" · marge {round(ic[0] * 100)} à {round(ic[1] * 100)}" if ic and ic[0] is not None else ""


def _taux(v):
    return "–" if v is None else f"{round(v * 100)} %"


def _lien_mois(m, D):
    return f"<a href='bilan/{m}.html'>{_e(_mois(m))}</a>" if m in (D.get("mois") or {}) else _e(_mois(m))


def _pages_bilan_mois(base, payload, dossier, csp):
    """Une page par mois : ce que les IA avaient prévu, ce qui s'est passé, le score honnête.
    Du contenu neuf chaque mois, et la preuve qu'on ne cache rien (même les ratés sont affichés)."""
    M = (((payload.get("suivi") or {}).get("detail") or {}).get("mois")) or {}
    if not M:
        return []
    noms = {t["ticker"]: t["nom"] for t in payload.get("titres", [])}
    os.makedirs(os.path.join(dossier, "bilan"), exist_ok=True)
    mois = sorted(M)
    out = []
    lien = lambda tk: (f"<a href='../titres/{slug(tk)}.html'>{_e(noms[tk])}</a>" if tk in noms else _e(aff_tk(tk)))
    for i, m in enumerate(mois):
        B, nm = M[m], _mois(m)
        nb_txt = f"{B['nb']:,}".replace(",", "\u202f")
        prov = B.get("attente", 0) > 0
        p, ref = B["precision"], B["reference"]
        ecart = p - ref
        verdict = ("mieux que la référence naïve" if ecart > 0.02 else "à peu près comme la référence naïve" if ecart > -0.02
                   else "moins bien que la référence naïve")
        corps = (f"<p class='muted'>Le bilan du mois</p><h1>{_e(nm)} : les prévisions du radar vérifiées</h1>"
                 + (f"<div class='carte'><p style='margin:0'><b>Bilan provisoire.</b> {B['attente']} prévisions de ce mois attendent encore "
                    "leur échéance (un mois après leur publication). Les chiffres vont encore bouger.</p></div>" if prov else "")
                 + f"<p>En {_e(nm)}, le radar a publié des prévisions sur {B['nb_jours']} jours. <b>{nb_txt}</b> ont été vérifiées un mois plus tard. "
                 f"Résultat : <b>{_taux(p)}</b> de bonnes directions, soit <b>{verdict}</b> ({_taux(ref)} en répondant toujours "
                 f"« {'hausse' if B['part_hausse'] >= .5 else 'baisse'} »). Sur un seul mois, la chance pèse beaucoup : "
                 "c'est la durée qui compte, voir les <a href='../resultats.html'>résultats depuis le début</a>.</p>")
        cases = [(_taux(p), "bonnes directions"), (_taux(ref), "référence : toujours la même réponse")]
        if B.get("marche"):
            cases.append((_taux(B["marche"]["precision"]), f"bons pronostics « mieux que son marché » ({B['marche']['nb']} cas)"))
        if B.get("agitation"):
            cases.append((_taux(B["agitation"]["dans"]), f"des prix sont restés dans l'agitation prévue (attendu : environ 2 sur 3)"))
        if B.get("fourchette"):
            cases.append((_taux(B["fourchette"]["taux"]), f"prix final dans la fourchette (promis : 80 %)"))
        corps += "<div class='carte grille'>" + "".join(f"<div class='k'><b>{v}</b><span>{l}</span></div>" for v, l in cases) + "</div>"
        if B.get("agitation"):
            r = B["agitation"]["ratio_median"]
            corps += ("<h2>L'agitation prévue</h2><p>C'est ce que les IA prévoient le mieux. En général, le prix a bougé de "
                      f"<b>{round(r * 100)} %</b> de l'agitation annoncée"
                      + (" : les marchés ont été plus calmes que prévu." if r < .7 else " : plus agités que prévu." if r > 1.3 else " : à peu près ce qui était prévu.")
                      + "</p>")
        if B.get("confiance"):
            corps += ("<h2>Selon le niveau de confiance</h2><div class='carte'><table>"
                      + "".join(f"<tr><td>Confiance {_e(c['nom'])}</td><td class='m'>{c['nb']} cas</td><td class='m'>{_taux(c['precision'])} justes</td></tr>" for c in B["confiance"])
                      + "</table></div>")
        if B.get("par_type"):
            corps += ("<h2>Par type de titre</h2><div class='carte'><table>"
                      + "".join(f"<tr><td>{_e(x['nom'])}</td><td class='m'>{x['nb']} cas</td><td class='m'>{_taux(x['precision'])} justes</td></tr>" for x in B["par_type"])
                      + "</table></div>")
        ligne = lambda r: (f"<li>{lien(r['ticker'])} le {_e(date_longue(str(r['date'])))} : {round(r['proba'] * 100)} chances sur 100 de hausse, "
                           f"résultat {_pct(r['rendement_reel'])}</li>")
        if B.get("beaux_coups"):
            corps += "<h2>Les plus beaux coups</h2><ul>" + "".join(ligne(r) for r in B["beaux_coups"]) + "</ul>"
        if B.get("rates"):
            corps += ("<h2>Les pires ratés</h2><p class='muted'>Affichés aussi : un radar qui ne montre que ses réussites ment.</p><ul>"
                      + "".join(ligne(r) for r in B["rates"]) + "</ul>")
        prec, suiv = (mois[i - 1] if i else None), (mois[i + 1] if i + 1 < len(mois) else None)
        corps += ("<p style='display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap'>"
                  + (f"<a href='{prec}.html'>← {_e(_mois(prec))}</a>" if prec else "<span></span>")
                  + (f"<a href='{suiv}.html'>{_e(_mois(suiv))} →</a>" if suiv else "<a href='../index.html'>Prévisions du jour →</a>") + "</p>"
                  "<p class='muted'>Projet éducatif : ces résultats ne garantissent rien pour l'avenir. Pas un conseil en investissement.</p>")
        chemin = f"bilan/{m}.html"
        titre = f"Bilan {nm} : les prévisions boursières du radar vérifiées | {NOM}"
        desc = f"{nm} : {_taux(p)} de bonnes directions sur {B['nb']} prévisions vérifiées, beaux coups et pires ratés, sans rien cacher."
        jsonld = {"@context": "https://schema.org", "@type": "Article", "headline": f"Bilan {nm} des prévisions du radar",
                  "datePublished": f"{m}-01", "inLanguage": "fr-FR", "isAccessibleForFree": True, "author": {"@type": "Organization", "name": NOM}}
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(_page(base, titre, desc, chemin, corps, jsonld, csp))
        out.append((chemin, "weekly" if prov else "yearly"))
    return out


def _page_resultats(base, payload, dossier, csp):
    S = payload.get("suivi") or {}
    D = S.get("detail") or {}
    horizon = payload.get("horizon", 20)
    nb_total, premiere = _info_historique()
    corps = ("<h1>Les résultats réels du radar</h1>"
             "<p class='muted'>Chaque prévision publiée est enregistrée le jour même, puis comparée à ce qui s'est "
             f"vraiment passé {horizon} séances plus tard. Rien n'est recalculé après coup : c'est la seule preuve qui compte, "
             "et elle est affichée même quand elle n'est pas flatteuse.</p>")
    if not S.get("nb_verifiees"):
        quand = ""
        if premiere:
            try:
                from datetime import timedelta
                d0 = datetime.strptime(premiere, "%Y-%m-%d") + timedelta(days=30)
                quand = f" Les premiers résultats arriveront vers le <b>{date_longue(d0.strftime('%Y-%m-%d'))}</b>."
            except ValueError:
                pass
        corps += (f"<div class='carte'><p style='margin:0'><b>Le suivi vient de commencer.</b> {nb_total} prédictions sont "
                  f"déjà enregistrées{f' depuis le {date_longue(premiere)}' if premiere else ''} et attendent leur échéance.{quand}</p></div>")
    else:
        base_h = D.get("base_hausse")
        F, R, FO = D.get("fourchette") or {}, D.get("marche") or {}, D.get("forts") or {}
        corps += "<div class='carte grille'>" + "".join(
            f"<div class='k'><b>{v}</b><span>{lib}</span></div>" for v, lib in (
                (f"{S['nb_verifiees']:,}".replace(",", "\u202f"), "prédictions vérifiées"),
                (_taux(S.get("precision")), "bonnes directions (hausse ou baisse)" + _marge(D.get("ic_precision"))),
                (_taux(max(base_h, 1 - base_h)) if base_h is not None else "–", "en répondant toujours la même chose (référence)"),
                (_taux(F.get("taux")), f"prix final dans la fourchette (promis : 80 %, {F.get('nb', 0)} cas)"),
                # version 145 : le résultat hors cryptos, à côté de sa propre référence (les cryptos tirent le total)
                (_taux((D.get("hors_cryptos") or {}).get("precision")),
                 f"bonnes directions hors cryptos ({(D.get('hors_cryptos') or {}).get('nb', 0)} cas ; référence "
                 f"{_taux((D.get('hors_cryptos') or {}).get('base'))})" + _marge((D.get("hors_cryptos") or {}).get("ic"))),
                (_taux(FO.get("precision")), f"signaux forts gagnants ({FO.get('nb', 0)} cas" + (" : trop peu pour conclure)" if FO.get("nb", 0) < 100 else ")") + _marge(FO.get("ic"))),
                (_taux((D.get("accord") or {}).get("precision")), f"justes quand les deux IA étaient d'accord ({(D.get('accord') or {}).get('nb', 0)} cas)"),
                (_taux((D.get("accord") or {}).get("precision_desaccord")), f"justes quand elles ne l'étaient pas ({(D.get('accord') or {}).get('nb_desaccord', 0)} cas"
                 + (" : trop peu pour conclure)" if (D.get("accord") or {}).get("nb_desaccord", 0) < 300 else ")")),
                (_taux(R.get("precision")), f"bons pronostics « mieux que son marché » ({R.get('nb', 0)} cas)"),
            )) + "</div>"
        corps += _fourchette_marches_html(D) + _echantillon_html(D)
        p, ref = S.get("precision"), (max(base_h, 1 - base_h) if base_h is not None else None)
        icp = D.get("ic_precision")
        if p is not None and ref is not None:
            corps += ("<p><b>Verdict honnête :</b> " + (
                "le radar fait mieux que la référence naïve, même en tenant compte de la marge d'erreur. L'écart doit encore tenir dans la durée."
                if icp and icp[0] > ref else
                "le radar a un meilleur chiffre que la référence naïve, mais la marge d'erreur est trop large pour affirmer que ce n'est pas de la chance."
                if p > ref else
                "le radar ne fait pas mieux que la référence naïve sur cette période. C'est fréquent : la Bourse est très difficile à prévoir."
            ) + f" Période vérifiée : du {date_longue(D['premiere'])} au {date_longue(D['derniere'])}.</p>")
        # version 92 (audit) : 455 prédictions faites sur quelques jours ne valent pas 455 cas indépendants. On le dit.
        try:
            # version 145 : le nombre de jours vient du bilan complet (avant : des 120 dernières lignes affichées, d'où « 2 jours »)
            jours = D.get("nb_jours") or len({r.get("date") for r in (payload.get("resultats") or []) if r.get("date")})
            types = D.get("par_type") or []
            gros = max(types, key=lambda m: m["nb"]) if types else None
            part = gros["nb"] / max(1, sum(m["nb"] for m in types)) if gros else 0
            if S.get("nb_verifiees") and (jours and jours < 40 or part > .5):
                corps += ("<div class='carte' style='border-left:4px solid #e0b444'><p style='margin:0'><b>À lire avant de juger.</b> "
                          + (f"Ces {S['nb_verifiees']:,} prédictions ont été faites sur seulement <b>{jours} jour{'s' if jours > 1 else ''} de prévisions</b>. ".replace(",", "\u202f") if jours else "")
                          + (f"{round(part * 100)} % d'entre elles portent sur un seul type de titre ({_e(gros['nom'].lower())}), qui bougent souvent tous ensemble. " if part > .5 else "")
                          + "En pratique, cela vaut beaucoup moins que des centaines de cas indépendants : ces chiffres ne prouvent encore rien, ni en bien ni en mal.")
                if F.get("taux") is not None and F.get("nb", 0) >= 50 and F["taux"] < .7:
                    corps += (f" La fourchette, elle, <b>n'a pas tenu sa promesse</b> sur cette période ({_taux(F['taux'])} au lieu de 80 %) : "
                              "les mouvements ont été plus forts que prévu. C'est affiché tel quel et suivi dans la durée.")
                corps += "</p></div>"
        except Exception:
            pass
        if D.get("par_mois"):
            corps += ("<h2>Mois par mois</h2><div class='carte'><table><tr><td><b>Mois</b></td><td><b>Vérifiées</b></td><td><b>Justes</b></td></tr>"
                      + "".join(f"<tr><td>{_lien_mois(m['nom'], D)}</td><td class='m'>{m['nb']}</td><td class='m'>{_taux(m['precision'])}</td></tr>" for m in D["par_mois"][-12:])
                      + "</table></div>")
        if D.get("par_type"):
            corps += ("<h2>Par type de titre</h2><p class='muted'>À comparer à la référence : le taux obtenu en répondant toujours la même chose "
                      "(toujours « hausse » ou toujours « baisse », la meilleure des deux) sur le même groupe.</p><div class='carte' style='overflow-x:auto' tabindex='0'><table>"
                      "<tr><td><b>Type</b></td><td class='m'><b>Cas</b></td><td class='m'><b>Justes</b></td><td class='m'><b>Référence</b></td><td><b>Verdict</b></td></tr>"
                      + "".join(f"<tr><td>{_e(m['nom'])}</td><td class='m'>{m['nb']}</td><td class='m'>{_taux(m['precision'])}</td>"
                                f"<td class='m'>{_taux(m.get('base'))}</td><td>"
                                + ("trop peu de cas" if m["nb"] < 100 else
                                   "<span class=up>mieux</span>" if m.get("base") is not None and m["precision"] > m["base"] + .02 else
                                   "<span class=down>moins bien</span>" if m.get("base") is not None and m["precision"] < m["base"] - .02 else "pareil")
                                + "</td></tr>" for m in D["par_type"])
                      + "</table></div>")
        cal = [c for c in D.get("calibration", []) if c["nb"]]
        if D.get("calibration_actions") is not None:   # version 145 : actions et cryptos séparées
            def _tab_cal(L, titre):
                L = [c for c in L if c["nb"]]
                return (f"<h3>{titre}</h3>" + _svg_calibration(L, titre) + "<div class='carte'><table>" + "".join(
                    f"<tr><td>Annoncé {_e(c['tranche'])}</td><td class='m'>{c['nb']} cas</td><td class='m'>"
                    + (f"monté {_taux(c['taux_hausse'])}" if c["nb"] >= 20 else "trop peu de cas") + "</td></tr>" for c in L)
                    + "</table></div>") if L else ""
            corps += ("<h2>Les probabilités tiennent-elles leurs promesses ?</h2><p class='muted'>Quand le radar annonçait une probabilité "
                      "de hausse donnée, à quelle fréquence le cours a-t-il vraiment monté ? Si tout allait bien, « 55–60 % » monterait "
                      "environ 57 fois sur 100. Sur une période courte, un mouvement général (toutes les cryptos qui baissent ensemble, par "
                      "exemple) peut tout décaler : c'est pourquoi actions et cryptos sont séparées.</p>"
                      + _tab_cal(D["calibration_actions"], "Actions, ETF et indices") + _tab_cal(D["calibration_cryptos"], "Cryptos"))
            cal = []
        if cal:
            corps += ("<h2>Les probabilités tiennent-elles leurs promesses ?</h2><p class='muted'>Quand le radar annonçait "
                      "une probabilité donnée, à quelle fréquence le cours a-t-il vraiment monté ?</p><div class='carte'><table>"
                      + "".join(f"<tr><td>Annoncé {_e(c['tranche'])}</td><td class='m'>{c['nb']} cas</td><td class='m'>"
                                + (f"monté {_taux(c['taux_hausse'])}" if c["nb"] >= 20 else "trop peu de cas") + "</td></tr>" for c in cal)
                      + "</table></div>")
        lignes = payload.get("resultats") or []
        if lignes:
            corps += ("<h2>Les dernières prédictions vérifiées</h2><div class='carte' style='overflow-x:auto' tabindex='0'><table>"
                      "<tr><td><b>Date</b></td><td><b>Titre</b></td><td><b>Proba</b></td><td><b>Réel</b></td><td><b>Résultat</b></td></tr>"
                      + "".join(f"<tr><td class='m'>{_e(r['date'])}</td><td><a href='titres/{slug(r['ticker'])}.html'>{_e(aff_tk(r['ticker']))}</a>"
                                f"{' ★' if r.get('fort') else ''}</td><td class='m'>{_taux(r.get('proba'))}</td><td>{_pct(r['rendement_reel'])}</td>"
                                f"<td>{'<span class=up>Juste</span>' if r['juste'] else '<span class=down>Faux</span>'}</td></tr>" for r in lignes[:120])
                      + "</table></div><p class='muted'>★ : signal fort. « Juste » : la direction annoncée (hausse si probabilité &gt; 50 %) s'est réalisée.</p>")
    corps += ("<h2>Comment lire ces chiffres</h2><p>La « marge » indique entre quelles valeurs se trouve probablement le vrai taux de réussite "
              "(95 chances sur 100). Elle est approximative, car les prévisions d'un même jour se ressemblent : elle est sans doute un peu trop étroite. "
              "Une probabilité de 60 % se trompe, par définition, 4 fois sur 10. "
              "Sur quelques semaines, la chance ou la malchance pèse beaucoup : il faut plusieurs mois de suivi et des centaines "
              "de cas pour juger. Ces résultats ne garantissent rien pour l'avenir.</p>"
              + (f"<p class='muted'>{D['douteuses']} vérification{'s' if D['douteuses'] > 1 else ''} écartée{'s' if D['douteuses'] > 1 else ''} : "
                 "le cours a varié de plus de 500 % en un mois, presque toujours une donnée cassée chez le fournisseur (changement de jeton ou "
                 "de symbole). Elles ne comptent ni pour ni contre l'IA.</p>" if (D or {}).get("douteuses") else "")
              + "<p><a class='btn' href='index.html'>Voir les prévisions du jour</a></p>")
    titre = f"Résultats réels : les prévisions du radar vérifiées | {NOM}"
    desc = "Chaque prévision publiée par Radar Bourse est vérifiée après coup : taux de réussite réel, fourchettes, signaux forts, mois par mois."
    with open(os.path.join(dossier, "resultats.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, titre, desc, "resultats.html", corps, csp=csp))


# ----------------------------------------------------------------------------
# Image du jour (format portrait 1080 × 1350, idéal Instagram / TikTok / X / WhatsApp)
# ----------------------------------------------------------------------------
def _humeur(titres):
    base = [t for t in titres if t.get("marche") != "tendances"]
    au = [t for t in base if t.get("au_dessus_200") is not None]
    largeur = sum(t["au_dessus_200"] for t in au) / len(au) if au else None
    achats = sum(str(t.get("signal", "")).startswith("ACHAT") for t in titres)
    ventes = sum(str(t.get("signal", "")).startswith("VENTE") for t in titres)
    if largeur is None:
        return "Mitigé", largeur
    if largeur >= 0.6 and achats > ventes:
        return "Optimiste", largeur
    if largeur < 0.4 or ventes > achats * 1.5:
        return "Prudent", largeur
    return "Mitigé", largeur


def _image_du_jour(payload: dict, chemin: str, base: str = "") -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    W, H = 1080, 1350
    fond, carte, ligne_c, blanc, gris = "#0b1424", "#132038", "#22314a", "#f2f5fa", "#93a3bb"
    vert, rouge, bleu, ambre = "#35c27d", "#ff6b62", "#7398ff", "#e5b453"
    img = Image.new("RGB", (W, H), fond)
    dr = ImageDraw.Draw(img)

    def police(taille, gras=False):
        for nom in (("DejaVuSans-Bold.ttf" if gras else "DejaVuSans.ttf"), ("arialbd.ttf" if gras else "arial.ttf")):
            for dossier in ("/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/", ""):
                try:
                    return ImageFont.truetype(dossier + nom, taille)
                except Exception:
                    continue
        return ImageFont.load_default()

    def pct(v):
        return "–" if v is None else f"{'+' if v > 0 else ''}{v * 100:.1f} %".replace(".", ",")

    def couper(txt, f, largeur):
        while dr.textlength(txt, font=f) > largeur and len(txt) > 4:
            txt = txt[:-2] + "…" if not txt.endswith("…") else txt[:-2] + "…"
        return txt

    titres = payload.get("titres", [])
    try:
        dt = datetime.strptime(payload.get("date_donnees", ""), "%Y-%m-%d")
        jour = f"{dt.day} {MOIS[dt.month - 1]} {dt.year}"
    except ValueError:
        jour = ""
    M = 64
    # en-tête
    dr.ellipse((M, 78, M + 26, 104), fill=vert)
    dr.text((M + 44, 60), NOM, font=police(54, True), fill=blanc)
    dr.text((M, 140), f"Le point du {jour}" if jour else "Le point du jour", font=police(36), fill=gris)
    mot, largeur = _humeur(titres)
    coul = {"Optimiste": vert, "Prudent": rouge}.get(mot, ambre)
    dr.rounded_rectangle((M, 214, W - M, 360), radius=22, fill=carte)
    dr.text((M + 34, 236), "MÉTÉO DU MARCHÉ", font=police(24, True), fill=gris)
    dr.text((M + 34, 272), mot, font=police(64, True), fill=coul)
    if largeur is not None:
        dr.text((W - M - 34, 250), f"{round(largeur * 100)} %", font=police(52, True), fill=blanc, anchor="ra")
        dr.text((W - M - 34, 316), "des titres en tendance haussière", font=police(22), fill=gris, anchor="ra")
    # indices
    y = 392
    ind = [i for i in payload.get("indices", []) if i["nom"].replace(" (ETF)", "") in ("CAC 40", "S&P 500", "Nasdaq 100", "Bitcoin")][:4]
    if ind:
        lw = (W - 2 * M - 3 * 16) / max(len(ind), 1)
        for i, x in enumerate(ind):
            x0 = M + i * (lw + 16)
            dr.rounded_rectangle((x0, y, x0 + lw, y + 128), radius=18, fill=carte)
            dr.text((x0 + 22, y + 18), couper(x["nom"], police(24, True), lw - 40), font=police(24, True), fill=gris)
            v = x.get("var_jour")
            dr.text((x0 + 22, y + 60), pct(v), font=police(40, True), fill=vert if (v or 0) >= 0 else rouge)
        y += 160
    # plus fortes probabilités de hausse
    dr.text((M, y), "Plus forte probabilité de hausse à un mois", font=police(32, True), fill=blanc)
    y += 58
    top = sorted([t for t in titres if t.get("proba_hausse") is not None and t.get("qualite_ok", True) and t.get("avis_net") is not False],
                 key=lambda t: -t["proba_hausse"])[:4]
    for t in top:
        dr.rounded_rectangle((M, y, W - M, y + 88), radius=16, fill=carte)
        dr.text((M + 26, y + 16), couper(t["nom"], police(34, True), 560), font=police(34, True), fill=blanc)
        dr.text((M + 26, y + 58), t["ticker"] + ("  · signal fort" if t.get("signal_fort") else ""), font=police(22), fill=gris)
        p = t["proba_hausse"]
        bx0, bx1 = W - M - 360, W - M - 160
        dr.rounded_rectangle((bx0, y + 40, bx1, y + 54), radius=7, fill=ligne_c)
        dr.rounded_rectangle((bx0, y + 40, bx0 + (bx1 - bx0) * p, y + 54), radius=7, fill=bleu)
        dr.text((W - M - 26, y + 24), f"{round(p * 100)} %", font=police(40, True), fill=blanc, anchor="ra")
        y += 100
    forts = sum(1 for t in titres if t.get("signal_fort"))
    y += 8
    dr.text((M, y), f"{forts} signal fort aujourd'hui" if forts == 1 else f"{forts} signaux forts aujourd'hui",
            font=police(30, True), fill=bleu)
    # avertissement très visible
    dr.rounded_rectangle((M, H - 250, W - M, H - 120), radius=20, outline=ambre, width=4, fill="#2a2210")
    dr.text((M + 30, H - 230), "⚠ Rien n'est sûr.", font=police(36, True), fill=ambre)
    dr.text((M + 30, H - 180), "Probabilités statistiques, pas des conseils. Elles se trompent souvent.",
            font=police(24), fill=blanc)
    site_txt = (base or "").replace("https://", "").rstrip("/")
    dr.text((M, H - 86), site_txt or "Projet éducatif gratuit", font=police(28, True), fill=gris)
    img.save(chemin, optimize=True)
    return True


# ----------------------------------------------------------------------------
# Page « Ce que sait l'IA » : son manuel de Bourse et le verdict de ses tests
# ----------------------------------------------------------------------------
def _fiche_valeurs(payload):
    """Les chiffres de la fiche technique, tirés des tests du soir (rien n'est écrit à la main)."""
    M = payload.get("modele") or {}
    F, R, Rel = M.get("fourchette") or {}, M.get("risque") or {}, M.get("relatif") or {}
    C = R.get("chute") or {}
    S = ((payload.get("suivi") or {}).get("detail") or {}).get("fourchette") or {}
    return M, F, R, Rel, C, S


def _page_fiche_ia(base, payload, dossier, csp):
    """Version 50 : la fiche technique de l'IA, comme en publient les acteurs sérieux. Mise à jour à chaque calcul du soir."""
    M, F, R, Rel, C, S = _fiche_valeurs(payload)
    p = lambda v, d=1: "–" if v is None else f"{v * 100:.{d}f} %".replace(".", ",")
    n = lambda v: "–" if v is None else f"{v:,}".replace(",", " ")
    nb_titres = len([t for t in payload.get("titres", []) if t.get("marche") != "tendances"])
    note_chute = "–" if C.get("auc") is None else f"{C['auc']:.3f}".replace(".", ",")
    A, SR = R.get("avis_surs") or {}, R.get("sens_recent") or {}
    lignes = [
        ("Sens du prix à un mois", f"{p(M.get('precision'))} de bonnes réponses", f"référence « toujours la réponse la plus fréquente » : {p(M.get('precision_base'))}",
         "Pas mieux que la référence : le site n'affiche un avis que là où il a fait ses preuves." if (M.get("precision") or 0) - (M.get("precision_base") or 0) < 0.005 else "Un peu mieux que la référence."),
        ("Faire mieux que son marché", f"{p(Rel.get('precision'))} de bonnes réponses", f"référence : {p(Rel.get('precision_base'))}",
         "Petit avantage, mesuré sur des années jamais vues." if (Rel.get("precision") or 0) > (Rel.get("precision_base") or 1) else "Pas d'avantage prouvé."),
        ("Agitation à un mois", f"erreur habituelle {p(R.get('erreur_ia'))}", f"méthode simple : {p(R.get('erreur_naif'))}",
         "Prouvé : nettement mieux que la méthode simple." if R.get("prouve") else "Pas encore prouvé."),
        ("Plus ou moins agité le mois prochain : avis sûrs", f"{p(A.get('taux'))} de bonnes réponses",
         f"environ {p(A.get('couverture'), 0)} des cas · règle simple « retour à la normale » dans les mêmes cas : {p(A.get('regle_simple'))}",
         (f"Au moins 77 % {A.get('annees_77')} années sur {A.get('annees')} ; seuil appris chaque année sur les seules années d'avant."
          if A.get("annees") else "Pas encore mesuré.")),
        ("Plus ou moins agité le mois prochain : avis très sûrs", f"{p((A.get('tres') or {}).get('taux'))} de bonnes réponses",
         f"environ {p((A.get('tres') or {}).get('couverture'), 0)} des cas",
         f"Pire année : {p((A.get('tres') or {}).get('pire_annee'))} ; même méthode, seuil plus exigeant." if A.get("tres") else "Pas encore mesuré."),
        ("Plus ou moins agité le mois prochain : tous les cas", f"{p(SR.get('taux'))} de bonnes réponses", f"réponse la plus fréquente : {p(SR.get('base'))}",
         "Prouvé : au-dessus de 60 % chaque année." if SR.get("annees") and SR.get("annees_60") == SR.get("annees") else "Mesuré sur des années jamais vues."),
        ("Risque de chute de plus de 10 %", f"note de tri {note_chute}",
         f"titres jugés les plus à risque : {p(C.get('taux_risque_haut'))} de chutes, contre {p(C.get('base'))} d'habitude",
         "Prouvé : la prévision la plus fiable du radar." if C.get("prouve") else "Pas encore prouvé."),
        ("Fourchette « 8 fois sur 10 »", f"tenue {p(F.get('couverture'))} du temps", f"promis : 80 % · sans correction : {p(F.get('couverture_brute'))}",
         "Promesse tenue à quelques points près." if F.get("couverture") and abs(F["couverture"] - .8) < .03 else "À surveiller."),
        ("Fourchette selon la nervosité du marché (en test, v132)",
         (f"jours nerveux : tenue {p((F.get('regime') or {}).get('jours_nerveux_nouvelle'))}" if (F.get('regime') or {}).get('jours_nerveux_nouvelle') is not None else "en attente du calcul du soir"),
         (f"méthode actuelle les mêmes jours : {p((F.get('regime') or {}).get('jours_nerveux_actuelle'))}" if (F.get('regime') or {}).get('jours_nerveux_actuelle') is not None else "élargissement unique"),
         ("Adoptée : fourchettes ajustées selon l'agitation de chaque marché." if (F.get('regime') or {}).get('adopte')
          else f"Non adoptée pour l'instant : {(F.get('regime') or {}).get('raison') or 'pas encore mesurée'}.")),
        ("Fourchette v2 : par marché, bas et haut réglés à part (en test, v134)",
         (" · ".join(f"{k} : {p(v.get('nouvelle'))}" for k, v in ((F.get('v2') or {}).get('par_marche') or {}).items()) or "en attente du calcul du soir"),
         (" · ".join(f"{k} avec la méthode actuelle : {p(v.get('actuelle'))}" for k, v in ((F.get('v2') or {}).get('par_marche') or {}).items()) or "élargissement unique"),
         ("Adoptée : chaque marché a son propre réglage." if (F.get('v2') or {}).get('adopte')
          else f"Non adoptée pour l'instant : {(F.get('v2') or {}).get('raison') or 'pas encore mesurée'}.")),
        ("Fourchette extrême « 9 fois sur 10 »", f"tenue {p(F.get('couverture_extreme'))} du temps", "promis : 90 %",
         "Promesse tenue à quelques points près." if F.get("couverture_extreme") and abs(F["couverture_extreme"] - .9) < .03 else "À surveiller."),
        ("Agitation sur une semaine", "plus proche de la réalité 57,7 % du temps", "que « comme la semaine dernière »",
         "Prouvé : meilleure 24 années sur 24 (test du 28 octobre 2026 sur 328 000 cas)."),
    ]
    tableau = ("<div class='carte' style='overflow-x:auto' tabindex='0' role='region' aria-label='Résultats mesurés'><table><tr><td><b>Ce que l'IA prévoit</b></td><td><b>Résultat</b></td><td><b>À comparer à</b></td><td><b>Verdict</b></td></tr>"
               + "".join(f"<tr><td>{_e(a)}</td><td class='m'>{_e(b)}</td><td>{_e(c)}</td><td>{_e(d)}</td></tr>" for a, b, c, d in lignes) + "</table></div>")
    direct = (f"<p>En conditions réelles, depuis la mise en ligne : sur {n(S.get('nb'))} prévisions arrivées à échéance, le prix est resté dans la fourchette "
              f"<b>{p(S.get('taux'))}</b> du temps (promis : 80 %).</p>") if S.get("nb") else ""
    direct += _fourchette_marches_html((payload.get("suivi") or {}).get("detail"))
    corps = ("<h1>Fiche technique de l'IA du radar</h1>"
             f"<p class='muted'>Mise à jour automatiquement à chaque calcul du soir · dernière évaluation : {_e(M.get('date_evaluation') or '–')}</p>"
             "<p>Cette page dit ce que l'IA sait faire, ce qu'elle ne sait pas faire, et comment on le vérifie. Tous les chiffres viennent de tests sur des "
             "périodes que l'IA n'avait <b>jamais vues</b> pendant son apprentissage.</p>"
             "<h2>Résultats mesurés</h2>" + tableau + direct
             + f"<p class='muted'>Prévisions testées : {n(M.get('nb_tests'))} · période : {_e(M.get('periode') or '–')} · recette : {_e(M.get('configuration') or '–')}.</p>"
             "<h2>Données utilisées</h2><ul>"
             f"<li><b>{nb_titres} titres</b> suivis : actions françaises, européennes, américaines et du monde entier (Japon, Chine, Royaume-Uni, Inde, Canada, Brésil…), ETF, indices et cryptomonnaies.</li>"
             "<li>Cours quotidiens sur tout l'historique disponible (jusqu'à 25 ans) : Yahoo Finance, avec Binance, CryptoCompare et Stooq en secours.</li>"
             "<li>Contexte du marché : VIX (peur sur les marchés), taux d'intérêt, dollar, or, pétrole, sentiment crypto.</li>"
             "<li>Contrôle qualité automatique : cours figés, trous, sauts anormaux et comparaison entre deux sources ; un titre douteux est exclu des signaux.</li></ul>"
             "<h2>Comment on teste, sans tricher</h2><ul>"
             "<li><b>Test « walk-forward »</b> : l'IA apprend sur le passé, puis prévoit une période qu'elle n'a jamais vue, avec un écart d'un mois entre les deux pour qu'aucune information du futur ne fuie.</li>"
             "<li><b>Marges d'erreur réalistes</b> : on tire des mois entiers au hasard (les jours d'un même mois se ressemblent), ce qui évite de se croire plus précis qu'on ne l'est.</li>"
             "<li><b>Examen final</b> : une amélioration n'est adoptée que si elle bat la référence de façon sûre même en comptant toutes les méthodes essayées, sur la majorité des années et sur les deux dernières années.</li>"
             "<li><b>Champion contre challenger</b> : une nouvelle version ne remplace l'ancienne que si elle fait mieux, de façon prouvée.</li>"
             "<li><b>Calibrage</b> : les fourchettes sont corrigées pour tenir leur promesse. Neuf autres corrections ont été testées sur 515 000 cas réels ; aucune ne faisait mieux.</li></ul>"
             "<h2>Ce que l'IA ne sait pas faire</h2><ul>"
             + (f"<li>Dire avec assurance si un prix sera plus haut ou plus bas dans un mois : elle fait à peine mieux que la réponse la plus simple "
                f"({p(M.get('precision'))} contre {p(M.get('precision_base'))}), soit environ une bonne réponse de plus tous les {round(1 / max(0.005, (M.get('precision') or 0) - (M.get('precision_base') or 0)))} avis. Le site le dit sur chaque fiche.</li>"
                if (M.get("precision") or 0) - (M.get("precision_base") or 0) >= 0.005 else
                "<li>Dire si un prix sera plus haut ou plus bas dans un mois : sur ce point, elle ne fait pas mieux que des règles simples. Le site le dit sur chaque fiche.</li>")
             + "<li>Prévoir les événements imprévisibles : annonces, crises, décisions politiques, piratages.</li>"
             "<li>Garantir l'avenir : des résultats passés, même testés honnêtement, peuvent ne pas se répéter.</li></ul>"
             "<h2>Surveillance</h2><ul>"
             "<li>Le site est recalculé toutes les heures ; s'il prend du retard, il est relancé automatiquement et un bandeau prévient les visiteurs.</li>"
             "<li>Chaque prévision publiée est enregistrée, puis vérifiée à son échéance : voir les <a href='resultats.html'>résultats réels</a>.</li>"
             "<li>Le risque de chute est suivi en public chaque mois : voir le <a href='suivi-chute.html'>suivi du risque de chute</a>.</li></ul>"
             "<p class='muted'>Projet éducatif. Rien de tout cela n'est un conseil en investissement. Voir aussi <a href='connaissances.html'>ce que sait l'IA</a>.</p>")
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "TechArticle", "headline": "Fiche technique de l'IA du radar", "inLanguage": "fr-FR",
         "dateModified": datetime.now().strftime("%Y-%m-%d"), "author": {"@type": "Organization", "name": NOM},
         "about": "Prévisions boursières par intelligence artificielle : méthode de test, précision mesurée et limites"},
        _jsonld_fil(base, [(NOM, ""), ("Fiche technique de l'IA", "fiche-technique-ia.html")])]}
    with open(os.path.join(dossier, "fiche-technique-ia.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Fiche technique de l'IA : méthode, tests et précision | {NOM}",
                      "Ce que l'IA de Radar Bourse sait prévoir, avec quelle précision, comment elle est testée sans tricher, et ses limites. Mis à jour chaque soir.",
                      "fiche-technique-ia.html", corps, jsonld, csp))
    return True


def _page_404(base, dossier, csp, payload=None):
    """Version 51 : une vraie page « introuvable » au design du site (au lieu de la page brute de GitHub).
    Elle peut s'afficher à n'importe quelle profondeur : tous ses liens partent de l'adresse du site (<base>)."""
    corps = ("<h1>Cette page n'existe pas (ou plus)</h1>"
             "<p>Le lien est peut-être ancien, ou le titre a quitté la liste suivie par le radar.</p>"
             "<div class='carte'><p><b>Pour retrouver ce que tu cherchais :</b></p><ul class='liste'>"
             "<li><a href='index.html'>L'appli : prévisions de toutes les actions et cryptos</a></li>"
             "<li><a href='titres.html'>Tous les titres suivis</a></li><li><a href='guides.html'>Les guides</a></li>"
             "<li><a href='resultats.html'>Les résultats réels de l'IA</a></li><li><a href='en/index.html' hreflang='en' lang='en'>English version</a></li>"
             "</ul></div><p><a class='btn' href='index.html'>Ouvrir l'appli</a></p>")
    # version 98 : Search Console signale des visiteurs qui arrivent sur d'anciennes adresses. On leur propose tout de suite
    # le titre le plus proche de l'adresse demandée, et une recherche parmi tous les titres suivis.
    liste = [[slug(t["ticker"]), t.get("nom", ""), aff_tk(t["ticker"])] for t in (payload or {}).get("titres", []) if t.get("marche") != "tendances"]
    if liste:
        corps = corps.replace("<div class='carte'>", "<div class='carte' id='p404-sugg' hidden></div>"
                              "<div class='carte'><label for='p404-q'><b>Chercher un titre</b></label>"
                              "<input id='p404-q' type='search' autocomplete='off' placeholder='LVMH, Bitcoin, Apple…' "
                              "style='width:100%;margin:8px 0;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit'>"
                              "<ul class='liste' id='p404-res'></ul></div><div class='carte'>", 1)
        corps += ("<script>(function(){const L=" + json.dumps(liste, ensure_ascii=False).replace("</", "<\\/") + ";"
                  "const n=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim();"
                  "const lien=x=>`<li><a href='${['titres',x[0]+'.html'].join('/')}'>${x[1].replace(/[<>&]/g,'')} <span class='muted'>(${x[2]})</span></a></li>`;"
                  "const bout=(location.pathname.split('/').pop()||'').replace(/\\.html$/,''),cle=n(bout);"
                  "if(cle){let m=L.find(x=>x[0]===bout)||L.find(x=>n(x[0])===cle)||L.find(x=>cle.length>2&&(n(x[0]).startsWith(cle)||cle.startsWith(n(x[0]))));"
                  "const z=document.getElementById('p404-sugg');if(m){z.hidden=false;z.innerHTML=`<p style='margin:0'>Tu cherchais peut-être : <a href='${['titres',m[0]+'.html'].join('/')}'><b>${m[1].replace(/[<>&]/g,'')}</b></a> ?</p>`;}}"
                  "const q=document.getElementById('p404-q'),r=document.getElementById('p404-res');"
                  "q.addEventListener('input',()=>{const v=n(q.value);r.innerHTML=v.length<2?'':L.filter(x=>n(x[1]+' '+x[2]).includes(v)).slice(0,8).map(lien).join('')||'<li class=muted>Aucun titre trouvé</li>';});"
                  "})();</script>")
    page = _page(base, f"Page introuvable | {NOM}", "Cette page n'existe pas ou plus sur Radar Bourse.", "404.html", corps,
                 csp=csp.replace("base-uri 'none'", "base-uri 'self'"))   # <base> doit être autorisé sur cette page seulement
    page = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex">', page, 1)
    page = re.sub(r'<link rel="canonical"[^>]*>\n?|<meta property="og:url"[^>]*>\n?', "", page)
    if base:
        page = page.replace("<head>\n", f'<head>\n<base href="{_e(base)}">\n', 1)
    with open(os.path.join(dossier, "404.html"), "w", encoding="utf-8") as f:
        f.write(page)


def _page_connaissances(base, payload, dossier, csp):
    from . import connaissances
    E = payload.get("entrainement") or {}
    V = E.get("connaissances") or {}
    quand = ""
    if E.get("date"):
        try:
            quand = date_longue(E["date"][:10])
        except ValueError:
            quand = E["date"][:10]
    corps = ("<h1>Ce que sait l'IA du radar</h1>"
             "<p class='muted'>On a donné à l'IA un « manuel de Bourse » : des règles connues, étudiées par des chercheurs "
             "en finance. Mais elle ne les croit pas sur parole. Lors de chaque entraînement, elle vérifie chaque règle "
             "sur des années qu'elle n'a jamais vues, teste plusieurs versions, et ne fait confiance qu'à celles qui aident "
             "vraiment. Beaucoup d'effets célèbres se sont affaiblis depuis leur découverte : c'est pour ça qu'on les teste.</p>"
             + (f"<div class='carte'><b>Dernier examen du manuel : {_e(quand)}.</b> "
                f"{sum(1 for v in V.values() if v.get('statut') == 'utile')} règle(s) sur {len(connaissances.REGLES)} prouvée(s) utile(s).</div>"
                if V else "<div class='carte'>Les règles seront vérifiées au prochain entraînement approfondi de l'IA.</div>"))
    for r in connaissances.REGLES:
        v = V.get(r["cle"]) or {}
        if v.get("statut") == "utile":
            badge = "<span class='up'><b>✓ Utile : vérifiée par l'IA</b></span>"
        elif v.get("statut"):
            badge = f"<span class='muted'><b>○ {_e(v['statut'].capitalize())}</b> : l'IA ne lui fait pas confiance pour l'instant</span>"
        else:
            badge = "<span class='muted'>Pas encore testée</span>"
        sens = ("" if v.get("dans_le_sens_annonce") is None else
                " · va dans le sens annoncé par les chercheurs" if v["dans_le_sens_annonce"] else " · va plutôt dans le sens inverse ces dernières années")
        corps += (f"<div class='carte'><h2 style='margin-top:0'>{_e(r['nom'])}</h2><p>{_e(r['idee'])}</p>"
                  f"<p class='muted' style='font-size:14px'>Source : {_e(r['source'])}</p><p>{badge}"
                  f"{(' · meilleure version : ' + _e(v['variante'])) if v.get('variante') else ''}{_e(sens)}</p></div>")
    corps += ("<p>Rien n'est sûr : une règle utile sur le passé peut cesser de fonctionner. Voir aussi les "
              "<a href='resultats.html'>résultats réels</a> du radar.</p>")
    with open(os.path.join(dossier, "connaissances.html"), "w", encoding="utf-8") as f:
        f.write(_page(base, f"Ce que sait l'IA : les règles de Bourse vérifiées | {NOM}",
                      "Momentum, faible volatilité, saisons, retournement… les règles de Bourse connues, et ce que l'IA du radar en a vraiment vérifié.",
                      "connaissances.html", corps, csp=csp))


def _sitemap_nettoyage(dossier, base):
    """Version 179 : la Search Console compte 4 490 pages indexées alors que le plan du site n'en propose que ~580 : ce sont
    surtout d'anciennes fiches simples (françaises et anglaises) et les pages « X ou Y », passées en noindex entre les
    versions 113 et 161 mais que Google n'a pas encore revisitées (seulement 241 « exclues par noindex »). Tant qu'elles
    restent dans son index, Google juge le site sur elles. Ce plan du site à part (sitemap-nettoyage.xml, à envoyer une fois
    dans la Search Console, jamais annoncé dans robots.txt) liste ces pages avec la date du jour pour qu'il repasse vite,
    voie le noindex et les retire. À supprimer de la Search Console quand « Exclue par la balise noindex » aura rattrapé."""
    import datetime as _dt
    try:
        from . import etendu as _et
        jamais = {f"titres/{slug(t)}.html" for t in _et.nouveaux()}
    except Exception:
        jamais = set()
    jour = _dt.date.today().isoformat()
    urls = []
    for rac, _ds, fs in os.walk(dossier):
        rel_d = os.path.relpath(rac, dossier).replace(os.sep, "/")
        if rel_d.split("/")[0] in ("widget", "donnees", "donnees-e", "dist"):
            continue
        for n in fs:
            if not n.endswith(".html"):
                continue
            rel = (n if rel_d == "." else f"{rel_d}/{n}")
            if rel in jamais:
                continue
            try:
                with open(os.path.join(rac, n), encoding="utf-8", errors="ignore") as f:
                    tete = f.read(4000)
            except Exception:
                continue
            if 'name="robots" content="noindex' in tete or "name='robots' content='noindex" in tete:
                urls.append(rel)
    urls.sort()
    with open(os.path.join(dossier, "sitemap-nettoyage.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls[:49000]:
            f.write(f"<url><loc>{_e(base or '')}{_e(u)}</loc><lastmod>{jour}</lastmod></url>\n")
        f.write("</urlset>\n")
    print(f"sitemap-nettoyage.xml : {len(urls)} pages en noindex à faire revisiter par Google")
