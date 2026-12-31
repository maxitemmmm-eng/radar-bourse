"""Version 67 : plus de 2 000 actions supplémentaires parmi les plus connues du monde (fiches simples).

Ces titres ne passent PAS par l'IA principale : ses performances ne bougent donc pas (elle reste mesurée sur les
titres qu'elle connaît). Leurs fiches donnent des faits vérifiables : cours, graphique, performances, tendance de fond,
agitation habituelle et la fourchette réellement observée sur deux ans. Elles le disent clairement.

Les cours sont téléchargés une fois par jour (le soir) et gardés dans .cache_etendu ; les mises à jour horaires
réécrivent les pages à partir de ce cache, sans rien retélécharger.
"""
from __future__ import annotations

import json
import re
import math
import os
import time
from datetime import datetime

from . import config, data

DOSSIER = ".cache_etendu"
FICHIER = os.path.join(DOSSIER, "etendu.json")
FICHIER_OHLC = os.path.join(DOSSIER, "cours.pkl")
FICHIER_PRED = os.path.join(DOSSIER, "avis_ia.json")
_OHLC: dict = {}
LISTE = os.path.join(os.path.dirname(__file__), "etendu_liste.json")
LISTE_2 = os.path.join(os.path.dirname(__file__), "etendu_liste_v178.json")   # version 178 : 2 050 actions de plus (fiche en français seulement)

PAYS = {  # suffixe Yahoo -> (pays FR, pays EN, devise)
    "": ("États-Unis", "United States", "$"), "T": ("Japon", "Japan", "¥"), "L": ("Royaume-Uni", "United Kingdom", "GBp"),
    "HK": ("Hong Kong", "Hong Kong", "HK$"), "DE": ("Allemagne", "Germany", "€"), "NS": ("Inde", "India", "₹"),
    "SW": ("Suisse", "Switzerland", "CHF"), "ST": ("Suède", "Sweden", "SEK"), "TO": ("Canada", "Canada", "C$"),
    "KS": ("Corée du Sud", "South Korea", "₩"), "TW": ("Taïwan", "Taiwan", "NT$"), "OL": ("Norvège", "Norway", "NOK"),
    "MI": ("Italie", "Italy", "€"), "PA": ("France", "France", "€"), "MC": ("Espagne", "Spain", "€"),
    "AX": ("Australie", "Australia", "A$"), "CO": ("Danemark", "Denmark", "DKK"), "AS": ("Pays-Bas", "Netherlands", "€"),
    "HE": ("Finlande", "Finland", "€"), "BR": ("Belgique", "Belgium", "€"), "VI": ("Autriche", "Austria", "€"),
    "SI": ("Singapour", "Singapore", "S$"), "LS": ("Portugal", "Portugal", "€"), "IR": ("Irlande", "Ireland", "€"),
}
SECTEURS = {"Information Technology": ("technologie", "technology"), "Financials": ("finance", "financials"),
            "Health Care": ("santé", "health care"), "Consumer Discretionary": ("consommation (hors besoins de base)", "consumer discretionary"),
            "Consumer Staples": ("consommation de base", "consumer staples"), "Industrials": ("industrie", "industrials"),
            "Energy": ("énergie", "energy"), "Utilities": ("services publics", "utilities"), "Materials": ("matériaux", "materials"),
            "Real Estate": ("immobilier", "real estate"), "Communication Services": ("communication", "communication services")}


def suffixe(tk: str) -> str:
    return tk.rsplit(".", 1)[1] if "." in tk else ""


def pays(tk: str, fr: bool = True) -> str:
    p = PAYS.get(suffixe(tk), PAYS[""])
    return p[0] if fr else p[1]


_NOUV_MEMO: set = set()


def nouveaux() -> set:
    global _NOUV_MEMO
    try:
        with open(LISTE_2, encoding="utf-8") as f:
            _NOUV_MEMO = set(json.load(f))
    except Exception:
        _NOUV_MEMO = set()
    return _NOUV_MEMO


