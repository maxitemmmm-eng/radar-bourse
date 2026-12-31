"""Version 148 : « Où acheter ce titre ? » en bas des fiches.

Idée : le visiteur qui a lu la fiche n'a pas à chercher ailleurs. Règles (confiance d'abord) :
- jamais à côté de l'avis de l'IA : tout en bas, après les chiffres ;
- plusieurs plateformes, par ordre alphabétique : ce n'est pas une recommandation ;
- liens simples (aucune commission). Si un jour un lien est rémunéré, mettre "affilie": True :
  il sera alors marqué « lien partenaire » et en rel="sponsored", comme la loi l'exige ;
- rappel du risque + lien vers les registres officiels pour vérifier qu'une plateforme est autorisée.
"""
import html
import json
import os

ACTIONS = [
    {"nom": "BoursoBank", "url": "https://www.boursobank.com/bourse/", "note": "PEA et compte-titres"},
    {"nom": "Bourse Direct", "url": "https://www.boursedirect.fr/", "note": "PEA et compte-titres"},
    {"nom": "DEGIRO", "url": "https://www.degiro.fr/", "note": "compte-titres"},
    {"nom": "Fortuneo", "url": "https://www.fortuneo.fr/bourse", "note": "PEA et compte-titres"},
    {"nom": "Interactive Brokers", "url": "https://www.interactivebrokers.ie/fr/", "note": "compte-titres, marchés du monde"},
    {"nom": "Trade Republic", "url": "https://traderepublic.com/fr-fr", "note": "PEA et compte-titres"},
]
CRYPTOS = [
    {"nom": "Bitpanda", "url": "https://www.bitpanda.com/fr", "note": ""},
    {"nom": "Coinbase", "url": "https://www.coinbase.com/fr", "note": ""},
    {"nom": "Kraken", "url": "https://www.kraken.com/fr", "note": ""},
]
# Version 149 : partenariat Ledger (portefeuille crypto physique, commission sur les ventes). Lien public, pas un secret.
LEDGER = (os.environ.get("RADAR_LEDGER", "") or "https://shop.ledger.com/?r=c6d674afa5d8").strip()
# version 157 : bannière officielle du programme affilié Ledger (français, 320 x 50, le format qui tient sur un téléphone)
LEDGER_BANNIERE = (os.environ.get("RADAR_LEDGER_BANNIERE", "") or "https://affiliate.ledger.com/image/320/50/French").strip()
LEDGER_BANNIERE_LIEN = (os.environ.get("RADAR_LEDGER_BANNIERE_LIEN", "")
                        or "https://shop.ledger.com/pages/ledger-nano-s-plus/?r=c6d674afa5d8").strip()

REGISTRE_ACTIONS = ("https://www.regafi.fr/", "le registre REGAFI (Banque de France)")
REGISTRE_CRYPTOS = ("https://www.amf-france.org/fr/espace-epargnants/proteger-son-epargne/listes-noires-et-mises-en-garde",
                    "les listes noires de l'AMF")

