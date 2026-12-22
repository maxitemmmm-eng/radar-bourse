"""Version 136 : plus de 1 000 cryptomonnaies parmi les plus connues (fiches simples) et une page « Toutes les cryptos ».

D'où vient la liste : le classement par capitalisation de CoinGecko (API gratuite, sans clé), relu une fois par semaine.
On écarte les « stablecoins » (copies du dollar) et les jetons « emballés » ou « en dépôt » (copies d'une autre crypto) :
leur cours n'apprend rien. Les cours viennent de Yahoo Finance, comme le reste du site.

Garde-fou : un même symbole peut désigner deux cryptos différentes (Yahoo ne prend pas toujours celle du classement).
On compare donc le prix de Yahoo à celui de CoinGecko ; s'ils ne collent pas (moins de la moitié, plus du double), la
crypto est écartée plutôt que d'afficher le cours d'une autre.

Ces cryptos ne passent PAS par l'IA principale (ses performances ne bougent donc pas). Les fiches donnent des faits
vérifiables (cours, graphique, variations, agitation, fourchette observée sur deux ans) et le disent. Comme les fiches
simples des actions depuis la version 125, elles restent en « noindex » : Google ne juge que les vraies fiches. La page
« Toutes les cryptos », elle, est proposée à Google : un vrai tableau, utile, triable, qu'on ne trouve pas en série.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.request
from datetime import datetime

from . import config, data

DOSSIER = ".cache_etendu"
FICHIER_ECHECS = os.path.join(DOSSIER, "cryptos_plus_echecs_v143.json")   # version 142 (nom changé en 143 : on réessaie tout)
FICHIER_LISTE = os.path.join(DOSSIER, "cryptos_plus_liste_12000.json")   # version 174 : liste plus longue   # version 140 : nouveau nom = liste relue tout de suite
FICHIER = os.path.join(DOSSIER, "cryptos_plus.json")
# version 140 : 6 pages ne donnaient que 727 cryptos en ligne (beaucoup n'ont pas un an de cours chez Yahoo,
# ou un autre jeton sous le même symbole) : on lit les 2 500 premières pour dépasser vraiment 1 000.
PAGES_COINGECKO = 48         # version 143 : 16 × 250 = les 4 000 premières par capitalisation
MIN_JOURS = 120              # version 143 : 200 jours de cours suffisent (moyenne 200 jours) ; sous un an, les pages disent « depuis N jours »
JOURS_AN = 365
MAX_EN = 1200          # version 174
MAX_LIGNES = 800       # version 174 : lignes écrites dans la page « Toutes les cryptos » ; le reste vient d'un fichier léger
STABLES = {"USDT", "USDC", "DAI", "FDUSD", "TUSD", "USDE", "USDD", "PYUSD", "USDP", "GUSD", "FRAX", "LUSD", "BUSD", "USDS",
           "USD0", "USDX", "EURC", "EURS", "EURT", "XAUT", "PAXG", "USDB", "USDY", "RLUSD", "USD1", "SUSDE", "CRVUSD", "GHO",
           "DOLA", "USDJ", "UST", "USTC", "MIM", "ALUSD", "SUSD", "BOLD", "AUSD", "USDG", "EUSD", "FXUSD", "USDF"}
EMBALLES = re.compile(r"^(wrapped|bridged|staked|liquid staked|restaked|coinbase wrapped|binance-peg|lido |rocket pool eth|"
                      r"mantle staked|jito staked|marinade staked|kelp|ether\.fi|renzo|stakewise|frax ether|savings |l2 standard)",
                      re.I)
_MEMO: dict | None = None


# ----------------------------------------------------------------------------
# La liste (CoinGecko, une fois par semaine)
# ----------------------------------------------------------------------------
def _get(url: str, essais: int = 3):
    for i in range(essais):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "radar-bourse", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except Exception as e:
            if "429" in str(e):     # limite de l'API gratuite : on patiente
                time.sleep(30 + 15 * i)
            else:
                time.sleep(3)
    return None


def _a_ecarter(c: dict) -> bool:
    sym, nom = str(c.get("symbol") or "").upper(), str(c.get("name") or "")
    if not re.fullmatch(r"[A-Z0-9]{1,10}", sym):
        return True
    if sym in STABLES or EMBALLES.match(nom):
        return True
    prix = c.get("current_price") or 0
    if 0.97 <= prix <= 1.03 and re.search(r"usd|dollar|euro|stable", nom, re.I):   # stablecoin pas encore dans la liste
        return True
    if re.search(r"\b(bridged|wrapped|staked)\b", nom, re.I):
        return True
    return False


def _liste_demo() -> list:
    return [{"sym": f"DEMO{i}", "nom": f"Démo Crypto {i}", "rang": 100 + i, "prix": None, "capi": 1e9 / (i + 1)} for i in range(40)]


def liste(forcer: bool = False) -> list:
    """[{sym, nom, rang, prix, capi}] dans l'ordre du classement ; relue au plus une fois par semaine."""
    if data.DEMO:
        return _liste_demo()
    try:
        if not forcer and time.time() - os.path.getmtime(FICHIER_LISTE) < 7 * 86400:
            with open(FICHIER_LISTE, encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    vus, out = set(), []
    for page in range(1, PAGES_COINGECKO + 1):
        d = _get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc"
                 f"&per_page=250&page={page}&sparkline=false")
        if not isinstance(d, list) or not d:
            break
        for c in d:
            if _a_ecarter(c):
                continue
            sym = str(c["symbol"]).upper()
            if sym in vus:        # même symbole plus loin dans le classement : on garde la plus grosse
                continue
            vus.add(sym)
            out.append({"sym": sym, "nom": str(c.get("name") or sym)[:60], "rang": c.get("market_cap_rank"),
                        "prix": c.get("current_price"), "capi": c.get("market_cap")})
        time.sleep(13)            # API sans clé : environ 5 appels par minute, on reste en dessous
    if len(out) >= 200:
        os.makedirs(DOSSIER, exist_ok=True)
        with open(FICHIER_LISTE, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        return out
    try:   # CoinGecko muet : l'ancienne liste plutôt que rien
        with open(FICHIER_LISTE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return out


def rangs() -> dict:
    """{ticker Yahoo: rang CoinGecko}, pour toutes les cryptos de la liste (y compris celles que l'IA suit)."""
    try:
        return {f"{c['sym']}-USD": c.get("rang") for c in liste() if c.get("rang")}
    except Exception:
        return {}


# ----------------------------------------------------------------------------
# Les cours (Yahoo, une fois par jour) et les chiffres
# ----------------------------------------------------------------------------
def _telecharger(tickers: list) -> dict:
    out = {}
    if data.DEMO:
        for t in tickers:
            df = data.cours_synthetiques(t, 730)
            out[t] = (list(df["Close"]), [d.strftime("%Y-%m-%d") for d in df.index])
        return out
    import contextlib
    import io
    import yfinance as yf
    debut = time.time()
    for i in range(0, len(tickers), 150):
        if time.time() - debut > 15 * 60:   # garde-fou : la suite attendra le lendemain (version 174 : 15 min)
            print(f"Cryptos en plus : téléchargement arrêté après 12 min ({len(out)} reçues).")
            break
        paquet = tickers[i:i + 150]
        brut = None
        for _ in range(2):
            try:
                data._silencieux()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    brut = yf.download(paquet, period="2y", interval="1d", auto_adjust=True, group_by="ticker",
                                       threads=True, progress=False, timeout=30)
                break
            except Exception:
                time.sleep(5)
        if brut is None or brut.empty:
            continue
        for t in paquet:
            try:
                s = (brut[t] if len(paquet) > 1 else brut)["Close"].dropna()
            except Exception:
                continue
            if len(s) >= MIN_JOURS:
                out[t] = (list(s.to_numpy()), [d.strftime("%Y-%m-%d") for d in s.index])
    return out


def stats(close, dates) -> dict | None:
    """Les chiffres d'une crypto (cotée 7 jours sur 7 : une semaine = 7 jours, un mois = 30, un an = 365)."""
    c = [float(x) for x in close if x is not None and x == x and x > 0]
    if len(c) < MIN_JOURS or len(c) != len(close):
        return None
    r = [math.log(c[i] / c[i - 1]) for i in range(1, len(c))]

    def ecart(seg):
        m = sum(seg) / len(seg)
        return math.sqrt(sum((x - m) ** 2 for x in seg) / (len(seg) - 1)) * math.sqrt(365)

    vols = [ecart(r[i - 30:i]) for i in range(30, len(r) + 1)]
    vols_an = sorted(vols[-365:])
    perf = lambda n: (c[-1] / c[-1 - n] - 1) if len(c) > n else None
    mois = sorted(c[i + 30] / c[i] - 1 for i in range(len(c) - 30))
    q = lambda p: mois[min(len(mois) - 1, max(0, int(p * (len(mois) - 1))))]
    an = c[-365:]
    pic, dd = an[0], 0.0
    for v in an:
        pic = max(pic, v)
        dd = min(dd, v / pic - 1)
    sma = lambda n: sum(c[-n:]) / len(c[-n:])   # version 174 : moins de 200 jours → moyenne sur tout l'historique
    debut_an = next((i for i, d in enumerate(dates) if d[:4] == dates[-1][:4]), None)
    return {"prix": c[-1], "date": dates[-1], "jours": len(c),
            "perf": {"1j": perf(1), "1s": perf(7), "1m": perf(30), "3m": perf(90), "1a": perf(365),
                     "ytd": (c[-1] / c[debut_an - 1] - 1) if debut_an and debut_an > 0 else None},
            "vol": vols[-1], "vol_normale": vols_an[len(vols_an) // 2], "haut": max(an), "bas": min(an), "dd": dd,
            "sma50": sma(50), "sma200": sma(200), "f10": q(0.10), "f90": q(0.90), "pire": mois[0], "meilleur": mois[-1],
            "serie": {"t": dates[-180:], "c": [float(f"{v:.6g}") for v in c[-180:]]}}


def _deja_suivies() -> set:
    return {t for u in config.UNIVERS.values() for t in u}


def charger(forcer: bool = False, avec_fiche: set | None = None) -> dict:
    global _MEMO
    if _MEMO is not None and not forcer:
        return _MEMO
    _MEMO = _charger(forcer, avec_fiche)
    return _MEMO


def _charger(forcer: bool = False, avec_fiche: set | None = None) -> dict:
    if os.environ.get("RADAR_ETENDU", "1") == "0" or os.environ.get("RADAR_CRYPTOS_PLUS", "1") == "0":
        return {}
    L = liste()
    if not L:
        return {}
    pris = _deja_suivies()
    if avec_fiche is not None:   # version 175 : une crypto « suivie » dont la grande fiche n'a pas pu être faite garde une fiche simple
        pris = {t for t in pris if t in avec_fiche}
    infos = {f"{c['sym']}-USD": c for c in L if f"{c['sym']}-USD" not in pris}
    try:
        if not forcer and not data.DEMO and time.time() - os.path.getmtime(FICHIER) < 20 * 3600:
            with open(FICHIER, encoding="utf-8") as f:
                d = json.load(f)
            return {k: v for k, v in d.items() if k in infos}
    except Exception:
        pass
    res, ecartees = {}, 0
    # version 142 : le téléchargement s'arrête au bout de 12 minutes ; avant, il reprenait toujours par le haut du
    # classement, et la fin de la liste n'était jamais atteinte (729 cryptos en ligne au lieu de 1 000+).
    # Maintenant : d'abord celles qu'on n'a pas encore, puis les autres ; celles que Yahoo ne connaît pas
    # (ou pas depuis un an) ne sont réessayées qu'une fois par semaine.
    try:
        with open(FICHIER, encoding="utf-8") as f:
            deja = {k: (v.get("maj", 0) if isinstance(v, dict) else 0) for k, v in json.load(f).items()}
    except Exception:
        deja = {}
    try:
        with open(FICHIER_ECHECS, encoding="utf-8") as f:
            echecs = {k: v for k, v in json.load(f).items() if time.time() - v < 7 * 86400}
    except Exception:
        echecs = {}
    # les déjà connues : les moins fraîches d'abord (chacune finit par être remise à jour)
    a_faire = ([t for t in infos if t not in deja and t not in echecs] + sorted((t for t in infos if t in deja), key=lambda t: deja[t]))
    recus = _telecharger(a_faire)
    essayes = set(a_faire[:max((i for i, t in enumerate(a_faire) if t in recus), default=-1) + 1])
    for t in essayes:
        if t not in recus and t not in deja:
            echecs[t] = time.time()
    for t, (c, dts) in recus.items():
        st = stats(c, dts)
        if not st:
            if t not in deja:
                echecs[t] = time.time()
            continue
        i = infos[t]
        ref = i.get("prix")
        if ref and not (0.5 <= st["prix"] / ref <= 2):   # pas la même crypto chez Yahoo et CoinGecko
            ecartees += 1
            echecs[t] = time.time()
            continue
        st.update({"ticker": t, "nom": i["nom"], "rang": i.get("rang"), "capi": i.get("capi"), "maj": round(time.time())})
        res[t] = st
    if not data.DEMO:
        try:
            os.makedirs(DOSSIER, exist_ok=True)
            with open(FICHIER_ECHECS, "w", encoding="utf-8") as f:
                json.dump(echecs, f, separators=(",", ":"))
        except OSError:
            pass
    print(f"Cryptos en plus : {len(recus)} reçues sur {len(a_faire)} demandées, {len(echecs)} mises de côté pour la semaine.")
    if ecartees:
        print(f"Cryptos en plus : {ecartees} écartées (le cours de Yahoo ne correspond pas à la crypto du classement).")
    if res and not data.DEMO:
        try:   # téléchargement partiel : on complète avec le calcul précédent plutôt que de perdre des fiches
            with open(FICHIER, encoding="utf-8") as f:
                for k, v in json.load(f).items():
                    if k in infos and k not in res:
                        res[k] = v
        except Exception:
            pass
        os.makedirs(DOSSIER, exist_ok=True)
        with open(FICHIER, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    elif not res and os.path.exists(FICHIER) and not data.DEMO:
        try:
            with open(FICHIER, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return res


def nombre() -> int:
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return len(json.load(f))
    except Exception:
        return 0


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def _sym(tk):
    return tk[:-4] if tk.endswith("-USD") else tk


def _capi(v, fr=True):
    if not v:
        return "–"
    for div, lib_fr, lib_en in ((1e12, "000 Md$", "T$"), (1e9, "Md$", "B$"), (1e6, "M$", "M$")):
        if v >= div:
            x = v / div
            if div == 1e12 and fr:
                return f"{x:,.1f} 000 Md$".replace(",", " ").replace(".", ",")
            s = f"{x:,.1f}" if x < 100 else f"{x:,.0f}"
            return (s.replace(",", " ").replace(".", ",") + " " + lib_fr) if fr else (s + lib_en)
    return f"{v:,.0f} $".replace(",", " ")


def _tendance(t):
    au200, au50 = t["prix"] > t["sma200"], t["prix"] > t["sma50"]
    return ("en hausse" if au200 and au50 else "en baisse" if not au200 and not au50 else "hésitante"), au200, au50


def _page_fr(seo, base, t, csp, voisins):
    e, px, pct = seo._e, seo._px, seo._pct
    from .hebdo import barres
    nom, tk = t["nom"], t["ticker"]
    sym, P = _sym(tk), t["perf"]
    tend, au200, au50 = _tendance(t)
    mvt = t["vol"] / math.sqrt(365) * math.sqrt(30)
    agite = t["vol"] / t["vol_normale"] if t.get("vol_normale") else 1
    agi_txt = "plus agitée que d'habitude" if agite > 1.25 else "plus calme que d'habitude" if agite < 0.8 else "agitée comme d'habitude"
    cls = {"en hausse": "rc-up", "en baisse": "rc-down"}.get(tend, "rc-nul")
    ic = {"en hausse": "↑", "en baisse": "↓"}.get(tend, "↔")
    rang = f"n° {t['rang']} par capitalisation" if t.get("rang") else ""
    j = t.get("jours") or JOURS_AN
    per = "un an" if j >= JOURS_AN else f"{j} jours (son historique)"          # version 143 : cryptos de moins d'un an
    per_c = "1 an" if j >= JOURS_AN else f"{j} jours"
    deux = "deux ans" if j >= 2 * JOURS_AN - 30 else f"{j} jours"
    sur_an = (f"soit {round(P['1a'] * 100):+d} % sur un an" if P.get("1a") is not None
              else f"soit {round((t['prix'] / t['serie']['c'][0] - 1) * 100):+d} % sur {min(j, 180)} jours")
    rc = (f"<div class='carte rc {cls}'><div class='rc-l'>La réponse courte</div>"
          f"<div class='rc-q rc-q1'><span class='rc-ic' aria-hidden='true'>{ic}</span><div><span class='rc-k'>Tendance actuelle (un fait, pas une prévision)</span>"
          f"<b>{tend[:1].upper() + tend[1:]}</b></div></div>"
          f"<p class='rc-t'>Le cours est {'au-dessus' if au200 else 'en dessous'} de sa moyenne {'des 200 derniers jours' if j >= 200 else 'depuis sa cotation'} et "
          f"{'au-dessus' if au50 else 'en dessous'} de celle des 50 derniers. Sur 3 mois : {pct(P.get('3m'))}. "
          "<span class='muted'>L'IA du radar ne donne pas d'avis sur cette crypto : personne ne peut dire de façon fiable si elle "
          "montera le mois prochain. Les cryptos que l'IA analyse sont sur la page <a href='../prediction-crypto.html'>Prédiction crypto</a>.</span></p>"
          f"<div class='rc-q rc-q2'><span class='rc-ic' aria-hidden='true'>↕</span><div><span class='rc-k'>De combien ça bouge d'habitude ?</span>"
          f"<b>±{round(mvt * 100)} % en un mois</b><span class='rc-s'>Sur {deux}, 8 mois sur 10, entre {pct(t['f10'], 0)} et {pct(t['f90'], 0)}</span></div></div></div>")
    courbe = seo.courbe_svg({"serie": t["serie"]}, {"prevision": "", "cours": "cours des 6 derniers mois", "bien": "", "probable": "",
                                                     "mal": "", "moitie": "", "aria": f"Graphique : cours de {nom} sur six mois"}, jours=180)
    graph = barres([("Depuis 24 h", P.get("1j")), ("Depuis 7 jours", P.get("1s")), ("Depuis 30 jours", P.get("1m")),
                    ("Depuis le 1er janvier", P.get("ytd")), ("Depuis 1 an", P.get("1a"))], titre=f"{e(nom)} : évolution du cours")
    lignes = [("Dernier cours", f"{px(t['prix'], '$')} <span class='muted'>({e(seo.date_longue(t['date']))})</span>"),
              ("Variation sur 24 h", pct(P.get("1j"), 2)),
              ("Classement", e(rang) if rang else "–"), ("Capitalisation (CoinGecko)", _capi(t.get("capi"))),
              (f"Plus haut sur {per}", px(t["haut"], "$")), (f"Plus bas sur {per}", px(t["bas"], "$")),
              (f"Pire baisse depuis un sommet ({per_c})", pct(t["dd"])),
              ("Agitation (30 derniers jours)", f"{round(t['vol'] * 100)} % par an, {agi_txt}"),
              (f"Meilleur mois / pire mois ({deux})", f"{pct(t['meilleur'])} / {pct(t['pire'])}")]
    table = "".join(f"<tr><th scope='row'>{a}</th><td class='m'>{b}</td></tr>" for a, b in lignes)
    faq = [(f"Quel est le cours de {nom} ({sym}) ?",
            f"Le dernier cours de {nom} est de {px(t['prix'], '$')} ({seo.date_longue(t['date'])}), "
            f"{sur_an}." + (f" C'est la crypto {rang}." if rang else "")),
           (f"{nom} va-t-elle monter ?",
            f"Personne ne peut le dire de façon fiable. Sa tendance de fond est {tend}, et sur {deux} elle a bougé 8 mois sur 10 "
            f"entre {round(t['f10'] * 100)} % et +{round(t['f90'] * 100)} % en un mois. Ce n'est pas un conseil d'achat."),
           (f"{nom} est-elle risquée ?",
            f"Son agitation récente est de {round(t['vol'] * 100)} % par an ({agi_txt}) et sa pire baisse depuis un sommet sur {per} "
            f"est de {round(t['dd'] * 100)} %. Une crypto peut perdre la plus grande partie de sa valeur, parfois en quelques jours.")]
    faq_html = "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)
    voisins_html = ("<h2>Cryptos voisines dans le classement</h2><ul class='liste'>"
                    + "".join(f"<li><a href='{seo.slug(v['ticker'])}.html'>{e(v['nom'])}</a>"
                              f"{' <span class=muted>n° ' + str(v['rang']) + '</span>' if v.get('rang') else ''}</li>" for v in voisins) + "</ul>") if voisins else ""
    corps = (seo.donnees_fiche(tk, nom, t["prix"], "$", P.get("1j"))
             + f"<p class='muted'><a href='../toutes-les-cryptos.html'>Toutes les cryptos</a>{' · ' + e(rang) if rang else ''}</p>"
             f"<h1>{e(nom)} ({e(sym)}) : cours et analyse</h1>"
             f"<p class='muted'>Cours au {e(seo.date_longue(t['date']))}, mis à jour chaque jour · fiche simple</p>"
             f"{rc}{courbe}{graph}{__import__('bourse_bot.ou_acheter', fromlist=['x']).securite('fiche')}<h2>Les chiffres clés</h2><div class='carte' style='overflow-x:auto' tabindex='0' role='region' "
             f"aria-label='Chiffres clés'><table class='kv'>{table}</table></div>"
             f"{__import__('bourse_bot.ou_acheter', fromlist=['x']).bloc(dict(t, marche='crypto', ticker=tk), nom)}{faq_html}{voisins_html}{seo.RECENTS}"
             "<p class='muted'>Fiche simple calculée automatiquement à partir des cours publics (Yahoo Finance) et du classement "
             "CoinGecko. Ce sont des faits passés, pas des prévisions. Projet éducatif, pas un conseil en investissement. "
             "<a href='../credits.html'>Sources et crédits</a>.</p>")
    mois = seo.MOIS[datetime.now().month - 1]
    titre = next((x for x in (f"{nom} ({sym}) : cours crypto et analyse {mois} {datetime.now().year}", f"{nom} ({sym}) : cours et analyse",
                              f"{nom} : cours") if len(x) <= 62), f"{nom[:50]} : cours")
    desc = (f"Cours de {nom} ({sym}) : {px(t['prix'], '$')} le {seo.date_longue(t['date'])}. {sur_an[5:6].upper() + sur_an[6:]}, "
            f"tendance {tend}, agitation habituelle ±{round(mvt * 100)} % par mois." + (f" Crypto {rang}." if rang else ""))
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Toutes les cryptos", "item": (base + "toutes-les-cryptos.html") if base else None},
            {"@type": "ListItem", "position": 2, "name": nom}]}]}
    chemin = f"titres/{seo.slug(tk)}.html"
    page = seo._page(base, titre, desc, chemin, corps, jsonld, csp, alternates={"fr": chemin, "x-default": chemin},
                     mots=seo.mots_titre(dict(t, marche="crypto")))
    return chemin, seo.sans_index(page)   # fiche simple : en ligne pour les visiteurs, pas proposée à Google (version 135)


def _page_en(seo, anglais, base, t, csp, voisins):
    e, px, pct = seo._e, anglais._px, anglais._pct
    from .hebdo import barres
    nom, tk = t["nom"], t["ticker"]
    sym, P = _sym(tk), t["perf"]
    tend, au200, au50 = _tendance(t)
    tend_en = {"en hausse": "up", "en baisse": "down"}.get(tend, "mixed")
    mvt = t["vol"] / math.sqrt(365) * math.sqrt(30)
    rang = f"#{t['rang']} by market cap" if t.get("rang") else ""
    j = t.get("jours") or JOURS_AN
    per = "1 year" if j >= JOURS_AN else f"{j} days"
    deux = "2 years" if j >= 2 * JOURS_AN - 30 else f"{j} days"
    sur_an = (f"1 year {round(P['1a'] * 100):+d}%" if P.get("1a") is not None
              else f"{min(j, 180)} days {round((t['prix'] / t['serie']['c'][0] - 1) * 100):+d}%")
    courbe = seo.courbe_svg({"serie": t["serie"]}, {"prevision": "", "cours": "price over the last 6 months", "bien": "", "probable": "",
                                                     "mal": "", "moitie": "", "aria": f"Chart: {nom} price over six months"}, jours=180)
    fmt = lambda v: f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v) * 100:.1f}%"
    graph = barres([("24 hours", P.get("1j")), ("7 days", P.get("1s")), ("30 days", P.get("1m")), ("Year to date", P.get("ytd")),
                    ("1 year", P.get("1a"))], fmt=fmt, titre=f"{e(nom)}: price change")
    lignes = [("Last price", f"{px(t['prix'], '$')} <span class='muted'>({e(t['date'])})</span>"), ("24h change", pct(P.get("1j"), 2)),
              ("Rank", e(rang) or "–"), ("Market cap (CoinGecko)", _capi(t.get("capi"), False)),
              (f"High ({per})", px(t["haut"], "$")), (f"Low ({per})", px(t["bas"], "$")), (f"Max drawdown ({per})", pct(t["dd"])),
              ("Volatility (last 30 days)", f"{round(t['vol'] * 100)}% a year"),
              (f"Best / worst month ({deux})", f"{pct(t['meilleur'])} / {pct(t['pire'])}")]
    table = "".join(f"<tr><th scope='row'>{a}</th><td class='m'>{b}</td></tr>" for a, b in lignes)
    voisins_html = ("<h2>Nearby in the ranking</h2><ul class='liste'>"
                    + "".join(f"<li><a href='{seo.slug(v['ticker'])}.html'>{e(v['nom'])}</a></li>" for v in voisins) + "</ul>") if voisins else ""
    corps = (f"<div id='rb-fiche' hidden data-tk='{e(tk)}' data-nom=\"{e(nom)}\" data-px='{e(px(t['prix'], '$'))}' data-v='{'' if P.get('1j') is None else round(P['1j'], 5)}' data-ia=''></div>"
             f"<p class='muted'><a href='../all-cryptos.html'>All cryptos</a>{' · ' + e(rang) if rang else ''}</p>"
             f"<h1>{e(nom)} ({e(sym)}): price and analysis</h1><p class='muted'>Price as of {e(t['date'])}, updated daily · simple page</p>"
             f"<div class='carte rc {'rc-up' if tend_en == 'up' else 'rc-down' if tend_en == 'down' else 'rc-nul'}'><div class='rc-l'>The short answer</div>"
             f"<p class='rc-t'>Trend: <b>{tend_en}</b> (price {'above' if au200 else 'below'} its {'200-day' if j >= 200 else 'all-time'} average). It usually moves about "
             f"<b>±{round(mvt * 100)}% in a month</b>. <span class='muted'>The radar's AI gives no call on this crypto: nobody can reliably say "
             "whether it will rise next month.</span></p></div>"
             f"{courbe}{graph}<h2>Key figures</h2><div class='carte' style='overflow-x:auto' tabindex='0' role='region' aria-label='Key figures'>"
             f"<table class='kv'>{table}</table></div>{voisins_html}{seo.RECENTS}<p class='muted'>Simple page computed from public prices (Yahoo Finance) "
             "and the CoinGecko ranking. Past facts, not forecasts. Educational project, not investment advice.</p>")
    chemin = f"en/stocks/{seo.slug(tk)}.html"
    titre = next((x for x in (f"{nom} ({sym}) price and analysis | {seo.NOM}", f"{nom} ({sym}) price and analysis",
                              f"{nom} price") if len(x) <= 62), f"{nom[:50]} price")
    desc = (f"{nom} ({sym}) price: {px(t['prix'], '$')} on {t['date']}. {sur_an}, "
            f"trend {tend_en}, usual move ±{round(mvt * 100)}% a month.")
    page = anglais._page(base, titre, desc, chemin, corps, csp, None, mots=seo.mots_titre(dict(t, marche="crypto"), "en"))
    return chemin, seo.sans_index(page)