def liste() -> dict:
    try:
        with open(LISTE, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return {}
    try:   # version 178
        with open(LISTE_2, encoding="utf-8") as f:
            for k, v in json.load(f).items():
                d.setdefault(k, v)
    except Exception:
        pass
    principaux = {t for u in config.UNIVERS.values() for t in u}
    return {k: v for k, v in d.items() if k not in principaux}


# ----------------------------------------------------------------------------
# Calcul (faits seulement, sur deux ans de cours quotidiens)
# ----------------------------------------------------------------------------
def _stats(close, dates) -> dict | None:
    c = [float(x) for x in close if x is not None and x == x and x > 0]
    if len(c) < 260 or len(c) != len(close):
        return None
    r = [math.log(c[i] / c[i - 1]) for i in range(1, len(c))]

    def ecart(seg):
        m = sum(seg) / len(seg)
        return math.sqrt(sum((x - m) ** 2 for x in seg) / (len(seg) - 1)) * math.sqrt(252)

    vols = [ecart(r[i - 20:i]) for i in range(20, len(r) + 1)]
    vols_an = sorted(vols[-252:])
    perf = lambda n: (c[-1] / c[-1 - n] - 1) if len(c) > n else None
    mois = sorted(c[i + 20] / c[i] - 1 for i in range(len(c) - 20))
    q = lambda p: mois[min(len(mois) - 1, max(0, int(p * (len(mois) - 1))))]
    an = c[-252:]
    pic, dd = an[0], 0.0
    for v in an:
        pic = max(pic, v)
        dd = min(dd, v / pic - 1)
    sma = lambda n: sum(c[-n:]) / n
    debut_an = next((i for i, d in enumerate(dates) if d[:4] == dates[-1][:4]), None)
    return {
        "prix": c[-1], "date": dates[-1],
        "perf": {"1j": perf(1), "1s": perf(5), "1m": perf(21), "3m": perf(63), "1a": perf(252),
                 "ytd": (c[-1] / c[debut_an - 1] - 1) if debut_an and debut_an > 0 else None},
        "vol": vols[-1], "vol_normale": vols_an[len(vols_an) // 2],
        "haut": max(an), "bas": min(an), "dd": dd,
        "sma50": sma(50), "sma200": sma(200),
        "f10": q(0.10), "f90": q(0.90), "pire": mois[0], "meilleur": mois[-1],
        "serie": {"t": dates[-130:], "c": [round(v, 6) for v in c[-130:]]},
        # version 112 : les 2 ans de cours, compacts (date de départ + écarts en jours), pour l'analyse approfondie dans le navigateur
        "long": _compact(c, dates),
    }


def _compact(c, dates):
    from datetime import date as _d
    try:
        j = [_d.fromisoformat(x[:10]) for x in dates]
        return {"t0": dates[0][:10], "dt": [0] + [(j[i] - j[i - 1]).days for i in range(1, len(j))],
                "c": [float(f"{v:.6g}") for v in c]}
    except Exception:
        return None


def _analyse_long(lg) -> dict | None:
    """Version 113 : des chiffres propres à chaque fiche simple, calculés sur ses 2 ans de cours (même méthode que l'analyse
    approfondie v112) : fourchette à un mois testée sur son passé, pire chute et rattrapage, risque de chute de 10 %, mois en hausse."""
    try:
        import numpy as np
        from datetime import date as _d, timedelta
        c = np.asarray(lg["c"], dtype=float)
        if len(c) < 260 or not np.all(c > 0):
            return None
        jours, d = [], _d.fromisoformat(lg["t0"])
        for g in lg["dt"]:
            d = d + timedelta(days=g)
            jours.append(d)
        n, lr = len(c), np.diff(np.log(c))
        sig = np.empty(len(lr))
        v = float(np.mean(lr[:20] ** 2))
        for i, r in enumerate(lr):
            v = 0.94 * v + 0.06 * r * r
            sig[i] = v ** 0.5
        cs, c2 = np.concatenate([[0], np.cumsum(lr)]), np.concatenate([[0], np.cumsum(lr ** 2)])
        se = lambda i: max(sig[i - 1], 0.8 * (max(0.0, c2[i] / i - (cs[i] / i) ** 2)) ** 0.5)
        h, q = 21, 0.09
        idx = list(range(60, n - h))
        z = np.array([np.log(c[i + h] / c[i]) / (se(i) * h ** 0.5) for i in idx])
        dedans = nb = 0
        for k in range(80, len(idx), 3):
            passe = z[:max(0, k - h + 1)]
            if len(passe) < 60:
                continue
            nb += 1
            dedans += int(np.quantile(passe, q) <= z[k] <= np.quantile(passe, 1 - q))
        sn = se(n - 1) * h ** 0.5
        bas, haut = c[-1] * np.exp(np.quantile(z, q) * sn), c[-1] * np.exp(np.quantile(z, 1 - q) * sn)
        pic, ip, pire, i_pic, i_creux = c[0], 0, 0.0, 0, 0
        for i in range(n):
            if c[i] > pic:
                pic, ip = c[i], i
            if c[i] / pic - 1 < pire:
                pire, i_pic, i_creux = c[i] / pic - 1, ip, i
        rattrape = next((i for i in range(i_creux, n) if c[i] >= c[i_pic]), None)
        chute10 = float(np.mean([c[i + 1:i + 21].min() / c[i] - 1 < -0.10 for i in range(n - 21)]))
        fins = {}
        for i, j in enumerate(jours):
            fins[(j.year, j.month)] = c[i]
        cles = sorted(fins)
        mens = [(cles[k][1], fins[cles[k]] / fins[cles[k - 1]] - 1) for k in range(1, len(cles) - 1)]
        return {"bas": float(bas), "haut": float(haut), "reussite": dedans / nb if nb else None,
                "pire": pire, "pic": jours[i_pic].isoformat(), "creux": jours[i_creux].isoformat(),
                "rattrape": (jours[rattrape] - jours[i_creux]).days if rattrape is not None else None,
                "chute10": chute10, "mois_hausse": sum(1 for _, r in mens if r > 0) / len(mens) if mens else None,
                "nb_mois": len(mens), "debut": jours[0].isoformat()}
    except Exception:
        return None


def _telecharger(tickers: list) -> dict:
    """{ticker: (closes, dates)} sur deux ans, par paquets (Yahoo), sans planter si un titre manque."""
    out = {}
    global _OHLC
    _OHLC = {}
    if data.DEMO:
        for t in tickers:
            df = data.cours_synthetiques(t, 520)
            out[t] = (list(df["Close"]), [d.strftime("%Y-%m-%d") for d in df.index])
            _OHLC[t] = df
        return out
    import contextlib
    import io
    import yfinance as yf
    debut = time.time()
    for i in range(0, len(tickers), 150):
        if time.time() - debut > 15 * 60:   # garde-fou : jamais plus de 15 minutes (la suite attendra le lendemain)
            print(f"Fiches simples : téléchargement arrêté après 15 min ({len(out)} titres reçus).")
            break
        paquet = tickers[i:i + 150]
        for essai in range(2):
            try:
                data._silencieux()   # coupe les messages de yfinance (ce n'est pas un « with » : correction v67.3)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    brut = yf.download(paquet, period="2y", interval="1d", auto_adjust=True, group_by="ticker",
                                       threads=True, progress=False, timeout=30)
                break
            except Exception:
                brut = None
                time.sleep(5)
        if brut is None or brut.empty:
            continue
        for t in paquet:
            try:
                df = (brut[t] if len(paquet) > 1 else brut)[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"])
            except Exception:
                continue
            if len(df) >= 260:
                if suffixe(t) == "L":   # Londres : cours en pence -> livres
                    df = df.copy()
                    df[["Open", "High", "Low", "Close"]] = df[["Open", "High", "Low", "Close"]] / 100.0
                s = df["Close"]
                out[t] = (list(s.to_numpy()), [d.strftime("%Y-%m-%d") for d in s.index])
                _OHLC[t] = df.astype("float32")
    return out


_MEMO: dict | None = None


def charger(forcer: bool = False) -> dict:
    """Les fiches simples : relues du cache (moins de 20 h), sinon recalculées (une seule fois par lancement)."""
    global _MEMO
    if _MEMO is not None and not forcer:
        return _MEMO
    _MEMO = _charger(forcer)
    # version 152 : pendant le test sur le PC avant la mise en ligne (RADAR_TEST_PC=1), on vérifie seulement 80 fiches
    # simples sur plus de 2 000 : le test passe de ~7 minutes à environ 1 minute, et le vrai site (sur GitHub) les fait toutes.
    if os.environ.get("RADAR_TEST_PC") == "1" and _MEMO:
        _MEMO = dict(list(_MEMO.items())[:80])
    return _MEMO


def _charger(forcer: bool = False) -> dict:
    if os.environ.get("RADAR_ETENDU", "1") == "0":
        return {}
    L = liste()
    if not L:
        return {}
    try:
        if not forcer and not data.DEMO and time.time() - os.path.getmtime(FICHIER) < 20 * 3600:
            with open(FICHIER, encoding="utf-8") as f:
                d = json.load(f)
            return {k: v for k, v in d.items() if k in L}
    except Exception:
        pass
    # version 178 : d'abord les titres absents du dernier calcul, puis les autres ; avec plus de 4 000 titres, le
    # garde-fou de 15 minutes arrêtait toujours le téléchargement au même endroit (la fin de la liste jamais atteinte)
    try:
        with open(FICHIER, encoding="utf-8") as f:
            deja = set(json.load(f))
    except Exception:
        deja = set()
    jour = datetime.now().timetuple().tm_yday
    connus = sorted(t for t in L if t in deja)
    if connus:
        d0 = (jour * 1500) % len(connus)
        connus = connus[d0:] + connus[:d0]
    bruts = _telecharger(sorted(t for t in L if t not in deja) + connus)
    res = {}
    for t, (c, dts) in bruts.items():
        st = _stats(c, dts)
        if st:
            nom, sec = L[t]
            st.update({"ticker": t, "nom": nom, "secteur": sec})
            res[t] = st
    if res and not data.DEMO:
        try:   # téléchargement partiel : on complète avec le calcul précédent plutôt que de perdre des fiches
            with open(FICHIER, encoding="utf-8") as f:
                ancien = json.load(f)
            for k, v in ancien.items():
                if k in L and k not in res:
                    res[k] = v
        except Exception:
            pass
        os.makedirs(DOSSIER, exist_ok=True)
        with open(FICHIER, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
        try:   # les cours complets (pour l'avis de l'IA), gardés jusqu'au prochain téléchargement
            import pickle
            with open(FICHIER_OHLC, "wb") as f:
                pickle.dump(_OHLC, f, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:
            pass
    elif not res and os.path.exists(FICHIER):   # Yahoo muet : on garde l'ancien calcul plutôt que rien
        try:
            with open(FICHIER, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return res


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
_MODELE: dict = {}


def _rc_ia(t, fr, px):
    """L'avis de l'IA du site (calculé une fois par jour) en haut de la fiche simple."""
    ia = t.get("ia")
    if not ia or ia.get("p") is None:
        return ""
    from .hebdo import reponse_courte_html
    mv = ia["v"] / math.sqrt(252) * math.sqrt(20) if ia.get("v") else t["vol"] / math.sqrt(252) * math.sqrt(20)
    t2 = {"proba_hausse": ia["p"], "avis_net": False if ia.get("c") == "faible" else True, "confiance": "moyenne",
          "risque_prevu": {"mouvement": mv}, "devise": _devise(t)}
    note = ("<p class='muted' style='font-size:14px;margin-top:-4px'>Avis calculé une fois par jour par l'IA du radar, "
            "à partir des mêmes indicateurs que pour les titres qu'elle suit en continu.</p>" if fr else
            "<p class='muted' style='font-size:14px;margin-top:-4px'>Call computed once a day by the radar's AI, from the same "
            "indicators as for the assets it follows continuously.</p>")
    return reponse_courte_html(t2, _MODELE, fr, px) + note


def _devise(t):
    return PAYS.get(suffixe(t["ticker"]), PAYS[""])[2]


def _fleche(t):
    p = (t.get("ia") or {}).get("p")
    if p is None:
        return ""
    return (f" <span class='{'up' if p >= .5 else 'down'}' title='{round(p * 100)} / 100' aria-label='{round(p * 100)} / 100'>"
            f"{'↑' if p >= .5 else '↓'}</span>")


def _sym(tk):
    return tk.split(".")[0]


def _rangs(t, groupe):
    """Version 67 : place du titre parmi les actions du même pays (une information propre à chaque fiche)."""
    perfs = [x["perf"].get("1a") for x in groupe if x["perf"].get("1a") is not None]
    vols = [x["vol"] for x in groupe if x.get("vol")]
    p, v = t["perf"].get("1a"), t.get("vol")
    rp = sum(1 for x in perfs if x < p) / len(perfs) if p is not None and len(perfs) >= 8 else None
    rv = sum(1 for x in vols if x < v) / len(vols) if v and len(vols) >= 8 else None
    return rp, rv, len(groupe)


def _page_fr(seo, base, t, csp, voisins, date, rangs=(None, None, 0)):
    e, px, pct = seo._e, seo._px, seo._pct
    from .hebdo import barres
    nom, tk, dev = t["nom"], t["ticker"], _devise(t)
    sym = _sym(tk)
    P = t["perf"]
    au200 = t["prix"] > t["sma200"]
    au50 = t["prix"] > t["sma50"]
    tend = ("en hausse" if au200 and au50 else "en baisse" if not au200 and not au50 else "hésitante")
    tend_txt = (f"Le cours est {'au-dessus' if au200 else 'en dessous'} de sa moyenne des 200 dernières séances "
                f"et {'au-dessus' if au50 else 'en dessous'} de celle des 50 dernières : sa tendance de fond est <b>{tend}</b>.")
    mvt = t["vol"] / math.sqrt(252) * math.sqrt(20)
    agite = t["vol"] / t["vol_normale"] if t["vol_normale"] else 1
    agi_txt = ("plus agité que d'habitude" if agite > 1.25 else "plus calme que d'habitude" if agite < 0.8 else "agité comme d'habitude")
    pays_fr = pays(tk)
    sec = (SECTEURS.get(t.get("secteur") or "") or (None, None))[0]
    cls = "rc-up" if tend == "en hausse" else "rc-down" if tend == "en baisse" else "rc-nul"
    ic = "↑" if tend == "en hausse" else "↓" if tend == "en baisse" else "↔"
    rc = (f"<div class='carte rc {cls}'><div class='rc-l'>La réponse courte</div>"
          f"<div class='rc-q rc-q1'><span class='rc-ic' aria-hidden='true'>{ic}</span><div><span class='rc-k'>Tendance actuelle (un fait, pas une prévision)</span>"
          f"<b>{tend[:1].upper() + tend[1:]}</b></div></div>"
          f"<p class='rc-t'>{tend_txt} Sur 3 mois : {pct(P.get('3m'))}. "
          f"<span class='muted'>L'IA du radar ne donne pas encore d'avis sur ce titre : personne ne peut dire de façon fiable "
          f"s'il montera le mois prochain. Les titres que l'IA analyse ont une <a href='../titres.html'>fiche complète</a>.</span></p>"
          f"<div class='rc-q rc-q2'><span class='rc-ic' aria-hidden='true'>↕</span><div><span class='rc-k'>De combien ça bouge d'habitude ?</span>"
          f"<b>±{round(mvt * 100)} % en un mois</b><span class='rc-s'>Sur deux ans, 8 mois sur 10, entre {pct(t['f10'], 0)} et {pct(t['f90'], 0)}</span></div></div></div>")
    courbe = seo.courbe_svg({"serie": t["serie"]}, {"prevision": "", "cours": "cours des 6 derniers mois", "bien": "", "probable": "",
                                                     "mal": "", "moitie": "", "aria": f"Graphique : cours de {nom} sur six mois"})
    graph = barres([("Depuis 1 semaine", P.get("1s")), ("Depuis 1 mois", P.get("1m")), ("Depuis 3 mois", P.get("3m")),
                    ("Depuis le 1er janvier", P.get("ytd")), ("Depuis 1 an", P.get("1a"))], titre=f"{e(nom)} : évolution du cours")
    lignes = [("Dernier cours", f"{px(t['prix'], dev)} <span class='muted'>({e(seo.date_longue(t['date']))})</span>"),
              ("Variation du jour", pct(P.get("1j"), 2)),
              ("Plus haut sur un an", px(t["haut"], dev)), ("Plus bas sur un an", px(t["bas"], dev)),
              ("Pire baisse depuis un sommet (1 an)", pct(t["dd"])),
              ("Agitation (20 dernières séances)", f"{round(t['vol'] * 100)} % par an, {agi_txt}"),
              ("Meilleur mois / pire mois (2 ans)", f"{pct(t['meilleur'])} / {pct(t['pire'])}"),
              ("Pays", e(pays_fr))] + ([("Secteur", e(sec))] if sec else [])
    table = "".join(f"<tr><th scope='row'>{a}</th><td class='m'>{b}</td></tr>" for a, b in lignes)
    faq = [(f"Quel est le cours de l'action {nom} ?",
            f"Le dernier cours de {nom} ({sym}) est de {px(t['prix'], dev)} ({seo.date_longue(t['date'])}), "
            f"soit {('+' if (P.get('1a') or 0) >= 0 else '')}{round((P.get('1a') or 0) * 100)} % sur un an."),
           (f"L'action {nom} va-t-elle monter ?",
            ((f"Selon l'IA du radar, {nom} est {'plutôt' if t['ia'].get('c') != 'faible' else 'légèrement'} "
              f"{'à la hausse' if t['ia']['p'] >= .5 else 'à la baisse'} pour le mois qui vient : {round(t['ia']['p'] * 100)} chances sur 100 "
              f"de finir plus haut (confiance {t['ia'].get('c', 'faible')}). ") if (t.get("ia") or {}).get("p") is not None else "")
            + f"Sa tendance de fond est {tend}, et sur deux ans elle a bougé "
            f"8 mois sur 10 entre {round(t['f10'] * 100)} % et +{round(t['f90'] * 100)} % en un mois. Rien n'est sûr : ce n'est pas un conseil d'achat."),
           (f"L'action {nom} est-elle risquée ?",
            f"Son agitation récente est de {round(t['vol'] * 100)} % par an ({agi_txt}), et sa pire baisse depuis un sommet sur un an "
            f"est de {round(t['dd'] * 100)} %. Toute action peut perdre beaucoup de valeur.")]
    rp, rv, ng = rangs
    compare = ""
    if rp is not None and rv is not None:
        compare = (f"<h2>Face aux autres actions ({e(pays_fr)})</h2><p>Sur un an, {e(nom)} a fait mieux que <b>{round(rp * 100)} %</b> "
                   f"des {ng} actions de ce pays suivies par le radar, et son agitation récente est plus forte que celle de "
                   f"<b>{round(rv * 100)} %</b> d'entre elles : c'est une action {'plutôt agitée' if rv > .66 else 'plutôt calme' if rv < .33 else 'moyennement agitée'} "
                   f"pour son marché.</p>")
    A = _analyse_long(t["long"]) if t.get("long") else None
    bloc_a = ""
    if A:
        dl = seo.date_longue
        bloc_a = (f"<h2>Ce que disent ses deux ans de cours</h2><div class='carte'><ul class='liste'>"
                  f"<li><b>Dans un mois</b>, fourchette probable (8 fois sur 10 en principe) : <b>{px(A['bas'], dev)} à {px(A['haut'], dev)}</b>"
                  + (f". Sur son propre passé, cette méthode a vu juste <b>{round(A['reussite'] * 100)} fois sur 100</b>" if A["reussite"] is not None else "")
                  + ".</li>"
                  f"<li><b>Pire chute</b> sur la période : <b>{pct(A['pire'], 0)}</b>, du {e(dl(A['pic']))} au {e(dl(A['creux']))}"
                  + (f", rattrapée en {A['rattrape']} jours." if A["rattrape"] is not None else ", pas encore rattrapée.") + "</li>"
                  f"<li>Une baisse de plus de 10 % en moins d'un mois est arrivée <b>{round(A['chute10'] * 100)} fois sur 100</b> (en partant d'un jour pris au hasard).</li>"
                  + (f"<li>Il a fini en hausse <b>{round(A['mois_hausse'] * A['nb_mois'])} mois sur {A['nb_mois']}</b>.</li>" if A["mois_hausse"] is not None else "")
                  + "</ul><p class='muted' style='font-size:14px'>Chiffres calculés sur les cours réels depuis le "
                  f"{e(dl(A['debut']))}. Le passé ne garantit rien. <a href='../analyse-approfondie.html?t={__import__('urllib.parse', fromlist=['x']).quote(tk)}'>Analyse complète (3 000 simulations, titres proches…)</a></p></div>")
        faq.insert(1, (f"Jusqu'où peut aller l'action {nom} dans un mois ?",
                       f"D'après ses deux ans de cours, la fourchette probable à un mois va de {px(A['bas'], dev)} à {px(A['haut'], dev)} "
                       f"(8 fois sur 10 en principe ; sur son passé, la méthode a vu juste {round((A['reussite'] or 0) * 100)} fois sur 100). "
                       f"Sa pire chute sur la période a été de {round(A['pire'] * 100)} %. Ce n'est pas une promesse ni un conseil."))
    faq_html = bloc_a + compare + "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(re.sub(r'<[^>]+>', '', a))}</p>" for q, a in faq)
    voisins_html = ("<h2>Autres actions du même pays</h2><ul class='liste'>"
                    + "".join(f"<li><a href='{seo.slug(v['ticker'])}.html'>{e(v['nom'])}</a></li>" for v in voisins) + "</ul>") if voisins else ""
    corps = (seo.donnees_fiche(tk, nom, t["prix"], dev, P.get("1j"), (t.get("ia") or {}).get("p"))   # version 136
             + f"<p class='muted'><a href='../toutes-les-actions.html'>Toutes les actions</a> · {e(pays_fr)}</p>"
             f"<h1>{e(nom)} ({e(sym)}) : cours de l'action et analyse</h1>"
             f"<p class='muted'>Cours au {e(seo.date_longue(t['date']))}, mis à jour chaque jour · fiche simple</p>"
             f"{_rc_ia(t, True, px) or rc}{courbe}"
             + (f"<p><a class='btn' href='../analyse-approfondie.html?t={__import__('urllib.parse', fromlist=['x']).quote(tk)}' data-goatcounter-click='analyse/fiche-simple'>🔬 Analyse approfondie de {e(nom)}</a> "
                "<span class='muted' style='font-size:14px'>fourchettes testées, 3 000 simulations, pires chutes (gratuit)</span></p>" if t.get("long") else "")
             + f"{graph}<h2>Les chiffres clés</h2><div class='carte' style='overflow-x:auto' tabindex='0' role='region' "
             f"aria-label='Chiffres clés'><table class='kv'>{table}</table></div>{faq_html}{voisins_html}{seo.RECENTS}"
             "<p class='muted'>Fiche simple calculée automatiquement à partir des cours publics (Yahoo Finance). "
             "Les chiffres clés sont des faits passés ; l'avis de l'IA est une prévision, pas une certitude. Projet éducatif, pas un conseil en investissement. "
             "<a href='../credits.html'>Sources et crédits</a>.</p>")
    mois = seo.MOIS[datetime.now().month - 1]
    titre = f"Action {nom} ({sym}) : cours et analyse {mois} {datetime.now().year}"
    if len(titre) > 62:
        titre = next((x for x in (f"{nom} ({sym}) : cours et analyse", f"Action {nom} : cours", f"{nom} : cours") if len(x) <= 62),
                     f"{nom[:50]} : cours")
    desc = (f"Cours de l'action {nom} ({sym}) : {px(t['prix'], dev)} le {seo.date_longue(t['date'])}. "
            f"Sur un an {round((P.get('1a') or 0) * 100):+d} %, tendance {tend}, agitation habituelle ±{round(mvt * 100)} % par mois.")
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Toutes les actions", "item": (base + "toutes-les-actions.html") if base else None},
            {"@type": "ListItem", "position": 2, "name": nom}]}]}
    chemin = f"titres/{seo.slug(tk)}.html"
    t2 = dict(t, marche="etendu")
    page = seo._page(base, titre, desc, chemin, corps, jsonld, csp, alternates={"fr": chemin, "x-default": chemin}, mots=seo.mots_titre(t2))
    # version 125 : chute Google du 15/11/2026 (position moyenne 40 → 72 sur tout le site). Les ~2 200 fiches simples, faites sur le
    # même modèle, pèsent sur la note de qualité du site entier pour presque rien (28 jours : 648 impressions, 0 clic, contre
    # 2 059 impressions et 26 clics pour les fiches complètes ; 2 463 pages « découvertes, non indexées »). Elles restent en ligne
    # pour les visiteurs (recherche, analyse approfondie), mais ne sont plus proposées à Google : il juge seulement les vraies fiches.
    page = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', page, 1)
    return chemin, page


