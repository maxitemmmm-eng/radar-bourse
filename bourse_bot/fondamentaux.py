"""Données fondamentales des entreprises (Yahoo Finance) : PER, marges, dette, rentabilité…

Affichées dans l'onglet « Entreprise » de chaque action. Elles n'entrent PAS dans le modèle :
Yahoo ne donne que les valeurs actuelles, sans historique, donc impossible de mesurer leur effet.
"""
from __future__ import annotations

import time
import zlib
from datetime import datetime, timedelta, timezone

from . import data

CHAMPS = {
    # clé Yahoo : (libellé, format, explication simple)
    "marketCap": ("Capitalisation", "montant", "Valeur totale de l'entreprise en Bourse."),
    "trailingPE": ("PER (12 derniers mois)", "x", "Prix de l'action divisé par le bénéfice par action. Plus il est élevé, plus le marché paie cher chaque euro de bénéfice."),
    "forwardPE": ("PER attendu", "x", "Même calcul avec les bénéfices prévus par les analystes pour l'année qui vient."),
    "pegRatio": ("PEG", "x", "PER divisé par la croissance attendue. Autour de 1 : prix cohérent avec la croissance."),
    "revenueGrowth": ("Croissance du chiffre d'affaires", "pct", "Évolution des ventes sur un an."),
    "profitMargins": ("Marge nette", "pct", "Part du chiffre d'affaires qui reste en bénéfice."),
    "returnOnEquity": ("Rentabilité des capitaux (ROE)", "pct", "Bénéfice rapporté à l'argent des actionnaires. Au-dessus de 15 % : très rentable."),
    "debtToEquity": ("Dette / capitaux propres", "ratio", "Poids de la dette. Au-dessus de 200 % : entreprise très endettée."),
    "dividendYield": ("Rendement du dividende", "pct_brut", "Dividende annuel rapporté au prix de l'action."),
    "freeCashflow": ("Trésorerie disponible (free cash-flow)", "montant", "Argent réellement généré après les investissements."),
    # version 103 : les fonds propres (ce qui appartient vraiment aux actionnaires) et le bilan simplifié
    "priceToBook": ("Cours / fonds propres (price-to-book)", "x", "Prix payé en Bourse pour 1 € de fonds propres. Sous 1 : l'action vaut moins que ses fonds propres."),
    "totalCash": ("Trésorerie au bilan", "montant", "Argent disponible sur les comptes de l'entreprise."),
    "totalDebt": ("Dette totale", "montant", "Tout ce que l'entreprise a emprunté."),
}
# calculé : fonds propres = valeur comptable par action × nombre d'actions (même devise que les comptes)
CHAMPS_CALCULES = {"fondsPropres": ("Fonds propres (capitaux propres)", "montant", "Ce qui resterait aux actionnaires si l'entreprise vendait tout et remboursait toutes ses dettes.")}


def _demo(ticker: str) -> dict:
    r = zlib.crc32(ticker.encode())
    jours = r % 60
    f = lambda a, b, k: a + (r >> k) % 1000 / 1000 * (b - a)
    return {"secteur": "Démo (données fictives)", "devise": data.devise(ticker), "valeurs": {
        "marketCap": f(5e9, 3e12, 1), "trailingPE": f(8, 45, 3), "forwardPE": f(8, 35, 5),
        "pegRatio": f(0.5, 3, 7), "revenueGrowth": f(-0.05, 0.3, 9), "profitMargins": f(0.02, 0.35, 11),
        "returnOnEquity": f(0.03, 0.45, 13), "debtToEquity": f(10, 250, 15), "dividendYield": f(0, 4, 17),
        "freeCashflow": f(1e8, 9e10, 19), "priceToBook": f(0.6, 9, 21), "totalCash": f(1e8, 6e10, 23),
        "totalDebt": f(1e8, 9e10, 25), "fondsPropres": f(1e9, 2e11, 27)},
        "resultats_le": (datetime.now() + timedelta(days=jours)).strftime("%Y-%m-%d")}


def rendement_dividende(info: dict) -> float | None:
    """Rendement du dividende en %, recoupé (version 182). Yahoo annonce parfois un vieux dividende non ajusté d'une
    division d'actions (Michelin : 4,50 € au lieu de 1,38 €, soit « 13,7 % » au lieu de 4 %). On compare donc le dividende
    annoncé au dividende réellement versé sur 12 mois : s'ils s'écartent nettement, on garde le plus petit."""
    nb = lambda k: info.get(k) if isinstance(info.get(k), (int, float)) and info.get(k) == info.get(k) else None
    px = nb("currentPrice") or nb("regularMarketPrice")
    if not px or px <= 0:
        v = nb("dividendYield")
        return float(v) if v is not None and 0 <= v <= 25 else None
    annonce, verse = nb("dividendRate"), nb("trailingAnnualDividendRate")
    candidats = [float(x) / px * 100 for x in (annonce, verse) if x is not None and x > 0]
    if not candidats:
        return 0.0 if 0 in (annonce, verse) else None
    r = min(candidats) if max(candidats) > 1.6 * min(candidats) else candidats[0]
    return r if r <= 25 else None   # valeur incohérente : on préfère ne rien afficher