# --- La page « Toutes les cryptos » : un vrai tableau triable (proposé à Google) ---
JS_TABLEAU = r"""
(function(){
  const tb=document.getElementById('tc');if(!tb)return;
  const EN=0,lignes=[...tb.tBodies[0].rows],champ=document.getElementById('tc-f'),nb=document.getElementById('tc-n'),bp=document.getElementById('tc-plus');
  let charge=!bp,enCours=null;
  const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const pc=v=>{if(v==null)return '<td>–';const s=(v>0?'+':'')+(v*100).toFixed(1).replace('.',EN?'.':',')+(EN?'%':' %');return '<td'+(v>0?' class=up':v<0?' class=down':'')+'>'+s};
  const prix=v=>v==null?'–':(v>=1?v.toLocaleString(EN?'en-US':'fr-FR',{maximumFractionDigits:2}):v.toPrecision(3))+(EN?' $':' $');
  function toutCharger(){if(charge)return Promise.resolve();if(enCours)return enCours;
    if(bp){bp.disabled=true;bp.textContent=EN?'Loading…':'Chargement…';}
    enCours=fetch((EN?'../':'')+'cryptos-suite.json').then(r=>r.json()).then(L=>{const f=document.createDocumentFragment(),t=document.createElement('tbody');
      t.innerHTML=L.map(x=>{const[rg,nm,sy,sl,p,j,s,a,en]=x,l=EN?(en?'stocks/':'../titres/'):'titres/';
        return '<tr data-q="'+esc((nm+' '+sy).toLowerCase())+'" data-rang="'+(rg??'')+'" data-prix="'+(p??'')+'" data-j="'+(j??'')+'" data-s="'+(s??'')+'" data-a="'+(a??'')+'"><td>'+(rg??'–')+'<td><a href="'+l+sl+'.html">'+esc(nm)+'</a> <span class=muted>'+esc(sy)+'</span><td>'+prix(p)+pc(j)+pc(s)+pc(a)}).join('');
      [...t.rows].forEach(r=>{lignes.push(r);f.appendChild(r)});tb.tBodies[0].appendChild(f);charge=true;
      const pp=document.getElementById('tc-plus-p');if(pp)pp.remove();}).catch(()=>{if(bp){bp.disabled=false;bp.textContent=EN?'Try again':'Réessayer';}enCours=null;});
    return enCours;}
  bp&&bp.addEventListener('click',()=>toutCharger().then(filtre));
  function filtre(){const q=(champ.value||'').trim().toLowerCase();let n=0;
    for(const r of lignes){const ok=!q||r.dataset.q.includes(q);r.hidden=!ok;if(ok)n++;}
    nb.textContent=n.toLocaleString(EN?'en-US':'fr-FR');}
  champ&&champ.addEventListener('input',()=>{filtre();if(!charge&&champ.value.trim())toutCharger().then(filtre);});
  tb.querySelectorAll('th[data-k]').forEach((th,i)=>{const b=th.querySelector('button');if(!b)return;
    b.addEventListener('click',async()=>{await toutCharger();const k=th.dataset.k,asc=th.getAttribute('aria-sort')!=='ascending';
      tb.querySelectorAll('th[aria-sort]').forEach(x=>x.removeAttribute('aria-sort'));th.setAttribute('aria-sort',asc?'ascending':'descending');
      const v=r=>{const x=k==='nom'?r.dataset.q:r.dataset[k];return k==='nom'?x:(x===undefined||x===''?(asc?Infinity:-Infinity):+x)};
      lignes.sort((a,b)=>{const A=v(a),B=v(b);return (A<B?-1:A>B?1:0)*(asc?1:-1)});
      lignes.forEach(r=>tb.tBodies[0].appendChild(r));});});
})();
"""