CSS = (".oa{margin:26px 0;padding:18px 20px;border-radius:14px;border:1px solid color-mix(in srgb,var(--accent) 45%,var(--line));"
       "background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 12%,var(--surface)),var(--surface) 70%);scroll-margin-top:140px}"
       ".oa h2{margin-top:0;scroll-margin-top:150px}.oa ul{list-style:none;padding:0;margin:12px 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(290px,100%),1fr));gap:10px}"
       ".oa li a{display:flex;align-items:center;gap:12px;padding:12px 14px;border:1px solid var(--line);border-radius:12px;text-decoration:none;color:inherit;background:var(--surface);transition:border-color .15s,transform .15s}"
       ".oa li a:hover,.oa li a:focus-visible{border-color:var(--accent);transform:translateY(-1px)}"
       ".oa .oa-i{flex:none;width:38px;height:38px;border-radius:10px;display:grid;place-content:center;font-weight:700;font-size:17px;background:var(--accent);color:var(--on-accent,#fff)}"
       ".oa .oa-t{flex:1;min-width:0}.oa li b{display:block;font-size:15.5px}.oa li small{color:var(--muted);font-size:12.5px}"
       ".oa .oa-go{flex:none;font-size:13px;font-weight:600;color:var(--accent)}"
       ".oa .oa-part{display:inline-block;font-size:11.5px;font-weight:500;border:1px solid var(--warn);border-radius:99px;padding:0 7px;margin-left:6px}"
       ".oa .oa-note{font-size:13px;color:var(--muted);margin:6px 0 0}"
       # version 149 : encadré Ledger juste sous le graphique des fiches crypto, bien visible
       ".oa-secu{margin:16px 0 22px;padding:16px 18px;border-radius:14px;border:1px solid color-mix(in srgb,var(--accent) 45%,var(--line));"
       "background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 12%,var(--surface)),var(--surface) 70%)}"
       ".oa-secu p{margin:0 0 10px}.oa-secu .oa-note{margin:10px 0 0;font-size:13px;color:var(--muted)}"
       ".oa-secu .oa-ban{margin:14px 0 0;display:flex;flex-direction:column;gap:4px;align-items:flex-start}"
       ".oa-ban .oa-part{margin:0}.oa-ban a{font-size:13px;display:block;width:100%;max-width:320px}.oa-ban img{display:block;width:100%;height:auto;border-radius:6px;aspect-ratio:320/50;background:var(--surface-2,#111)}"
       ".oa-secu a.oa-cta{display:inline-block;font-size:16px;font-weight:700;padding:11px 22px;border-radius:99px;background:var(--accent);color:var(--on-accent,#fff);border:0;text-decoration:none}"
       ".oa-secu a.oa-cta:hover,.oa-secu a.oa-cta:focus-visible{filter:brightness(1.1)}"
       ".oa-part{display:inline-block;font-size:11.5px;border:1px solid var(--warn);border-radius:99px;padding:0 7px;margin-left:6px;vertical-align:middle}"
       "@media(prefers-reduced-motion:reduce){.oa li a{transition:none}.oa li a:hover{transform:none}}")


def _liste(crypto):
    """RADAR_OU_ACHETER (JSON {"actions": [...], "cryptos": [...]}) permet de changer la liste sans toucher au code."""
    try:
        x = json.loads(os.environ.get("RADAR_OU_ACHETER", "") or "{}")
        l = x.get("cryptos" if crypto else "actions")
        if isinstance(l, list) and l:
            return l
    except Exception:
        pass
    return CRYPTOS if crypto else ACTIONS


def bloc(t, nom):
    tk = t.get("ticker", "") or ""
    if tk.startswith("^") or t.get("marche") == "tendances":
        return ""   # un indice ne s'achète pas directement
    crypto = t.get("marche") == "crypto" or tk.endswith("-USD")
    e = lambda s: html.escape(str(s or ""), quote=True)
    items = []
    for c in sorted(_liste(crypto), key=lambda c: str(c.get("nom", "")).lower()):
        if not c.get("nom") or not str(c.get("url", "")).startswith("https://"):
            continue
        aff = bool(c.get("affilie"))
        rel = "sponsored noopener" if aff else "nofollow noopener"
        items.append(f"<li><a href='{e(c['url'])}' rel='{rel}' target='_blank' data-goatcounter-click='ou-acheter/{e(c['nom'])}'>"
                     f"<span class='oa-i' aria-hidden='true'>{e(str(c['nom'])[:1].upper())}</span><span class='oa-t'>"
                     f"<b>{e(c['nom'])}{'<span class=oa-part>lien partenaire</span>' if aff else ''}</b>"
                     f"<small>{e(c.get('note') or ('plateforme crypto' if crypto else 'courtier'))}</small></span>"
                     f"<span class='oa-go' aria-hidden='true'>Ouvrir ↗</span><span class='sr'> (nouvel onglet)</span></a></li>")
    if not items:
        return ""
    reg = REGISTRE_CRYPTOS if crypto else REGISTRE_ACTIONS
    pea = ("" if crypto else " Pour une action européenne, le PEA peut alléger les impôts "
           "(<a href='../formation/pea-cto-assurance-vie.html'>PEA ou compte-titres ?</a>).")
    verif = (f"Avant d'ouvrir un compte, vérifie que la plateforme n'est pas sur <a href='{reg[0]}' rel='noopener' target='_blank'>{reg[1]}</a>. " if crypto else
             f"Avant d'ouvrir un compte, vérifie que la plateforme est autorisée sur <a href='{reg[0]}' rel='noopener' target='_blank'>{reg[1]}</a>. ")
    return (f"<section class='oa' aria-labelledby='h-oa'><h2 id='h-oa'>Où acheter {e(nom)} ?</h2>"
            f"<p>Pour ne pas avoir à chercher : quelques {'plateformes' if crypto else 'courtiers'} où l'on trouve en général "
            f"{'cette crypto' if crypto else 'ce titre'}, par ordre alphabétique.{pea}</p><ul>{''.join(items)}</ul>"
            f"<p class='oa-note'>Ce n'est ni un classement ni un conseil : vérifie les frais et que le titre est bien proposé. "
            + verif + "Investir peut faire perdre de l'argent, parfois tout.</p>"
            + "</section>")


