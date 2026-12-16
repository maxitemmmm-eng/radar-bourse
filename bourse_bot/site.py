"""Génère le site « Radar Bourse » : une page autonome (site/index.html) avec toutes les données."""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from importlib import resources

import numpy as np
import pandas as pd

from . import backtest, config, fondamentaux, seo
from .indicators import NOMS_CHANDELIERS
from .scoring import propre

# version 163 : SPY et QQQ sont des ETF (≈ 1/10e et 1/40e de l'indice) : leur prix n'est pas celui de l'indice, d'où « (ETF) »
INDICES = [("^FCHI", "CAC 40"), ("^STOXX50E", "Euro Stoxx 50"), ("SPY", "S&P 500 (ETF)"), ("QQQ", "Nasdaq 100 (ETF)"), ("BTC-USD", "Bitcoin")]
JOURS_GRAPHIQUE = 400   # ~1 an et demi de bougies dans chaque graphique
Z_80 = 1.2816           # fourchette « 8 chances sur 10 » (quantiles 10 % et 90 %)

# Politique de sécurité du contenu : la page ne peut charger que ce dont elle a besoin
CSP = ("default-src 'self'; "
       "script-src 'self' 'unsafe-inline'; "
       "style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; "
       "img-src 'self' data: https://saascity.io https://affiliate.ledger.com; "   # v150 badge SaaSCity · v157 bannière Ledger
       "connect-src 'self' https://api.binance.com wss://stream.binance.com:9443 wss://ws.finnhub.io https://min-api.cryptocompare.com; "
       "object-src 'none'; base-uri 'none'; form-action 'none'")


def _arrondi(v):
    if v is None or not np.isfinite(v):
        return None
    return float(f"{v:.6g}")


def _serie(d: pd.DataFrame, jours: int = JOURS_GRAPHIQUE) -> dict:
    d = d.iloc[-jours:]
    return {"t": [f"{x:%Y-%m-%d}" for x in d.index],
            **{k: [_arrondi(v) for v in d[col]] for k, col in
               (("o", "Open"), ("h", "High"), ("l", "Low"), ("c", "Close"), ("v", "Volume"),
                ("sma50", "sma50"), ("sma200", "sma200"), ("bbh", "bb_haut"), ("bbb", "bb_bas"),
                ("rsi", "rsi"))}}


def _trajectoire(prix, q, k, horizon):
    """Prix bas / central / haut après k séances, à partir des scénarios de l'IA à l'horizon."""
    b, m, h = q
    f = k / horizon
    centre = m * f
    return (prix * np.exp(centre - (m - b) * np.sqrt(f)), prix * np.exp(centre),
            prix * np.exp(centre + (h - m) * np.sqrt(f)))


def _cone(a, d: pd.DataFrame, rendement: float, horizon: int) -> dict | None:
    """Fourchette de prix pour les prochaines séances. Priorité aux scénarios appris par l'IA
    (quantiles corrigés pour tenir 8 fois sur 10) ; sinon, estimation par la volatilité."""
    crypto = a.ticker.endswith("-USD")
    dates = pd.date_range(d.index[-1], periods=horizon + 1, freq="D" if crypto else "B")
    if len(a.quantiles) == 3:
        pts = [_trajectoire(a.prix, a.quantiles, k, horizon) for k in range(horizon + 1)]
        a.fourchette = (float(pts[-1][0]), float(pts[-1][2]))
        return {"t": [f"{x:%Y-%m-%d}" for x in dates], "source": "ia",
                "bas": [_arrondi(p[0]) for p in pts], "mediane": [_arrondi(p[1]) for p in pts],
                "haut": [_arrondi(p[2]) for p in pts]}
    return _cone_volatilite(a, d, rendement, horizon)


def _previsions(a, horizon: int) -> dict | None:
    """Estimations à 1 semaine, 2 semaines et 1 mois (pour l'espace simulation).
    Actions : 5, 10 et 20 séances. Cryptos (cotées 7 j/7) : 7, 14 et 30 jours."""
    if len(a.quantiles) != 3:
        return None
    pas = (7, 14, 30) if a.ticker.endswith("-USD") else (5, 10, horizon)
    out = {}
    for nom, k in zip(("1s", "2s", "1m"), pas):
        b, m, h = _trajectoire(a.prix, a.quantiles, k, horizon)
        out[nom] = {"bas": _arrondi(b), "centre": _arrondi(m), "haut": _arrondi(h)}
        if len(a.extremes) == 2:   # scénarios extrêmes (1 chance sur 20 de chaque côté), mode risque
            eb, _, eh = _trajectoire(a.prix, (a.extremes[0], a.quantiles[1], a.extremes[1]), k, horizon)
            out[nom]["ext_bas"], out[nom]["ext_haut"] = _arrondi(eb), _arrondi(eh)
    return out


def _cone_volatilite(a, d: pd.DataFrame, rendement: float, horizon: int) -> dict | None:
    """Prévision : trajectoire médiane (rendement historique observé pour cette probabilité)
    entourée d'une fourchette à 80 % tirée de la volatilité réelle du titre."""
    vol_an = a.perf.get("volatilité annuelle")
    if vol_an is None or not np.isfinite(vol_an) or not np.isfinite(rendement):
        return None
    crypto = a.ticker.endswith("-USD")
    vol_j = vol_an / np.sqrt(365 if crypto else 252)
    dates = pd.date_range(d.index[-1], periods=horizon + 1, freq="D" if crypto else "B")
    k = np.arange(horizon + 1)
    mediane = a.prix * (1 + rendement) ** (k / horizon)
    ecart = np.exp(Z_80 * vol_j * np.sqrt(k))
    a.fourchette = (float(mediane[-1] / ecart[-1]), float(mediane[-1] * ecart[-1]))
    return {"t": [f"{x:%Y-%m-%d}" for x in dates],
            "mediane": [_arrondi(v) for v in mediane],
            "haut": [_arrondi(v) for v in mediane * ecart],
            "bas": [_arrondi(v) for v in mediane / ecart]}