def _ligne_hub(seo, t, lien, ia=None, fr=True):
    e, px = seo._e, seo._px
    P = t.get("perf") or {}
    def p(v):
        if v is None:
            return "<td>–"
        cls = " class=up" if v > 0 else " class=down" if v < 0 else ""
        s = f"{'+' if v > 0 else ''}{v * 100:.1f} %" if fr else f"{'+' if v > 0 else ''}{v * 100:.1f}%"
        return f"<td{cls}>{s.replace('.', ',') if fr else s}"
    d = lambda v: "" if v is None else f"{v:.4g}"
    fl = ""
    if ia is not None:
        fl = (f" <span class='{'up' if ia >= .5 else 'down'}' title='{'Avis de l’IA' if fr else 'AI call'} : {round(ia * 100)}/100'>"
              f"{'↑' if ia >= .5 else '↓'}{round(ia * 100)}</span>")
    rang = t.get("rang")
    return (f"<tr data-q=\"{e((t['nom'] + ' ' + _sym(t['ticker'])).lower())}\" data-rang='{rang or ''}' "
            f"data-prix='{d(t.get('prix'))}' data-j='{d(P.get('1j'))}' data-s='{d(P.get('1s'))}' data-a='{d(P.get('1a'))}'>"
            f"<td>{rang or '–'}<td><a href='{lien}'>{e(t['nom'])}</a> <span class=muted>{e(_sym(t['ticker']))}</span>{fl}"
            f"<td>{px(t.get('prix'), '$')}{p(P.get('1j'))}{p(P.get('1s'))}{p(P.get('1a'))}")