def _page_en(seo, anglais, base, t, csp, voisins):
    e, px, pct = seo._e, anglais._px, anglais._pct
    from .hebdo import barres
    nom, tk, dev = t["nom"], t["ticker"], _devise(t)
    sym = _sym(tk)
    P = t["perf"]
    au200, au50 = t["prix"] > t["sma200"], t["prix"] > t["sma50"]
    tend = "up" if au200 and au50 else "down" if not au200 and not au50 else "mixed"
    mvt = t["vol"] / math.sqrt(252) * math.sqrt(20)
    cls = {"up": "rc-up", "down": "rc-down"}.get(tend, "rc-nul")
    ic = {"up": "↑", "down": "↓"}.get(tend, "↔")
    rc = (f"<div class='carte rc {cls}'><div class='rc-l'>The short answer</div>"
          f"<div class='rc-q rc-q1'><span class='rc-ic' aria-hidden='true'>{ic}</span><div><span class='rc-k'>Current trend (a fact, not a forecast)</span>"
          f"<b>{'Trending up' if tend == 'up' else 'Trending down' if tend == 'down' else 'Mixed'}</b></div></div>"
          f"<p class='rc-t'>The price is {'above' if au200 else 'below'} its 200-session average and {'above' if au50 else 'below'} its 50-session "
          f"average. Over 3 months: {pct(P.get('3m'))}. <span class='muted'>The radar's AI does not give a call on this stock yet: nobody can reliably "
          f"say whether it will rise next month.</span></p>"
          f"<div class='rc-q rc-q2'><span class='rc-ic' aria-hidden='true'>↕</span><div><span class='rc-k'>How much does it usually move?</span>"
          f"<b>±{round(mvt * 100)}% in a month</b><span class='rc-s'>Over two years, 8 months in 10 between {pct(t['f10'], 0)} and {pct(t['f90'], 0)}</span></div></div></div>")
    courbe = seo.courbe_svg({"serie": t["serie"]}, {"prevision": "", "cours": "price over the last 6 months", "bien": "", "probable": "",
                                                     "mal": "", "moitie": "", "aria": f"Chart: {nom} price over six months"})
    fmt = lambda v: f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v) * 100:.1f}%"
    graph = barres([("1 week", P.get("1s")), ("1 month", P.get("1m")), ("3 months", P.get("3m")), ("Year to date", P.get("ytd")),
                    ("1 year", P.get("1a"))], fmt=fmt, titre=f"{e(nom)}: price change")
    lignes = [("Last price", f"{px(t['prix'], dev)} <span class='muted'>({e(t['date'])})</span>"), ("Day change", pct(P.get("1j"), 2)),
              ("1-year high", px(t["haut"], dev)), ("1-year low", px(t["bas"], dev)), ("Max drawdown (1 year)", pct(t["dd"])),
              ("Volatility (last 20 sessions)", f"{round(t['vol'] * 100)}% a year"),
              ("Best / worst month (2 years)", f"{pct(t['meilleur'])} / {pct(t['pire'])}"), ("Country", e(pays(tk, False)))]
    sec = (SECTEURS.get(t.get("secteur") or "") or (None, None))[1]
    if sec:
        lignes.append(("Sector", e(sec)))
    table = "".join(f"<tr><th scope='row'>{a}</th><td class='m'>{b}</td></tr>" for a, b in lignes)
    voisins_html = ("<h2>Other stocks from the same country</h2><ul class='liste'>"
                    + "".join(f"<li><a href='{'../../titres/' if v['ticker'] in _NOUV_MEMO else ''}{seo.slug(v['ticker'])}.html'>{e(v['nom'])}</a></li>" for v in voisins) + "</ul>") if voisins else ""
    corps = (f"<div id='rb-fiche' hidden data-tk='{e(tk)}' data-nom=\"{e(nom)}\" data-px='{e(px(t['prix'], dev))}' data-v='{'' if P.get('1j') is None else round(P['1j'], 5)}' data-ia=''></div>"
             f"<p class='muted'><a href='../all-stocks.html'>All stocks</a> · {e(pays(tk, False))}</p>"
             f"<h1>{e(nom)} ({e(sym)}): stock price and analysis</h1><p class='muted'>Price as of {e(t['date'])}, updated daily · simple page</p>"
             f"{_rc_ia(t, False, px) or rc}{courbe}{graph}<h2>Key figures</h2><div class='carte' style='overflow-x:auto' tabindex='0' role='region' aria-label='Key figures'>"
             f"<table class='kv'>{table}</table></div>{voisins_html}{seo.RECENTS}<p class='muted'>Simple page computed from public prices (Yahoo Finance). "
             "Key figures are past facts; the AI's call is a forecast, not a certainty. Educational project, not investment advice.</p>")
    chemin = f"en/stocks/{seo.slug(tk)}.html"
    desc = (f"{nom} ({sym}) stock price: {px(t['prix'], dev)} on {t['date']}. 1 year {round((P.get('1a') or 0) * 100):+d}%, "
            f"trend {tend}, usual move ±{round(mvt * 100)}% a month.")
    titre = next((x for x in (f"{nom} ({sym}) stock: price and analysis | {seo.NOM}", f"{nom} ({sym}) stock: price and analysis",
                              f"{nom} ({sym}) stock price", f"{nom} stock price") if len(x) <= 62), f"{nom[:50]} stock price")
    page = anglais._page(base, titre, desc, chemin, corps, csp, None, mots=seo.mots_titre(dict(t, marche="etendu"), "en"))
    # version 113 : ~2 000 fiches simples en anglais = 73 % des impressions Google mais 2 clics en 12 jours (positions 40 à 70) :
    # du contenu fabriqué en masse aux yeux de la mise à jour de novembre 2026, qui a fait chuter tout le site. Elles restent
    # en ligne pour les visiteurs, mais ne sont plus proposées à Google (comme les autres langues depuis la version 97).
    page = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', page, 1)
    return chemin, page