def _niveaux(d: pd.DataFrame) -> dict:
    x = d.iloc[-1]
    return {"support": _arrondi(d["Low"].iloc[-20:].min()),        # plus bas des 20 dernières séances
            "resistance": _arrondi(d["Close"].iloc[-252:].max()),  # plus haut sur un an
            "sma50": _arrondi(x["sma50"]), "sma200": _arrondi(x["sma200"]),
            "rsi": _arrondi(x["rsi"]), "adx": _arrondi(x["adx"])}


_CACHE_BT: dict | None = None
_FICHIER_BT = os.path.join(".cache_modeles", "backtests.json")


def _backtest(ticker: str, d: pd.DataFrame) -> dict | None:
    """Version 67 : le backtest de chaque titre (3 ans de stratégie rejouée) n'est recalculé qu'une fois par jour de
    cotation ; les mises à jour horaires du même jour réutilisent le résultat (gain : ~15 s par mise à jour)."""
    global _CACHE_BT
    if _CACHE_BT is None:
        try:
            with open(_FICHIER_BT, encoding="utf-8") as f:
                _CACHE_BT = json.load(f)
        except Exception:
            _CACHE_BT = {}
    try:
        jour = pd.Timestamp(d.index[-1]).strftime("%Y-%m-%d")
    except Exception:
        jour = None
    c = _CACHE_BT.get(ticker)
    if jour and isinstance(c, dict) and c.get("jour") == jour and c.get("n") == len(d):
        return c.get("r")
    r = _backtest_calcul(ticker, d)
    if jour:
        _CACHE_BT[ticker] = {"jour": jour, "n": len(d), "r": r}
    return r


def _sauver_cache_bt():
    if _CACHE_BT:
        try:
            os.makedirs(os.path.dirname(_FICHIER_BT), exist_ok=True)
            with open(_FICHIER_BT, "w", encoding="utf-8") as f:
                json.dump(_CACHE_BT, f, separators=(",", ":"), default=lambda v: None)
        except Exception:
            pass


def _backtest_calcul(ticker: str, d: pd.DataFrame) -> dict | None:
    jours_an = 365 if ticker.endswith("-USD") else 252
    dispo = len(d.dropna(subset=["sma200"])) / jours_an
    if dispo < 1:
        return None
    annees = min(3, int(dispo))
    try:
        r = backtest.lancer(ticker, d, 1000, annees)
    except Exception:
        return None
    return {"annees": annees, "bot": r.stats_strategie["rendement total"],
            "garder": r.stats_buy_hold["rendement total"],
            "trades": r.stats_strategie["nombre de trades"],
            "drawdown_bot": r.stats_strategie["pire baisse (drawdown)"]}


def _dernier_entrainement():
    """Dernier entraînement approfondi lancé sur le PC (entrainement_ia.py), pour l'afficher sur le site."""
    try:
        from .model import _lire_fichier_modele
        liste = [e for e in ((_lire_fichier_modele() or {}).get("entrainements") or []) if not e.get("demo")]
        if not liste:
            return None
        e = liste[-1]
        out = {k: e.get(k) for k in ("date", "mode", "nb_titres", "nb_lignes", "retenu", "en_place", "change_methode",
                                     "raison", "series_economiques", "examen_donnees", "precision", "ic_precision", "connaissances")}
        # l'examen des crises n'est fait qu'en mode Normal ou Expert : on garde le plus récent disponible
        avec = [x for x in liste if x.get("crises")]
        if avec:
            out["crises"] = avec[-1]["crises"]
            out["crises_date"] = avec[-1].get("date")
        return out
    except Exception:
        return None