def recuperer(ticker: str, marche: str) -> dict | None:
    if ticker.endswith("-USD") or ticker.startswith("^") or marche == "etf":
        return None  # pas de fondamentaux pour les cryptos, indices et ETF
    if data.DEMO:
        return _demo(ticker)
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info or {}
    except Exception:
        return None
    if info.get("quoteType") not in (None, "EQUITY"):
        return None
    valeurs = {}
    for k in CHAMPS:
        v = info.get(k)
        if isinstance(v, (int, float)) and v == v:
            valeurs[k] = float(v)
    # Rendement du dividende en % : Yahoo a changé plusieurs fois de format (0,0041 ou 0,41 pour 0,41 %), ce qui affichait
    # « 31 % » pour Apple. Version 109 : on le recalcule nous-mêmes (dividende annuel ÷ cours), sinon on garde le format en %.
    rdt = rendement_dividende(info)
    valeurs.pop("dividendYield", None)
    if rdt is not None:
        valeurs["dividendYield"] = rdt
    resultats = None
    for cle in ("earningsTimestamp", "earningsTimestampStart"):
        ts = info.get(cle)
        if isinstance(ts, (int, float)) and ts > 0:
            resultats = datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
            break
    # version 63 : comptes publiés dans une autre devise que le cours (ex. Toyota en yens, cotée en dollars) :
    # les montants seraient faux (« -3 600 Md $ »), on ne garde que les ratios et la capitalisation (dans la devise du cours)
    bv, nb = info.get("bookValue"), info.get("sharesOutstanding")
    if isinstance(bv, (int, float)) and isinstance(nb, (int, float)) and bv == bv and nb > 0:
        valeurs["fondsPropres"] = float(bv) * float(nb)
    if info.get("financialCurrency") and info.get("currency") and info["financialCurrency"] != info["currency"]:
        for k in ("freeCashflow", "totalCash", "totalDebt", "fondsPropres"):   # montants dans une autre devise : on ne les montre pas
            valeurs.pop(k, None)
    if not valeurs and not resultats:
        return None
    # version 125 : carte d'identité réelle de l'entreprise (siège, effectif, site officiel) : des faits propres à chaque fiche
    profil = {}
    for cle, nom in (("city", "ville"), ("country", "pays"), ("website", "site"), ("industry", "industrie")):
        if isinstance(info.get(cle), str) and 0 < len(info[cle]) < 120:
            profil[nom] = info[cle].strip()
    if isinstance(info.get("fullTimeEmployees"), (int, float)) and info["fullTimeEmployees"] > 0:
        profil["salaries"] = int(info["fullTimeEmployees"])
    return {"secteur": info.get("sector") or "", "devise": "€" if info.get("currency") == "EUR" else "$",
            "valeurs": valeurs, "resultats_le": resultats, "profil": profil}


ELARGISSEMENT_RESULTATS = 1.3   # règle de prudence fixe (non mesurée) : +30 % d'amplitude


def elargir_fourchette(a) -> None:
    """Une publication de résultats avant l'échéance peut faire bouger le cours bien plus que
    d'habitude : on élargit les scénarios bas et haut autour du scénario central."""
    if len(a.quantiles or ()) != 3 or a.fourchette_elargie:
        return
    b, m, h = a.quantiles
    k = ELARGISSEMENT_RESULTATS
    a.quantiles = (m - (m - b) * k, m, m + (h - m) * k)
    if len(a.extremes or ()) == 2:
        eb, eh = a.extremes
        a.extremes = (m - (m - eb) * k, m + (eh - m) * k)
    a.fourchette_elargie = True


def enrichir(analyses) -> None:
    aujourd_hui = datetime.now().date()
    for a in analyses:
        appel = []
        if data.DEMO:
            a.fondamentaux = recuperer(a.ticker, a.marche)
        else:   # les fondamentaux changent peu : une fois par jour suffit (cache de 20 h)
            a.fondamentaux = data.cache_json("fondamentaux3", a.ticker, 20,   # version 182 : nouveau cache (dividende recoupé)
                                             lambda: appel.append(1) or recuperer(a.ticker, a.marche))
        date = (a.fondamentaux or {}).get("resultats_le")
        if date:
            ecart = (datetime.strptime(date, "%Y-%m-%d").date() - aujourd_hui).days
            if 0 <= ecart <= 30:
                a.resultats_le = date
                quand = "aujourd'hui" if ecart == 0 else "demain" if ecart == 1 else f"dans {ecart} jours"
                a.alertes.insert(0, f"📅 Résultats trimestriels {quand} ({datetime.strptime(date, '%Y-%m-%d'):%d/%m}) : "
                                    "le cours peut bouger fortement, même au-delà de la fourchette prévue")
                if ecart <= 28:   # publication avant l'échéance de la prévision (~20 séances)
                    elargir_fourchette(a)
        if appel and a.fondamentaux is not None:
            time.sleep(0.2)


def libelles() -> dict:
    return {k: {"libelle": l, "format": f, "aide": aide} for k, (l, f, aide) in CHAMPS.items()}