# Version 178 : la page « Toutes les actions » devient un annuaire qu'on peut fouiller (plus de 4 000 titres : l'ancienne
# liste faisait 90 000 pixels de haut). Recherche instantanée, filtre par secteur, tri, variation sur un an et avis de l'IA
# visibles d'un coup d'œil. Tous les liens restent dans la page (lisibles par Google) ; rien n'est chargé en plus.
CSS_INDEX = """<style>
.ta-outils{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:12px;margin:14px 0 6px;
 background:color-mix(in srgb,var(--surface,#14213d) 92%,transparent);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:16px}
.ta-outils input,.ta-outils select{font:inherit;font-size:15px;color:var(--ink);background:var(--bg,#0b1426);border:1px solid var(--line);border-radius:10px;padding:9px 12px}
.ta-outils input{flex:2 1 320px;min-width:0}.ta-outils select{min-width:0;max-width:100%}
@media (min-width:761px){.ta-outils{position:sticky;top:8px;z-index:5}}
@media (max-width:760px){.ta-pays{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-right:-16px;padding-right:16px}.ta-pays li{flex:0 0 auto}.ta-outils select{flex:1 1 45%}}.ta-outils input:focus-visible,.ta-outils select:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.ta-n{font-size:14px;color:var(--muted);margin-left:auto}
.ta-pays{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px;padding:0;list-style:none}
.ta-pays a{display:inline-block;padding:5px 11px;border:1px solid var(--line);border-radius:999px;font-size:13.5px;text-decoration:none;color:var(--ink)}
.ta-pays a:hover,.ta-pays a:focus-visible{border-color:var(--accent);color:var(--accent)}.ta-pays b{font-weight:600;color:var(--muted);margin-left:4px}
.ta-sec{content-visibility:auto;contain-intrinsic-size:auto 900px}
.ta-sec h2{display:flex;align-items:baseline;gap:10px;margin:26px 0 8px}.ta-sec h2 small{font-size:14px;font-weight:500;color:var(--muted)}
.ta-l{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:0 22px;padding:0;margin:0;list-style:none}
.ta-l li{display:flex;align-items:baseline;gap:8px;padding:6px 2px;border-bottom:1px solid var(--line);min-width:0}
.ta-l a{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-decoration:none;color:var(--ink);font-weight:500}
.ta-l a:hover,.ta-l a:focus-visible{color:var(--accent);text-decoration:underline}
.ta-l i{font-style:normal;font-size:12px;color:var(--muted);letter-spacing:.02em}
.ta-l em{font-style:normal;font-size:13px;font-variant-numeric:tabular-nums;min-width:52px;text-align:right}
.ta-l em.u{color:var(--up)}.ta-l em.d{color:var(--down)}
.ta-l b{font-weight:800;font-size:14px}.ta-l b.u{color:var(--up)}.ta-l b.d{color:var(--down)}
.ta-vide{padding:18px;border:1px dashed var(--line);border-radius:14px;color:var(--muted);text-align:center}
.ta-l li[hidden],.ta-sec[hidden]{display:none!important}
</style>"""