def bouton(t):
    """Bouton « Où l'acheter ? » dans la ligne de boutons du haut de fiche : descend jusqu'à la section."""
    tk = t.get("ticker", "") or ""
    if tk.startswith("^") or t.get("marche") == "tendances":
        return ""
    return "<a class='btn ghost' href='#h-oa'>🛒 Où l'acheter ?</a>"


def securite(page=""):
    """Encadré « garder ses cryptos en sécurité » : un conseil utile d'abord, le lien partenaire Ledger ensuite (marqué)."""
    if not LEDGER.startswith("https://"):
        return ""
    e = lambda x: html.escape(str(x or ""), quote=True)
    lien = LEDGER + ("&" if "?" in LEDGER else "?") + "tracker=radarbourse" + (f"-{page}" if page else "")
    return ("<div class='oa-secu'><p><b>Et pour garder ses cryptos en sécurité ?</b> Laisser ses cryptos sur une plateforme, c'est lui confier ses clés : "
            "si elle fait faillite ou se fait pirater, on peut tout perdre. Un portefeuille physique garde les clés chez soi, hors ligne. "
            + ("" if page == "lecon" else "<a href='../formation/acheter-conserver-crypto.html'>Comprendre en 5 minutes</a>.") + "</p>"
            f"<a class='btn oa-cta' href='{e(lien)}' rel='sponsored noopener' target='_blank' data-goatcounter-click='partenaire/ledger-{e(page or 'fiche')}'>"
            "🔐 Voir sur Ledger<span class='sr'> (nouvel onglet)</span></a> <span class='oa-part'>lien partenaire</span>"
            "<p class='oa-note'>Si tu achètes via ce lien, Radar Bourse touche une petite commission, sans surcoût pour toi. "
            "Ça finance le site. Un portefeuille physique ne protège pas d'une baisse des cours.</p>"
            + _banniere(page) + "</div>")


def _banniere(page=""):
    """La bannière Ledger, marquée « publicité partenaire », chargée seulement quand on arrive dessus (pas de ralentissement)."""
    if not (LEDGER_BANNIERE.startswith("https://") and LEDGER_BANNIERE_LIEN.startswith("https://")):
        return ""
    e = lambda x: html.escape(str(x or ""), quote=True)
    lien = LEDGER_BANNIERE_LIEN + ("&" if "?" in LEDGER_BANNIERE_LIEN else "?") + "tracker=radarbourse-banniere" + (f"-{page}" if page else "")
    return (f"<p class='oa-ban'><span class='oa-part'>publicité partenaire</span>"
            f"<a href='{e(lien)}' rel='sponsored noopener' target='_blank' data-goatcounter-click='partenaire/ledger-banniere-{e(page or 'fiche')}'>"
            f"<img src='{e(LEDGER_BANNIERE)}' width='320' height='50' loading='lazy' decoding='async' "
            "alt='Ledger Nano S Plus'></a></p>")