def _principales(payload, R):
    """Les cryptos suivies par l'IA, au même format que les fiches simples (pour un seul tableau)."""
    out = []
    for t in payload.get("titres", []):
        if t.get("marche") != "crypto" or not t.get("prix"):
            continue
        pf = t.get("perf") or {}
        out.append({"ticker": t["ticker"], "nom": t["nom"], "prix": t["prix"], "rang": R.get(t["ticker"]),
                    "perf": {"1j": pf.get("1 jour"), "1s": pf.get("1 semaine"), "1a": t.get("perf_an")},
                    "_ia": t.get("proba_hausse")})
    return out


def _hub(seo, anglais, base, dossier, csp, payload, E):
    e = seo._e
    R = rangs()
    principales = _principales(payload, R)
    tout = principales + list(E.values())
    tout.sort(key=lambda t: (t.get("rang") is None, t.get("rang") or 0, t["nom"].lower()))
    n = len(tout)
    tete = lambda fr: ("<thead><tr>" + "".join(
        f"<th scope='col' data-k='{k}'><button type='button' class='lnk'>{lib}</button></th>" for k, lib in (
            (("rang", "Rang"), ("nom", "Crypto"), ("prix", "Cours"), ("j", "24 h"), ("s", "7 jours"), ("a", "1 an")) if fr else
            (("rang", "Rank"), ("nom", "Crypto"), ("prix", "Price"), ("j", "24h"), ("s", "7 days"), ("a", "1 year")))) + "</tr></thead>")
    en_ok = {t["ticker"] for t in principales} | {t["ticker"] for t in sorted(E.values(), key=lambda t: (t.get("rang") is None, t.get("rang") or 0))[:MAX_EN]}
    lien_en = lambda t: f"stocks/{seo.slug(t['ticker'])}.html" if t["ticker"] in en_ok else f"../titres/{seo.slug(t['ticker'])}.html"
    lignes_fr = "".join(_ligne_hub(seo, t, f"titres/{seo.slug(t['ticker'])}.html", t.get("_ia")) for t in tout[:MAX_LIGNES])
    lignes_en = "".join(_ligne_hub(seo, t, lien_en(t), t.get("_ia"), fr=False) for t in tout[:MAX_LIGNES])
    # version 174 : les suivantes dans un fichier léger, chargé au premier clic ou à la première recherche
    r6 = lambda v: None if v is None else float(f"{v:.4g}")
    reste = [[t.get("rang"), t["nom"], _sym(t["ticker"]), seo.slug(t["ticker"]), r6(t.get("prix")),
              r6((t.get("perf") or {}).get("1j")), r6((t.get("perf") or {}).get("1s")), r6((t.get("perf") or {}).get("1a")),
              1 if t["ticker"] in en_ok else 0] for t in tout[MAX_LIGNES:]]
    with open(os.path.join(dossier, "cryptos-suite.json"), "w", encoding="utf-8") as f:
        json.dump(reste, f, ensure_ascii=False, separators=(",", ":"))
    plus = lambda fr: (f"<p id='tc-plus-p' style='text-align:center'><button type='button' class='btn' id='tc-plus'>"
                       + (f"Afficher les {len(reste):,} autres cryptos".replace(",", " ") if fr else f"Show the other {len(reste):,} cryptos")
                       + "</button></p>") if reste else ""
    nb_ia = len(principales)
    style = ("<style>#tc{width:100%;border-collapse:collapse;font-size:15px}#tc th,#tc td{padding:7px 8px;border-bottom:1px solid var(--line,#26324a);"
             "text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}#tc th:nth-child(2),#tc td:nth-child(2){text-align:left;white-space:normal}"
             "#tc thead th{position:sticky;top:0;background:var(--card,#111a29);z-index:1}#tc th .lnk{font:inherit;font-weight:700;padding:0;background:none;border:0;color:inherit;cursor:pointer;text-decoration:none}#tc th .lnk:hover{color:var(--accent)}"
             "#tc th[aria-sort=ascending] .lnk::after{content:' ▲'}#tc th[aria-sort=descending] .lnk::after{content:' ▼'}"
             "#tc tbody tr:hover{background:rgba(115,152,255,.07)}.tc-f{width:100%;max-width:420px;padding:10px 12px;border-radius:10px;"
             "border:1px solid var(--line,#26324a);background:transparent;color:inherit;font:inherit}</style>")
    corps = (style + f"<h1>Toutes les cryptos : le cours de {n:,} cryptomonnaies".replace(",", " ") + "</h1>"
             f"<p>Les cryptomonnaies les plus connues, classées par capitalisation (classement CoinGecko), avec leur cours et leurs "
             f"variations, mis à jour chaque jour. Les <b>{nb_ia}</b> marquées d'une flèche ↑ ou ↓ sont analysées par l'IA du radar "
             "(ses chances sur 100 de hausse le mois prochain) ; les autres ont une fiche simple : cours, graphique, agitation, "
             "fourchette observée. <a href='prediction-crypto.html'>Les prédictions crypto de l'IA</a>.</p>"
             "<p class='muted' style='font-size:14px'>Sans les « stablecoins » (copies du dollar) ni les jetons « emballés » "
             "(copies d'une autre crypto). Classement et capitalisation : CoinGecko ; cours : Yahoo Finance. Pas un conseil en investissement.</p>"
             "<p><label for='tc-f'><b>Chercher une crypto</b></label><br><input id='tc-f' class='tc-f' type='search' "
             "placeholder='Nom ou symbole (ex. Pepe, SOL)' autocomplete='off'> <span class='muted'><span id='tc-n'>"
             f"{n}</span> affichées</span></p>"
             "<div class='carte' style='overflow-x:auto;max-height:80vh;padding:0' tabindex='0' role='region' aria-label='Tableau des cryptos'>"
             f"<table id='tc'>{tete(True)}<tbody>{lignes_fr}</tbody></table></div>" + plus(True) +
             "<p class='muted' style='font-size:14px'>Clique sur un titre de colonne pour trier. Une crypto peut perdre la plus grande "
             "partie de sa valeur, parfois en quelques jours.</p><script>" + JS_TABLEAU + "</script>")
    corps_en = (style + f"<h1>All cryptos: prices of {n:,} cryptocurrencies</h1>"
                f"<p>The best-known cryptocurrencies ranked by market cap (CoinGecko), with price and changes, updated daily. The {nb_ia} "
                "with an ↑ or ↓ arrow are analysed by the radar's AI; the others have a simple page.</p>"
                "<p><label for='tc-f'><b>Find a crypto</b></label><br><input id='tc-f' class='tc-f' type='search' placeholder='Name or symbol' "
                f"autocomplete='off'> <span class='muted'><span id='tc-n'>{n}</span> shown</span></p>"
                "<div class='carte' style='overflow-x:auto;max-height:80vh;padding:0' tabindex='0' role='region' aria-label='Crypto table'>"
                f"<table id='tc'>{tete(False)}<tbody>{lignes_en}</tbody></table></div>" + plus(False) + "<script>" + JS_TABLEAU.replace("fr-FR", "en-US").replace("const EN=0", "const EN=1") + "</script>")
    an = datetime.now().year
    jsonld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Toutes les cryptos", "numberOfItems": n,
              "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t["nom"],
                                   "url": (base + f"titres/{seo.slug(t['ticker'])}.html") if base else None} for i, t in enumerate(tout[:100])]}
    alt = {"fr": "toutes-les-cryptos.html", "en": "en/all-cryptos.html", "x-default": "toutes-les-cryptos.html"}
    with open(os.path.join(dossier, "toutes-les-cryptos.html"), "w", encoding="utf-8") as f:
        f.write(seo._page(base, f"Cours crypto {an} : {n} cryptomonnaies classées | {seo.NOM}",
                          f"Le cours de {n} cryptomonnaies classées par capitalisation : prix, variation sur 24 h, 7 jours et un an, "
                          "mis à jour chaque jour. Avis de l'IA pour les principales, vérifié en public.",
                          "toutes-les-cryptos.html", corps, jsonld, csp, alternates=alt))
    os.makedirs(os.path.join(dossier, "en"), exist_ok=True)
    with open(os.path.join(dossier, "en", "all-cryptos.html"), "w", encoding="utf-8") as f:
        f.write(anglais._page(base, f"Crypto prices: {n} cryptocurrencies ranked | {seo.NOM}",
                              f"Prices of {n} cryptocurrencies ranked by market cap: 24h, 7-day and 1-year change, updated daily.",
                              "en/all-cryptos.html", corps_en, csp, alt))
    return [("toutes-les-cryptos.html", "daily", "0.8"), ("en/all-cryptos.html", "daily", "0.5")]