JS_INDEX = r"""<script>(function(){var q=document.getElementById('ta-q'),sec=document.getElementById('ta-s'),tri=document.getElementById('ta-t'),n=document.getElementById('ta-n'),vide=document.getElementById('ta-vide');
if(!q)return;var S=[].slice.call(document.querySelectorAll('.ta-sec')),T=+n.dataset.t,FR=document.documentElement.lang!=='en';
var norm=function(x){return (x||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()};
var L=[].slice.call(document.querySelectorAll('.ta-l li'));L.forEach(function(li,i){li._k=norm(li.textContent);li._i=i});
var tm;function filtrer(){var v=norm(q.value.trim()),s=sec.value,k=0;
 S.forEach(function(se){var m=0;[].forEach.call(se.querySelectorAll('li'),function(li){var ok=(!v||li._k.indexOf(v)>=0)&&(!s||li.dataset.s===s);li.hidden=!ok;if(ok)m++});se.hidden=!m;k+=m});
 var f=function(x){return x.toLocaleString(FR?'fr-FR':'en')};n.textContent=(k===T?f(T):f(k)+' / '+f(T))+(FR?' actions':' stocks');
 vide.hidden=k>0;try{var u=new URL(location.href);v?u.searchParams.set('q',q.value.trim()):u.searchParams.delete('q');history.replaceState(null,'',u)}catch(e){}}
function trier(){var m=tri.value;S.forEach(function(se){var ul=se.querySelector('.ta-l');var l=[].slice.call(ul.children);
 l.sort(function(a,b){if(m==='nom')return a._i-b._i;var x=parseFloat(a.dataset.p),y=parseFloat(b.dataset.p);x=isNaN(x)?-1e9:x;y=isNaN(y)?-1e9:y;return m==='haut'?y-x:(x===-1e9?1:y===-1e9?-1:x-y)});
 l.forEach(function(li){ul.appendChild(li)})})}
q.addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(filtrer,120)});sec.addEventListener('change',filtrer);tri.addEventListener('change',trier);
try{var d=new URLSearchParams(location.search).get('q');if(d){q.value=d;filtrer()}}catch(e){}
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'&&document.activeElement.tagName!=='SELECT'){e.preventDefault();q.focus()}});
})();</script>"""