def construire(analyses, donnees, evaluation, suivi, indices_bruts, demo=False, actus_marche=None,
               qualite=None) -> dict:
    horizon = config.HORIZON_PREDICTION
    titres = []
    for a in sorted(analyses, key=lambda a: a.score, reverse=True):
        d = donnees[a.ticker]
        if evaluation is not None and a.proba_hausse == a.proba_hausse:
            a.rendement_attendu = evaluation.rendement_attendu(a.proba_hausse)
        rend = a.rendement_attendu if a.rendement_attendu == a.rendement_attendu else 0.0
        if len(a.quantiles) == 3:   # rendement central appris par l'IA
            a.rendement_attendu = float(np.expm1(a.quantiles[1]))
            rend = a.rendement_attendu
        item = a.to_dict()
        item["cone"] = _cone(a, d, rend, horizon)
        item["previsions"] = _previsions(a, horizon)
        item["fourchette"] = list(a.fourchette)
        item["serie"] = _serie(d)
        item["niveaux"] = _niveaux(d)
        fig = d["chandelier"].iloc[-30:]   # seulement les figures récentes, pour garder un graphique lisible
        item["chandeliers"] = [{"t": f"{dt:%Y-%m-%d}", "code": c, "nom": NOMS_CHANDELIERS[c][0],
                                "sens": NOMS_CHANDELIERS[c][1]}
                               for dt, c in fig.items() if c and c != "doji" and c in NOMS_CHANDELIERS]
        item["backtest"] = _backtest(a.ticker, d)
        item["prev_close"] = float(d["Close"].iloc[-2]) if len(d) > 1 else None
        q = (qualite or {}).get("details", {}).get(a.ticker)
        item["qualite_ok"] = True if q is None else q["ok"]
        item["spark"] = [float(f"{v:.4g}") for v in d["Close"].iloc[-63:] if np.isfinite(v)]
        # rendements quotidiens réels (3 dernières années) pour le simulateur Monte-Carlo du site
        lr = np.log(d["Close"]).diff().dropna().iloc[-750:]
        item["rendements"] = [round(float(v), 5) for v in lr if np.isfinite(v)]
        item["jours_an"] = 365 if a.ticker.endswith("-USD") else 252
        try:   # version 94 : saisonnalité (rendement de chaque mois, 10 ans au plus)
            from . import visuels_pro
            item["saison"] = visuels_pro.saison(d["Close"])
        except Exception:
            item["saison"] = None
        x = d.iloc[-1]
        item["au_dessus_200"] = bool(x["Close"] > x["sma200"]) if x["sma200"] == x["sma200"] else None
        item["indice_nom"] = config.NOM_BENCHMARK.get(a.indice_ref, a.indice_ref)
        # quelques chiffres d'entreprise gardés dans la page légère (filtre de recherche) ; le détail reste dans la fiche
        fv = ((a.fondamentaux or {}).get("valeurs") or {}) if getattr(a, "fondamentaux", None) else {}
        item["div"] = _arrondi(fv.get("dividendYield")) if fv.get("dividendYield") is not None else None
        item["per"] = _arrondi(fv.get("trailingPE")) if fv.get("trailingPE") is not None else None
        # version 60 : capitalisation (en milliards) pour dimensionner les cases de la carte du marché
        item["capi"] = round(float(fv["marketCap"]) / 1e9, 1) if isinstance(fv.get("marketCap"), (int, float)) and fv["marketCap"] > 0 else None
        item["secteur"] = (a.fondamentaux or {}).get("secteur") or None if getattr(a, "fondamentaux", None) else None
        item["perf_an"] = _arrondi(float(d["Close"].iloc[-1] / d["Close"].iloc[-min(len(d), 253)] - 1)) if len(d) > 200 else None
        titres.append(item)

    # version 88 : Prediction Engine 2.0 — trois horizons, hausse / stable / baisse, détecteur de situations risquées
    try:
        from . import moteur2
        par_marche_vol = {}
        for item in titres:
            v = (item.get("perf") or {}).get("volatilité annuelle")
            if v is not None:
                par_marche_vol.setdefault(item.get("marche"), []).append(v)
        for item in titres:
            d = donnees.get(item["ticker"])
            if d is None:
                continue
            crypto = item.get("marche") == "crypto" or item["ticker"].endswith("-USD")
            item["horizons"] = moteur2.horizons(d["Close"], item, crypto)
            v, autres = (item.get("perf") or {}).get("volatilité annuelle"), par_marche_vol.get(item.get("marche"), [])
            rang = (sum(x <= v for x in autres) / len(autres)) if (v is not None and len(autres) >= 10) else None
            item["situation"] = moteur2.situation(item, d, rang)
    except Exception as e:
        print(f"Prediction Engine 2.0 indisponible cette fois : {e}")

    # version 83 : les prévisions passées de l'IA sur chaque titre (fourchette annoncée et prix réel un mois après),
    # posées sur le graphique de l'appli et comptées dans le tableau « fiabilité vérifiée »
    passes_tous = {"n": 0, "k": 0, "sens_n": 0, "sens_k": 0}
    try:
        from . import graphique_pro
        for item in titres:
            ps = graphique_pro.passes(item, horizon)[-24:]
            if not ps:
                continue
            dates = (item.get("serie") or {}).get("t") or []
            item["passes_ia"] = [{"d0": p["d0"], "d1": dates[p["i1"]], "bas": _arrondi(p["bas"]), "haut": _arrondi(p["haut"]),
                                  "pf": _arrondi(p["pf"]), "dans": p["dans"], "juste": p["juste"]} for p in ps]
            for p in graphique_pro.passes(item, horizon):
                passes_tous["n"] += 1
                passes_tous["k"] += p["dans"]
                if p["juste"] is not None:
                    passes_tous["sens_n"] += 1
                    passes_tous["sens_k"] += bool(p["juste"])
    except Exception:
        pass

    indices = []
    for t, nom in INDICES:
        d = indices_bruts.get(t)
        if d is None or len(d) < 2:
            continue
        c = d["Close"]
        indices.append({"ticker": t, "nom": nom, "prix": float(c.iloc[-1]),
                        "var_jour": float(c.iloc[-1] / c.iloc[-2] - 1),
                        "devise": "€" if t in ("^FCHI", "^STOXX50E") else "$",
                        "prev_close": float(c.iloc[-2]),
                        "spark": [_arrondi(v) for v in c.iloc[-60:]]})

    # Contexte économique : dernière valeur et évolution sur un mois
    contexte = []
    infos = {"vix": ("Peur des marchés (VIX)", "pts", "Sous 15 : marché calme. Au-dessus de 30 : forte nervosité."),
             "taux": ("Taux à 10 ans américain", "%", "Des taux qui montent pèsent souvent sur les actions de croissance."),
             "dollar": ("Dollar (indice DXY)", "pts", "Un dollar fort pèse souvent sur les cryptos et les matières premières."),
             "or": ("Or (once)", "$", "Valeur refuge : il monte souvent quand les investisseurs ont peur."),
             "fng": ("Sentiment crypto (Fear & Greed)", "/100", "0 = peur extrême, 100 = avidité extrême.")}
    for cle, serie in (indices_bruts.get("__macro__") or {}).items():
        serie = serie.dropna()
        if cle not in infos or len(serie) < 25:
            continue
        nom, unite, aide = infos[cle]
        v, avant = float(serie.iloc[-1]), float(serie.iloc[-22])
        contexte.append({"cle": cle, "nom": nom, "valeur": v, "unite": unite, "aide": aide,
                         "variation": (v - avant) if cle in ("taux", "fng") else (v / avant - 1),
                         "variation_type": "points" if cle in ("taux", "fng") else "pct",
                         "spark": [_arrondi(x) for x in serie.iloc[-60:]]})

    # Taux de change pour le portefeuille virtuel (les cours en $ sont convertis en €)
    usd_eur = 0.92
    fx = indices_bruts.get("EURUSD=X")
    if fx is not None and len(fx) and not demo:
        dernier = float(fx["Close"].iloc[-1])
        if 0.5 < dernier < 2:
            usd_eur = 1 / dernier

    date_max = max(a.date_cours for a in analyses)
    if not demo:
        _sauver_cache_bt()
    suivi = dict(suivi or {})
    resultats = suivi.pop("toutes", [])
    return propre({
        "genere_le": datetime.now().isoformat(timespec="seconds"),
        "date_donnees": date_max, "demo": demo, "horizon": horizon, "passes_tous": passes_tous,
        "detecteur": __import__("bourse_bot.moteur2", fromlist=["x"]).DETECTEUR,
        "modele": None if evaluation is None else evaluation.to_dict(),
        "suivi": suivi, "indices": indices, "titres": titres,
        "live": {"finnhub": config.FINNHUB_CLE},
        "actus_marche": actus_marche or [],
        "legal": {"editeur": config.EDITEUR, "contact": config.CONTACT, "conflits": config.CONFLITS},
        "contexte": contexte,
        "usd_eur": usd_eur,
        "stats": bool(config.GOATCOUNTER) and not demo,
        "qualite": None if not qualite else {
            "resume": qualite["resume"],
            "a_verifier": [{"ticker": t, "problemes": v["problemes"]} for t, v in qualite["details"].items() if not v["ok"]],
            "demo": demo},
        "sante": _sante(analyses, qualite, demo),
        "telegram": config.TELEGRAM_CHAINE.lstrip("@") if config.TELEGRAM_CHAINE else "",
        "fondamentaux_libelles": fondamentaux.libelles(),
        "resultats": resultats,   # liste complète des prédictions vérifiées (page « résultats » seulement)
        "elargissement_resultats": fondamentaux.ELARGISSEMENT_RESULTATS,
        "entrainement": _dernier_entrainement(),
    })