def generer(seo, anglais, base, dossier, csp, payload) -> list:
    avec = {t.get('ticker') for t in payload.get('titres', [])}
    E = charger(avec_fiche=avec)
    pris = {seo.slug(t) for t in _deja_suivies() if t in avec}   # version 175
    E = {k: v for k, v in E.items() if seo.slug(k) not in pris}
    os.makedirs(os.path.join(dossier, "titres"), exist_ok=True)
    os.makedirs(os.path.join(dossier, "en", "stocks"), exist_ok=True)
    ordre = sorted(E.values(), key=lambda t: (t.get("rang") is None, t.get("rang") or 0))
    for i, t in enumerate(ordre):
        voisins = [ordre[j] for j in (i - 3, i - 2, i - 1, i + 1, i + 2, i + 3) if 0 <= j < len(ordre)]
        try:
            # version 174 : jusqu'à 5 000 cryptos ; la version anglaise (non proposée à Google) seulement pour les 1 200
            # premières, pour garder le site sous la limite de taille de GitHub Pages
            pages = [_page_fr(seo, base, t, csp, voisins)] + ([_page_en(seo, anglais, base, t, csp, voisins)] if i < MAX_EN else [])
            for chemin, page in pages:
                with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                    f.write(page)
        except Exception as ex:
            print(f"Fiche crypto {t.get('ticker')} non générée : {ex}")
    urls = _hub(seo, anglais, base, dossier, csp, payload, E)
    # la recherche du site trouve aussi ces cryptos (même liste légère que les actions en fiches simples)
    try:
        chemin = os.path.join(dossier, "recherche-etendue.json")
        L = []
        if os.path.exists(chemin):
            with open(chemin, encoding="utf-8") as f:
                L = [x for x in json.load(f) if not str(x[1]).endswith("-USD") or x[1] not in E]
        L += [[t["nom"], t["ticker"], seo.slug(t["ticker"]), "Crypto", 0, ""] for t in ordre]
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(L, f, ensure_ascii=False, separators=(",", ":"))
    except Exception as ex:
        print(f"Recherche des cryptos en plus non mise à jour : {ex}")
    return urls