def _index(seo, E, par_pays, ordre, fr, NOUV) -> str:
    e = seo._e
    k = 0 if fr else 1
    secteurs = sorted({t.get("secteur") for t in E.values() if t.get("secteur") in SECTEURS}, key=lambda x: SECTEURS[x][k])
    idx = {x: i for i, x in enumerate(secteurs)}
    n = len(E)
    nf = f"{n:,}".replace(",", "\u202f") if fr else f"{n:,}"
    tete = ((f"<h1>Toutes les actions : cours et analyse</h1><p>{nf} actions parmi les plus connues du monde, en plus des titres analysés "
             "chaque heure par l'IA (<a href='titres.html'>fiches complètes</a>). Chaque fiche donne le cours, le graphique, la tendance, "
             "l'agitation habituelle et l'avis de l'IA quand il existe. Cherche par nom ou symbole, filtre par secteur, trie par variation sur un an.</p>")
            if fr else
            (f"<h1>All stocks: prices and analysis</h1><p>{nf} of the world's best-known stocks, on top of the assets the AI analyses every hour. "
             "Search by name or ticker, filter by sector, sort by one-year change.</p>"))
    outils = ("<div class='ta-outils' role='search'>"
              f"<input id='ta-q' type='search' autocomplete='off' placeholder='{'Nom ou symbole (ex. : Ford, SharkNinja, CPNG)…' if fr else 'Name or ticker (e.g. Ford, CPNG)…'}' "
              f"aria-label='{'Rechercher une action' if fr else 'Search a stock'}'>"
              f"<select id='ta-s' aria-label='{'Secteur' if fr else 'Sector'}'><option value=''>{'Tous les secteurs' if fr else 'All sectors'}</option>"
              + "".join(f"<option value='{i}'>{e(SECTEURS[x][k].capitalize())}</option>" for i, x in enumerate(secteurs)) + "</select>"
              f"<select id='ta-t' aria-label='{'Trier' if fr else 'Sort'}'><option value='nom'>{'Ordre alphabétique' if fr else 'A to Z'}</option>"
              f"<option value='haut'>{'Plus forte hausse sur un an' if fr else 'Best one-year change'}</option>"
              f"<option value='bas'>{'Plus forte baisse sur un an' if fr else 'Worst one-year change'}</option></select>"
              f"<span class='ta-n' id='ta-n' data-t='{n}' aria-live='polite'>{nf} {'actions' if fr else 'stocks'}</span></div>")
    puces = ("<ul class='ta-pays'>" + "".join(f"<li><a href='#p-{s or 'us'}'>{e(PAYS[s][k])}<b>{len(par_pays[s])}</b></a></li>" for s in ordre) + "</ul>")

    def ligne(t):
        tk = t["ticker"]
        p = (t.get("perf") or {}).get("1a")
        dossier = "titres" if fr else ("../titres" if tk in NOUV else "stocks")
        ok = isinstance(p, (int, float))
        pi = (t.get("ia") or {}).get("p")
        ia = "" if pi is None else (f"<b class={'u' if pi >= .5 else 'd'}>{'↑' if pi >= .5 else '↓'}</b>")
        var = f"<em class={'u' if p >= 0 else 'd'}>{'+' if p >= 0 else '−'}{abs(round(p * 100))}\u00a0%</em>" if ok else "<em></em>"
        return (f"<li data-s={idx.get(t.get('secteur'), '')} data-p={round(p * 100) if ok else ''}>"
                f"<a href={dossier}/{seo.slug(tk)}.html>{e(t['nom'])}</a><i>{e(_sym(tk))}</i>{ia}{var}</li>")
    corps = "".join(f"<section class='ta-sec' id='p-{s or 'us'}'><h2>{e(PAYS[s][k])} <small>{len(par_pays[s])}</small></h2>"
                    f"<ul class='ta-l'>{''.join(ligne(t) for t in par_pays[s])}</ul></section>" for s in ordre)
    vide = f"<p class='ta-vide' id='ta-vide' hidden>{"Aucune action de cette liste ne correspond. Les plus grandes (Apple, Nvidia, LVMH…) ont une <a href='titres.html'>fiche complète avec l’avis de l’IA</a> ; tu peux aussi essayer son symbole ou <a href='analyse-approfondie.html'>l’analyse approfondie</a>." if fr else "No match in this list. The largest stocks (Apple, Nvidia…) have a <a href='../app-en.html'>full AI page</a>."}</p>"
    leg = ("<p class='muted' style='font-size:13.5px'>À droite de chaque nom : son symbole, l'avis de l'IA pour le mois qui vient (↑ hausse / ↓ baisse, quand il existe) "
           "et la variation du cours sur un an (un fait passé, pas une prévision). Astuce : la touche / place le curseur dans la recherche.</p>"
           if fr else "<p class='muted' style='font-size:13.5px'>Next to each name: ticker, AI view for the coming month (↑/↓, when available) and one-year price change (past fact).</p>")
    return CSS_INDEX + tete + outils + puces + leg + vide + corps + JS_INDEX