def _sante(analyses, qualite, demo) -> dict:
    """Version 49 : état de santé des données, affiché aux visiteurs si quelque chose ne va pas."""
    from . import data
    tks = [a.ticker for a in analyses if a.marche != "tendances"]
    sources = data.SOURCES_UTILISEES
    anciens = [t for t in tks if sources.get(t) == "ancien cache"]
    a_verifier = [t for t, v in ((qualite or {}).get("details") or {}).items() if not v.get("ok") and t in set(tks)]
    return {"total": len(tks), "anciens": len(anciens), "a_verifier": len(a_verifier),
            "exemples": (anciens + a_verifier)[:6], "demo": bool(demo)}


def _json_sur(payload: dict) -> str:
    """JSON insérable sans risque dans une balise <script>."""
    s = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return (s.replace("</", "<\\/").replace("<!--", "<\\!--")
             .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _alleger(x):
    """Version 82 : nombres raccourcis dans les données de l'accueil (0.015132736321391116 → 0.015133).
    5 chiffres significatifs pour les petits nombres (taux, rendements), 7 pour les prix : invisible à l'écran,
    mais la page d'accueil devient nettement plus légère et plus rapide à lire sur téléphone."""
    if isinstance(x, float):
        if x != x or x in (float("inf"), float("-inf")) or x == 0:
            return x
        return float(f"{x:.5g}") if abs(x) < 100 else float(f"{x:.7g}")
    if isinstance(x, dict):
        return {k: _alleger(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_alleger(v) for v in x]
    return x


ABSENT = "\u0001"


def _schema(valeurs: list):
    """Forme commune d'une colonne : 0 si ce ne sont pas des objets, sinon {"k": clés, "s": formes des sous-colonnes}."""
    objets = [v for v in valeurs if v is not None and not (isinstance(v, str) and v == ABSENT)]
    if not objets or not all(isinstance(v, dict) for v in objets):
        return 0
    cles, vus = [], set()
    for v in objets:
        for k in v:
            if k not in vus:
                vus.add(k)
                cles.append(k)
    return {"k": cles, "s": [_schema([v[k] for v in objets if k in v]) for k in cles]}


def _coder(v, forme):
    if not forme or not isinstance(v, dict):
        return v
    r = [_coder(v[k], s) if k in v else ABSENT for k, s in zip(forme["k"], forme["s"])]
    while r and isinstance(r[-1], str) and r[-1] == ABSENT:
        r.pop()
    return r


def _colonnes(payload: dict) -> dict:
    """Version 140 : la liste des titres écrite en colonnes ({"sch": forme, "rows": [[...], ...]}) : les noms des
    ~80 champs (et des sous-champs : prévisions, risque, performances…) ne sont plus répétés pour chacun des ~470
    titres. Un champ absent vaut ABSENT (jamais une vraie valeur) et la page refait exactement les mêmes objets
    au chargement (site_template.html, juste après DATA)."""
    T = payload.get("titres") if isinstance(payload, dict) else None
    if not isinstance(T, list) or len(T) < 2 or not all(isinstance(t, dict) for t in T):
        return payload
    forme = _schema(T)
    return {**payload, "titres": {"sch": forme, "rows": [_coder(t, forme) for t in T]}}


def _json_rapide(payload: dict) -> str:
    """Version 69 : les données de l'accueil passées par JSON.parse('…') au lieu d'un gros objet JavaScript.
    Le navigateur lit du JSON bien plus vite que du code (téléphones lents : l'accueil se fige moins au chargement).
    Aucun « < » ne reste dans la page (échappé en \\u003c), donc rien ne peut fermer la balise <script>."""
    s = json.dumps(_colonnes(_alleger(payload)), ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    lit = json.dumps(s, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return f"JSON.parse({lit})"


CHAMPS_DETAIL = ("serie", "rendements", "cone", "chandeliers", "backtest", "niveaux", "actus",
                 "fondamentaux", "raisons_pour", "raisons_contre", "raisons_ia", "passes_ia", "experts", "horizons", "saison")
TOUJOURS_COMPLETS = {"^FCHI"}
SUIVI_INUTILE_APPLI = ("toutes",)
SUIVI_DETAIL_INUTILE_APPLI = ("historique_par_titre", "fourchette_par_titre")
# version 82 : champs calculés pour les pages fixes et l'historique, jamais lus par l'appli : retirés de la page d'accueil
INUTILES_APPLI = ("quantiles", "extremes", "fiabilite_modele", "proba_brute", "proba_ia1", "proba_ia2")  # premier graphique de l'accueil : affiché tout de suite (les autres sont chargés au clic)


def _decouper(payload: dict, dossier: str) -> dict:
    """Sort les données lourdes de chaque titre dans donnees/<titre>.json (chargées à l'ouverture
    de la fiche). La page d'accueil devient plusieurs fois plus légère."""
    os.makedirs(os.path.join(dossier, "donnees"), exist_ok=True)
    leger = dict(payload)
    leger["titres"] = []
    # version 140 : listes complètes du suivi servies aux pages fixes (historique, fiches), jamais lues par l'appli
    if isinstance(leger.get("suivi"), dict):
        sv = {k: v for k, v in leger["suivi"].items() if k not in SUIVI_INUTILE_APPLI}
        if isinstance(sv.get("detail"), dict):
            sv["detail"] = {k: v for k, v in sv["detail"].items() if k not in SUIVI_DETAIL_INUTILE_APPLI}
        leger["suivi"] = sv
    for t in payload["titres"]:
        nom = f"donnees/{seo.slug(t['ticker'])}.json"
        if t["ticker"] in TOUJOURS_COMPLETS:
            # version 103 : le fichier détail existe aussi pour eux (le simulateur de stop-loss le lit)
            with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
                json.dump({k: t.get(k) for k in CHAMPS_DETAIL}, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            leger["titres"].append(t)
            continue
        with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
            json.dump({**{k: t.get(k) for k in CHAMPS_DETAIL}, "alertes": t.get("alertes") or []}, f,
                      ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        court = {k: v for k, v in t.items() if k not in CHAMPS_DETAIL and k not in INUTILES_APPLI}
        # version 140 : la liste n'affiche que la 1re alerte ; toutes les autres arrivent avec la fiche
        if isinstance(court.get("alertes"), list):
            court["alertes"] = court["alertes"][:1]
        sp = court.get("spark")
        if isinstance(sp, list) and len(sp) > 42:   # version 82 : 40 points suffisent pour une mini-courbe de quelques pixels
            pas = len(sp) / 40
            court["spark"] = [sp[int(i * pas)] for i in range(40)] + [sp[-1]]
        court["detail"] = nom
        # version 95 : page d'accueil plus légère : chiffres arrondis à ce qui s'affiche (4 ou 5 chiffres significatifs)
        def _arr(v, n):
            if isinstance(v, float) and v == v and v not in (float("inf"), float("-inf")):
                return float(f"{v:.{n}g}")
            if isinstance(v, dict):
                return {k: _arr(x, n) for k, x in v.items()}
            if isinstance(v, list):
                return [_arr(x, n) for x in v]
            return v
        for cle, n in (("perf", 4), ("risque_prevu", 4), ("previsions", 6), ("horizons", 5), ("experts", 3)):
            if cle in court:
                court[cle] = _arr(court[cle], n)
        leger["titres"].append(court)
    return leger


_FICHIER_CODE = re.compile(r"^app-[0-9a-f]{10}\.(?:js|css)$")   # essais locaux de la version 140, plus utilisés


def _nettoyer_code(dossier: str) -> None:
    try:
        for nom in os.listdir(dossier):
            if _FICHIER_CODE.match(nom):
                os.remove(os.path.join(dossier, nom))
    except OSError:
        pass


def _ecrire_fichier_code(dossier: str, nom: str, contenu: str) -> str:
    """Nom fixe + ?v=<empreinte> : le fichier existe toujours (même pour une page gardée quelques minutes en cache
    par le navigateur ou GitHub Pages), et le navigateur reprend la bonne version dès qu'elle change."""
    import hashlib
    from . import mini   # version 143 : fichiers minifiés
    if not nom.endswith("-donnees.js"):   # les données sont déjà compactes (JSON sans espaces)
        contenu = mini.css(contenu) if nom.endswith(".css") else mini.js(contenu) if nom.endswith(".js") else contenu
    with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
        f.write(contenu)
    return f"{nom}?v={hashlib.sha256(contenu.encode('utf-8')).hexdigest()[:10]}"


def _sortir_code(page: str, dossier: str, base: str) -> str:
    """Version 140 : Bing signalait « Html size is too long » sur l'accueil (1,8 Mo). Les données du jour,
    le code de l'appli (≈ 350 Ko) et sa feuille de style (≈ 115 Ko) passent dans trois fichiers à part
    (<base>-donnees.js, <base>.js, <base>.css). Ce sont des scripts classiques, non différés, placés au même
    endroit : ils s'exécutent dans le même ordre qu'avant, et le code et les styles restent en cache d'une heure à l'autre."""
    os.makedirs(dossier, exist_ok=True)
    m = re.search(r"<script>(\s*const DATA = )", page)
    if m:
        debut_code = m.start(1)
        fin_script = page.index("</script>", debut_code)
        code = page[debut_code:fin_script]
        k = len(m.group(1))
        dec = json.JSONDecoder()
        try:
            if code.startswith("JSON.parse(", k):
                _v, fin = dec.raw_decode(code, k + len("JSON.parse("))
                assert code[fin] == ")"
                fin += 1
            elif code.startswith("null", k):
                fin = k + 4
            else:
                _v, fin = dec.raw_decode(code, k)
            assert code[fin] == ";"
            fin += 1
        except (ValueError, AssertionError, IndexError):
            fin = None
        if fin is not None and len(code) - fin > 20000:
            n_donnees = _ecrire_fichier_code(dossier, base + "-donnees.js", code[:fin].strip() + "\n")
            n_code = _ecrire_fichier_code(dossier, base + ".js", code[fin:].lstrip("\n"))
            # version 161 : la bibliothèque de graphiques (160 Ko) bloquait l'affichage depuis le <head> (premier affichage
            # à 2,7 s sur un téléphone moyen) : elle est chargée juste avant le code de l'appli, qui est le seul à s'en servir
            lib_tag = '<script src="lightweight-charts.js"></script>'
            avant = page[:m.start()]
            if avant.count(lib_tag) == 1 and "LightweightCharts" not in re.sub(r"<script\b[^>]*\bsrc=[^>]*>", "", avant):
                avant = avant.replace(lib_tag, "", 1)
            else:
                lib_tag = ""
            page = (avant + lib_tag + (f"\n" if lib_tag else "") + f'<script src="{n_donnees}"></script>\n<script src="{n_code}"></script>'
                    + page[fin_script + len("</script>"):])
    m = max(re.finditer(r"<style>(.*?)</style>", page, re.S), key=lambda x: len(x.group(1)), default=None)
    if m and len(m.group(1)) > 20000:
        nom = _ecrire_fichier_code(dossier, base + ".css", m.group(1).strip("\n") + "\n")
        page = page[:m.start()] + f'<link rel="stylesheet" href="{nom}">' + page[m.end():]
    return page


TITRE_APP_EN = "Radar Bourse: free AI stock and crypto forecasts, checked"
DESCRIPTION_APP_EN = ("Free one-month AI forecasts for __NB_IA__ stocks, ETFs and cryptos: chances of a rise, price ranges, "
                      "volatility, live prices and measured reliability.")


def _ecrire_anglais(gabarit: str, donnees: str, dossier: str, lib: str) -> None:
    """Version 54 : la même appli en anglais (app-en.html). Les données restent celles du site français ;
    seul le texte de l'interface est traduit (dictionnaire traductions_en), le code n'est jamais modifié."""
    from . import traduction_appli, traductions_en
    tete, corps = gabarit.split("<!--__CORPS__-->", 1)
    # version 83 : le Défi du jour (dossier d'analyse) et la barre latérale ne sont écrits qu'en français : masqués dans l'appli anglaise
    corps = corps.replace('<section aria-labelledby="h-defi" id="defi" class="dossier">', '<section aria-labelledby="h-defi" id="defi" class="dossier" hidden>', 1)
    corps = corps.replace("<aside class='p-side'", "<aside class='p-side' hidden style='display:none'", 1)
    base = seo.url_site()
    alternates = None   # l'accueil déclare déjà en/index.html comme version anglaise : pas de liens de langue contradictoires
    debut, fin = tete.index("<!--META-->"), tete.index("<!--/META-->") + len("<!--/META-->")
    jsonld = {"@context": "https://schema.org", "@type": "WebApplication", "name": "Radar Bourse",
              "url": (base + "app-en.html") if base else None, "inLanguage": "en", "applicationCategory": "FinanceApplication",
              "operatingSystem": "Any (web browser)", "isAccessibleForFree": True, "description": DESCRIPTION_APP_EN,
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
    tete = (tete[:debut] + seo.balises_tete(base, TITRE_APP_EN, DESCRIPTION_APP_EN, "app-en.html", jsonld=jsonld,
                                            alternates=alternates, langue="en") + tete[fin:])
    tete = tete.replace("<title>Radar Bourse</title>", f"<title>{TITRE_APP_EN}</title>", 1)
    corps = corps.replace("<!--__FAQ__-->", "", 1).replace(
        "<!--__LIENS_SEO__-->", '<p><a class="lien-site" href="en/index.html">All stocks and cryptos (English pages)</a> · '
        '<a class="lien-site" href="en/guides.html">Beginner guides</a> · <a class="lien-site" href="en/themes.html">Stocks by theme</a> · <a class="lien-site" href="en/verified-calls.html">AI calls checked in public</a> · <a class="lien-site" href="index.html" hreflang="fr" lang="fr">Version française</a></p>', 1)
    securite = (f'<meta http-equiv="Content-Security-Policy" content="{seo.csp_avec_stats(CSP)}">\n'
                '<meta name="referrer" content="strict-origin-when-cross-origin">\n' + seo.script_stats() + "\n")
    html = ("<!doctype html>\n<html lang=\"en\" data-theme=\"dark\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<script>try{var t=localStorage.getItem(\"radar-theme\");if(t)document.documentElement.dataset.theme=t}catch(e){}</script>\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            + securite + tete.replace("<!--__LIB__-->", lib) + "\n</head>\n<body class=\"partie-pronos\">\n" + corps + "\n</body>\n</html>\n")
    html = traduction_appli.traduire_page(html, traductions_en.EN)
    for _fr, _en in (("avis-surs-verifies.html", "en/verified-calls.html"), ('"themes.html"', '"en/themes.html"'), ('"credits.html"', '"en/credits.html"'), ('"toutes-les-actions.html"', '"en/all-stocks.html"'), ('"prediction-crypto.html"', '"en/crypto-prediction.html"'), ('"prediction-bourse.html"', '"en/stock-market-prediction.html"')):
        html = html.replace(_fr, _en)   # version 65 : les liens de l'appli anglaise vont vers les pages anglaises
    html = html.replace("/*__DATA__*/null", donnees, 1)
    html = html.replace("</body>", traduction_appli.SCRIPT_DONNEES_EN + "\n</body>", 1)
    from . import chiffres
    html = chiffres.appliquer(html, "en")
    html = _sortir_code(html, dossier, "app-en")   # version 140
    with open(os.path.join(dossier, "app-en.html"), "w", encoding="utf-8") as f:
        f.write(html)


def ecrire(payload: dict, dossier: str = config.DOSSIER_SITE, pour_artifact: bool = False) -> str:
    # version 62 : le défi 5 jours de l'IA (avance seulement lors du calcul du soir, ou sur le PC)
    try:
        from . import defi
        avance = os.environ.get("RADAR_SELECTION") == "1" or os.environ.get("GITHUB_ACTIONS") != "true"
        payload = {**payload, "defi_5j": defi.mettre_a_jour(payload, ecrire=avance and not pour_artifact)}
    except Exception as e:
        print(f"Défi 5 jours non mis à jour : {e}")
    if os.environ.get("RADAR_SAUVER_PAYLOAD"):   # version 103 : pour tester une page sans tout recalculer (développement)
        try:
            import pickle
            with open(os.environ["RADAR_SAUVER_PAYLOAD"], "wb") as _f:
                pickle.dump(payload, _f)
        except Exception as e:
            print(f"Payload non sauvé : {e}")
    gabarit = resources.files(__package__).joinpath("site_template.html").read_text(encoding="utf-8")
    from . import chiffres   # version 92 : une seule source de vérité pour tous les chiffres publics
    _c = chiffres.calculer(payload)
    payload = {**payload, "chiffres": {k: v for k, v in _c.items() if k != "sources"}}
    from . import defi_dossier   # version 83 : le Défi du jour, dossier d'analyse sérieux
    from . import transitions, pronos_coque   # version 83 : mini-animations, et la même architecture que l'Académie
    from . import visuels_pro   # version 94 : bulles, jauges, profil, saisonnalité
    from . import visite_guidee   # version 95 : visite guidée pour les nouveaux venus
    import re as _re
    _m = _re.search(r'<svg class="logo".*?</svg>', gabarit, _re.S)
    _logo = _re.sub(r"(id=|url\(#|href=)(['\"]?#?)(rb\w+)", lambda m: m.group(1) + m.group(2) + m.group(3) + "s", _m.group(0)) if _m else ""
    gabarit = gabarit.replace("<!--__SOUTIEN_ACCUEIL__-->", (f'<p class="muted" style="font-size:14px;margin:10px 2px 0">☕ Radar Bourse est gratuit et sans compte. '
                                                              f'Si le site t\u2019aide : <a href="{config.SOUTIEN}" target="_blank" rel="noopener noreferrer">soutenir le projet</a>.</p>') if config.SOUTIEN else "", 1)
    gabarit = gabarit.replace('<button class="theme-btn" id="theme"', __import__("bourse_bot.communaute", fromlist=["x"]).bouton_compte("") + '<button class="theme-btn" id="theme"', 1)   # version 122
    gabarit = gabarit.replace("<!--__SOUTIEN__-->", (f'    <p class="credits-ligne">Projet gratuit et indépendant : <a href="{config.SOUTIEN}" target="_blank" '
                                                      'rel="noopener noreferrer">soutenir le projet</a> (facultatif)</p>') if config.SOUTIEN else "", 1)
    from . import abonnement as _ab
    if not _ab.analyse_ouverte():   # version 107 : pas de lien vers l'analyse approfondie tant que son serveur n'est pas installé
        gabarit = gabarit.replace('<a href="analyse-approfondie.html" class="lien-site"><b>Analyse approfondie à la demande</b></a>', "", 1)
    if not payload.get("demo"):
        # version 103 : le bandeau « données fictives » était caché mais présent dans la page : les robots et les IA
        # (ChatGPT) le lisaient et croyaient que le site en ligne ne marchait pas. Il n'existe plus hors mode démo.
        gabarit = _re.sub(r'<div class="demo gutter" id="demo"[^>]*><div class="wrap">.*?</div></div>\n?', "", gabarit, 1, _re.S)
    gabarit = (gabarit.replace("<!--__DEFI__-->", defi_dossier.HTML, 1).replace("/*__DEFI_CSS__*/", defi_dossier.CSS + transitions.CSS + pronos_coque.CSS + visuels_pro.CSS + visite_guidee.CSS, 1)
               .replace("/*__DEFI_JS__*/", defi_dossier.JS + transitions.CODE + pronos_coque.JS + visuels_pro.JS + visite_guidee.js(), 1)
               .replace('  <section aria-labelledby="h-ctx" class="expert">', visuels_pro.HTML + '  <section aria-labelledby="h-ctx" class="expert">', 1)
               .replace('<header class="top gutter">', pronos_coque.html(_logo) + '<header class="top gutter">', 1))
    # En ligne (robot GitHub), on découpe ; en local (ouverture du fichier sur le PC), tout reste
    # dans la page car les navigateurs bloquent la lecture de fichiers voisins en « file:// ».
    decouper = not pour_artifact and (os.environ.get("GITHUB_ACTIONS") == "true" or os.environ.get("RADAR_DECOUPER") == "1")
    if os.path.isdir(os.path.join(dossier, "donnees")):
        shutil.rmtree(os.path.join(dossier, "donnees"))
    pour_page = {k: v for k, v in payload.items() if k not in ("resultats", "registre")}
    # jeu « Remonte le temps » : fichier à part en ligne (chargé seulement si on joue), intégré sinon
    try:
        with open(os.path.join(config.DOSSIER_HISTORIQUE, "jeu_temps.json"), encoding="utf-8") as f:
            jeu_temps = json.load(f).get("items") or []
    except (OSError, ValueError, AttributeError):
        jeu_temps = []
    if jeu_temps:
        if decouper:
            os.makedirs(dossier, exist_ok=True)
            with open(os.path.join(dossier, "jeu_temps.json"), "w", encoding="utf-8") as f:
                json.dump(jeu_temps, f, ensure_ascii=False, separators=(",", ":"))
            pour_page["jeu_temps"] = "jeu_temps.json"
        else:
            pour_page["jeu_temps"] = jeu_temps[:80]
    donnees = _json_rapide(_decouper(pour_page, dossier) if decouper else pour_page)
    page = gabarit.replace("/*__DATA__*/null", donnees)
    tete, corps = page.split("<!--__CORPS__-->", 1)
    corps = corps.replace("<!--__FAQ__-->", seo.html_faq(), 1)
    if pour_artifact:  # aperçu Claude : bibliothèque depuis un CDN autorisé, pas de CSP propre
        lib = '<script src="https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"></script>'
        html = tete.replace("<!--__LIB__-->", lib) + corps
    else:              # vrai site : tout est servi par le site lui-même
        lib = '<script src="lightweight-charts.js"></script>'
        # balises de référencement complètes à la place des balises minimales de l'aperçu
        debut, fin = tete.index("<!--META-->"), tete.index("<!--/META-->") + len("<!--/META-->")
        tete = (tete[:debut] + seo.balises_tete(seo.url_site(), seo.TITRE_ACCUEIL,
                                                 seo.description_accueil(payload), "", jsonld=seo.jsonld_accueil(),
                                                 alternates=__import__("bourse_bot.langues", fromlist=["x"]).alternates_accueil()) + tete[fin:])
        faq = json.dumps(seo.jsonld_faq(), ensure_ascii=False).replace("</", "<\\/")
        tete = tete.replace("<!--__LIB__-->", f'<script type="application/ld+json">{faq}</script>\n<!--__LIB__-->', 1)
        tete = tete.replace("<title>Radar Bourse</title>",
                            f"<title>{seo.TITRE_ACCUEIL}</title>", 1)
        corps = corps.replace("<!--__LIENS_SEO__-->", seo.liens_accueil(payload), 1)
        securite = (f'<meta http-equiv="Content-Security-Policy" content="{seo.csp_avec_stats(CSP)}">\n'
                    '<meta name="referrer" content="strict-origin-when-cross-origin">\n'
                    '<meta name="radar-sw" content="1">\n'   # le site en ligne peut s'ouvrir hors connexion
                    + seo.script_stats() + "\n")
        # version 61 : thème sombre par défaut (le choix « clair » de chacun reste mémorisé et appliqué avant l'affichage)
        html = ("<!doctype html>\n<html lang=\"fr\" data-theme=\"dark\">\n<head>\n<meta charset=\"utf-8\">\n"
                "<script>try{var t=localStorage.getItem(\"radar-theme\");if(t)document.documentElement.dataset.theme=t}catch(e){}</script>\n"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
                + securite + tete.replace("<!--__LIB__-->", lib) + "\n</head>\n<body class=\"partie-pronos\">\n" + corps
                + __import__("bourse_bot.academie_social", fromlist=["x"]).JS_SERIE   # version 120 : rappel de série (flottant)
                + "\n</body>\n</html>\n")
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, "index.html")
    html = chiffres.appliquer(html, "fr")
    if not pour_artifact:   # version 140 : code et styles de l'appli dans des fichiers à part (mis en cache)
        _nettoyer_code(dossier)
        html = _sortir_code(html, dossier, "app")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(html)
    if not pour_artifact:
        vendeur = resources.files(__package__).joinpath("vendor")
        for nom in ("lightweight-charts.js", "LICENSE-lightweight-charts.txt"):
            with resources.as_file(vendeur.joinpath(nom)) as src:
                shutil.copyfile(src, os.path.join(dossier, nom))
        # petit fichier public servant seulement à détecter une nouvelle version des prévisions
        with open(os.path.join(dossier, "version.json"), "w", encoding="utf-8") as f:
            json.dump({"genere_le": payload["genere_le"]}, f)
        seo.generer(payload, dossier, CSP)
        cname = os.path.join(dossier, "CNAME")
        if config.DOMAINE:
            with open(cname, "w", encoding="utf-8") as f:
                f.write(config.DOMAINE + "\n")
        elif os.path.exists(cname):
            os.remove(cname)
        _ecrire_anglais(gabarit, donnees, dossier, lib)
        try:   # version 92 : chiffres.json public + contrôle des anciens chiffres écrits à la main
            chiffres.ecrire_json(dossier)
            for x in chiffres.controler(dossier):
                print(f"Chiffre incohérent à corriger : {x}")
        except Exception as e:
            print(f"Contrôle des chiffres impossible : {e}")
        ancien = os.path.join(dossier, "donnees.json")
        if os.path.exists(ancien):
            os.remove(ancien)
    return chemin