def generer(seo, anglais, base, dossier, csp, date) -> list:
    E = charger()
    if not E:
        return []
    pris = {seo.slug(t) for u in config.UNIVERS.values() for t in u}
    E = {k: v for k, v in E.items() if seo.slug(k) not in pris}
    os.makedirs(os.path.join(dossier, "titres"), exist_ok=True)
    os.makedirs(os.path.join(dossier, "en", "stocks"), exist_ok=True)
    par_pays = {}
    for t in E.values():
        par_pays.setdefault(suffixe(t["ticker"]), []).append(t)
    for v in par_pays.values():
        v.sort(key=lambda t: t["nom"].lower())
    urls = []
    NOUV = nouveaux()
    rates = set()   # version 162 : fiches qui n'ont pas pu être générées : plus listées (évite des liens vers des pages 404)
    for t in E.values():
        tk = t["ticker"]
        if seo.slug(tk) in pris:   # une fiche complète existe déjà sous ce nom : jamais d'écrasement
            continue
        groupe = par_pays.get(suffixe(tk), [])
        i = groupe.index(t)
        voisins = [groupe[(i + d) % len(groupe)] for d in (1, 2, 3, 4, 5, -1) if len(groupe) > 6]
        try:
            chemin, page = _page_fr(seo, base, t, csp, voisins, date, _rangs(t, groupe))
            with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                f.write(page)
            # version 125 : plus dans le plan du site (noindex) ; version 178 : pas de version anglaise pour les 2 050 nouvelles
            # (taille du site : GitHub Pages limite à 1 Go)
            if tk not in NOUV:
                chemin, page = _page_en(seo, anglais, base, t, csp, voisins)
                with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                    f.write(page)
        except Exception as ex:
            rates.add(tk)
            print(f"Fiche simple {tk} non générée : {ex}")
    if rates:
        for k in list(par_pays):
            par_pays[k] = [t for t in par_pays[k] if t["ticker"] not in rates]
            if not par_pays[k]:
                del par_pays[k]
        E = {k: v for k, v in E.items() if v["ticker"] not in rates}
    # Index : toutes les actions, par pays
    e = seo._e
    ordre = sorted(par_pays, key=lambda s: -len(par_pays[s]))
    corps = _index(seo, E, par_pays, ordre, True, NOUV)
    corps_en = _index(seo, E, par_pays, ordre, False, NOUV)
    alt = {"fr": "toutes-les-actions.html", "en": "en/all-stocks.html", "x-default": "toutes-les-actions.html"}
    with open(os.path.join(dossier, "toutes-les-actions.html"), "w", encoding="utf-8") as f:
        f.write(seo._page(base, f"Toutes les actions du monde : cours et analyse | {seo.NOM}",
                          f"{len(E)} actions parmi les plus connues (États-Unis, Europe, Japon, Chine, Inde…) : cours, graphique, tendance et agitation, mis à jour chaque jour.",
                          "toutes-les-actions.html", corps, csp=csp, alternates=alt))
    with open(os.path.join(dossier, "en", "all-stocks.html"), "w", encoding="utf-8") as f:
        f.write(anglais._page(base, f"All stocks: prices and analysis | {seo.NOM}",
                              f"{len(E)} of the best-known stocks worldwide: price, chart, trend and volatility, updated daily.",
                              "en/all-stocks.html", corps_en, csp, alt))
    urls += [("toutes-les-actions.html", "daily", "0.7")]
    # Version 112 : les cours compacts de chaque fiche simple, pour l'analyse approfondie (chargés seulement à la demande)
    os.makedirs(os.path.join(dossier, "donnees-e"), exist_ok=True)
    for t in E.values():
        lg = t.get("long")
        if not lg or seo.slug(t["ticker"]) in pris:
            continue
        ia = t.get("ia") or {}
        try:
            with open(os.path.join(dossier, "donnees-e", seo.slug(t["ticker"]) + ".json"), "w", encoding="utf-8") as f:
                json.dump({**lg, "nom": t["nom"], "dev": _devise(t), "sec": t.get("secteur") or "",
                           "ia": {"p": ia.get("p"), "c": ia.get("c")} if ia.get("p") is not None else None},
                          f, ensure_ascii=False, separators=(",", ":"))
        except Exception as ex:
            print(f"Cours compacts {t['ticker']} non écrits : {ex}")
    # Recherche : la liste légère, chargée seulement quand on tape dans la barre de recherche
    with open(os.path.join(dossier, "recherche-etendue.json"), "w", encoding="utf-8") as f:
        json.dump([[t["nom"], t["ticker"], seo.slug(t["ticker"]), pays(t["ticker"]),
                    (1 if t["ia"]["p"] >= .5 else -1) if (t.get("ia") or {}).get("p") is not None else 0,
                    (t.get("ia") or {}).get("c", "")] for t in sorted(E.values(), key=lambda t: t["nom"].lower())],
                  f, ensure_ascii=False, separators=(",", ":"))
    return urls


def nombre() -> int:
    """Nombre de fiches simples réellement disponibles (lu dans le cache, sans rien télécharger)."""
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return len(json.load(f))
    except Exception:
        return 0


# ----------------------------------------------------------------------------
# Version 67.5 : l'avis de l'IA du site pour chaque fiche simple (calculé une fois par jour)
# ----------------------------------------------------------------------------
REFERENCE = {"us": "SPY", "eu": "^STOXX50E", "monde": "VEU"}
EU_SUF = ("DE", "PA", "AS", "MC", "MI", "SW", "L", "ST", "BR", "HE", "CO", "OL", "VI", "LS", "IR")


def _marche(tk):
    sx = suffixe(tk)
    return "us" if not sx else "eu" if sx in EU_SUF else "monde"


def _ligne(t, brut, bench, ctx):
    """Indicateurs du dernier jour d'une fiche simple (fonction de haut niveau : calcul en parallèle)."""
    try:
        return _ligne_calc(t, brut, bench, ctx)
    except Exception:
        return None


def _ligne_calc(t, brut, bench, ctx):
    from . import indicators, model
    d = indicators.calculer(brut.astype("float64"), bench, ctx)
    cols = [c for c in model.FEATURES if c in d.columns]
    ligne = d[cols].iloc[[-1]].copy()
    n = d[["vol_20j"]].iloc[-260:].copy()
    model.ajouter_normale(n)
    ligne["vol_normale"] = float(n["vol_normale"].iloc[-1])
    ligne["vol_normale_60"] = float(n["vol_normale_60"].iloc[-1])
    ligne["ticker"] = t
    return ligne


def predire(bruts_site: dict, marge: float = 0.02, modele: dict | None = None) -> dict:
    """Ajoute à chaque fiche simple l'avis de l'IA du site (proba de hausse à un mois, agitation prévue).
    Une fois par jour : le résultat est gardé dans .cache_etendu/avis_ia.json pour les mises à jour horaires."""
    global _MODELE
    _MODELE = dict(modele or {})
    _MODELE.setdefault("avis_net", {"marge": marge})
    E = charger()
    if not E:
        return {}
    jour = datetime.now().strftime("%Y-%m-%d")
    preds = None
    if not data.DEMO:
        try:
            with open(FICHIER_PRED, encoding="utf-8") as f:
                c = json.load(f)
            if c.get("jour") == jour:
                preds = c.get("avis") or {}
        except Exception:
            preds = None
    if preds is None:
        global _OHLC
        if not _OHLC:
            try:
                import pickle
                with open(FICHIER_OHLC, "rb") as f:
                    _OHLC = pickle.load(f)
            except Exception:
                _OHLC = {}
        ctx = {k: v for k, v in (bruts_site.get("__macro__") or {}).items() if k != "fng"}
        travaux = [(t, df, bruts_site.get(REFERENCE[_marche(t)]), ctx) for t, df in _OHLC.items() if t in E]
        lignes = []
        n = min(4, os.cpu_count() or 1)
        try:
            if n > 1 and os.environ.get("RADAR_PARALLELE", "1") != "0":
                from concurrent.futures import ProcessPoolExecutor
                with ProcessPoolExecutor(n) as ex:
                    for r in ex.map(_ligne, *zip(*travaux), chunksize=16):
                        if r is not None:
                            lignes.append(r)
            else:
                raise RuntimeError
        except Exception:
            lignes = []
            for tr in travaux:
                r = _ligne(*tr)
                if r is not None:
                    lignes.append(r)
        from . import model
        brut = model.predire_autres(lignes) if lignes else {}
        preds = {}
        for t, r in brut.items():
            p = r["proba"]
            preds[t] = {"p": round(p, 4), "c": "moyenne" if abs(p - .5) >= marge else "faible"}
            if r.get("vol"):
                preds[t]["v"] = round(r["vol"], 4)
        if preds and not data.DEMO:
            try:
                os.makedirs(DOSSIER, exist_ok=True)
                with open(FICHIER_PRED, "w", encoding="utf-8") as f:
                    json.dump({"jour": jour, "avis": preds}, f, separators=(",", ":"))
            except Exception:
                pass
    for t, r in preds.items():
        if t in E:
            E[t]["ia"] = r
    return preds
